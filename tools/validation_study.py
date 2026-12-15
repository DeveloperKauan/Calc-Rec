"""Monte Carlo sanity check of Newcombe interval and approximate design power.
Simulated independent Bernoulli observations; not validation with real users.
"""
from pathlib import Path
import json,math
import numpy as np
R=Path(__file__).resolve().parents[1];rng=np.random.default_rng(176);B=20000;z=1.959963984540054

def wilson(k,n):
    p=k/n;den=1+z*z/n;c=(p+z*z/(2*n))/den;h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return np.maximum(0,c-h),np.minimum(1,c+h)
def simulate(pa,pb,n,m):
    a=rng.binomial(n,pa,B);b=rng.binomial(m,pb,B);p=a/n;q=b/m;pl,pu=wilson(a,n);ql,qu=wilson(b,m);d=q-p;lo=d-np.hypot(q-ql,pu-p);hi=d+np.hypot(qu-q,p-pl);true=pb-pa
    return {'pA':pa,'pB':pb,'nA':n,'nB':m,'coverage':float(np.mean((lo<=true)&(hi>=true))),'lower_bound_above_mde':float(np.mean(lo>.015)),'two_sided_reject_zero':float(np.mean((lo>0)|(hi<0)))}
N=math.ceil((1.959964+.841621)**2*(.23*.77/.5+.265*.735/.5)/(.035-.015)**2);n=math.ceil(N/2)
result={'kind':'synthetic statistical validation','seed':176,'replicates_per_scenario':B,'planned_total':2*n,'scenarios':[simulate(.23,.23,n,n),simulate(.23,.265,n,n),simulate(.01,.01,250,250)],'warning':'Only independent Bernoulli model. Discrete sparse coverage need not equal nominal 95%; no sequential looks, clusters, multiplicity or real-world interference.'}
(R/'reports'/'experiment-method-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
