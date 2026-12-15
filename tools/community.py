"""Offline feasibility analysis and strict census join. No telemetry client."""
import json, sys, re
from datetime import datetime,timedelta
from pathlib import Path

def power():
    import numpy as np
    from scipy.special import kl_div
    def bound(k,n,upper):
        p=k/n
        a,b=(p,np.ones_like(p)) if upper else (np.zeros_like(p),p)
        for _ in range(42):
            m=(a+b)/2
            inside=(kl_div(p,m)+kl_div(1-p,1-m))*n<=np.log(8/.05)
            left=inside if upper else ~inside
            a,b=np.where(left,m,a),np.where(left,b,m)
        return (a+b)/2
    rng=np.random.default_rng(20261215)
    results=[]
    for total in [6000,12000,18000,24000]:
        n=rng.binomial(total,.5,10000)
        def effect(p,q):
            return bound(rng.binomial(total-n,q),total-n,False)-bound(rng.binomial(n,p),n,True)
        primary=effect(.10,.15)>.015
        safe=effect(.05,.05)>-.03
        results.append(dict(total=total,primary=float(primary.mean()),safety=float(safe.mean()),
                            joint=float((primary&safe).mean()),joint_lower_union=max(0,float(primary.mean()+safe.mean()-1))))
    return dict(kind='planning assumptions only',baseline=.10,alternative=.15,bad=.05,guard=.03,mde=.015,
                seed=20261215,trials=10000,assumptions='Independent endpoints, complete observation, 50/50, fixed horizon, no SRM gate simulated',results=results)

def stamp(t):
    return datetime.strptime(t,'%Y-%m-%dT%H:%M:%SZ')

def assemble(plan,census,events,as_of):
    """Join immutable server assignments to event rows. Missing coverage stays unknown."""
    out={}
    for a in census:
        if set(a)!={'unit','assigned_at','arm','observed_through'} or not re.fullmatch('[0-9a-f]{32}',a['unit']) or a['unit'] in out:
            raise ValueError('Invalid or duplicate census row')
        start=stamp(a['assigned_at'])
        through=stamp(a['observed_through'])
        if not start<=through<=stamp(as_of) or a['arm'] not in ('A','B'):raise ValueError('Coverage')
        known=0 if through>=start+timedelta(hours=plan['followup_hours']) else None
        out[a['unit']]={**a,'converted':known,'bad':known}
    for e in events:
        if set(e)!={'unit','at','event'} or e['unit'] not in out or e['event'] not in ('community_click','calculator_error'):
            raise ValueError('Unexpected event or unassigned unit')
        r=out[e['unit']]
        start=stamp(r['assigned_at'])
        when=stamp(e['at'])
        if not start<=when<=stamp(r['observed_through']):raise ValueError('Out of coverage')
        if r['converted'] is not None and when<start+timedelta(hours=plan['followup_hours']):
            r['converted' if e['event']=='community_click' else 'bad']=1
    return dict(schema=1,plan=plan,as_of=as_of,units=list(out.values()))

if __name__=='__main__':
    if sys.argv[1:]==['power']:print(json.dumps(power(),indent=2))
    elif len(sys.argv)==5:
        print(json.dumps(assemble(*(json.loads(Path(p).read_text()) for p in sys.argv[1:4]),sys.argv[4])))
    else:raise SystemExit('community.py power | PLAN CENSUS EVENTS AS_OF_UTC')
