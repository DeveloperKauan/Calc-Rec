"""Independent NumPy/SciPy verification on the actual derived sample and a DCF fixture."""
import json,subprocess,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'data/risk-replay.json').read_text());X=np.array([r['r'] for r in d['rows']]);RF=np.array([r['cash'] for r in d['rows']]);B=np.array([r['benchmark'] for r in d['rows']]);A=np.column_stack([X,RF]);
js='''const D=require('./src/desk.js'),d=require('./data/risk-replay.json');let out=[];for(let w of [[.3,.3,.3],[.8,.1,.05],[0,0,0]])for(let h of [1,5,21])for(let conf of [.95,.975,.99])out.push(D.risk(d,{weights:w,capital:10000,confidence:conf,horizon:h,shocks:[-.15,-.25,-.2]}));let v=D.valuation({price:30,years:5,scenarios:[{fcfe:2,growth:-.03,discount:.19,terminal:.03,prob:.25},{fcfe:3,growth:.05,discount:.16,terminal:.04,prob:.5},{fcfe:4,growth:.09,discount:.14,terminal:.04,prob:.25}]});console.log(JSON.stringify({out,v}));'''
res=json.loads(subprocess.check_output(['node','-e',js],cwd=R,text=True));checks=[]
def compare(name,a,b):
    a=float(a);b=float(b);err=abs(a-b);assert np.isclose(a,b,rtol=1e-10,atol=1e-10),(name,a,b,err);checks.append(err)
for r in res['out']:
    w=np.array(r['weights']+[r['cashWeight']]);ret=A@w;h=r['horizon'];conf=r['confidence'];hret=np.prod(np.lib.stride_tricks.sliding_window_view(1+ret,h),axis=1)-1;loss=np.sort(-hret)[::-1];mass=len(loss)*(1-conf);k=int(np.floor(mass+1e-12));f=max(0,mass-k);es=(loss[:k].sum()+f*loss[k])/mass;var=loss[int(np.ceil(mass-1e-12))-1];nav=np.r_[1,np.cumprod(1+ret)];vol=np.sqrt(252*np.var(ret,ddof=1));C=np.cov(A,rowvar=False)*252;contrib=w*(C@w)/vol;beta=np.cov(ret-RF,B-RF,ddof=1)[0,1]/np.var(B-RF,ddof=1)
    for name,a,b in [('VaR',r['tail']['var'],var),('ES',r['tail']['es'],es),('vol',r['vol'],vol),('CAGR',r['cagr'],nav[-1]**(252/len(ret))-1),('DD',r['drawdown'],(nav/np.maximum.accumulate(nav)-1).min()),('beta',r['beta'],beta),('stress',r['stressPnl'],10000*np.dot(w[:3],[-.15,-.25,-.2]))]:compare(name,a,b)
    for i,c in enumerate(r['components']):compare('Euler',c['volContribution'],contrib[i])
    compare('Euler sum',sum(c['volContribution'] for c in r['components']),vol)
    assert np.allclose(r['nav'],nav,rtol=1e-10,atol=1e-10)

def vcalc(fcfe,growth,discount,terminal,years):
    t=np.arange(1,years+1);f=fcfe*(1+growth)**t;pv=np.sum(f/(1+discount)**t);tv=f[-1]*(1+terminal)/(discount-terminal)/(1+discount)**years;return pv,tv
v=res['v'];ref=[]
for s in v['scenarios']:
    pv,tv=vcalc(*(s[k] for k in ['fcfe','growth','discount','terminal','years']));compare('PV explicit',s['pvExplicit'],pv);compare('PV terminal',s['pvTerminal'],tv);compare('DCF',s['value'],pv+tv);compare('FCFE implied',s['impliedFcfe'],s['fcfe']*v['price']/(pv+tv));ref.append(pv+tv)
compare('Weighted DCF',v['weighted'],np.dot(ref,[s['prob'] for s in v['scenarios']]))
s=v['scenarios'][1];root=brentq(lambda g:sum(vcalc(s['fcfe'],g,s['discount'],s['terminal'],s['years']))-v['price'],-.8,1);compare('Reverse growth',v['baseImpliedGrowth'],root)
for row in v['sensitivity']:
    for cell in row['cells']:
        if cell['value'] is not None:compare('Sensitivity',cell['value'],sum(vcalc(s['fcfe'],s['growth'],row['discount'],cell['terminal'],s['years'])))
assert hashlib.sha256((R/'data/b3-risk-replay-2022-2023.csv').read_bytes()).hexdigest()==d['sha256']
r=res['out'][0];summary={k:r[k] for k in ['n','from','to','capital','vol','cagr','drawdown','beta','tail','varBrl','esBrl','stressReturn','stressPnl','components','worst']};out={'risk_configurations':len(res['out']),'scalar_comparisons':len(checks),'max_abs_error':max(checks),'example_risk':summary,'example_valuation':{k:v[k] for k in ['price','years','weighted','weightedGap','baseImpliedGrowth','scenarios']},'sample_sha256':d['sha256'],'method':'Independent NumPy sliding windows, sample covariance and SciPy brentq. Derived sample, not authentication of original vendor data.'};(R/'reports/desk-independent-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:out[k] for k in ['risk_configurations','scalar_comparisons','max_abs_error','sample_sha256']},indent=2))
