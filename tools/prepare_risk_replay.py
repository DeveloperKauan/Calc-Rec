"""Reproduce the frozen, derived risk sample from exact educational mirror blobs.
No raw price redistribution. Obtain authorized copies of the two CSVs separately.
The strict default validates the Git object SHA-1; never silently updates a study.
"""
import argparse, csv, datetime as dt, hashlib, io, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PRICE_SHA='174c9f10816f7bf41c428eaf63f37c876e577b8c'
RF_SHA='46849ee06dd9a364c37facf719107017b775f390'

def git_blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def check(condition,message):
    if not condition: raise ValueError(message)
def exact_bytes(path,expected):
    b=Path(path).read_bytes();check(git_blob(b)==expected,f'Git blob mismatch: {path}');return b

def derive(prices,factors):
    rd=csv.reader(io.StringIO(prices.decode('utf-8-sig')))
    h=next(rd);t=next(rd);d=next(rd)
    check(h[:5]==['Price']+['Adj Close']*4 and t[:5]==['Ticker','ITUB4.SA','PETR4.SA','VALE3.SA','^BVSP'] and d[0]=='Date','Unexpected adjusted-close schema')
    rr=csv.DictReader(io.StringIO(factors.decode('utf-8-sig')));rf={}
    check('Date' in rr.fieldnames and 'Risk_Free' in rr.fieldnames,'Unexpected NEFIN schema')
    for row in rr:
        date=dt.date.fromisoformat(row['Date']);v=float(row['Risk_Free']);check(date not in rf and math.isfinite(v) and v>-1 and v<=1,'Invalid factor observation');rf[date]=v
    rows=[];prev=None;previous_date=None;first=None;sums=[0]*5
    def jsround(x):return math.floor(x+.5)
    for r in rd:
        if not r:continue
        day=dt.date.fromisoformat(r[0]);px=list(map(float,r[1:5]));check(len(px)==4 and all(math.isfinite(x) and x>0 for x in px) and day.weekday()<5,'Invalid price row')
        if first is None:first=day
        if prev is not None:
            check(previous_date<day and (day-previous_date).days<=7 and day in rf,'Invalid calendar alignment')
            k=[jsround((v/p-1)*1e5) for v,p in zip(px,prev)]+[jsround(rf[day]*1e7)];check(all(-32768<=v<=32767 for v in k),'Return outside encoded range')
            sums=[a+b for a,b in zip(sums,k)];rows.append(dict(date=day.isoformat(),r=[v/1e5 for v in k[:3]],benchmark=k[3]/1e5,cash=k[4]/1e7))
        prev=px;previous_date=day
    return first,previous_date,rows,sums

def verify(prices,factors):
    first,last,rows,sums=derive(prices,factors);meta=json.loads((ROOT/'data/risk-replay.json').read_text());check(str(first)==meta['coverage'][0] and str(last)==meta['coverage'][1],'Coverage differs')
    check(rows==meta['rows'] and len(rows)==352 and sums==[30728,59233,250,7130,1702962],'Derived observations differ')
    out=io.StringIO(newline='');w=csv.writer(out);w.writerow(['date','cash','ITUB4','PETR4','VALE3','benchmark']);w.writerows([[r['date'],f"{r['cash']:.7f}",*[f'{v:.5f}' for v in r['r']],f"{r['benchmark']:.5f}"] for r in rows]);encoded=out.getvalue().encode()
    check(hashlib.sha256(encoded).hexdigest()==meta['sha256'] and encoded==(ROOT/'data/b3-risk-replay-2022-2023.csv').read_bytes(),'CSV digest mismatch')
    return {'verified':True,'rows':len(rows),'first_price_date':str(first),'last_price_date':str(last),'integer_column_checksums':sums,'sha256':meta['sha256']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('prices',type=Path);p.add_argument('factors',type=Path);a=p.parse_args();print(json.dumps(verify(exact_bytes(a.prices,PRICE_SHA),exact_bytes(a.factors,RF_SHA)),indent=2))
