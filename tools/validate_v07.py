"""Independent validation: SciPy binomial tests, exact grid coverage, LP extrema,
NumPy risk forecast reproduction and simulated sequential decision error rates.
No live data or claims of financial/experimental performance."""
from pathlib import Path
import itertools,json,subprocess
import numpy as np
from scipy.stats import binom,binomtest,norm
from scipy.optimize import linprog
R=Path(__file__).resolve().parents[1]

def node(code,payload):
    prefix="const V=require('./src/validation'),D=require('./src/desk'),E=require('./src/engine');let s='';process.stdin.on('data',x=>s+=x);process.stdin.on('end',()=>{const x=JSON.parse(s);"
    return json.loads(subprocess.run(['node','-e',prefix+code+'});'],cwd=R,input=json.dumps(payload),text=True,capture_output=True,check=True,timeout=120).stdout)

def main():
    rng=np.random.default_rng(7521)
    cases=[(n,k,p) for n in [10,50,124,250,1000] for p in [.01,.025,.05,.3,.5] for k in sorted({0,n,int(n*p),min(n,int(n*p)+5),max(0,int(n*p)-5)})]
    got=node('console.log(JSON.stringify(x.map(([n,k,p])=>V.exactBinomial(n,k,p))))',cases)
    err_bin=max(abs(g-binomtest(k,n,p).pvalue) for g,(n,k,p) in zip(got,cases))
    grid_cases=[(k,n,d) for n in [5,10,50,100,500] for d in [.001,.01,.05] for k in range(n+1)]
    bounds=node('console.log(JSON.stringify(x.map(([k,n,d])=>V.bernoulliBounds(k,n,d))))',grid_cases)
    worst_one_sided=0; coverage_checks=0
    for (n,delta),group in itertools.groupby(zip(grid_cases,bounds),lambda x:(x[0][1],x[0][2])):
        arr=list(group);lo=np.array([b['lower'] for _,b in arr]);hi=np.array([b['upper'] for _,b in arr]);k=np.arange(n+1)
        # Examine every discontinuity and neighboring points of each failure event,
        # plus dense grid values. For p < lo(k) the tail increases until its boundary;
        # for p > hi(k) it decreases from its boundary.
        probs=np.unique(np.r_[np.linspace(.00001,.99999,201),lo,hi,np.nextafter(lo,0),np.nextafter(hi,1)])
        for q in probs:
            mass=binom.pmf(k,n,q);failure=max(mass[lo>q].sum(),mass[hi<q].sum());worst_one_sided=max(worst_one_sided,float(failure/delta));coverage_checks+=2
    lp_cases=[]
    for _ in range(60):
        n=int(rng.integers(2,9));lp_cases.append({'v':rng.uniform(-50,100,n).tolist(),'p':rng.dirichlet(np.ones(n)).tolist(),'r':float(rng.random())})
    lp_results=node('console.log(JSON.stringify(x.map(a=>D.probabilityAmbiguity(a.v,a.p,a.r))))',lp_cases);lp_error=0
    for a,z in zip(lp_cases,lp_results):
        v=np.array(a['v']);p=np.array(a['p']);n=len(v);eye=np.eye(n)
        # q,p fixed, auxiliary u >= |q-p|; sum u <= 2*radius.
        aub=np.vstack([np.c_[eye,-eye],np.c_[-eye,-eye],np.r_[np.zeros(n),np.ones(n)][None,:]])
        bub=np.r_[p,-p,2*a['r']];eq=np.r_[np.ones(n),np.zeros(n)][None,:]
        for sign,key in [(1,'low'),(-1,'high')]:
            r=linprog(np.r_[sign*v,np.zeros(n)],A_ub=aub,b_ub=bub,A_eq=eq,b_eq=[1],bounds=[(0,1)]*n+[(0,None)]*n,method='highs');assert r.success,r.message
            lp_error=max(lp_error,abs(z[key]['value']-sign*r.fun));assert np.abs(np.array(z[key]['weights'])-p).sum()/2<=a['r']+1e-10
    d=json.loads((R/'data/risk-replay.json').read_text());r=np.array([sum(.3*np.array(x['r']))+.1*x['cash'] for x in d['rows']]);j=node('console.log(JSON.stringify([.95,.975,.99].map(c=>V.forecastSeries(x,c))))',r.tolist());ferr=0;fcount=0
    def tail(loss,c):
        loss=np.sort(loss)[::-1];mass=len(loss)*(1-c);whole=int(np.floor(mass+1e-12));frac=max(0,mass-whole);return loss[int(np.ceil(mass-1e-12))-1],(loss[:whole].sum()+frac*loss[whole])/mass
    for c,actual in zip([.95,.975,.99],j):
        ew=max(1e-12,np.mean(r[:20]**2));residual=[];preds={}
        for t in range(20,len(r)+1):
            sd=np.sqrt(ew)
            if t>=146:preds[t]={'HS126':tail(-r[t-126:t],c),'EWMA_NORMAL':(norm.ppf(c)*sd,norm.pdf(norm.ppf(c))*sd/(1-c)),'EWMA_FILTERED':tail(np.array(residual[-126:])*sd,c)}
            if t<len(r):residual.append(-r[t]/sd);ew=max(1e-12,.94*ew+.06*r[t]**2)
        for item in actual:
            for key,pair in preds[item['t']].items():
                g=item['forecasts'][key];ferr=max(ferr,abs(pair[0]-g['var']),abs(pair[1]-g['es']));fcount+=2
    # Simulated operating characteristics of the conservative multi-look protocol.
    plan={'looks':[10000,30000,60000],'alpha':.05,'split':.5,'mde':.015,'guard':.005,'unit':'independent_bernoulli'}
    rep=2000;scenarios=[('null_at_MDE',.245,.009),('guard_at_limit',.275,.015),('beneficial_safe',.275,.009),('harmful',.275,.025)]
    all_cases=[]
    for name,pb,gb in scenarios:
        prev=np.zeros((rep,6),dtype=np.int64);looks=[];prior=0
        for total in plan['looks']:
            cohort=total-prior;prior=total;na=rng.binomial(cohort,.5,rep);nb=cohort-na
            delta=np.column_stack([na,nb,rng.binomial(na,.23),rng.binomial(nb,pb),rng.binomial(na,.01),rng.binomial(nb,gb)])
            prev+=delta;looks.append(prev.copy())
        all_cases.append({'name':name,'paths':[[dict(zip(['nA','nB','cA','cB','gA','gB'],l[i].tolist())) for l in looks] for i in range(rep)]})
    mc=node("console.log(JSON.stringify(x.scenarios.map(s=>{let outcomes={},first=[];for(let a of s.paths){let r=V.experiment(x.plan,a,{integrity:true,kind:'synthetic'});let z=r.results.find(z=>!['CONTINUE','FINAL_INCONCLUSIVE'].includes(z.decision))||r.results.at(-1);outcomes[z.decision]=(outcomes[z.decision]||0)+1;first.push(z.look)}return {name:s.name,counts:outcomes,average_looks:first.reduce((a,b)=>a+b,0)/first.length}})))",{'plan':plan,'scenarios':all_cases})
    result={'exact_binomial_comparisons':len(cases),'max_binomial_error':err_bin,'bernoulli_bound_count':len(bounds),'grid_one_sided_checks':coverage_checks,'max_observed_failure_to_nominal_ratio':worst_one_sided,'linear_program_comparisons':2*len(lp_cases),'max_lp_error':lp_error,'risk_forecast_numeric_comparisons':fcount,'max_forecast_error':ferr,'sequential_simulation_reps_per_scenario':rep,'sequential_operating_characteristics':mc,'limitations':['Grid coverage checks are numerical, not a proof; KL Chernoff and union bound justify the protocol under stated assumptions.','Simulation assumes independent Bernoulli arms and outcomes, no missingness, prespecified looks. No live experiment.','Risk reproduction uses a frozen 2022–2023 sample, not present-day risk.','The sample and simulations are not independent validation of performance; checks verify logic and numerical agreement.']}
    result['passed']=bool(err_bin<1e-8 and worst_one_sided<=1+1e-8 and lp_error<1e-7 and ferr<1e-12)
    (R/'reports/v07-independent-validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
