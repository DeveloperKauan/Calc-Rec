"""Independent Python quantitative research harness.
Reproduce Atlas forecasts/portfolio metrics and compare long-only minimum variance
using historical sample vs Ledoit-Wolf shrinkage covariances. Optional HAC factor
attribution on holdout returns. All series are retrospective research proxies.
"""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf
import statsmodels.api as sm

MODELS=[('Rolling 20','rolling',20),('Rolling 60','rolling',60),('EWMA 0.94','ewma',.94),('EWMA 0.97','ewma',.97),('EWMA 0.99','ewma',.99)]

def load(path):
    x=pd.read_csv(path);assert_columns={'date','cash'}
    if not assert_columns<=set(x.columns) or len(x.columns)<3:raise ValueError('Expected date,cash,asset columns')
    if len(x.columns)>22 or not 500<=len(x)<=15000:raise ValueError('Unsupported dimensions')
    dates=pd.to_datetime(x.pop('date'),format='%Y-%m-%d',errors='raise')
    if not dates.is_monotonic_increasing or dates.duplicated().any():raise ValueError('Dates must be strictly increasing')
    cash=x.pop('cash').astype(float).to_numpy();r=x.astype(float).to_numpy();a=np.column_stack([r,cash])
    if not np.isfinite(a).all() or (a<=-1).any() or (a>1).any():raise ValueError('Invalid returns')
    return dates,r,cash,list(x.columns)

def forecast(r,kind,p):
    v=np.full(len(r),np.nan);var=np.mean(r[:20]**2)
    for i in range(20,len(r)):
        if kind=='ewma':v[i]=max(var,1e-10);var=p*var+(1-p)*r[i]**2
        elif i>=p:v[i]=max(np.mean(r[i-p:i]**2),1e-10)
    return v

def choose(r):
    a,b=int(.6*len(r)),int(.8*len(r));rank=[]
    for name,kind,p in MODELS:
        v=np.r_[np.nan,forecast(r,kind,p)[:-1]];loss=np.mean(np.log(v[a:b])+r[a:b]**2/v[a:b]);rank.append((float(loss),name,v))
    rank.sort(key=lambda x:x[0]);return rank,b

def portfolio_metrics(returns,cash,turns,fees):
    nav=np.r_[1,np.cumprod(1+returns)];ex=returns-cash;s=np.std(ex,ddof=1)
    return {'total':float(nav[-1]-1),'cagr':float(nav[-1]**(252/len(returns))-1),'vol':float(np.std(returns,ddof=1)*np.sqrt(252)),'sharpe':float(np.mean(ex)/s*np.sqrt(252)) if s>1e-12 else None,'mdd':float(np.min(nav/np.maximum.accumulate(nav)-1)),'turnover':float(np.sum(turns)),'fees':float(np.sum(fees))}

def backtest(r,cash,start,cost,policy):
    """Policy receives index t and pretrade drifted weights; no same-day return input.
    The closure must only use historical slices. Cost charged against pretrade NAV.
    """
    old=np.r_[np.zeros(r.shape[1]),1.];net=[];turns=[];fees=[];weights=[];nav=1.
    for t in range(start,len(r)):
        w=np.array(policy(t,old.copy()),float)
        if w.shape!=old.shape or not np.isfinite(w).all() or np.min(w)<-1e-9 or abs(w.sum()-1)>1e-7:raise ValueError('Invalid weight vector')
        turn=.5*np.abs(w-old).sum();fee=cost*turn;rr=np.r_[r[t],cash[t]];gross=1+w@rr
        if gross<=0:raise ValueError('Nonpositive gross NAV')
        rrnet=(1-fee)*gross-1;net.append(rrnet);turns.append(turn);fees.append(nav*fee);weights.append(w);nav*=1+rrnet;old=w*(1+rr)/gross
    net=np.array(net);return portfolio_metrics(net,cash[start:],turns,fees),net,np.array(weights)

def minvar(cov):
    n=len(cov);cov=np.asarray(cov,float);cov=cov/(max(np.trace(cov)/n,1e-12));w=np.ones(n)/n
    result=minimize(lambda x:float(x@cov@x),w,jac=lambda x:2*cov@x,bounds=[(0,1)]*n,constraints={'type':'eq','fun':lambda x:x.sum()-1,'jac':lambda x:np.ones(n)},method='SLSQP',options={'ftol':1e-11,'maxiter':300})
    if not result.success or not np.isfinite(result.x).all() or np.min(result.x)<-1e-7:raise RuntimeError('Minimum-variance optimization did not converge: '+result.message)
    out=np.clip(result.x,0,1);return out/out.sum()

