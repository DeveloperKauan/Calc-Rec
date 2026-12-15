"""Independent Python/SciPy oracle for both synthetic experiment bundles.
Does not call the JS engine or read raw identifiers into output.
"""
import json,hashlib,math
from pathlib import Path
from collections import Counter
from scipy.optimize import brentq
from scipy.special import rel_entr
ROOT=Path(__file__).resolve().parents[1]
R=json.loads((ROOT/'data/experiment-audit-demo.json').read_text())
checks=0;error=0

def compare(a,b):
    global checks,error
    if a is None or b is None:
        assert a is b;checks+=1;return
    e=abs(a-b);assert e<1e-10,(a,b,e);error=max(error,e);checks+=1

def bounds(k,n,d):
    p=k/n;t=math.log(1/d)/n
    def f(q):return float(rel_entr(p,q)+rel_entr(1-p,1-q))-t
    return (0. if k==0 else brentq(f,1e-15,p,xtol=1e-14),1. if k==n else brentq(f,p,1-1e-15,xtol=1e-14))

for label,path in [('full','experiment-audit-synthetic-bundle.json'),('missing','experiment-audit-missing-bundle.json')]:
    b=json.loads((ROOT/'reports'/path).read_text());r=R[label];p=b['plan'];arms={x:Counter() for x in 'AB'};seen=set();d=p['alpha']/8
    for u in b['units']:
        raw=json.dumps([p['experiment'],u['unit']],separators=(',',':'),ensure_ascii=False).encode();h=hashlib.sha256(raw).digest();a='A' if int.from_bytes(h[:4],'big')/2**32<p['split'] else 'B';assert u['arm']==a;assert u['unit'] not in seen;seen.add(u['unit']);checks+=1
        arms[a]['n']+=1
        for k in ['converted','bad']:
            if u[k] is None:arms[a]['missing_'+k]+=1
            else:arms[a][k]+=u[k]
    for a in arms:
        for k,v in r['counts'][a].items():compare(arms[a][k],v)
    for k,label2 in [('converted','primary'),('bad','safety')]:
        a,b=arms['A'],arms['B'];ma=a['missing_'+k];mb=b['missing_'+k];low=b[k]/b['n']-(a[k]+ma)/a['n'];high=(b[k]+mb)/b['n']-a[k]/a['n'];cc=b[k]/(b['n']-mb)-a[k]/(a['n']-ma)
        lower=bounds(b[k],b['n'],d)[0]-bounds(a[k]+ma,a['n'],d)[1];upper=bounds(b[k]+mb,b['n'],d)[1]-bounds(a[k],a['n'],d)[0]
        for key,v in [('complete_case',cc),('identified_low',low),('identified_high',high),('confidence_low',lower),('confidence_high',upper)]:compare(r[label2][key],v)
    n=sum(a['n'] for a in arms.values());pa=arms['A']['n']/n;kl=float(rel_entr(pa,p['split'])+rel_entr(1-pa,1-p['split']));compare(r['srm_bound'],min(1,2*math.exp(-n*kl)));compare(r['total'],n)
result={'source':'synthetic bundles only','method':'independent SHA-256 assignment; Python Counter; SciPy brentq inversion of relative entropy','checks':checks,'max_abs_error':error,'status':'PASS'}
(ROOT/'reports/experiment-audit-independent.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
