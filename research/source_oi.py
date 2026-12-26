"""Download published Open Images manifests. Keep data local. Uses only public OI and CVDF mirrors."""
import csv, requests, time, sys, os, io, zipfile, hashlib, re, threading
from collections import Counter, defaultdict
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
P = Path(os.environ.get('PAW_DATA','work/data/oi'))
P.mkdir(exist_ok=True,parents=True)
G='https://storage.googleapis.com/openimages/'
PET={'/m/01yrx':'cat','/m/0bt9lr':'dog'}
PARTS='01234567'
SPLITS=('validation','test','train')
def fetch(url, dest):
    if dest.exists() and dest.stat().st_size>0: return dest
    tmp=dest.with_suffix(dest.suffix+'.part')
    for retry in range(4):
        try:
            with requests.get(url,timeout=(20,95),stream=True) as r:
                r.raise_for_status()
                with tmp.open('wb') as f:
                    for part in r.iter_content(2**19):
                        f.write(part)
                if r.headers.get('Content-Length') and not r.headers.get('Content-Encoding'):
                    assert int(r.headers['Content-Length'])==tmp.stat().st_size
            tmp.replace(dest)
            return dest
        except Exception as e:
            if retry==3: raise
            time.sleep(2**retry)
def rows(path):
    with path.open('r',encoding='utf-8-sig',errors='replace',newline='') as f:
        yield from csv.DictReader(f)
def save(path,items):
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0])); w.writeheader(); w.writerows(items)
def get_split(split, parts=PARTS):
    target=P/(split+'_pets.csv')
    if target.exists(): return list(rows(target))
    ann=fetch(G+'v5/'+split+'-annotations-object-segmentation.csv',P/(split+'.csv'))
    src='train-images-boxable-with-rotation.csv' if split=='train' else split+'-images-with-rotation.csv'
    md=fetch(G+'2018_04/'+split+'/'+src,P/(split+'-md.csv'))
    byid=defaultdict(list)
    with ann.open(encoding='utf-8') as f:
        next(f)
        for line in f:
            if ',/m/01yrx,' not in line and ',/m/0bt9lr,' not in line: continue
            name,im,cls,bid,x1,x2,y1,y2,*_=line.split(',',9)
            if split=='train' and im[0] not in parts: continue
            assert re.fullmatch(r'[0-9a-f]{16}',im) and re.fullmatch(r'[0-9a-z_]+\.png',name)
            byid[im].append((name,PET[cls],(float(x2)-float(x1))*(float(y2)-float(y1))))
    ids=set(byid); print(split,'pet images',len(ids))
    output=[]; lic=Counter()
    for r in rows(md):
        im=r['ImageID']
        if im not in ids: continue
        lic[r['License']]+=1
        if r['License'].replace('http:','https:').rstrip('/')!='https://creativecommons.org/licenses/by/2.0': continue
        masks=byid[im]
        author=r['AuthorProfileURL'].rstrip('/') or r['Author'] or im
        output.append(dict(id=im,split=split,group=hashlib.sha256(author.encode('utf-8')).hexdigest()[:20],
                           species='+'.join(sorted(set(x[1] for x in masks))),n=len(masks),
                           size=round(max(x[2] for x in masks),6),rotation=r['Rotation'],
                           masks=' '.join(sorted(x[0] for x in masks)),license=r['License'],author=r['Author'],
                           title=r['Title'],source=r['OriginalLandingURL']))
    print(split,'license counts',lic,'kept',len(output),'unique authors',len(set(x['group'] for x in output)))
    output.sort(key=lambda r:r['id'])
    save(target,output)
    return output
def get_masks(split, rr):
    (P/'masks').mkdir(exist_ok=True)
    (P/'archives').mkdir(exist_ok=True)
    byprefix=defaultdict(list)
    for r in rr: byprefix[r['id'][0]].extend(r['masks'].split())
    for i,masknames in sorted(byprefix.items()):
        required=[m for m in masknames if not (P/'masks'/m).is_file()]
        if not required: continue
        name=split+'-masks-'+i+'.zip'
        p=fetch(G+'v5/'+split+'-masks/'+name,P/'archives'/name)
        with zipfile.ZipFile(p) as z:
            for m in required:
                assert Path(m).name==m
                (P/'masks'/m).write_bytes(z.read(m))
        print(name,len(required),'masks')
local=threading.local()
def get_jpg(item):
    if not hasattr(local,'session'): local.session=requests.Session()
    im,split=item['id'],item['split']
    path=P/'jpg'/(im+'.jpg')
    if path.exists() and path.stat().st_size>1000: return 0
    assert split in SPLITS and re.fullmatch(r'[0-9a-f]{16}',im)
    for retry in range(4):
        try:
            with local.session.get(f'https://open-images-dataset.s3.amazonaws.com/{split}/{im}.jpg',timeout=(12,40)) as r:
                r.raise_for_status()
                raw=r.content
            if len(raw)<800 or raw[:2]!=b'\xff\xd8': raise ValueError('image unavailable')
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(raw); tmp.replace(path)
            return len(raw)
        except Exception as e:
            if retry==3: return -1
            time.sleep((retry+1)**2)
def get_images(rr,workers=6):
    (P/'jpg').mkdir(exist_ok=True)
    errs=[]; total=0
    with ThreadPoolExecutor(workers) as pool:
        for i,k in enumerate(pool.map(get_jpg,rr),start=1):
            if k<0: errs.append(rr[i-1]['id'])
            else: total+=k
            if i%250==0 or i==len(rr): print('images',i,len(rr),round(total/1e6,1),'MB',len(errs),'errors')
    if errs: print('Unavailable',errs[:20])
if __name__=='__main__':
    records={s:get_split(s) for s in SPLITS}
    with ThreadPoolExecutor(2) as pool:
        a=pool.submit(lambda:[get_masks(s,x) for s,x in records.items()])
        b=pool.submit(lambda:[get_images(x) for s,x in records.items()])
        a.result();b.result()
