"""Fetch the public NEFIN monthly value-weighted factor CSV, validate, cache.
Runs independently of brapi. Never substitute generated data on failure.
This is an adapter to documented fields, not a verified live-provider integration.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,math,os,re,threading,time
from pathlib import Path
from urllib.request import Request
from urllib.error import HTTPError,URLError
from market_data import OPENER,ROOT,MarketError,need,today,iso,atomic_json,digest,safe_error,numeric
URL='https://nefin.com.br/nefindata/risk-factors/nefin_factors_monthly.csv'
DOC='https://nefin.com.br/data/risk-factors/'
COLS=('MKT','SMB','HML','WML','IML','RF')
ALIASES={'MKT':('mkt','rmrf','rmminusrf','marketpremium','market'),'SMB':('smb',),'HML':('hml',),'WML':('wml','mom'),'IML':('iml',),'RF':('rf','riskfree','riskfreerate')}
MAX=2_000_000

def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
def month(s):
    need(isinstance(s,str) and re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])',s) is not None,'Período inválido: YYYY-MM')
    y,m=map(int,s.split('-'));need(1900<=y<=2200,'Ano inválido');return y*12+m-1

def validate(rows,cutoff=None):
    cutoff=cutoff or today().strftime('%Y-%m');limit=month(cutoff)
    need(isinstance(rows,list) and 36<=len(rows)<=2400,'Exige 36–2.400 meses completos')
    last=None
    for r in rows:
        need(isinstance(r,dict) and set(r)=={'period',*COLS},'Colunas normalizadas inválidas')
        i=month(r['period']);need(i<limit,'Mês atual ou futuro não permitido');need(last is None or i==last+1,'Datas duplicadas, fora de ordem ou lacuna mensal');last=i
        need(all(numeric(r[k]) and abs(r[k])<1 for k in COLS) and r['RF']>=0,'Retorno inválido; fatores devem estar em frações')
    return rows

def parse(raw,cutoff=None):
    need(isinstance(raw,bytes) and 0<len(raw)<=MAX,'Resposta vazia ou excede 2 MB')
    try:
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')));h=reader.fieldnames or []
        need(len(h)>0 and len(set(map(norm,h)))==len(h),'Cabeçalhos vazios ou duplicados')
        def col(a):
            m=[x for x in h if norm(x) in a];need(len(m)==1,'Coluna ausente ou ambígua: '+a[0]);return m[0]
        mapping={k:col(ALIASES[k]) for k in COLS};dates=[x for x in h if norm(x) in ('period','date','monthdate')];need(len(dates)<=1,'Coluna de período ambígua')
        if not dates:y,m=col(('year','ano')),col(('month','mes'))
        out=[]
        for r in reader:
            need(None not in r and all(v is not None for v in r.values()),'Linha CSV irregular')
            if dates:p=r[dates[0]].strip()
            else:
                yy,mm=r[y].strip(),r[m].strip();need(re.fullmatch(r'\d{4}',yy) and re.fullmatch(r'\d{1,2}',mm),'Ano ou mês inválido');p=yy+'-'+mm.zfill(2)
            out.append(dict(period=p,**{k:float(r[c].strip()) for k,c in mapping.items()}))
            need(len(out)<=2400,'Limite de observações excedido')
        return validate(out,cutoff)
    except (UnicodeError,ValueError,TypeError,csv.Error):raise MarketError('CSV inválido ou conteúdo numérico não reconhecido') from None

def download():
    try:
        with OPENER.open(Request(URL,headers={'Accept':'text/csv,application/octet-stream,text/plain','User-Agent':'DecisionSystemsLab/0.5 (personal research)'}),timeout=15) as r:
            raw=r.read(MAX+1)
        need(len(raw)<=MAX,'Resposta excede 2 MB');return raw
    except HTTPError as e:raise MarketError(f'Fonte NEFIN retornou HTTP {e.code}') from None
    except (URLError,TimeoutError,OSError):raise MarketError('Sem conexão com NEFIN ou timeout') from None

def blank():return {'schema':1,'dataset':None,'attempt_at':None,'error':None,'source':DOC,'automatic':False}
def read(path):
    try:
        x=json.loads(Path(path).read_text());need(x.get('schema')==1 and x.get('source')==DOC,'Cache inválido');d=x.get('dataset')
        if d is not None:
            need(d.get('kind')=='nefin_monthly_value_weighted' and d.get('source')==URL,'Origem do cache inválida');validate(d['rows']);need(d.get('sha256')==digest(d['rows']),'Hash do cache inválido')
        return x
    except (OSError,ValueError,MarketError,TypeError,KeyError,AttributeError):return blank()

def refresh(previous,fetch=download,cutoff=None):
    x=json.loads(json.dumps(previous));x['attempt_at']=iso();x['error']=None
    try:
        raw=fetch();rows=parse(raw,cutoff);old=x.get('dataset')
        if old:
            need(rows[-1]['period']>=old['rows'][-1]['period'] and rows[0]['period']<=old['rows'][0]['period'],'Cobertura regrediu; última base preservada')
        revised=0
        if old:
            before={r['period']:r for r in old['rows']};revised=sum(r['period'] in before and r!=before[r['period']] for r in rows)
        x['dataset']={'kind':'nefin_monthly_value_weighted','source':URL,'documentation':DOC,'rows':rows,'raw_sha256':hashlib.sha256(raw).hexdigest(),'sha256':digest(rows),'retrieved_at':iso(),'revised_overlap_months':revised,'unit':'fraction','frequency':'monthly'}
    except Exception as e:x['error']=safe_error(e)
    return x

class FactorStore:
    def __init__(self,path,hours=24):
        need(6<=hours<=168,'B3_FACTOR_HOURS deve estar entre 6 e 168');self.path=Path(path);self.hours=hours;self.lock=threading.Lock();self.cache=read(path);self.stop=threading.Event();self.running=False
    def view(self):
        with self.lock:return dict(self.cache,automatic=True,refresh_hours=self.hours,running=self.running)
    def collect(self):
        with self.lock:
            if self.running:return False
            self.running=True;previous=self.cache
        try:
            next_=refresh(previous);atomic_json(self.path,next_)
            with self.lock:self.cache=next_
            return not bool(next_['error'])
        finally:
            with self.lock:self.running=False
    def loop(self):
        while not self.stop.is_set():
            try:self.collect()
            except Exception as e:print('NEFIN: cache não gravado:',safe_error(e),flush=True)
            self.stop.wait(self.hours*3600)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',type=Path,default=ROOT/'data/factor-cache.json');p.add_argument('--csv',type=Path,help='Validate a local CSV without claiming download provenance');a=p.parse_args()
    if a.csv:
        rows=parse(a.csv.read_bytes());print(json.dumps({'kind':'local_file_unverified','rows':len(rows),'first':rows[0]['period'],'last':rows[-1]['period'],'sha256':digest(rows)},indent=2));return 0
    x=refresh(read(a.cache));atomic_json(a.cache,x);d=x['dataset'];print(json.dumps({'error':x['error'],'attempt_at':x['attempt_at'],'coverage':[d['rows'][0]['period'],d['rows'][-1]['period']] if d else None},ensure_ascii=False,indent=2));return int(bool(x['error']))
if __name__=='__main__':raise SystemExit(main())
