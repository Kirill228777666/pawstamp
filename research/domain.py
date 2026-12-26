"""Descriptive transfer check. Never fit a model on Pawpularity or treat attention as donation."""
from pathlib import Path
import cv2,numpy as np,pandas as pd,os,time,json
from measure import frame_rgb,infer_pair,features,deploy_session,FEATURES
from policy import passable,predict_policy
CONTEXT=['Subject Focus','Eyes','Face','Near','Action','Accessory','Group','Collage','Human','Occlusion','Info','Blur']
def domain_report(root,session,cfg,hash_id):
    root=Path(root)
    meta=pd.read_csv(root/'train.csv',usecols=['Id']+CONTEXT)
    assert len(meta)==meta.Id.nunique()==9912 and meta[CONTEXT].isin([0,1]).all().all()
    rows=[]
    t=time.perf_counter()
    for i,ident in enumerate(meta.Id):
        photo=cv2.imread(str(root/'train'/(ident+'.jpg')),cv2.IMREAD_COLOR)
        assert photo is not None, 'Incomplete starter files'
        # Match the studio's long-side cap, then the model's 320-pixel letterbox.
        h,w=photo.shape[:2]
        if max(h,w)>1800:
            k=1800/max(h,w)
            photo=cv2.resize(photo,(int(k*w+.5),int(k*h+.5)),interpolation=cv2.INTER_AREA)
        data,box=frame_rgb(photo)
        u,v,z=infer_pair(session,data,box)
        f,_=features(u,v,z)
        rows.append(f)
        if (i+1)%1000==0:
            print('Starter photos',i+1,'of',len(meta),round(time.perf_counter()-t,1),'s',flush=True)
    table=pd.DataFrame(rows)
    assert np.isfinite(table[FEATURES].to_numpy()).all()
    score=predict_policy(table,cfg)
    automatic=passable(table)&(score>=cfg['cut'])
    clean=(meta[['Near','Face','Eyes']].sum(axis=1)==3)&(meta[['Group','Blur','Occlusion','Collage','Human','Info']].sum(axis=1)==0)
    slices=[('All',np.ones(len(table),dtype=bool)),('Clear face proxy',clean),('Other photos',~clean)]
    slices+=[(k,meta[k]==1) for k in CONTEXT]+[(k+' absent',meta[k]==0) for k in CONTEXT]
    result=[]
    for name,q in slices:
        result.append(dict(group=name,n=int(q.sum()),cutouts=int(automatic[q].sum()),
            frames=int((~automatic[q]).sum()),rate=float(automatic[q].mean()),
            mean_quality_score=float(score[q].mean())))
    return dict(model=cfg['version'],sha=hash_id,cut=cfg['cut'],photos=int(len(meta)),groups=result)
def starter_folder(input_folder):
    opts=list(Path(input_folder).glob('petfinder-ai-fur-good/petfinder-pawpularity-score/train.csv'))
    if not opts: opts=list(Path(input_folder).rglob('petfinder-pawpularity-score/train.csv'))
    return opts[0].parent if opts else None
if __name__=='__main__':
    import hashlib
    files=Path(os.environ['PAW_INPUT'])
    cfg=json.loads((files/'calibrated.json').read_text(encoding='utf-8'))
    decision=json.loads((files/'decision.json').read_text(encoding='utf-8'))
    m=files/decision['filename']
    fingerprint=hashlib.sha256(m.read_bytes()).hexdigest()
    assert fingerprint==decision['model_sha']
    cv2.setNumThreads(1)
    report=domain_report(os.environ['PAW_STARTER'],deploy_session(m),cfg,fingerprint)
    out=Path(os.environ.get('PAW_OUT','run'))
    out.mkdir(exist_ok=True,parents=True)
    (out/'transfer.json').write_text(json.dumps(report,indent=2))
    print(report['groups'][:3])
