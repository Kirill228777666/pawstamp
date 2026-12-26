"""Post hoc overlap check on two observed composition variables, separate from selection."""
import numpy as np,pandas as pd
def compare_animals(raw):
    t=raw.loc[raw.species.isin(['cat','dog'])].copy()
    t['size']=pd.cut(t.fraction,bins=[0,.10,.25,.4,.6,1.001],right=False,
                     labels=['<10%','10–25%','25–40%','40–60%','≥60%'])
    t['masks']=np.where(t.n==1,'one','several')
    per=t.groupby(['size','masks','species'],observed=True).agg(n=('id','size'),mean=('fused','mean'),
            automatic=('auto','mean')).unstack('species')
    per.columns=[a+'_'+b for a,b in per.columns]
    per=per.fillna(0)
    per['kept']=per[['n_cat','n_dog']].min(axis=1)>=10
    on=per[per.kept].copy()
    weights=on.n_cat+on.n_dog
    assert (weights>0).all() and len(on)>0
    delta=lambda x,y:float(np.average(x-y,weights=weights))
    direct=lambda m,k:float(np.average(on[m+'_'+k],weights=weights))
    return dict(included=int(weights.sum()),eligible=int(len(t)),weighted_iou_gap=delta(on.mean_cat,on.mean_dog),
        weighted_coverage_gap=delta(on.automatic_cat,on.automatic_dog),cat=direct('mean','cat'),dog=direct('mean','dog'),
        bins=per.reset_index().to_dict(orient='records'))
