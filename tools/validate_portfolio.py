"""Independent numerical check using SciPy SLSQP and NumPy accounting.
This checks implementation consistency on synthetic data, not market performance.
"""
import json,subprocess
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize,brentq
R=Path(__file__).resolve().parents[1]

def capped_project(v,cap):
    t=brentq(lambda t:np.clip(v-t,0,cap).sum()-1,min(v)-cap-1,max(v)+1,xtol=1e-14)
    return np.clip(v-t,0,cap)

def minvar(c,cap):
    n=len(c);c=c/max(np.max(np.abs(c).sum(axis=1)),1e-15)
    z=minimize(lambda w:float(w@c@w),np.ones(n)/n,jac=lambda w:2*c@w,method='SLSQP',bounds=[(0,cap)]*n,constraints={'type':'eq','fun':lambda w:w.sum()-1,'jac':lambda w:np.ones(n)},options={'ftol':1e-14,'maxiter':1000})
    if not z.success:raise RuntimeError(z.message)
    return z.x

def solve(r,policy,cap,shrink):
    n=r.shape[1]
    if policy=='equal':return np.ones(n)/n
    c=np.cov(r,rowvar=False)
    if policy=='inverse_vol':
        w=1/np.sqrt(np.maximum(np.diag(c),1e-12));return capped_project(w/w.sum(),cap)
    if policy=='minvar_shrink':c=(1-shrink)*c+shrink*np.diag(np.diag(c))
    return minvar(c,cap)

def backtest(x,dates,cash,start,end,policy,cfg):
    n=x.shape[1];old=np.r_[np.zeros(n),1.];nav=1.;rets=[];turns=[];fees=[];weights=[]
    for t in range(start,end):
        w=old
        if t==start or dates[t][:7]!=dates[t-1][:7]:
            w=np.r_[solve(x[t-1-cfg['lookback']:t-1],policy,cfg['cap'],cfg['shrink']),0.];weights.append(w[:-1])
        turn=np.abs(old-w).sum()/2;fee=turn*cfg['cost'];rr=np.r_[x[t],cash[t]];g=1+w@rr;net=(1-fee)*g-1
        rets.append(net);turns.append(turn);fees.append(nav*fee);nav*=1+net;old=w*(1+rr)/g
    r=np.array(rets);e=r-cash[start:end];curve=np.r_[1.,np.cumprod(1+r)];loss=np.sort(-r)[::-1];m={'total':curve[-1]-1,'cagr':curve[-1]**(252/len(r))-1,'vol':np.std(r,ddof=1)*np.sqrt(252),'sharpe':np.mean(e)/np.std(e,ddof=1)*np.sqrt(252),'mdd':np.min(curve/np.maximum.accumulate(curve)-1),'expected_shortfall_95':np.mean(loss[:int(np.ceil(.05*len(r)))]),'turnover':sum(turns),'fees_initial_nav':sum(fees)}
    return m,np.array(weights),curve

def main():
    d=pd.read_csv(R/'data/atlas-synthetic-returns.csv');dates=d.date.tolist();cash=d.cash.to_numpy();x=d.drop(columns=['date','cash']).to_numpy();js=json.loads((R/'reports/portfolio-demo.json').read_text());cfg=js['config'];n=len(d);a,b=int(.6*n),int(.8*n);errors={};vrank=[]
    for p in js['test']:
        policy=p['policy'];v,_,_=backtest(x,dates,cash,a,b,policy,cfg);vrank.append((v['vol'],v['turnover'],policy));m,w,nav=backtest(x,dates,cash,b,n,policy,cfg)
        errors[policy]={'max_metric_abs':max(abs(float(m[k])-p['metrics'][k]) for k in m),'max_weight_abs':float(np.max(np.abs(w-np.array([a['weights'] for a in p['allocations']])))),'max_nav_abs':float(np.max(np.abs(nav-np.array(p['metrics']['nav']))))}
    chosen=sorted(vrank)[0][2];rng=np.random.default_rng(1337);cases=[]
    for i in range(36):
        n=2+i%9;m=rng.normal(size=(n+5,n));cov=m.T@m;cap=max(1/n,.25)+rng.uniform(0,1-max(1/n,.25));cases.append({'c':cov.tolist(),'cap':float(cap)})
    code="const P=require('./src/portfolio');let input='';process.stdin.on('data',s=>input+=s);process.stdin.on('end',()=>console.log(JSON.stringify(JSON.parse(input).map(x=>P.minvar(x.c,x.cap)))));"
    actual=json.loads(subprocess.run(['node','-e',code],cwd=R,input=json.dumps(cases),text=True,capture_output=True,check=True).stdout)
    obj=[]
    for case,got in zip(cases,actual):
        c=np.array(case['c']);w=np.array(got['weights']);ref=minvar(c,case['cap']);target=ref@c@ref;obj.append(abs(w@c@w-target)/max(abs(target),1e-12))
    result={'dataset':'bundled synthetic returns; no market claims','policies':len(js['test']),'metric_comparisons':len(js['test'])*8,'independent_selected':chosen,'javascript_selected':js['selected'],'errors':errors,'max_relative_objective_error_36_psd_cases':max(obj),'tolerances':{'metric_abs':2e-5,'weight_abs':2e-5,'nav_abs':2e-5,'relative_objective':1e-6},'passed':bool(chosen==js['selected'] and max(max(e.values()) for e in errors.values())<2e-5 and max(obj)<1e-6)}
    (R/'reports/portfolio-independent-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
