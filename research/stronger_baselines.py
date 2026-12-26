import os
from pathlib import Path
import cv2,numpy as np
cv2.setNumThreads(1)
def mask_for(cache,r):
    a=cv2.imread(str(cache/(r['id']+'.png')),cv2.IMREAD_UNCHANGED)
    return np.ascontiguousarray(a[:,:,:3]),a[:,:,3]>127
def iou(a,b):
    return float((a&b).sum() / max((a|b).sum(),1))
def tuned_shape(rows,cache,template):
    probs=np.arange(0.10,0.601,0.025)
    table=[]
    for r in rows:
        if int(r['n'])==0: continue
        _,y=mask_for(cache,r)
        score=cv2.resize(template,y.shape[::-1],interpolation=cv2.INTER_LINEAR)
        table.append([iou(score>p,y) for p in probs])
    m=np.asarray(table).mean(0)
    return float(probs[m.argmax()]),float(max(m))
def graph_cut(img):
    h,w=img.shape[:2]
    dx=max(1,int(.05*w));dy=max(1,int(.05*h))
    mask=np.zeros((h,w),np.uint8)
    cv2.setRNGSeed(1709)
    try:
        cv2.grabCut(img,mask,(dx,dy,w-2*dx,h-2*dy),None,None,3,cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return np.zeros((h,w),bool)
    return mask%2==1
def benchmark(rows,cache,template,th):
    from concurrent.futures import ThreadPoolExecutor
    def one(r):
        frame,y=mask_for(cache,r)
        prior=cv2.resize(template,y.shape[::-1],interpolation=cv2.INTER_LINEAR)>th
        return dict(id=r['id'],shape_tuned=iou(prior,y),grabcut=iou(graph_cut(frame),y))
    records=[]
    chosen=[r for r in rows if int(r['n'])>0]
    with ThreadPoolExecutor(max_workers=min(3,os.cpu_count() or 1)) as workers:
        for i,rec in enumerate(workers.map(one,chosen),1):
            records.append(rec)
            if i%250==0:print('GrabCut',i,'of',len(chosen),flush=True)
    return records
if __name__=='__main__':
    import csv,psutil
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    P=Path('work/data/oi')
    C=P/'cache-320'
    dst=Path('work/experiments/PS-OI-01')
    rr=list(csv.DictReader((P/'clean.csv').open()))
    dev=[q for q in rr if q['split']=='validation']
    t=np.load(dst/'prior.npy')
    th,score=tuned_shape(dev,C,t);print('tuned prior',th,score)
    vals=benchmark(dev,C,t,th)
    print('GrabCut',np.mean([x['grabcut'] for x in vals]))
    with (dst/'classical_dev.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=vals[0].keys());out.writeheader();out.writerows(vals)
