"""Independent statsmodels HC3 validation + seeded coverage illustration."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
import statsmodels.api as sm
R=Path(__file__).resolve().parents[1]
def main():
    d=pd.read_csv(R/'data/experiment-continuous-synthetic.csv');z=(d.group=='B').astype(float);x=d.pre-d.pre.mean();X=np.column_stack([np.ones(len(d)),z,x,z*x]);fit=sm.OLS(d.post,X).fit(cov_type='HC3');js=json.loads((R/'reports/causal-demo.json').read_text());diff={k:abs(v-js['adjusted'][k]) for k,v in {'effect':float(fit.params.iloc[1]),'se':float(fit.bse.iloc[1]),'variance':float(fit.cov_params().iloc[1,1])}.items()}
    # Illustrate finite-sample normal interval coverage under one specified iid DGP.
    # This is not a proof of general coverage or actual product impact.
    rng=np.random.default_rng(2026);n=400;z=np.repeat([0.,1.],n//2);rep=600;covered=0;var_ratio=[];raw_covered=0
    for i in range(rep):
        pre=rng.normal(size=n);y=.8*pre+z*(.25+.2*pre)+rng.normal(size=n)*(1+.3*z);x=pre-pre.mean();X=np.column_stack([np.ones(n),z,x,z*x]);f=sm.OLS(y,X).fit(cov_type='HC3');se=f.bse[1];target=.25+.2*pre.mean();covered+=abs(f.params[1]-target)<=1.95996398454*se
        a=y[z==0];b=y[z==1];v=a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b);raw_covered+=abs(b.mean()-a.mean()-target)<=1.95996398454*np.sqrt(v);var_ratio.append(1-se**2/v)
    out={'independent_hc3_abs_differences':diff,'passed':max(diff.values())<1e-10,'coverage_study':{'replicates':rep,'n_per_trial':n,'true_effect':'0.25 + 0.2 × pooled mean of realized pre covariate','adjusted_coverage':covered/rep,'raw_coverage':raw_covered/rep,'mean_relative_variance_reduction':float(np.mean(var_ratio)),'note':'One synthetic DGP, Monte Carlo illustration only; not a general validity certificate.'}}
    (R/'reports/causal-independent-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2));return int(not out['passed'])
if __name__=='__main__':raise SystemExit(main())
