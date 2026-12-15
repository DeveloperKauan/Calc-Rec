"""Independent NumPy reference of the frozen empirical research (not source audit)."""
import csv,hashlib,json,subprocess,math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
D=json.loads((R/'data/nefin-market-monthly.json').read_text());A=json.loads((R/'data/brazil-evidence.json').read_text())
with (R/'data/nefin-market-monthly-2001-2026.csv').open() as f:rows=list(csv.DictReader(f))
assert hashlib.sha256((R/'data/nefin-market-monthly-2001-2026.csv').read_bytes()).hexdigest()==D['csv_sha256']
for a,b in zip(rows,D['rows']):assert a['period']==b['period'] and float(a['market'])==b['market'] and float(a['cash'])==b['cash'] and int(a['days'])==b['days']
js=json.loads(subprocess.check_output(['node','-e',"console.log(JSON.stringify({monthly:require('./src/nefin-risk.js').research(require('./data/nefin-market-monthly.json').rows),annual:require('./src/evidence.js').annual(require('./data/brazil-evidence.json').rows)}))"],cwd=R));m=js['monthly'];ann=js['annual'];returns=np.array([[float(r['market']),float(r['cash'])] for r in rows]);x=np.square(returns[:,0]-returns[:,1]);n=len(x);a=int(n*.6);b=int(n*.8);names=['RMS12','RMS24','EWMA85','EWMA94'];pred=np.full((n,4),np.nan)
# Express EWMA as weighted sums independently of the JavaScript recurrence.
for t in range(25,n):
 k=t-2;pred[t,0]=np.mean(x[k-11:k+1]);pred[t,1]=np.mean(x[k-23:k+1]);
 for col,lam in [(2,.85),(3,.94)]:
  delta=k-23;pred[t,col]=lam**delta*np.mean(x[:24])+(1-lam)*np.dot(lam**np.arange(delta-1,-1,-1),x[24:k+1])
pred=np.maximum(pred,1e-8);scores=np.mean(np.log(pred[a:b])+x[a:b,None]/pred[a:b],axis=0);selected=np.argmin(scores);assert names[selected]==m['selected'];checks=[]
def compare(label,x,y):
 if x is None or y is None:assert x is None and y is None;err=0
 else:err=float(abs(x-y));assert err<1e-9,(label,x,y,err)
 checks.append({'check':label,'absolute_error':err})
for r in m['scores']:compare('QLIKE '+r['model'],scores[names.index(r['model'])],r['qlike'])
for j,p in enumerate(m['policies']):
 w=np.minimum(.12/np.sqrt(12*pred[b:,selected]),1) if j==0 else np.full(n-b,[0,1,.6,0][j]);gross=np.sum(np.column_stack([w,1-w])*returns[b:],axis=1)+1;drift=w*(1+returns[b:,0])/gross;turn=np.abs(w-np.r_[0,drift[:-1]]);net=(1-.001*turn)*gross-1;path=np.r_[1,np.cumprod(1+net)];excess=net-returns[b:,1];vol_excess=np.std(excess,ddof=1);metric={'cagr':path[-1]**(12/(n-b))-1,'vol':np.std(net,ddof=1)*np.sqrt(12),'sharpe':np.mean(excess)/vol_excess*np.sqrt(12) if vol_excess>1e-14 else None,'month_end_drawdown':np.max(1-path/np.maximum.accumulate(path)),'mean_weight':np.mean(w),'annual_turnover':12*np.mean(turn),'final_multiple':path[-1]};
 for key,value in metric.items():compare(p['policy']+' '+key,value,p['metrics'][key]);
 compare(p['policy']+' weights max error',np.max(np.abs(w-p['weights'])),0);compare(p['policy']+' returns max error',np.max(np.abs(net-p['returns'])),0)
# Annual: derive returns from level ratios and constant weights, then compute path vector.
r=np.array([[d[k] for k in ('IBOV','IFIX','IBXL')] for d in A['rows']]);ar=r[1:]/r[:-1]-1;cash=np.array([d['CDI'] for d in A['rows'][1:]]);mix=np.column_stack([ar[:,:2],cash]);w=np.array([.5,.25,.25]);g=1+mix@w;drift=w*(1+mix)/g[:,None];turn=np.abs(np.vstack([w,drift[:-1]])-w).sum(axis=1)/2;mixret=(1-.001*turn)*g-1
for k,ret in zip(['IBOV','IFIX','IBXL','CDI','mix'],[ar[:,0],ar[:,1],ar[:,2],cash,mixret]):
 path=np.r_[1,np.cumprod(1+ret)];s=ann['stats'][k];compare(k+' annual CAGR',path[-1]**(1/15)-1,s['cagr']);compare(k+' annual SD',np.std(ret,ddof=1),s['annual_sd']);compare(k+' annual DD',np.max(1-path/np.maximum.accumulate(path)),s['year_end_drawdown']);compare(k+' annual final multiple',path[-1],s['final_brl']/10000)
report={'status':'PASS','checks':len(checks),'max_abs_error':max(x['absolute_error'] for x in checks),'source_sha256':D['csv_sha256'],'selected_model':m['selected'],'reference':'Independent NumPy vectorized calculations on packaged derived CSV; not independent authentication of underlying raw file.','results':checks};(R/'reports/nefin-independent-validation.json').write_text(json.dumps(report,indent=2));(R/'reports/nefin-research.json').write_text(json.dumps(m,indent=2));(R/'reports/brazil-annual-research.json').write_text(json.dumps(ann,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2))
