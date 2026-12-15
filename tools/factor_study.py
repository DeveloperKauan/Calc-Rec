"""Reproduce daily factor descriptive/HAC study from the exact mirror blob.
Requires raw CSV; no reconstructed daily series or generated data.
"""
import argparse,csv,hashlib,io,json,math
from pathlib import Path
from nefin_market import BLOB,FROZEN,MIRROR,fetch
from market_data import ROOT,need
KEYS=['MKT','SMB','HML','WML','IML','RF'];NAMES=['Rm_minus_Rf','SMB','HML','WML','IML','Risk_Free'];PERIODS=[('Amostra completa','2001-01-01','2026-09-01'),('2001–2010','2001-01-01','2011-01-01'),('2011–2019','2011-01-01','2020-01-01'),('2020–ago/2026','2020-01-01','2026-09-01')]

def inference(key,mean,vol,se):
    return dict(factor=key,mean=mean,vol=vol,se=se,low=mean-1.959963984540054*se,high=mean+1.959963984540054*se,p=math.erfc(abs(mean/se)/math.sqrt(2)) if se>0 and key!='RF' else None,holm=None)

def holm(results):
    test=sorted([r for r in results if r['p'] is not None],key=lambda r:r['p']);p=0.
    for i,r in enumerate(test):p=max(p,min(1.,(len(test)-i)*r['p']));r['holm']=p
    return results

def hac(values,lag=5):
    n=len(values);m=math.fsum(values)/n;u=[x-m for x in values];ss=math.fsum(x*x for x in u);g=ss
    for l in range(1,lag+1):g+=2*(1-l/(lag+1))*math.fsum(u[j]*u[j-l] for j in range(l,n))
    return 252*m,math.sqrt(ss/(n-1)*252),252*math.sqrt(max(0,g))/n

def compute(raw):
    need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BLOB,'Mirror blob differs; no reproduction claim')
    d=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))));out=[]
    for label,start,end in PERIODS:
        r=[x for x in d if start<=x['Date']<end];rows=holm([inference(k,*hac([float(x[name]) for x in r])) for k,name in zip(KEYS,NAMES)]);out.append(dict(label=label,n=len(r),first=r[0]['Date'],last=r[-1]['Date'],results=rows))
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--file',type=Path);g.add_argument('--download',action='store_true');a=p.parse_args();rows=compute(a.file.read_bytes() if a.file else fetch(MIRROR));expected=json.loads((ROOT/'data/nefin-factor-daily-study.json').read_text())['periods'];checks=0
    for x,y in zip(rows,expected):
        for key in ('n','first','last'):assert x[key]==y[key]
        for r,s in zip(x['results'],y['results']):
            assert r['factor']==s['factor']
            for k in ('mean','vol','se','low','high','p','holm'):
                if r[k] is None:assert s[k] is None
                else:assert abs(r[k]-s[k])<1e-10,(r['factor'],k,r[k],s[k])
                checks+=1
    print(json.dumps(dict(status='PASS',compared=checks,source_blob=BLOB),indent=2))
if __name__=='__main__':main()
