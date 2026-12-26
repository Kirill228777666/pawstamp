"""Purely local research CLI. Run from the repository root.
smoke      Check the shipped app graph twice on the two synthetic photos.
evaluation Rebuild the external evaluation cohort using the public sources and a pinned dataset.
train      Fit and select both networks from the public pretrained files, in a NEW destination.
"""
import argparse,sys,os,hashlib,time,json
from pathlib import Path
import cv2,numpy as np,pandas as pd
from measure import deploy_session,infer_pair,features,frame_rgb,measure_rows,load_rows
from policy import fit_policy,apply_policy,predict_policy,passable
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,obj):Path(p).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
def fingerprint(rows):
    return hashlib.sha256(''.join(r['id']+r['split']+r['sha256'] for r in rows).encode()).hexdigest()
def materialize(cache,training=False):
    from source_oi import get_masks,get_images
    from choose_oi import build
    from audit import process
    sections=['test','validation']+(['train'] if training else [])
    if (cache/'clean.csv').exists():
        data=[r for s in sections for r in load_rows(cache/'clean.csv',s)]
        assert not training or len(data)==12416,'For training use a separate complete cache.'
    else:
        chosen=[r for r in build() if r['split'] in sections]
        for s in sections:
            batch=[r for r in chosen if r['split']==s]
            get_masks(s,batch)
            get_images(batch,6)
            missing=[q for q in batch if not (cache/'jpg'/(q['id']+'.jpg')).exists()]
            if missing:get_images(missing,2)
        data=process(chosen,jobs=3)
    assert data, 'Missing external files. Re-run to retry without changing the cohort.'
    for section,expected in [('validation','a65d4bca8f87bdb9ab92415477613e6e79a2e1d160b5e93de1475f967419ab4b'),
                             ('test','62fbe474397426c1c3af468f130bdfe310a75caf3258d1e1511c83c59ffb0038')]:
        assert fingerprint([r for r in data if r['split']==section])==expected
    if training:assert fingerprint(data)==load(ROOT/'evidence/decision.json')['cohort']
    return data
def smoke():
    app=ROOT/'src/ml'
    cfg=load(app/'policy.json')
    decision=load(ROOT/'evidence/decision.json')
    graph=app/'cutout.onnx'
    assert sha(graph)==decision['model_sha'] and cfg['version']==decision['version']
    assert cfg['cut']==decision['gate_cut']
    assert any(sha(p)==decision['model_sha'] for p in (ROOT/'docs/assets').glob('*.onnx'))
    session=deploy_session(graph)
    print('Verified',decision['version'],sha(graph))
    for example in ('mochi','pair'):
        img=cv2.imread(str(ROOT/'examples'/(example+'.png')))
        assert img is not None
        rgb,box=frame_rgb(img)
        t0=time.perf_counter()
        stats,fg=features(*infer_pair(session,rgb,box))
        elapsed=time.perf_counter()-t0
        tab=pd.DataFrame([stats])
        score=float(predict_policy(tab,cfg)[0])
        assert 0<=score<=1 and fg.size==box[2]*box[3]
        print(example,round(score,4),'frame' if score<cfg['cut'] or not passable(tab)[0] else 'cutout',round(elapsed*1000),'ms')
def evaluate(cache,inbox,out):
    from report_metrics import with_baselines,summary_test,tuned_shape
    from focus_study import focus_study
    from stress import shifts
    from species_gap import compare_animals
    from lookalikes import lookalikes
    files=load(ROOT/'research/pawstamp-hashes.json')
    for f,h in files.items():assert Path(f).name==f and sha(inbox/f)==h,f
    decision=load(inbox/'decision.json')
    cfg=load(inbox/'calibrated.json')
    net=deploy_session(inbox/decision['filename'])
    samples=materialize(cache)
    images=cache/'cache-320'
    dev=[r for r in samples if r['split']=='validation']
    test=[r for r in samples if r['split']=='test']
    template=np.load(inbox/'prior.npy',allow_pickle=False)
    th,_=tuned_shape(dev,images,template)
    assert abs(decision['prior_threshold']-th)<1.e-8
    fit_data=measure_rows(net,dev,images)
    policy,_,stats,_=fit_policy(fit_data,cfg['version'])
    assert abs(policy['cut']-cfg['cut'])<=.011
    save(out/'refit.json',stats)
    frozen=apply_policy(measure_rows(net,test,images),cfg)
    measured=with_baselines(frozen,test,images,template,th)
    answer=summary_test(measured,cfg)
    assert abs(answer['means']['fused']-load(inbox/'summary.json')['means']['fused'])<.001
    save(out/'evaluation.json',answer)
    print('Mean IoU',answer['means'],'routing',answer['gate'])
    save(out/'focus.json',focus_study(measured,net,cfg,images))
    save(out/'stress.json',shifts(test,images,measured,net,cfg))
    save(out/'species.json',compare_animals(measured))
    save(out/'challenge.json',lookalikes(net,cfg))
def train(cache,out):
    import gc,torch,timm
    from petnet import train_one,BACKBONES,SEED,DEVICE
    from baselines import train_template
    from pack_onnx import export_pair
    from measure import compare_dev
    from lock_and_test import plan
    from source_oi import fetch
    if any(out.iterdir()):raise RuntimeError('Please use a new training destination.')
    data=materialize(cache,training=True)
    tr=[r for r in data if r['split']=='train']
    va=[r for r in data if r['split']=='validation']
    assert len(tr)==9619 and len(va)==607
    images=cache/'cache-320'
    np.save(out/'prior.npy',train_template(tr,images))
    for kind in ['small','large']:
        base,revision,expected=BACKBONES[kind]
        pretrained=fetch(f'https://huggingface.co/timm/{base}/resolve/{revision}/model.safetensors',cache/(base+'.safetensors'))
        assert sha(pretrained)==expected
        net,history=train_one(kind,tr,va,images,pretrained,out,epochs=14,bs=24,jobs=0)
        record=dict(run='PS-OI-01-reproduction',kind=kind,history=history,best_dev_iou=max(x['dev_iou'] for x in history),
            seed=SEED,epochs=14,batch=24,device=DEVICE,params=sum(p.numel() for p in net.parameters()),
            cohort=fingerprint(data),torch_version=torch.__version__,timm_version=timm.__version__,
            train=len(tr),val=len(va),test_used=False)
        save(out/(kind+'.json'),record)
        del net
        gc.collect()
        if DEVICE=='cuda':torch.cuda.empty_cache()
        export=export_pair(kind,out/(kind+'.safetensors'),out/(kind+'_full.onnx'),out/(kind+'_half.onnx'))
        save(out/(kind+'_export.json'),export)
        compare_dev(out,kind,cache)
    plan(out,cache)
    print('Reproduction complete. Use an independent test cohort for new performance claims.')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('mode',nargs='?',choices=['smoke','evaluation','train'],default='smoke')
    a.add_argument('--cache',type=Path)
    a.add_argument('--weights',type=Path,default=ROOT/'research/inputs')
    a.add_argument('--out',type=Path)
    o=a.parse_args()
    cv2.setNumThreads(1)
    if o.mode=='smoke':
        smoke()
    else:
        cache=(o.cache or ROOT/'work'/('oi-'+o.mode)).resolve()
        os.environ['PAW_DATA']=str(cache)
        out=(o.out or ROOT/'work'/('results-'+o.mode)).resolve()
        out.mkdir(exist_ok=True,parents=True)
        if o.mode=='evaluation':evaluate(cache,o.weights.resolve(),out)
        else:train(cache,out)
