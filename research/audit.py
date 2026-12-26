"""Deterministic image decoding, padding and cross-split duplicate audit."""
import os, csv, hashlib, time, sys, json, cv2, numpy as np
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
P=Path(os.environ.get('PAW_DATA','work/data/oi'))
SIDE=320
CACHE=P/f'cache-{SIDE}'
CACHE.mkdir(exist_ok=True,parents=True)
cv2.setNumThreads(1)
def packhash(img):
    tiny=cv2.resize(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(32,32),interpolation=cv2.INTER_AREA)
    freq=cv2.dct(tiny.astype(np.float32))[:8,:8].ravel()
    return np.packbits(freq>np.median(freq)).tobytes().hex()
def prepare(r):
    im=r['id']
    fn=P/'jpg'/(im+'.jpg')
    if not fn.is_file(): return {'id':im,'error':'absent'}
    data=fn.read_bytes()
    bgr=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
    if bgr is None: return {'id':im,'error':'decode'}
    h,w=bgr.shape[:2]
    k=int(float(r['rotation'] or 0))//90 if r['rotation']!='nan' else 0
    if k: bgr=np.rot90(bgr,k).copy()
    h0,w0=bgr.shape[:2]
    a=SIDE/max(h0,w0)
    W,H=max(1,int(w0*a+.5)),max(1,int(h0*a+.5))
    l,t=(SIDE-W)//2,(SIDE-H)//2
    frame=cv2.resize(bgr,(W,H),interpolation=cv2.INTER_AREA if a<1 else cv2.INTER_LINEAR)
    mask=np.zeros((H,W),np.uint8)
    for m in r['masks'].split():
        y=cv2.imread(str(P/'masks'/m),0)
        if y is None: return {'id':im,'error':'no mask'}
        if abs((y.shape[1]/y.shape[0])/(w/h)-1)>.02: return {'id':im,'error':'aspect mismatch'}
        if k: y=np.rot90(y,k).copy()
        mask=np.maximum(mask,cv2.resize(y,(W,H),interpolation=cv2.INTER_NEAREST))
    mask=(mask>=128).astype('uint8')*255
    n=int(r['n'])
    if bool(mask.any())!=bool(n): return {'id':im,'error':'empty label'}
    pil=np.dstack((frame,mask))
    assert cv2.imwrite(str(CACHE/(im+'.png')),pil,[cv2.IMWRITE_PNG_COMPRESSION,1])
    return dict(id=im,split=r['split'],group=r['group'],species=r['species'],n=n,
                h=H,w=W,brightness=round(float(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY).mean()),3),
                fraction=round(float(mask.mean()/255),7),sha256=hashlib.sha256(data).hexdigest(),
                phash=packhash(bgr),flip=packhash(bgr[:,::-1]))
def dedup(items):
    # Seven unequal-width disjoint slices of 64 bits. Hamming <=6 implies a shared slice.
    bins=defaultdict(list); retained=[]; log=[]
    limits=[(9*j,511 if j<6 else 1023) for j in range(7)]
    for r in sorted(items,key=lambda q:(('test','validation','train').index(q['split']),q['id'])):
        a,b=[int(r[x],16) for x in ('phash','flip')]
        candidates=set()
        for v in (a,b):
            for i,mask in limits: candidates.update(bins.get((i,(v>>i)&mask),[]))
        nearest=min((((v^h).bit_count(),im,s) for h,im,s in candidates for v in (a,b)),default=(65,None,None))
        if nearest[0]<=6:
            log.append((r['id'],r['split'],*nearest)); continue
        retained.append(r)
        for i,mask in limits: bins[(i,(a>>i)&mask)].append((a,r['id'],r['split']))
    assert len({r['sha256'] for r in retained})==len(retained)
    assert len({r['group'] for r in retained})==len({(r['group'],r['split']) for r in retained})
    return retained,log
def process(records,jobs=3,incremental=False):
    from time import perf_counter
    started=perf_counter()
    prev={}
    partfile=P/'audit.jsonl'
    if incremental and partfile.exists():
        prev={q['id']:q for q in map(json.loads,partfile.read_text().splitlines()) if (CACHE/(q['id']+'.png')).exists()}
    todo=[r for r in records if r['id'] not in prev and (P/'jpg'/(r['id']+'.jpg')).is_file()]
    errors=[]
    with ThreadPoolExecutor(jobs) as pool,partfile.open('a' if incremental else 'w') as fout:
        for i,r in enumerate(pool.map(prepare,todo)):
            if 'error' in r:
                errors.append(r); continue
            prev[r['id']]=r; print(json.dumps(r),file=fout)
            if (i+1)%1000==0: print('cache',i+1,'/',len(todo),round(perf_counter()-started,1),'s')
    print('decode errors',len(errors),errors[:5], 'unavailable',len(records)-len(prev)-len(errors))
    if len(prev)+len(errors)!=len(records): return
    keep,duplicates=dedup(prev.values())
    print('dropped near copies',len(duplicates),Counter((x[1],x[4]) for x in duplicates))
    print('retained',Counter((r['split'],r['species']) for r in keep))
    with (P/'clean.csv').open('w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=list(keep[0]));out.writeheader();out.writerows(keep)
    (P/'drop.json').write_text(json.dumps({'errors':errors,'near_duplicates':duplicates}))
    return keep
if __name__=='__main__':
    with (P/'candidate.csv').open(encoding='utf-8') as f: process(list(csv.DictReader(f)),incremental=True)
