"""Make a development-only choice, then evaluate once. Never modify a frozen decision."""
import hashlib,sys,os,json,time,shutil
import numpy as np,pandas as pd,cv2
from datetime import datetime,timezone
from pathlib import Path
from measure import deploy_session,measure_rows,load_rows,PIXEL,USABLE,AREA
from policy import fit_policy,apply_policy
from report_metrics import with_baselines,summary_test,facts,tuned_shape
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def save(path,data):Path(path).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')
def plan(out,data):
    if (out/'decision.json').exists():
        print('Reusing the immutable decision.')
        return load(out/'decision.json')
    runs={k:load(out/(k+'.json')) for k in ['small','large']}
    scores={name:d['best_dev_iou'] for name,d in runs.items()}
    for name,r in runs.items():
        assert not r['test_used'] and r['epochs']==14 and r['batch']==24 and r['seed']==1709
        assert r['cohort']==runs['small']['cohort'] and r['train']==9619 and r['val']==607
        assert max(h['dev_iou'] for h in r['history'])==scores[name]
    chosen='large' if scores['large']-scores['small']>=.01 else 'small'
    comparison=load(out/(chosen+'_comparison.json'))
    prec='half' if comparison['half']['iou']>=comparison['full']['iou']-.001 else 'full'
    assert comparison['packed_ok']==(prec=='half')
    base=chosen+'_'+prec
    dev=pd.read_csv(out/(base+'_dev.csv'),dtype={'id':str,'group':str})
    assert len(dev)==607 and (dev.n>0).sum()==407
    cfg,p,metrics,curve=fit_policy(dev,'PS-OI-01-'+chosen+'-'+prec)
    print('Gate regularized logistic OOF',metrics,flush=True)
    save(out/(chosen+'_gate.json'),cfg)
    save(out/(chosen+'_oof.json'),metrics)
    save(out/'model.json',cfg)
    fname=base+'.onnx'
    hashes=load(out/(chosen+'_export.json'))
    assert sha(out/fname)==hashes['packed_sha' if prec=='half' else 'fp32_sha']
    assert sha(out/(chosen+'.safetensors'))==hashes['source_sha']
    template=np.load(out/'prior.npy',allow_pickle=False)
    threshold,dev_prior=tuned_shape(load_rows(data/'clean.csv','validation'),data/'cache-320',template)
    print('Dev prior',threshold,dev_prior)
    frozen=dict(run='PS-OI-01',when=datetime.now(timezone.utc).isoformat(),selected=chosen,storage=prec,
                checkpoint_best_dev=scores,large_margin_required=.01,storage_allowed_loss=.001,
                version=cfg['version'],prior_threshold=threshold,gate_cut=cfg['cut'],area=AREA,
                pixel=PIXEL,usable=USABLE,quality_target=.94,negative_ceiling=.02,score_opened=False,
                cohort=runs['small']['cohort'],filename=fname,model_sha=sha(out/fname),
                weights_sha=hashes['source_sha'],gate_sha=sha(out/'model.json'),prior_sha=sha(out/'prior.npy'),
                evaluation=dict(author_bootstrap=5000,seed=7017,boundary_tolerance_px=3,
                 slices=['cat','dog','one','multiple','<10%','10-40%','>=40%','luma<70','luma>=70']))
    save(out/'decision.json',frozen)
    print('Locked',frozen,sha(out/'decision.json'),flush=True)
    return frozen
def test(out,data):
    assert (out/'decision.json').exists(), 'Lock the policy before evaluating.'
    frozen=load(out/'decision.json');cfg=load(out/'model.json')
    assert sha(out/'model.json')==frozen['gate_sha'] and sha(out/'prior.npy')==frozen['prior_sha']
    assert sha(out/frozen['filename'])==frozen['model_sha']
    assert (cfg['version'],cfg['cut'],cfg['pixel'])==(frozen['version'],frozen['gate_cut'],frozen['pixel'])
    rows=load_rows(data/'clean.csv','test')
    assert hashlib.sha256(''.join(r['id']+r['split']+r['sha256'] for r in rows).encode()).hexdigest()=='62fbe474397426c1c3af468f130bdfe310a75caf3258d1e1511c83c59ffb0038'
    assert len(rows)==2190
    template=np.load(out/'prior.npy',allow_pickle=False)
    path=out/'locked_test_raw.csv'
    if not path.is_file():
        model=deploy_session(out/frozen['filename'])
        test=measure_rows(model,rows,data/'cache-320')
        test.to_csv(path,index=False)
    else:
        test=pd.read_csv(path,dtype={'id':str,'group':str})
        assert list(test.id)==[r['id'] for r in rows]
    print('Prepared frozen inference. Measuring controls and baselines.',flush=True)
    measured=apply_policy(test,cfg)
    full=with_baselines(measured,rows,data/'cache-320',template,frozen['prior_threshold'])
    full.to_csv(out/'locked_test.csv',index=False)
    print('Computing intervals.',flush=True)
    summary=summary_test(full,cfg);summary['decision_sha']=sha(out/'decision.json')
    save(out/'summary.json',summary)
    print('Test means',summary['means'])
    print('Selective routing',summary['gate'])
    print('Intervals',summary['intervals'])
    save(out/'calibrated.json',dict(cfg,**facts(summary)))
    print('Locked report',sha(out/'summary.json'),facts(summary)['facts'])
if __name__=='__main__':
    cv2.setNumThreads(1)
    out=Path(os.environ.get('PAW_EXP','work/experiments/PS-OI-01'))
    data=Path(os.environ.get('PAW_DATA','work/data/oi'))
    if sys.argv[1]=='lock':plan(out,data)
    elif sys.argv[1]=='test':test(out,data)
    else: raise SystemExit('Choose lock or test')
