"""Exploratory out-of-domain audit. Approximate animal lookalikes, not labelled true negatives."""
from pathlib import Path
import numpy as np,pandas as pd,cv2,io,os,hashlib,csv,json
from source_oi import P,rows,PET,get_images
from measure import deploy_session,features,infer_pair,frame_rgb
from policy import passable,predict_policy
def lookalikes(session,cfg):
    # Exclude every original candidate ID and contributor. Require a different class with an instance mask.
    existing=list(rows(P/'candidate.csv'))
    occupied={r['group'] for r in existing}
    forbidden={r['id'] for r in existing}
    targets={
        '/m/0kmg4':'Teddy bear','/m/01dws':'Bear','/m/07dm6':'Tiger','/m/096mb':'Lion','/m/06mf6':'Rabbit',
        '/m/07bgp':'Sheep','/m/03k3r':'Horse','/m/071qp':'Squirrel','/m/0306r':'Fox','/m/01xq0k1':'Cattle'}
    for lab in rows(P/'test-human.csv'):
        if lab['LabelName'] in PET and lab['Confidence']=='1': forbidden.add(lab['ImageID'])
    matches={}
    for lab in rows(P/'test.csv'):
        cat,key=lab['LabelName'],lab['ImageID']
        if cat in PET:forbidden.add(key)
        if cat in targets:
            area=(float(lab['BoxXMax'])-float(lab['BoxXMin']))*(float(lab['BoxYMax'])-float(lab['BoxYMin']))
            if area>=.12:matches[key]=max(matches.get(key,(0,'')),(area,targets[cat]))
    source=[]
    for item in rows(P/'test-md.csv'):
        key=item['ImageID']
        if key in forbidden or key not in matches or item['License']!='https://creativecommons.org/licenses/by/2.0/': continue
        author=item['AuthorProfileURL'].rstrip('/') or item['Author'] or key
        grp=hashlib.sha256(author.encode('utf-8')).hexdigest()[:20]
        name=matches[key][1]
        source.append(dict(id=key,split='test',group=grp,source=item['OriginalLandingURL'],author=item['Author'],
            title=item['Title'],license=item['License'],rotation=item['Rotation'],label=name))
    chosen=[];counts={}
    for cand in sorted(source,key=lambda r:hashlib.sha256(('stress-animal-v1/'+r['id']).encode()).hexdigest()):
        k=cand['label']
        if cand['group'] in occupied or counts.get(k,0)>=30:continue
        occupied.add(cand['group']);counts[k]=counts.get(k,0)+1;chosen.append(cand)
    assert len(chosen)>100
    with (P/'challenge-credits.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=chosen[0].keys());writer.writeheader();writer.writerows(chosen)
    get_images(chosen,6)
    missing=[r for r in chosen if not (P/'jpg'/(r['id']+'.jpg')).is_file()]
    if missing:get_images(missing,2)
    numbers=[]
    fingerprint=hashlib.sha256()
    for r in chosen:
        data=(P/'jpg'/(r['id']+'.jpg')).read_bytes()
        fingerprint.update(r['id'].encode()+hashlib.sha256(data).digest())
        im=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
        k=int(float(r['rotation'] or 0))//90 if r['rotation']!='nan' else 0
        if k: im=np.rot90(im,k).copy()
        rgb,box=frame_rgb(im)
        f,_=features(*infer_pair(session,rgb,box))
        numbers.append(dict(label=r['label'],**f))
    panel=pd.DataFrame(numbers)
    panel['auto']=passable(panel)&(predict_policy(panel,cfg)>=cfg['cut'])
    counts=panel.groupby('label').auto.agg(['size','sum','mean']).reset_index()
    return dict(n=len(panel),automatic=int(panel.auto.sum()),rate=float(panel.auto.mean()),
                by_label=counts.to_dict(orient='records'),source_sha=fingerprint.hexdigest())
if __name__=='__main__':
    base=Path('work/experiments/PS-OI-01')
    cv2.setNumThreads(1)
    cfg=json.loads((base/'model.json').read_text())
    m=deploy_session(base/json.loads((base/'decision.json').read_text())['filename'])
    stats=lookalikes(m,cfg)
    (base/'lookalikes.json').write_text(json.dumps(stats,indent=2))
    print(stats)
