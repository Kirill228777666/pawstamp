"""Pawstamp cost and pilot planning. All money in the calculation is in sen.
Inputs are explicit, hypothetical. Each donor has one settled payment unless refunded.
"""
import math
from statistics import NormalDist

def gift_sen(amount):
    if type(amount)!=int or not 500<=amount<=50000: raise ValueError('Use 500 to 50,000 sen')
    fee=100+(3*amount+50)//100
    return amount-fee,fee,min(1000,amount)

def month(payments=20,users=1000,gift=2000,sponsor=0,refunds=0,host=0,ops=4000,
          transfer=0,acquisition=0):
    """Fixed-ticket volume scenario. Refunded matches return to the pool before allocation.
    Sponsor budget is cash already cleared. All inputs except counts are in sen.
    """
    if any(type(x)!=int or x<0 for x in (payments,users,gift,sponsor,refunds,host,ops,transfer,acquisition)):
        raise ValueError('Expected nonnegative integers')
    if not 0<=refunds<=payments<=users or users==0: raise ValueError('Invalid funnel')
    donor_net,fee,match=gift_sen(gift)
    settled=payments-refunds
    unlocked=min(settled*match,sponsor)
    available=settled*donor_net+unlocked
    operator=host+ops+transfer+acquisition+fee*refunds
    result=available-operator
    assert result==payments*gift-refunds*gift-payments*fee+unlocked-host-ops-transfer-acquisition
    return dict(users=users,gifts=payments,conversion=payments/users,settled=settled,
        gross=payments*gift/100,returned=refunds*gift/100,fees=payments*fee/100,
        donor_net=settled*donor_net/100,match=unlocked/100,beneficiary=available/100,
        hosting=host/100,api=0.,operator=operator/100,**{'after_costs':result/100},
        per_visitor=result/100/users)

def scenarios():
    cases={
        'Zero gifts':dict(payments=0),
        '5 gifts':dict(payments=5),
        '20 gifts':dict(),
        '50 gifts':dict(payments=50),
        '20 gifts + capped match':dict(sponsor=10000),
        '50 gifts + capped match':dict(payments=50,sponsor=10000),
        '20 gifts at RM 5':dict(gift=500),
        'Stress, no sponsor':dict(payments=5,gift=1000,refunds=1,host=2500,ops=4000,transfer=500),
        'Paid operations, no sponsor':dict(refunds=1,host=2500,ops=4000,transfer=500),
        'Paid acquisition':dict(acquisition=40000)
    }
    return {name:month(**args) for name,args in cases.items()}

def break_even(users=1000,**args):
    for payments in range(users+1):
        if month(payments,users,**args)['after_costs']>=0:
            return payments
    return None

def equal_arm_size(p0=.02,p1=.03,power=.80,alpha=.05):
    """Normal-approximation planning scale, two independent proportions, two-sided."""
    if not 0<p0<p1<1 or not 0<alpha<1 or not 0<power<1: raise ValueError('Check input rates')
    a=NormalDist().inv_cdf(1-alpha/2)
    b=NormalDist().inv_cdf(power)
    p=(p0+p1)/2
    return math.ceil(((a*math.sqrt(2*p*(1-p))+b*math.sqrt(p0*(1-p0)+p1*(1-p1)))/(p1-p0))**2)

def economics():
    """Return only aggregates. Fixed amounts make net per visitor proportional to conversion for planning."""
    data=scenarios()
    assert data['20 gifts']['beneficiary']==368.0 and data['20 gifts + capped match']['beneficiary']==468.0
    assert data['Stress, no sponsor']['after_costs']==-36.5
    return dict(unit='MYR',cases=data,breakeven_gifts_no_match=break_even(),
        breakeven_gifts_with_paid_host=break_even(host=2500,transfer=500),
        per_arm_2_to_3=equal_arm_size(),per_arm_2_to_2p5=equal_arm_size(.02,.025))

if __name__=='__main__':
    import json
    print(json.dumps(economics(),indent=2))
