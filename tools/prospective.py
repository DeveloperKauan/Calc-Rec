"""Prospective NEFIN paper research. A locked 12-month protocol, no trades.

Events are serialized with a SQLite write lock and hash chained. Local hashes and
clock are not trusted external timestamps. A missing forecast is never backfilled.
Official collector snapshots are required; frozen mirror/demo data cannot lock signals.
"""
from __future__ import annotations
import argparse, hashlib, json, math, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path
from market_data import ROOT, BRT, canonical, digest, now
from nefin_market import URL, read as read_nefin, validate as validate_nefin

VERSION='paper-rms24-v1'
PROTOCOL={'version':VERSION,'first_month':'2027-01','months':12,'model':'RMS24','lookback':24,'lag_months':2,'annual_target':0.12,'one_way_cost_bps':10,'policies':['risk','market','fixed60','cash'],'accounting':'Independent monthly cash-to-cash paper exposures; entry and exit costs; no carry of positions','primary':'Paired mean monthly net return difference risk minus cash; descriptive only at fixed end; all 12 months required','secondary':'Net cumulative returns and paired mean difference risk minus full market; monthly drawdown only if complete','scope':'NEFIN market proxy and risk-free series; no investable or live orders','source':URL}

class ProtocolError(ValueError): pass

def require(ok,msg):
    if not ok: raise ProtocolError(msg)

def index(month):
    require(isinstance(month,str) and len(month)==7 and month[4]=='-','Invalid month')
    try: y,m=map(int,month.split('-'))
    except ValueError: raise ProtocolError('Invalid month') from None
    require(1900<=y<=2200 and 1<=m<=12 and month==f'{y:04d}-{m:02d}','Invalid month');return 12*y+m-1

def label(i):return f'{i//12:04d}-{i%12+1:02d}'
def timestamp(t):
    require(isinstance(t,datetime) and t.tzinfo is not None,'Timezone required');return t.astimezone(timezone.utc).isoformat(timespec='microseconds')
def parse_ts(s):
    try:t=datetime.fromisoformat(s)
    except (ValueError,TypeError):raise ProtocolError('Invalid timestamp') from None
    require(t.tzinfo is not None,'Timezone required');return t.astimezone(timezone.utc)
def local_month(t):return index(t.astimezone(BRT).strftime('%Y-%m'))
def engine_sha():return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def required_months(target):
    end=index(target)-2;return [label(i) for i in range(end-23,end+1)]

def data_snapshot(d,clock):
    require(isinstance(d,dict) and d.get('kind')=='nefin_official_daily_aggregated' and d.get('source')==URL,'Official collector dataset required')
    rows=d.get('rows');retrieved=parse_ts(d.get('retrieved_at'));require(retrieved<=clock,'Future collection timestamp')
    validate_nefin(rows,retrieved.astimezone(BRT).strftime('%Y-%m'))
    require(d.get('sha256')==digest(rows),'Collector rows hash mismatch')
    raw=d.get('raw_sha256');require(isinstance(raw,str) and len(raw)==64 and all(c in '0123456789abcdef' for c in raw),'Missing raw SHA-256')
    return {r['period']:r for r in rows},{'source':URL,'retrieved_at':timestamp(retrieved),'raw_sha256':raw,'rows_sha256':d['sha256'],'coverage':[rows[0]['period'],rows[-1]['period']],'rows':rows}

def check_provenance(pr,clock):
    require(isinstance(pr,dict) and set(pr)=={'source','retrieved_at','raw_sha256','rows_sha256','coverage','rows'},'Bad provenance fields')
    rows,_=data_snapshot({'kind':'nefin_official_daily_aggregated','source':pr['source'],'retrieved_at':pr['retrieved_at'],'raw_sha256':pr['raw_sha256'],'sha256':pr['rows_sha256'],'rows':pr['rows']},clock)
    require(pr['coverage']==[pr['rows'][0]['period'],pr['rows'][-1]['period']],'Coverage metadata mismatch')
    return rows

def forecast(rows):
    require(len(rows)==24,'24 months required')
    variance=math.fsum((r['market']-r['cash'])**2 for r in rows)/24
    vol=math.sqrt(12*max(variance,1e-8));return {'vol_annual':vol,'weight':min(1.,.12/vol)}

