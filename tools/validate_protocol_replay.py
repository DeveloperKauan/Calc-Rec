"""Independent NumPy calculation of every replay weight and net return.
This validates numerical implementation, not external source authenticity.
"""
import json, math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
D=json.loads((R/'data/nefin-market-monthly.json').read_text());A=json.loads((R/'data/protocol-replay.json').read_text());rows=D['rows'];p=A['records'];n=len(p)
x=np.array([[r['market'],r['cash']] for r in rows]);variance=np.mean(np.lib.stride_tricks.sliding_window_view((x[:,0]-x[:,1])**2,24)[:n],axis=1);vol=np.sqrt(12*np.maximum(variance,1e-8));w=np.minimum(1,.12/vol);weights=np.column_stack([w,np.ones(n),np.full(n,.6),np.zeros(n)]);r=x[25:];c=.001;net=(1-c*weights)*((1-weights)*(1+r[:,1,None])+weights*(1+r[:,0,None])*(1-c))-1;keys=['risk','market','fixed60','cash'];checks=[]
def cmp(label,a,b):
    err=abs(float(a)-float(b));assert err<1e-10,(label,a,b,err);checks.append(err)
for i,o in enumerate(p):
    assert o['period']==rows[i+25]['period'] and o['history_last']==rows[i+23]['period']
    cmp('weight',w[i],o['weight']);cmp('vol',vol[i],o['forecast_vol'])
    for j,k in enumerate(keys):cmp('net '+k,net[i,j],o['returns'][k])
for j,k in enumerate(keys):
    a=net[:,j];nav=np.r_[1,np.cumprod(1+a)];s=A['full']['policies'][k];cmp('terminal',nav[-1],s['terminal_multiple']);cmp('CAGR',nav[-1]**(12/n)-1,s['cagr']);cmp('vol',np.std(a,ddof=1)*np.sqrt(12),s['vol_annual']);cmp('DD',max(1-nav/np.maximum.accumulate(nav)),s['month_end_drawdown']);cmp('excess',np.mean(a-net[:,3]),s['mean_monthly_excess_cash'])
for z in A['calendar_years']:
    ix=[i for i,o in enumerate(p) if o['period'].startswith(str(z['year']))];assert len(ix)==12
    for j,k in enumerate(keys):cmp('year',np.prod(1+net[ix,j])-1,z['returns'][k])
for key,j in [('risk_minus_cash',3),('risk_minus_market',1)]:
    a=np.prod(1+np.lib.stride_tricks.sliding_window_view(net[:,0],12),axis=1)-np.prod(1+np.lib.stride_tricks.sliding_window_view(net[:,j],12),axis=1);s=A['rolling_12m'][key];assert (a>0).sum()==s['positive'] and (a<0).sum()==s['negative'];cmp('rolling median',np.median(a),s['median']);cmp('rolling min',a.min(),s['worst'][key]);cmp('rolling max',a.max(),s['best'][key])
out={'status':'PASS','numeric_comparisons':len(checks),'max_absolute_error':max(checks),'months':n,'reference':'Vectorized independent NumPy implementation, same historical derived data, frozen model/accounting; no prospective or authenticity claim.'};(R/'reports/protocol-replay-independent-validation.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
