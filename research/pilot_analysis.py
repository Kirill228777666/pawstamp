"""Thirty-day, two-arm pilot accounting from anonymous frequency tables.

Run --example for a deliberately fictional comparison or supply a JSON file.
Only import distributions of net contributions per assigned recipient.
This program never reads app storage, receipts, campaign links or payment data.
"""
import argparse,json,math
from pathlib import Path
import numpy as np
from statistics import NormalDist

FIELDS={'assigned','fixed_sen','histogram'}
ARMS=('ordinary','pawstamp')
def integer(x,min_value=0,max_value=10**11):
    if type(x)!=int or not min_value<=x<=max_value:raise ValueError('Check integer fields in sen or recipients')
    return x

def parse(a):
    if type(a)!=dict or set(a)!=FIELDS:raise ValueError('Only assigned, fixed_sen and histogram are accepted per arm')
    n=integer(a['assigned'],2,10000000)
    fixed=integer(a['fixed_sen'])
    h=a['histogram']
    if type(h)!=list or not 1<=len(h)<=10000:raise ValueError('Expected a non-empty frequency table')
    counts={}
    for pair in h:
        if type(pair)!=list or len(pair)!=2: raise ValueError('Use pairs [net_sen, count]')
        net=integer(pair[0],-100000000,100000000)
        count=integer(pair[1],1,n)
        if net in counts:raise ValueError('Combine equal net amounts before analysis')
        counts[net]=count
    if sum(counts.values())!=n: raise ValueError('Counts must cover all assigned recipients including non-openers')
    return n,fixed,counts

def moments(n,fixed,h):
    total=sum(amount*c for amount,c in h.items())
    mean=total/n
    ss=sum(c*(amount-mean)**2 for amount,c in h.items())
    return dict(assigned=n,net_before_fixed_sen=total,fixed_sen=fixed,net_after_fixed_sen=total-fixed,
                per_assigned_myr=(total-fixed)/n/100,nonzero=n-h.get(0,0),variance_sen2=ss/(n-1))

def analyse(d,draws=20000,seed=1709):
    """Descriptive and design-based comparison for one fixed-size randomization.

    The interval uses independent recipient means with a large-sample normal critical value.
    Fixed costs are pre-specified constants per arm. Uncertainty in them is not modeled.
    """
    if type(d)!=dict or set(d)!=set(ARMS):raise ValueError('Only ordinary and pawstamp arms are accepted')
    n0,c0,h0=parse(d['ordinary'])
    n1,c1,h1=parse(d['pawstamp'])
    integer(draws,999,100000); integer(seed)
    a=moments(n0,c0,h0); b=moments(n1,c1,h1)
    delta=b['per_assigned_myr']-a['per_assigned_myr']
    se=math.sqrt(a['variance_sen2']/n0+b['variance_sen2']/n1)/100
    wide=NormalDist().inv_cdf(.975)*se
    # Conditional randomization on the pooled net amounts. No recipient identifiers.
    # This tests the sharp null for variable net outcomes before subtracting fixed costs.
    # The observed and simulated contrasts share a denominator n0*n1.
    amounts=sorted(set(h0)|set(h1))
    population=np.array([h0.get(v,0)+h1.get(v,0) for v in amounts],dtype=np.int64)
    values=np.asarray(amounts,dtype=np.int64)
    total=a['net_before_fixed_sen']+b['net_before_fixed_sen']
    obs=abs(b['net_before_fixed_sen']*n0-a['net_before_fixed_sen']*n1)
    rng=np.random.default_rng(seed)
    if obs==0:
        extreme=draws
    else:
        extreme=0
        block=max(1,min(512,1000000//len(values)))
        for start in range(0,draws,block):
            ns=min(block,draws-start)
            selected=rng.multivariate_hypergeometric(population,n1,size=ns,method='marginals')@values
            # Python int avoids overflow in the cross-product for a large experiment.
            extreme+=sum(abs(int(v)*(n0+n1)-total*n1)>=obs for v in selected)
    p=(extreme+1)/(draws+1)
    notes=['One predeclared analysis after day 30. Independent assignments with fixed arm sizes only.',
           'The permutation test concerns the sharp null before fixed costs. It cannot establish profitability.',
           'Review late disputes, staff time, safety, complaints and any missing settlements separately.']
    if min(a['nonzero'],b['nonzero'])<30 or se==0:
        notes.append('Sparse or degenerate outcomes. Do not rely on the normal interval to make a scaling decision.')
    return dict(ordinary=a,pawstamp=b,
        effect_myr_per_assigned=delta,effect_myr_per_1000_at_same_unit_costs=delta*1000,
        approx_95pct_interval_myr=[delta-wide,delta+wide] if se>0 else None,
        permutation_p_two_sided_before_fixed=p,randomizations=draws,seed=seed,notes=notes)

def example():
    return dict(ordinary=dict(assigned=1000,fixed_sen=0,histogram=[[0,980],[1840,20]]),
        pawstamp=dict(assigned=1000,fixed_sen=4000,histogram=[[0,975],[1840,24],[-160,1]]))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--example',action='store_true')
    source.add_argument('--input',type=Path)
    opt=parser.parse_args()
    d=example() if opt.example else json.loads(opt.input.read_text(encoding='utf-8-sig'))
    out={'source':'Synthetic example. No observed donations.' if opt.example else 'User-supplied aggregate data.',
         'analysis':analyse(d)}
    print(json.dumps(out,indent=2,allow_nan=False))

if __name__=='__main__':main()