def net_return(weight,market,cash,cost=.001):
    # Pay entry on target risky notional (conservative), invest remaining capital,
    # liquidate risky leg at month end; no financing or slippage assumption beyond cost.
    require(all(math.isfinite(x) for x in (weight,market,cash,cost)) and 0<=weight<=1 and market>-1 and cash>-1 and 0<=cost<1,'Invalid accounting inputs')
    remaining=1-cost*weight
    gross=remaining*(weight*(1+market)+(1-weight)*(1+cash))
    return gross-cost*remaining*weight*(1+market)-1

def outcomes(w,row):return {k:net_return(v,row['market'],row['cash']) for k,v in [('risk',w),('market',1.),('fixed60',.6),('cash',0.)]}

def base_event(seq,kind,at,payload,prev):return {'seq':seq,'kind':kind,'at':at,'payload':payload,'prev':prev}

def check_row(r,period):
    require(isinstance(r,dict) and set(r)=={'period','market','cash','days'} and r['period']==period,'Bad observation')
    require(type(r['market']) in (int,float) and math.isfinite(r['market']) and -.99<r['market']<2 and type(r['cash']) in (int,float) and math.isfinite(r['cash']) and 0<=r['cash']<.2 and type(r['days']) is int and 10<=r['days']<=31,'Invalid monthly observation')

def verify(events):
    """Verify hashes and reconstruct state from semantics, not cached counters."""
    if not events:return None,{}
    prev='0'*64;last=None;states={};cfg=None
    for i,e in enumerate(events,1):
        require(set(e)=={'seq','kind','at','payload','prev','hash'},'Invalid event fields');require(e['seq']==i and e['prev']==prev,'Broken sequence or chain')
        require(digest({k:v for k,v in e.items() if k!='hash'})==e['hash'],'Event hash mismatch');prev=e['hash']
        t=parse_ts(e['at']);require(last is None or t>=last,'Nonmonotonic clock');last=t;p=e['payload'];kind=e['kind']
        if i==1:
            require(kind=='INIT' and isinstance(p,dict) and set(p)=={'protocol','engine_sha256'} and p['protocol']==PROTOCOL and p['engine_sha256']==engine_sha(),'Protocol or engine changed')
            require(local_month(t)<index(PROTOCOL['first_month']),'Protocol registered too late');cfg=p['protocol'];states={label(index(cfg['first_month'])+j):{} for j in range(cfg['months'])};continue
        require(kind in ('LOCK','MISSED','SETTLE','REVISION'),'Unknown event');m=p.get('month');require(m in states,'Out-of-protocol month');s=states[m];mi=index(m);tm=local_month(t)
        if kind=='LOCK':
            require(set(p)=={'month','history','provenance','forecast'} and not s and tm==mi-1,'Late, duplicate or early forecast lock')
            expected=required_months(m);h=p['history'];require(isinstance(h,list) and len(h)==len(expected),'History size mismatch')
            for row,period in zip(h,expected):check_row(row,period)
            pr=p['provenance'];rs=check_provenance(pr,t);require(all(rs.get(r['period'])==r for r in h),'History does not match archived source snapshot')
            require(p['forecast']==forecast(h),'Forecast not reproducible');s.update(lock=e,revisions=[])
        elif kind=='MISSED':
            require(set(p)=={'month','reason'} and not s and tm>=mi,'Invalid missed event');s.update(missed=e)
        elif kind=='SETTLE':
            require(set(p)=={'month','row','provenance','returns'} and 'lock' in s and 'settle' not in s and tm>mi,'Invalid settlement')
            check_row(p['row'],m);pr=p['provenance'];rs=check_provenance(pr,t);require(rs.get(m)==p['row'] and local_month(parse_ts(pr['retrieved_at']))>mi,'Settlement provenance is early or invalid')
            require(p['returns']==outcomes(s['lock']['payload']['forecast']['weight'],p['row']),'Settlement not reproducible');s['settle']=e
        else:
            require(set(p)=={'month','row','provenance','original_settlement_hash'} and 'settle' in s and p['original_settlement_hash']==s['settle']['hash'],'Revision without settlement')
            check_row(p['row'],m);prior=s['revisions'][-1]['payload']['row'] if s['revisions'] else s['settle']['payload']['row'];require(prior!=p['row'],'Duplicate revision')
            pr=p['provenance'];rs=check_provenance(pr,t);prev_event=s['revisions'][-1] if s['revisions'] else s['settle'];require(rs.get(m)==p['row'] and parse_ts(pr['retrieved_at'])>parse_ts(prev_event['payload']['provenance']['retrieved_at']),'Revision provenance invalid or stale');s['revisions'].append(e)
    return cfg,states

