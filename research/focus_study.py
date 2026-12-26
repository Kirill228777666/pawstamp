"""Post hoc bounded focus study. The coarse tap is an optimistic label-derived hint for diagnosis."""
import numpy as np,pandas as pd,cv2,math
from measure import frame_rgb,infer_pair,features,iou,USABLE
from policy import apply_policy
from report_metrics import cluster_interval
def cropbox(w,h,cx=.5,cy=.5,z=2.):
    # Match the crop in the client. Coordinates are fractions of the original.
    width=max(1,int(w/z+.5));height=max(1,int(h/z+.5))
    left=max(0,min(w-width,math.floor(cx*w-width*.5+.5)))
    top=max(0,min(h-height,math.floor(cy*h-height*.5+.5)))
    return left,top,width,height
def focus_study(testset,session,cfg,cache):
    source=testset[(testset.n==1)&(testset.fraction<.10)].reset_index(drop=True).copy()
    arms={'Fixed centre':[],'Coarse tap proxy':[]}
    def quantize(x):
        return (np.clip(np.floor(x*4),0,3)+.5)/4
    for r in source.itertuples():
        frame=cv2.imread(str(cache/(r.id+'.png')),cv2.IMREAD_UNCHANGED)
        label=frame[:,:,3]>127
        H,W=label.shape
        y,x=np.nonzero(label)
        hint=quantize((x.mean()+.5)/W),quantize((y.mean()+.5)/H)
        for key,(cx,cy) in [('Fixed centre',(.5,.5)),('Coarse tap proxy',hint)]:
            x0,y0,w,h=cropbox(W,H,cx,cy)
            local=np.ascontiguousarray(frame[y0:y0+h,x0:x0+w,:3])
            rgb,box=frame_rgb(local)
            f,m=features(*infer_pair(session,rgb,box))
            pred=np.zeros_like(label)
            pred[y0:y0+h,x0:x0+w]=cv2.resize(m.astype('uint8'),(w,h),interpolation=cv2.INTER_NEAREST)>0
            arms[key].append(dict(id=r.id,n=1,group=r.group,fused=iou(pred,label),**f))
    def row(name,t):
        assert list(t.id)==list(source.id)
        diff=t.fused-source.fused
        boot=cluster_interval(t,diff)
        return dict(view=name,n=len(t),mean_iou=float(t.fused.mean()),paired_lift=boot['mean'],lo=boot['lo'],hi=boot['hi'],
            higher=int((diff>0).sum()),lower=int((diff<0).sum()),usable=int((t.fused>=USABLE).sum()),
            automatic=int(t.auto.sum()),failed_automatic=int((t.auto&~t.good).sum()))
    return [row('Original',source)]+[row(name,apply_policy(pd.DataFrame(a),cfg)) for name,a in arms.items()]
if __name__=='__main__':
    from measure import deploy_session
    from pathlib import Path
    import json
    base=Path('work/experiments/PS-OI-01')
    data=Path('work/data/oi')
    cv2.setNumThreads(1)
    cfg=json.loads((base/'model.json').read_text())
    m=deploy_session(base/json.loads((base/'decision.json').read_text())['filename'])
    samples=apply_policy(pd.read_csv(base/'locked_test_raw.csv',dtype={'id':str,'group':str}),cfg)
    res=focus_study(samples,m,cfg,data/'cache-320')
    (base/'focus.json').write_text(json.dumps(res,indent=2))
    print(res)
