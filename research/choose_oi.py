"""Specify all cohorts before training. Split and subsample by stable ID, never by prediction."""
from source_oi import G, P, SPLITS, rows, save, get_images, get_split, fetch, PET
import hashlib, csv, os
from collections import Counter
import sys
def build():
    sel=[]; occupied=set()
    all_ids=set()
    for s in ('test','validation','train'):
        ls=get_split(s)
        a=[r for r in ls if r['group'] not in occupied]
        print('pets',s,len(ls),'->',len(a),Counter(r['species'] for r in a))
        occupied.update(r['group'] for r in a)
        all_ids.update(r['id'] for r in ls)
        sel.extend(a)
    for s,cap in (('test',500),('validation',200),('train',1800)):
        tab=fetch(G+'v5/'+s+'-annotations-human-imagelabels-boxable.csv',P/(s+'-human.csv'))
        neg=set(); pos=set()
        with tab.open() as f:
            next(f)
            for line in f:
                if not any(term in line for term in (',/m/04rky,',',/m/0bt9lr,',',/m/01yrx,')): continue
                i,src,k,val=line.strip().split(',')
                if k=='/m/04rky' and val=='0': neg.add(i)
                if k in PET and val=='1': pos.add(i)
        ids=neg-pos-all_ids
        candidates=[]
        for r in rows(P/(s+'-md.csv')):
            if r['ImageID'] not in ids or r['License']!='https://creativecommons.org/licenses/by/2.0/': continue
            author=r['AuthorProfileURL'].rstrip('/') or r['Author'] or r['ImageID']
            g=hashlib.sha256(author.encode('utf-8')).hexdigest()[:20]
            if g in occupied: continue
            candidates.append(dict(id=r['ImageID'],split=s,group=g,species='none',n='0',size='0',rotation=r['Rotation'],
                masks='',license=r['License'],author=r['Author'],title=r['Title'],source=r['OriginalLandingURL']))
        a=[]
        for r in sorted(candidates,key=lambda x: hashlib.sha256(('neg-v1:'+x['id']).encode()).hexdigest()):
            if r['group'] in occupied: continue
            a.append(r); occupied.add(r['group'])
            if len(a)==cap: break
        print('non-mammals',s,len(ids),len(candidates),len(a))
        sel.extend(a)
    assert len(set(r['id'] for r in sel))==len(sel)
    save(P/'candidate.csv',sel)
    return sel
if __name__=='__main__':
    sel=build()
    get_images([r for r in sel if r['species']=='none'],workers=3)
