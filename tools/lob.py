"""Small non-impacting buy orders on synchronized LOBSTER L1 event pairs."""
from bisect import bisect_right
from decimal import Decimal
from pathlib import Path
from statistics import median,mean
from zipfile import ZipFile
import csv, hashlib, io, itertools, json, sys

SOURCE='https://php.lobsterdata.com/info/sample/LOBSTER_SampleFile_AMZN_2012-06-21_1.zip'

def read(path):
    events=[]
    with ZipFile(path) as archive:
        def rows(kind):
            name=f'AMZN_2012-06-21_34200000_57600000_{kind}_1.csv'
            if archive.getinfo(name).file_size>20_000_000: raise ValueError('size')
            return csv.reader(io.TextIOWrapper(archive.open(name),encoding='ascii'))
        for msg,book in itertools.zip_longest(rows('message'),rows('orderbook')):
            if not msg or not book or len(msg)!=6: raise ValueError('unpaired')
            t=int(Decimal(msg[0])*10**9)
            typ,oid,size,price,side=map(int,msg[1:])
            ask,aq,bid,bq=map(int,book)
            if not (1<=typ<=5 and side in (-1,1) and min(size,price,aq,bq,bid)>0 and ask>bid
                    and 34200*10**9<=t<=57600*10**9 and (not events or t>=events[-1][0])):
                raise ValueError(f'invalid event {len(events)}')
            events.append((t,ask,aq,bid,bq,typ,price,size,side))
    return events

def replay(events,times,start,policy,qty,latency_ms=25,fee_bps=1):
    start*=10**9
    i=bisect_right(times,start)-1
    if i<0: raise ValueError('missing arrival')
    mid=(events[i][1]+events[i][3])/2
    remaining=qty
    cost=0
    limit=None
    ahead=0
    # One IOC or one posted bid. No reusing displayed quantity.
    arrival=start+latency_ms*10**6
    k=bisect_right(times,arrival)-1
    _,ask,aq,bid,bq,*_=events[k]
    if policy=='ioc':
        filled=min(remaining,aq)
        cost=filled*ask
        remaining-=filled
    elif policy=='join':
        limit=bid
        ahead=bq
    else: raise ValueError('unknown policy')
    stop=bisect_right(times,start+60*10**9)
    if limit:
        for t,a,_,b,_,typ,px,size,side in events[k+1:stop]:
            # Cancellations never improve our queue. Stop tracking on price loss.
            if typ==4 and side==1 and px==limit:
                filled=min(remaining,max(0,size-ahead))
                ahead=max(0,ahead-size)
                cost+=filled*limit
                remaining-=filled
            if b!=limit or not remaining: break
    terminal=(events[stop-1][1]+events[stop-1][3])/2
    return 1-remaining/qty,10000*((cost*(1+fee_bps/10000)+remaining*terminal)/(mid*qty)-1)

def study(path):
    e=read(path)
    times=[x[0] for x in e]
    qty=int(median(x[2] for x in e if x[0]<43200*10**9))
    out={}
    for policy in ['ioc','join']:
        for latency in [0,25,250]:
            r=[replay(e,times,t,policy,qty,latency) for t in range(46800,57540,120)]
            out[f'{policy}_{latency}ms']=dict(n=len(r),fill=mean(x for x,y in r),partial=sum(0<x<1 for x,y in r),meanISbps=mean(y for x,y in r))
    return dict(source=SOURCE,sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),events=len(e),shares=qty,
                calibration='09:30–12:00 ET',evaluation='13:00–16:00 ET, same day',results=out)
if __name__=='__main__': print(json.dumps(study(sys.argv[1]),indent=2))
