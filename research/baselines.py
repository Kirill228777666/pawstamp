from pathlib import Path
import cv2,numpy as np,csv,os,sys,hashlib,time
from collections import Counter
cv2.setNumThreads(1)
def train_template(records,cache):
    total=np.zeros((80,80),dtype=np.float64)
    count=0
    for r in records:
        if int(r['n'])==0: continue
        label=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)[:,:,3]
        total+=cv2.resize(label,(80,80),interpolation=cv2.INTER_AREA).astype(float)/255.
        count+=1
    return (total/count).astype(np.float32)
def measure_simple(records,cache,template):
    tab=[]
    for r in records:
        if int(r['n'])==0: continue
        label=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)[:,:,3]>127
        h,w=label.shape; y,x=np.ogrid[:h,:w]
        ell=((x+.5-w/2)/(.38*w))**2+((y+.5-h/2)/(.45*h))**2<=1.
        fitted=cv2.resize(template,(w,h),interpolation=cv2.INTER_LINEAR)>=.5
        row=dict(id=r['id'],group=r['group'],frame=float(label.mean()))
        for nm,pred in [('ellipse',ell),('prior',fitted)]:
            row[nm]=float((pred&label).sum()/(pred|label).sum())
        tab.append(row)
    return tab
if __name__=='__main__':
    P=Path('work/data/oi')
    C=P/'cache-320'
    dst=Path('work/experiments/PS-OI-01')
    rr=list(csv.DictReader((P/'clean.csv').open()))
    train=[q for q in rr if q['split']=='train']
    dev=[q for q in rr if q['split']=='validation']
    t=train_template(train,C);np.save(dst/'prior.npy',t)
    scores=measure_simple(dev,C,t)
    with (dst/'baseline_dev.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=scores[0].keys());out.writeheader();out.writerows(scores)
    for met in ['frame','ellipse','prior']:
        a=np.array([r[met] for r in scores])
        print(len(a),met,a.mean(),np.quantile(a,[.1,.5,.9]),(a>=.7).mean())