def drawdown(returns):
    nav=peak=1.;dd=0.
    for r in returns:
        nav*=1+r;peak=max(peak,nav);dd=max(dd,1-nav/peak)
    return dd

def report(events,clock,dataset=None):
    cfg,states=verify(events);tm=local_month(clock)
    if cfg is None:
        return {'status':'NOT_REGISTERED','protocol':PROTOCOL,'registered':False,'source_note':'Only official collected data can lock a forecast; no historical backfill.'}
    rows={};source_error=None
    try:rows,_=data_snapshot(dataset,clock)
    except Exception as e:source_error=str(e)[:160]
    months=[]
    for m,s in states.items():
        mi=index(m);entry={'month':m,'state':'SCHEDULED','required_through':label(mi-2)}
        if 'missed' in s:entry.update(state='MISSED',reason=s['missed']['payload']['reason'])
        elif 'lock' in s:
            entry.update(state='LOCKED',weight=s['lock']['payload']['forecast']['weight'],locked_at=s['lock']['at'],lock_hash=s['lock']['hash'])
            if 'settle' in s:entry.update(state='OBSERVED',returns=s['settle']['payload']['returns'],settled_at=s['settle']['at'],revisions=len(s['revisions']))
            elif tm>mi:entry['state']='AWAITING_OUTCOME'
        elif tm>=mi:entry['state']='UNRECORDED_MISSED'
        elif tm==mi-1:entry['state']='READY' if all(k in rows for k in required_months(m)) else 'WAITING_FOR_HISTORY'
        months.append(entry)
    complete=all(m['state']=='OBSERVED' for m in months);end=index(cfg['first_month'])+cfg['months']
    summary=None
    if complete and tm>=end:
        by={k:[x['returns'][k] for x in months] for k in cfg['policies']}
        summary={'n':len(months),'mean_monthly_difference_vs_cash':math.fsum(a-b for a,b in zip(by['risk'],by['cash']))/len(months),'mean_monthly_difference_vs_market':math.fsum(a-b for a,b in zip(by['risk'],by['market']))/len(months),'compound':{k:math.prod(1+x for x in v)-1 for k,v in by.items()},'month_end_drawdown':{k:drawdown(v) for k,v in by.items()},'note':'Descriptive fixed-horizon result, not inference or investable returns.'}
    status='COMPLETE_DESCRIPTIVE' if summary else 'INCOMPLETE_NO_SCORE' if tm>=end and any(m['state'] in ('MISSED','UNRECORDED_MISSED') for m in months) else 'ACTIVE_NO_FINAL_SCORE'
    return {'status':status,'registered':True,'protocol':cfg,'registered_at':events[0]['at'],'engine_sha256':events[0]['payload']['engine_sha256'],'head_sha256':events[-1]['hash'],'event_count':len(events),'months':months,'summary':summary,'source_error':source_error,'source_coverage':list(rows)[-1] if rows else None,'clock':timestamp(clock),'warning':'Local timestamps and hash chain detect accidental changes, not independent proof of publication. Export/anchor head externally before each target month. First observed outcome retained; later revisions are logged.'}