def monthly_policy(r,dates,start,covariance,lookback=60):
    n=r.shape[1];months=dates.dt.to_period('M').to_numpy();rebalance={start}|{t for t in range(start+1,len(r)) if months[t]!=months[t-1]}
    def policy(t,old):
        if t not in rebalance:return old
        if covariance=='equal':return np.r_[np.ones(n)/n,0.]
        past=r[t-lookback-1:t-1]
        cov=LedoitWolf().fit(past).covariance_ if covariance=='shrinkage' else np.atleast_2d(np.cov(past,rowvar=False))
        return np.r_[minvar(cov),0.]
    return policy

def factor_attribution(factor_path,dates,returns,cash):
    """Excess return regression on caller-defined DAILY FRACTION factors; HAC(5)."""
    f=pd.read_csv(factor_path)
    if 'date' not in f or len(f.columns)<2:raise ValueError('Factor CSV requires date and named factor columns')
    f['date']=pd.to_datetime(f.date,format='%Y-%m-%d',errors='raise')
    if f.date.duplicated().any():raise ValueError('Duplicate factor dates')
    f=f.set_index('date').apply(pd.to_numeric,errors='raise');d=pd.DataFrame({'excess':returns-cash},index=pd.DatetimeIndex(dates));a=d.join(f,how='left')
    if a.isna().any().any() or not np.isfinite(a.to_numpy()).all():raise ValueError('Factor data missing on holdout; no silent alignment loss')
    X=sm.add_constant(a.drop(columns='excess'),has_constant='add');
    if np.linalg.matrix_rank(X.to_numpy())<len(X.columns) or len(X)<max(100,10*len(X.columns)):raise ValueError('Ill-conditioned or insufficient factor sample')
    m=sm.OLS(a.excess,X).fit(cov_type='HAC',cov_kwds={'maxlags':5});ci=m.conf_int();return {'n':int(m.nobs),'r2':float(m.rsquared),'covariance':'HAC maxlags=5','coefficients':{k:{'estimate':float(m.params[k]),'low':float(ci.loc[k,0]),'high':float(ci.loc[k,1]),'p':float(m.pvalues[k])} for k in m.params.index},'warning':'Retrospective exposure estimates, not causal attribution; daily intercept is not promised alpha.'}

def research(path,target=.12,cost=.001,factors=None):
    if not .03<=target<=.35 or not 0<=cost<=.01:raise ValueError('Invalid target or cost')
    dates,r,cash,assets=load(path);n=r.shape[1];rank,start=choose(r.mean(axis=1));v=rank[0][2]
    def adaptive(t,_):
        risk=np.clip(target/np.sqrt(252*v[t]),0,1);return np.r_[np.full(n,risk/n),1-risk]
    def static(t,_):return np.r_[np.full(n,1/n),0.]
    runs={};daily={};weight_path={}
    for name,p in [('adaptive_daily',adaptive),('equal_daily',static),*[(f'{m}_monthly',monthly_policy(r,dates,start,m)) for m in ['equal','sample','shrinkage']]]:
        runs[name],daily[name],weight_path[name]=backtest(r,cash,start,cost,p)
    a=int(.6*len(r));output={'source':str(path),'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'dataset_kind':'synthetic if using bundled fixture; otherwise caller-provided, unverified','assets':assets,'split':{'training':[str(dates.iloc[0].date()),str(dates.iloc[a-1].date())],'validation':[str(dates.iloc[a].date()),str(dates.iloc[start-1].date())],'test':[str(dates.iloc[start].date()),str(dates.iloc[-1].date())]},'target':target,'cost':cost,'forecast_model':rank[0][1],'validation_qlike':[{ 'model':m,'loss':l} for l,m,_ in rank],'results':runs,'signal_lag_sessions':1,'monthly_exploratory':True,'warnings':['Daily and monthly policies are different hypotheses; compare minimum-variance only to monthly equal weight for clean rebalance frequency.','Monthly covariance lookback fixed at 60 observations; no model tuning on holdout.','No leverage, real execution, capacity or taxes. Repeated viewing/tuning makes holdout exploratory.']}
    if factors:output['factor_attribution']=factor_attribution(factors,dates.iloc[start:],daily['adaptive_daily'],cash[start:])
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('--target',type=float,default=.12);p.add_argument('--cost',type=float,default=.001);p.add_argument('--factors');p.add_argument('--output',default='reports/python-quant.json');a=p.parse_args();result=research(a.input,a.target,a.cost,a.factors);path=Path(a.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':main()
