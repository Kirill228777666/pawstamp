"""Post-selection diagnostics. No threshold fitting. A single representative per contributor."""
import hashlib
from pathlib import Path
import cv2,numpy as np,pandas as pd
from measure import frame_rgb,infer_pair,features,iou,USABLE
from policy import apply_policy
from report_metrics import cluster_interval

def shifts(rows,cache,frozen,session,cfg,n=300):
    def order(r):return hashlib.sha256(('stress01-'+r['id']).encode()).hexdigest()
    chosen=[]; groups=set()
    for r in sorted(rows,key=order):
        if int(r['n'])==0 or r['group'] in groups:continue
        groups.add(r['group']);chosen.append(r)
        if len(chosen)==n:break
    assert len(chosen)==n
    base=frozen.set_index('id',drop=False).loc[[r['id'] for r in chosen]].reset_index(drop=True)
    stats=[]
    for r in chosen:
        f=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)
        label=f[:,:,3]>127
        bgr=f[:,:,:3].copy()
        h,w=bgr.shape[:2]
        s=80/max(h,w)
        small=cv2.resize(bgr,(max(1,round(w*s)),max(1,round(h*s))),interpolation=cv2.INTER_AREA)
        restored=cv2.resize(small,(w,h),interpolation=cv2.INTER_LINEAR)
        for name,input_ in [('Quarter resolution',restored),('Underexposure',np.rint(bgr*.32).astype('uint8')),
            ('Gaussian blur',cv2.GaussianBlur(bgr,(0,0),3.0))]:
            rgb,box=frame_rgb(input_)
            vals,mask=features(*infer_pair(session,rgb,box))
            stats.append(dict(id=r['id'],group=r['group'],n=int(r['n']),fused=iou(mask,label),condition=name,**vals))
    baseline=base[base.n>0].reset_index(drop=True)
    modified=apply_policy(pd.DataFrame(stats),cfg)
    def row(name,t):
        t=t.reset_index(drop=True)
        assert list(t.id)==list(baseline.id)
        diff=cluster_interval(t,t.fused-baseline.fused)
        return dict(condition=name,n=len(t),mean_iou=float(t.fused.mean()),delta=diff['mean'],
                    low=diff['lo'],high=diff['hi'],accepted=int(t.auto.sum()),failed=int((t.auto&~t.good).sum()),
                    selected_precision=float(t.good[t.auto].mean()) if t.auto.any() else None,
                    frames=int((~t.auto).sum()))
    return [row('Original',baseline)]+[row(k,g) for k,g in modified.groupby('condition',sort=False)]