class Registry:
    def __init__(self,path):self.path=Path(path)
    def _connect(self,create=False):
        if not create:require(self.path.is_file(),'Protocol not registered')
        self.path.parent.mkdir(parents=True,exist_ok=True);c=sqlite3.connect(self.path,timeout=10,isolation_level=None);c.execute('PRAGMA busy_timeout=10000');return c
    @staticmethod
    def _load(c):return [json.loads(x[0]) for x in c.execute('SELECT body FROM events ORDER BY seq')]
    @staticmethod
    def _append(c,events,kind,at,payload):
        e=base_event(len(events)+1,kind,timestamp(at),payload,events[-1]['hash'] if events else '0'*64);e['hash']=digest(e);candidate=events+[e];verify(candidate);c.execute('INSERT INTO events(seq,body) VALUES(?,?)',(e['seq'],canonical(e).decode()));events.append(e)
    def init(self,clock=None):
        clock=clock or now();require(local_month(clock)<index(PROTOCOL['first_month']),'Start date already reached; register a new version, never backdate')
        c=self._connect(True)
        try:
            c.execute('BEGIN IMMEDIATE');c.execute('CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL)');events=self._load(c);require(not events,'Protocol already registered');self._append(c,events,'INIT',clock,{'protocol':PROTOCOL,'engine_sha256':engine_sha()});c.commit();return report(events,clock)
        finally:c.close()
    def bootstrap(self,receipt,clock=None):
        # Only a packaged registration, never old forecasts/outcomes, may seed a new ledger.
        clock=clock or now();events=receipt.get('events');require(isinstance(events,list) and len(events)==1 and events[0].get('kind')=='INIT','Only an initial registration may be restored');verify(events);require(parse_ts(events[0]['at'])<=clock,'Registration receipt is from the future')
        c=self._connect(True)
        try:
            c.execute('BEGIN IMMEDIATE');c.execute('CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,body TEXT NOT NULL)');existing=self._load(c)
            if existing:
                verify(existing);require(existing[0]==events[0],'Existing registration differs');c.commit();return report(existing,clock)
            c.execute('INSERT INTO events(seq,body) VALUES(?,?)',(1,canonical(events[0]).decode()));c.commit();return report(events,clock)
        finally:c.close()
    def events(self):
        if not self.path.exists():return []
        c=self._connect()
        try:events=self._load(c);verify(events);return events
        finally:c.close()
    def status(self,dataset=None,clock=None):return report(self.events(),clock or now(),dataset)
    def tick(self,dataset,clock=None):
        clock=clock or now();c=self._connect()
        try:
            c.execute('BEGIN IMMEDIATE');events=self._load(c);cfg,states=verify(events);require(cfg is not None,'Protocol not registered');require(parse_ts(events[-1]['at'])<=clock,'Clock moved backward')
            try:rows,pr=data_snapshot(dataset,clock)
            except Exception:rows,pr={},None
            tm=local_month(clock)
            for m,s in states.items():
                mi=index(m)
                if not s and tm>=mi:self._append(c,events,'MISSED',clock,{'month':m,'reason':'No prediction committed before the target month'})
                elif not s and tm==mi-1 and all(k in rows for k in required_months(m)):
                    hist=[rows[k] for k in required_months(m)];self._append(c,events,'LOCK',clock,{'month':m,'history':hist,'provenance':pr,'forecast':forecast(hist)})
                elif 'lock' in s and tm>mi and m in rows:
                    row=rows[m];collected_after=local_month(parse_ts(pr['retrieved_at']))>mi
                    if not collected_after:continue
                    if 'settle' not in s:self._append(c,events,'SETTLE',clock,{'month':m,'row':row,'provenance':pr,'returns':outcomes(s['lock']['payload']['forecast']['weight'],row)})
                    else:
                        previous_event=s['revisions'][-1] if s['revisions'] else s['settle'];previous=previous_event['payload']['row']
                        if previous!=row and parse_ts(pr['retrieved_at'])>parse_ts(previous_event['payload']['provenance']['retrieved_at']):self._append(c,events,'REVISION',clock,{'month':m,'row':row,'provenance':pr,'original_settlement_hash':s['settle']['hash']})
            c.commit();return report(events,clock,dataset)
        finally:c.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['init','tick','status','export','verify']);p.add_argument('--db',type=Path,default=ROOT/'data/private-state/prospective.sqlite3');p.add_argument('--cache',type=Path,default=ROOT/'data/nefin-market-cache.json');p.add_argument('--output',type=Path);p.add_argument('--input',type=Path);a=p.parse_args()
    try:
        r=Registry(a.db);d=read_nefin(a.cache).get('dataset')
        if a.action=='init':out=r.init()
        elif a.action=='tick':out=r.tick(d)
        elif a.action=='status':out=r.status(d)
        elif a.action=='export':out={'events':r.events(),'status':r.status(d)}
        else:
            require(a.input is not None,'Provide --input');events=json.loads(a.input.read_text())['events'];require(bool(events),'No events');verify(events);out={'verified':True,'event_count':len(events),'head_sha256':events[-1]['hash'] if events else None}
        result=json.dumps(out,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
        if a.output:a.output.write_text(result,encoding='utf-8')
        print(result,end='');return 0
    except Exception as e:print('PROTOCOL BLOCKED:',str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
