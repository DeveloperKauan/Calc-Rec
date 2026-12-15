"""Rebuild the frozen market proxy from the exact public mirror blob, or collect
complete months from the documented official daily NEFIN source. No fake data.
Daily market = market premium + risk-free; compound each separately.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,math,re,threading,os,tempfile
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request
from urllib.error import HTTPError,URLError
from market_data import ROOT,OPENER,MarketError,need,today,iso,digest,atomic_json,safe_error,numeric,BRT
from factor_data import month,norm

DOC='https://nefin.com.br/data/risk-factors/'
URL='https://nefin.com.br/nefindata/risk-factors/nefin_factors.csv'
MIRROR='https://raw.githubusercontent.com/analisemacropro/dados-cursos/main/mfgp/nefin_factors.csv'
BLOB='46849ee06dd9a364c37facf719107017b775f390'
MAX=5_000_000
ARCHIVE_QUOTA=512_000_000
FROZEN=ROOT/'data/nefin-market-monthly.json'

def validate(rows,cutoff=None):
    limit=month(cutoff or today().strftime('%Y-%m'));prev=None
    need(isinstance(rows,list) and 120<=len(rows)<=2400,'Exige 120–2.400 meses completos')
    for r in rows:
        need(isinstance(r,dict) and set(r)=={'period','market','cash','days'},'Colunas inválidas')
        i=month(r['period']);need(i<limit and (prev is None or i==prev+1),'Mês atual/futuro, lacuna ou duplicata');prev=i
        need(numeric(r['market']) and -.99<r['market']<2 and numeric(r['cash']) and 0<=r['cash']<.2 and type(r['days']) is int and 10<=r['days']<=31,'Retorno mensal ou dias inválidos')
    return rows

def parse_daily(raw,cutoff=None):
    cutoff=cutoff or today().strftime('%Y-%m');limit=month(cutoff)
    need(isinstance(raw,bytes) and 0<len(raw)<=MAX,'Arquivo vazio ou maior que 5 MB')
    try:
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')));h=reader.fieldnames or []
        need(len(h)>0 and len(set(map(norm,h)))==len(h),'Cabeçalhos duplicados')
        def col(aliases):
            a=[x for x in h if norm(x) in aliases];need(len(a)==1,'Coluna ausente ou ambígua: '+aliases[0]);return a[0]
        dcol=col(('date','data'));mcol=col(('rmminusrf','rmrf','mkt','marketpremium'));rcol=col(('riskfree','rf','riskfreerate'))
        first=prev=None;count=0;groups={}
        for r in reader:
            need(None not in r and all(v is not None for v in r.values()),'Linha CSV irregular')
            ds=r[dcol].strip();need(re.fullmatch(r'\d{4}-\d{2}-\d{2}',ds) is not None,'Data não ISO');d=date.fromisoformat(ds)
            need(d.weekday()<5 and d<=today(),'Data de pregão inválida');need(prev is None or 0<(d-prev).days<=10,'Data duplicada, fora de ordem ou lacuna longa')
            first=first or d;prev=d;count+=1;need(count<=60000,'Limite diário excedido');p=ds[:7]
            m,f=float(r[mcol]),float(r[rcol]);need(math.isfinite(m) and math.isfinite(f) and abs(m)<1 and 0<=f<.1 and m+f>-1,'Retorno diário inválido')
            g=groups.setdefault(p,[1.,1.,0,d,d]);g[0]*=1+m+f;g[1]*=1+f;g[2]+=1;g[4]=d
        need(count>0,'Série vazia');out=[]
        for p,(a,b,n,start,end) in groups.items():
            # Exclude boundary months unless coverage plausibly reaches both edges.
            # Not a full exchange-calendar audit; record this limitation.
            next_month=date(end.year+(end.month==12),end.month%12+1,1)
            if month(p)>=limit:continue
            if p==first.isoformat()[:7] and start.day>7:continue
            if p==prev.isoformat()[:7] and (next_month-end).days>7:continue
            need(10<=n<=31,'Mês interno com cobertura insuficiente')
            rounded=lambda x:math.floor(x*1e8+.5)/1e8
            out.append({'period':p,'market':rounded(a-1),'cash':rounded(b-1),'days':n})
        validate(out,cutoff)
        return out,{'raw_coverage':[first.isoformat(),prev.isoformat()],'raw_rows':count,'included_days':sum(r['days'] for r in out),'raw_sha256':hashlib.sha256(raw).hexdigest()}
    except (ValueError,TypeError,UnicodeError,csv.Error,OverflowError):raise MarketError('CSV diário inválido') from None

def fetch(url=URL):
    try:
        with OPENER.open(Request(url,headers={'Accept':'text/csv,text/plain,application/octet-stream','User-Agent':'DecisionSystemsLab/0.5 research'}),timeout=20) as r:raw=r.read(MAX+1)
        need(len(raw)<=MAX,'Resposta excede 5 MB');return raw
    except HTTPError as e:raise MarketError(f'Fonte retornou HTTP {e.code}') from None
    except (URLError,TimeoutError,OSError):raise MarketError('Sem conexão ou timeout') from None

def archive_raw(raw,folder,quota=ARCHIVE_QUOTA):
    """Deduplicate exact official CSV bytes by SHA-256; never silently delete vintages."""
    need(isinstance(raw,bytes) and 0<len(raw)<=MAX,'Invalid raw archival size');folder=Path(folder);folder.mkdir(parents=True,exist_ok=True);h=hashlib.sha256(raw).hexdigest();name=h+'.csv';target=folder/name
    if target.exists():
        need(target.is_file() and target.stat().st_size==len(raw) and hashlib.sha256(target.read_bytes()).hexdigest()==h,'Arquivo bruto arquivado corrompido; reparo manual necessário');return name
    used=sum(x.stat().st_size for x in folder.glob('*.csv') if x.is_file());need(used+len(raw)<=quota,'Limite do arquivo bruto atingido; preserve/exporte vintages antes de ampliar o espaço')
    fd,tmp=tempfile.mkstemp(prefix='.nefin-',suffix='.tmp',dir=folder)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    return name

def verify_raw(dataset,folder,*,require_live_cutoff=False):
    """Verify both bytes AND the exact derived dataset. Hash-only validation is
    insufficient: rows and their hash could be changed while retaining the raw hash.
    Retrieval date is local metadata, not an independent publication timestamp.
    Legacy archives without a cutoff use the retrieval month.
    """
    need(isinstance(dataset,dict) and dataset.get('kind')=='nefin_official_daily_aggregated' and dataset.get('source')==URL,'Origem inválida para auditoria do bruto')
    h=dataset.get('raw_sha256');name=dataset.get('raw_archive');need(isinstance(h,str) and re.fullmatch(r'[a-f0-9]{64}',h) is not None and name==h+'.csv','Metadados do arquivo bruto inválidos');p=Path(folder)/name
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=MAX,'Arquivo bruto ausente, inválido ou corrompido')
    raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==h,'Arquivo bruto ausente ou corrompido')
    try:
        collected=datetime.fromisoformat(dataset['retrieved_at']);need(collected.tzinfo is not None,'Timestamp de coleta sem fuso')
        local_day=collected.astimezone(BRT).date();retrieval_month=local_day.strftime('%Y-%m');cutoff=dataset.get('aggregation_cutoff',retrieval_month)
        need(month(cutoff)<=month(retrieval_month),'Corte de agregação posterior à coleta')
        if require_live_cutoff:need(cutoff==retrieval_month,'Corte não corresponde ao mês da coleta oficial')
    except (KeyError,TypeError,ValueError):raise MarketError('Timestamp/corte de agregação inválido') from None
    rows,meta=parse_daily(raw,cutoff)
    need(meta['raw_coverage'][-1]<=local_day.isoformat(),'Bruto contém observações posteriores à coleta declarada')
    need(dataset.get('rows')==rows and dataset.get('sha256')==digest(rows),'Agregação mensal não reproduz o arquivo bruto')
    for k in ('raw_coverage','raw_rows','included_days','raw_sha256'):
        if k in dataset:need(dataset[k]==meta[k],'Metadado do bruto não reproduzível: '+k)
    return p

def blank():return {'schema':1,'source':DOC,'dataset':None,'error':None,'attempt_at':None,'automatic':False}
def read(path):
    try:
        x=json.loads(Path(path).read_text());need(x.get('schema')==1 and x.get('source')==DOC,'Cache inválido');d=x.get('dataset')
        if d is not None:
            need(d.get('kind')=='nefin_official_daily_aggregated' and d.get('source')==URL,'Origem inválida');validate(d['rows']);need(d.get('sha256')==digest(d['rows']),'Hash inválido')
            if d.get('raw_archive'):verify_raw(d,Path(path).parent/'nefin-raw')
        return x
    except (OSError,ValueError,MarketError,TypeError,KeyError,AttributeError):return blank()

def refresh(previous,loader=fetch,cutoff=None,archive=None):
    x=json.loads(json.dumps(previous));x['attempt_at']=iso();x['error']=None
    try:
        raw=loader();collected_at=iso();actual_cutoff=cutoff or datetime.fromisoformat(collected_at).astimezone(BRT).strftime('%Y-%m');rows,meta=parse_daily(raw,actual_cutoff);old=x.get('dataset')
        # The live cache cannot replace the frozen snapshot with shorter coverage.
        minfirst,minlast='2001-01','2026-08'
        if old:minfirst,minlast=old['rows'][0]['period'],old['rows'][-1]['period']
        need(rows[0]['period']<=minfirst and rows[-1]['period']>=minlast,'Cobertura regrediu; base preservada')
        before={r['period']:r for r in old['rows']} if old else {}
        if archive is not None:meta['raw_archive']=archive_raw(raw,archive)
        x['dataset']={'kind':'nefin_official_daily_aggregated','source':URL,'documentation':DOC,'retrieved_at':collected_at,'aggregation_cutoff':actual_cutoff,'rows':rows,'sha256':digest(rows),'revised_overlap_months':sum(r['period'] in before and r!=before[r['period']] for r in rows),**meta}
    except Exception as e:x['error']=safe_error(e)
    return x

class NefinMarketStore:
    def __init__(self,path,hours=24):
        need(6<=hours<=168,'Horas inválidas');self.path=Path(path);self.hours=hours;self.lock=threading.Lock();self.cache=read(path);self.stop=threading.Event();self.running=False
    def view(self):
        with self.lock:return dict(self.cache,automatic=True,refresh_hours=self.hours,running=self.running)
    def collect(self):
        with self.lock:
            if self.running:return False
            self.running=True;previous=self.cache
        try:
            new=refresh(previous,archive=self.path.parent/"nefin-raw");atomic_json(self.path,new)
            with self.lock:self.cache=new
            return not bool(new['error'])
        finally:
            with self.lock:self.running=False
    def loop(self):
        while not self.stop.is_set():
            try:self.collect()
            except Exception as e:print('NEFIN market:',safe_error(e),flush=True)
            self.stop.wait(self.hours*3600)

def verify_frozen(raw):
    blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    need(blob==BLOB,'Blob Git mudou; não sobrescreva a pesquisa congelada')
    rows,meta=parse_daily(raw,'2026-09');f=json.loads(FROZEN.read_text());need(rows==f['rows'],'Série mensal não reproduzida');return {'blob_sha1':blob,'months':len(rows),**meta}

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument('--verify-file',type=Path);g.add_argument('--verify-download',action='store_true');p.add_argument('--cache',type=Path,default=ROOT/'data/nefin-market-cache.json');a=p.parse_args()
    if a.verify_file or a.verify_download:
        print(json.dumps(verify_frozen(a.verify_file.read_bytes() if a.verify_file else fetch(MIRROR)),indent=2));return 0
    new=refresh(read(a.cache),archive=a.cache.parent/"nefin-raw");atomic_json(a.cache,new);d=new['dataset'];print(json.dumps({'error':new['error'],'coverage':[d['rows'][0]['period'],d['rows'][-1]['period']] if d else None},ensure_ascii=False));return int(bool(new['error']))
if __name__=='__main__':raise SystemExit(main())
