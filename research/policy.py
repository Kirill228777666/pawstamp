"""Fit the quality router on contributor-held-out development predictions only."""
import hashlib,json,numpy as np,pandas as pd
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score,brier_score_loss
from measure import FEATURES,PIXEL,USABLE,AREA
def author_fold(group):
    return int(hashlib.sha256(('paw-gate-v1/'+str(group)).encode()).hexdigest()[:10],16)%5
def targets(tab):
    return ((tab.fused.to_numpy()>=USABLE)&(tab.n.to_numpy()>0)).astype(int)
def passable(tab):
    return tab.root_area.to_numpy()**2>=AREA-1.e-14
def logit_fit(x,y):
    norm=StandardScaler().fit(x)
    fit=LogisticRegression(max_iter=1000,solver='lbfgs',tol=1.e-10).fit(norm.transform(x),y)
    return dict(means=norm.mean_.tolist(),sd=norm.scale_.tolist(),
                coef=fit.coef_[0].tolist(),intercept=float(fit.intercept_[0]))
def predict_policy(tab,cfg):
    x=tab[FEATURES].to_numpy(dtype=np.float64)
    logit=((x-cfg['means'])/cfg['sd'])@np.array(cfg['coef'])+cfg['intercept']
    return 1/(1+np.exp(-np.clip(logit,-80,80)))
def routing(tab,prob,cut):
    auto=passable(tab)&(prob>=cut)
    y=targets(tab).astype(bool)
    pet=tab.n.to_numpy()>0
    return dict(cut=float(cut),picked=int(auto.sum()),good=int(y[auto].sum()),bad=int((~y&auto).sum()),
            precision=float(y[auto].mean()) if auto.any() else 0.,
            coverage=float(auto[pet].mean()),usable_recall=float(auto[y].mean()) if y.any() else 0.,
            false_accept=float(auto[~pet].mean()) if (~pet).any() else 0.)
def summarize_gate(tab,prob,cut):
    return dict(**routing(tab,prob,cut),auc=float(roc_auc_score(targets(tab),prob)),
              brier=float(brier_score_loss(targets(tab),prob)))
def fit_policy(tab,version):
    assert set(tab.split)=={'validation'},'No training or test data in this fit.'
    assert tab.id.nunique()==len(tab)
    groups=tab.group.map(author_fold).to_numpy()
    x=tab[FEATURES].to_numpy(dtype=np.float64)
    y=targets(tab)
    p=np.full(len(tab),np.nan)
    for k in range(5):
        val=groups==k
        assert set(tab.group[val]).isdisjoint(set(tab.group[~val]))
        fitted=logit_fit(x[~val],y[~val])
        p[val]=predict_policy(tab[val],fitted)
    assert np.isfinite(p).all()
    # Among feasible models choose the largest count, with a higher cut resolving ties.
    trade=[routing(tab,p,i/100) for i in range(1,101)]
    valid=[r for r in trade if r['picked']>=40 and r['precision']>=.94 and r['false_accept']<=.02]
    if not valid: raise RuntimeError('No feasible automatic cutout. Keep frame mode by default.')
    preferred=max(valid,key=lambda r:(r['picked'],r['cut']))
    gate=dict(version=version,ready=True,flip=True,pixel=PIXEL,**logit_fit(x,y),cut=preferred['cut'],facts='',factsMs='')
    return gate,p,summarize_gate(tab,p,preferred['cut']),pd.DataFrame(trade)
def apply_policy(tab,cfg):
    out=tab.copy()
    prob=predict_policy(tab,cfg)
    out['score']=prob
    out['auto']=passable(tab)&(prob>=cfg['cut'])
    out['good']=targets(tab).astype(bool)
    return out
if __name__=='__main__':
    import sys
    exp=Path('work/experiments/PS-OI-01')
    name=sys.argv[1]
    comparison=json.loads((exp/(name+'_comparison.json')).read_text())
    prec='half' if comparison['packed_ok'] else 'full'
    fname=name+'_'+prec
    dev=pd.read_csv(exp/(fname+'_dev.csv'),dtype={'id':str,'group':str})
    gate,p,metrics,trade=fit_policy(dev,'PS-OI-01-'+fname.replace('_','-'))
    print(name,metrics)
    print(dev[dev.n>0].groupby('species')[['fused','raw','boundary']].agg(['mean','count']).round(4))
    trade.to_csv(exp/(name+'_frontier.csv'),index=False)
    dev['oof']=p
    dev[['id','oof']].to_csv(exp/(name+'_oof.csv'),index=False)
    (exp/(name+'_oof.json')).write_text(json.dumps(metrics,indent=2))
    (exp/(name+'_gate.json')).write_text(json.dumps(gate,indent=2))
