"""Held-out accounting, clustered uncertainty, predeclared and mutually overlapping error slices."""
import numpy as np,pandas as pd
import json,math
from pathlib import Path
from measure import FEATURES,PIXEL,USABLE,AREA,deploy_session,measure_rows,load_rows
from policy import apply_policy,summarize_gate,targets,passable
from baselines import measure_simple
from stronger_baselines import benchmark,tuned_shape
def with_baselines(t,rows,cache,template,threshold):
    simple=pd.DataFrame(measure_simple(rows,cache,template)).drop(columns='group')
    classic=pd.DataFrame(benchmark(rows,cache,template,threshold))
    both=simple.merge(classic,on='id',validate='one_to_one')
    assert set(both.id)==set(t.loc[t.n>0,'id'])
    return t.merge(both,on='id',how='left',validate='one_to_one')
def cluster_interval(tab,values,den=None,draws=5000,seed=7017):
    """Percentile CI on a ratio of sums, re-sampling source contributors with replacement."""
    if den is None: den=np.ones(len(tab))
    u=np.asarray(values,dtype='float64'); v=np.asarray(den,dtype='float64')
    assert len(u)==len(v)==len(tab) and v.sum()>0
    idx,groups=pd.factorize(tab.group,sort=True)
    U=np.bincount(idx,weights=u);V=np.bincount(idx,weights=v)
    rng=np.random.default_rng(seed)
    out=[]
    for i in range(0,draws,100):
        j=rng.integers(len(groups),size=(min(100,draws-i),len(groups)))
        denom=V[j].sum(1); ok=denom>0
        out.extend((U[j].sum(1)[ok]/denom[ok]).tolist())
    ci=np.quantile(out,[.025,.975])
    return dict(mean=float(u.sum()/v.sum()),lo=float(ci[0]),hi=float(ci[1]),groups=len(groups),draws=len(out))
def wilson(good,n,z=1.959963984540054):
    p=good/n
    w=1+z*z/n
    mid=(p+z*z/(2*n))/w
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/w
    return dict(mean=p,lo=max(0.,mid-half),hi=min(1.,mid+half),count=int(good),n=int(n))
def composition(tab):
    pet=tab[tab.n>0]
    rows=[]
    for name,q in [('All annotated',pet),('Cat',pet[pet.species=='cat']),('Dog',pet[pet.species=='dog']),
            ('One mask',pet[pet.n==1]),('Several masks',pet[pet.n>1]),('Area <10%',pet[pet.fraction<.1]),
            ('Area 10–40%',pet[(pet.fraction>=.1)&(pet.fraction<.4)]),('Area ≥40%',pet[pet.fraction>=.4]),
            ('Luma <70',pet[pet.brightness<70]),('Luma ≥70',pet[pet.brightness>=70])]:
        if not len(q): continue
        a=q[q.auto]
        rows.append(dict(slice=name,n=int(len(q)),mean_iou=float(q.fused.mean()),median=float(q.fused.median()),
                     p10=float(q.fused.quantile(.1)),boundary_f1=float(q.boundary.mean()),
                     accepted=int(len(a)),coverage=float(q.auto.mean()),reliable=int(a.good.sum()),
                     precision=float(a.good.mean()) if len(a) else None))
    return rows
def calibration(tab):
    table=[]
    for lo,hi in zip([0,.2,.4,.6,.8],[.2,.4,.6,.8,1.00001]):
        part=tab[(tab.score>=lo)&(tab.score<hi)]
        if part.empty: continue
        table.append(dict(lower=lo,upper=min(hi,1.),n=len(part),p=float(part.score.mean()),
                          actual=float(part.good.mean())))
    return table
def summary_test(full,cfg):
    assert set(full.split)=={'test'}
    pets=full[full.n>0];none=full[full.n==0];auto=full[full.auto];rejected=pets[~pets.auto]
    assert len(full)==full.id.nunique() and len(pets) and len(none)
    assert none.group.nunique()==len(none)
    metrics=['frame','ellipse','prior','shape_tuned','grabcut','raw','fused','boundary']
    assert np.isfinite(pets[metrics].to_numpy()).all()
    means={k:float(pets[k].mean()) for k in metrics}
    intervals={k:cluster_interval(pets,pets[k]) for k in ['grabcut','fused','boundary']}
    intervals['lift_over_grabcut']=cluster_interval(pets,pets.fused-pets.grabcut)
    intervals['lift_over_single']=cluster_interval(pets,pets.fused-pets.raw)
    intervals['coverage']=cluster_interval(pets,pets.auto)
    intervals['precision']=cluster_interval(full,full.auto&full.good,full.auto)
    intervals['false_accept']=wilson(int(none.auto.sum()),len(none))
    def gate_row(s,a):
        return dict(name=s,n=int(a.sum()),accepted_pet=int((a&(full.n>0)).sum()),
                    true_positive=int((a&full.good).sum()),bad=int((a&~full.good).sum()),
                    positive_coverage=float(a[full.n>0].mean()),precision=float(full.good[a].mean()) if a.any() else 0.,
                    negative_auto=float(a[full.n==0].mean()))
    compare=[
        gate_row('Always cut',pd.Series(True,index=full.index)),
        gate_row('At least 1.5% area',pd.Series(passable(full),index=full.index)),
        gate_row('Presence > 0 and area',pd.Series(passable(full),index=full.index)&(full.presence>0)),
        gate_row('Selective cut',full.auto)]
    return dict(test_n=len(full),positive_n=len(pets),negative_n=len(none),positive_authors=int(pets.group.nunique()),
                multi=int((pets.n>1).sum()),means=means,intervals=intervals,
                median_iou=float(pets.fused.median()),p10_iou=float(pets.fused.quantile(.1)),
                pet_usable_always=int(pets.good.sum()),pet_iou_auto=float(auto.loc[auto.n>0,'fused'].mean()),
                below_point5_auto=int((auto.fused<.5).sum()),
                good_deferred=int(rejected.good.sum()),total_deferred=int(len(rejected)),
                negative_any_pixel=int((none.root_area>0).sum()),
                negative_enough=int(passable(none).sum()),calibration=calibration(full),ablation=compare,
                gate=summarize_gate(full,full.score.to_numpy(),cfg['cut']),slices=composition(full))
def summary_text(d):
    m=d['means'];q=d['gate'];neg=d['intervals']['false_accept']
    return (f"Open Images test · {d['positive_n']:,} pet photos. Mean IoU {m['fused']:.3f}. "
            f"{q['coverage']:.1%} used automatic cutouts. {q['good']:,} of {q['picked']:,} auto-cutouts reached 0.70 IoU. "
            f"{neg['count']} of {neg['n']} non-mammal controls passed.")
def facts(d):
    m=d['means'];q=d['gate'];neg=d['intervals']['false_accept']
    return dict(facts=summary_text(d),
          factsMs=f"Ujian Open Images · {d['positive_n']:,} foto haiwan. Purata IoU {m['fused']:.3f}. "
          f"{q['coverage']:.1%} dipotong secara automatik. {q['good']:,} daripada {q['picked']:,} potongan mencapai IoU 0.70. "
          f"{neg['count']} daripada {neg['n']} kawalan bukan mamalia lulus.")
