"""B3 market-data adapters. No credentials in output, no simulated fallback.
Only documented APIs; Yahoo adapter is opt-in for authorized personal research.
All providers are injectable to exercise failure paths offline.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, tempfile, time
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
BRT = ZoneInfo('America/Sao_Paulo')
DEMO = ('PETR4','VALE3','ITUB4','MGLU3')
DEFAULT = ('PETR4','VALE3','ITUB4','BBDC4','ABEV3','ITSA4','B3SA3','^BVSP')
BRAPI = 'https://brapi.dev/api/v2/stocks/'
BCB = 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados'
BRAPI_DOC = 'https://brapi.dev/docs/acoes/historico'
BCB_DOC = 'https://dadosabertos.bcb.gov.br/dataset/11-taxa-de-juros---selic'
YAHOO_DOC = 'https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html'
TICKER = re.compile(r'(?:[A-Z0-9]{4}\d{1,2}|\^BVSP|IFIX|IDIV|SMLL|IBXX)\Z')

class MarketError(Exception): pass

def now(): return datetime.now(timezone.utc)
def iso(t=None): return (t or now()).isoformat()
def today(): return now().astimezone(BRT).date()
def need(ok, msg):
    if not ok: raise MarketError(msg)
def canonical(x): return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def numeric(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def optional_num(x): return x if numeric(x) else None
def day(x):
    try: return date.fromisoformat(x)
    except (TypeError,ValueError): raise MarketError('Data ISO inválida') from None

def safe_error(exc):
    # Never include HTTP body, URL, exception repr or secret-bearing headers.
    return str(exc) if isinstance(exc,MarketError) else f'Falha inesperada ({type(exc).__name__})'

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        a,b=urlsplit(req.full_url),urlsplit(newurl)
        if b.scheme!='https' or a.netloc!=b.netloc:
            raise MarketError('Redirecionamento para origem diferente recusado')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

OPENER=build_opener(SafeRedirect())

def open_retry(request, timeout=12):
    for attempt in range(3):
        delay=2**attempt
        try:
            return OPENER.open(request,timeout=timeout)
        except HTTPError as exc:
            if attempt==2 or exc.code not in (429,502,503,504): raise
            retry=(exc.headers or {}).get('Retry-After')
            if retry:
                if not retry.isdigit() or int(retry)>8: raise
                delay=max(delay,int(retry))
        except (URLError,TimeoutError):
            if attempt==2: raise
        time.sleep(delay)

def http_json(base, params, token=None):
    url = base+'?'+urlencode(params)
    headers={'Accept':'application/json','User-Agent':'DecisionSystemsLab/0.4 (personal research)'}
    if token: headers['Authorization']='Bearer '+token
    try:
        with open_retry(Request(url,headers=headers),timeout=12) as r:
            raw=r.read(15_000_001)
            need(len(raw)<=15_000_000,'Resposta excede limite de 15 MB')
        obj=json.loads(raw)
        return obj,hashlib.sha256(raw).hexdigest()
    except HTTPError as e:
        msg={401:'Autenticação necessária ou inválida',403:'Acesso não permitido pelo plano',404:'Ativo ou recurso indisponível',429:'Limite da API atingido; aguarde a próxima janela',400:'Consulta recusada; confira ticker, janela e plano'}.get(e.code,'Erro HTTP do provedor')
        raise MarketError(f'{msg} (HTTP {e.code})') from None
    except (URLError,TimeoutError,OSError): raise MarketError('Sem conexão com a fonte ou timeout') from None
    except (ValueError,UnicodeError): raise MarketError('Resposta JSON inválida') from None

@dataclass(frozen=True)
class Config:
    token: str = ''
    symbols: tuple = DEMO
    research: tuple = DEMO
    history_provider: str = 'brapi'
    range: str = '3mo'
    quote_minutes: int = 60
    history_hours: int = 24
    accumulate: bool = True
    def __post_init__(self):
        for group in (self.symbols,self.research):
            need(1<=len(group)<=20 and len(set(group))==len(group) and all(isinstance(s,str) and TICKER.fullmatch(s) for s in group),'Universo exige 1–20 tickers válidos e únicos')
        need(self.history_provider in ('brapi','yahoo','none'),'Provedor histórico inválido')
        need(self.range in ('3mo','6mo','1y','2y','5y','10y'),'Janela inválida')
        need(isinstance(self.accumulate,bool),'Configuração de arquivo inválida')
        need(15<=self.quote_minutes<=1440 and 6<=self.history_hours<=168,'Intervalos fora do limite')
    @classmethod
    def from_env(cls):
        t=os.environ.get('BRAPI_TOKEN','').strip()
        def symbols(name,default): return tuple(x.strip().upper() for x in os.environ.get(name,','.join(default)).split(',') if x.strip())
        sy=symbols('B3_SYMBOLS',DEFAULT if t else DEMO)
        rs=symbols('B3_RESEARCH_SYMBOLS',tuple(s for s in sy if not s.startswith('^') and s not in ('IFIX','IDIV','SMLL','IBXX')) or DEMO)
        return cls(t,sy,rs,os.environ.get('B3_HISTORY_PROVIDER','brapi'),os.environ.get('B3_HISTORY_RANGE','5y'),int(os.environ.get('B3_QUOTE_MINUTES','60')),int(os.environ.get('B3_HISTORY_HOURS','24')),os.environ.get('B3_ACCUMULATE_HISTORY','1')=='1')

def result_data(payload,symbol):
    need(isinstance(payload,dict) and isinstance(payload.get('results'),list),'Envelope inesperado do provedor')
    matches=[x for x in payload['results'] if isinstance(x,dict) and x.get('requestedSymbol')==symbol]
    need(len(matches)==1,f'{symbol}: resposta ausente ou duplicada')
    x=matches[0]
    need(x.get('symbol')==symbol and x.get('changed') is False,f'{symbol}: identidade alterada; mapeamento exige revisão')
    need(isinstance(x.get('data'),dict),'Objeto de dados ausente')
    return x['data']

def quote_time(x):
    try:
        t=datetime.fromisoformat(x.replace('Z','+00:00'))
        need(t.tzinfo is not None,'Horário sem fuso')
        need(t<=now()+timedelta(minutes=5),'Cotação datada no futuro')
        return t
    except (AttributeError,TypeError,ValueError): raise MarketError('Horário da cotação inválido') from None

def get_quote(symbol,cfg,fetch=http_json):
    p,h=fetch(BRAPI+'quote',{'symbols':symbol},cfg.token or None)
    d=result_data(p,symbol)
    px=d.get('regularMarketPrice'); t=quote_time(d.get('regularMarketTime'))
    need(numeric(px) and px>0 and d.get('currency')=='BRL',f'{symbol}: preço/moeda inválidos')
    return {'symbol':symbol,'name':str(d.get('shortName') or symbol)[:120],'price':px,'unit':'points' if symbol=='^BVSP' else 'BRL','change_pct':optional_num(d.get('regularMarketChangePercent')),'volume':optional_num(d.get('regularMarketVolume')),'as_of':t.astimezone(BRT).date().isoformat(),'market_time':iso(t),'retrieved_at':iso(),'source':'brapi v2','url':'https://brapi.dev/docs/acoes/cotacao','raw_sha256':h,'snapshot_type':'provider_quote_not_certified_close'}

def require_nonregressing_quote(q,old):
    if not old: return
    symbol=q['symbol']
    need(q['as_of']>=old['as_of'],f'{symbol}: provedor retornou pregão anterior ao cache')
    if old.get('market_time'):
        need(quote_time(q['market_time'])>=quote_time(old['market_time']),f'{symbol}: timestamp regrediu')
    if old.get('snapshot_type')=='published_close' and q['as_of']==old['as_of']:
        need(quote_time(q['market_time'])>=quote_time(old['published_at']),f'{symbol}: dado anterior à publicação de fechamento preservada')

CATALOG_URL='https://brapi.dev/api/quote/list'
CATALOG_DOC='https://brapi.dev/docs/acoes/list'

def get_catalog(fetch=http_json):
    # Separate bulk discovery from timestamped quotes: this endpoint supplies a
    # response timestamp, not a market timestamp per asset.
    rows={}; hashes=[]; page=1; total=None; requested=[]
    while True:
        p,h=fetch(CATALOG_URL,{'limit':2000,'page':page,'sortBy':'volume','sortOrder':'desc'},None)
        need(isinstance(p,dict) and isinstance(p.get('stocks'),list) and len(p['stocks'])<=2000,'Catálogo inválido')
        need(p.get('currentPage')==page and isinstance(p.get('hasNextPage'),bool),'Paginação do catálogo inválida')
        n=p.get('totalCount'); need(isinstance(n,int) and not isinstance(n,bool) and 0<n<=10000,'Cobertura do catálogo inválida')
        if total is None: total=n
        need(total==n,'Catálogo mudou durante a paginação; tente novamente')
        hashes.append(h)
        if p.get('requestedAt'): requested.append(iso(quote_time(p['requestedAt'])))
        for r in p['stocks']:
            need(isinstance(r,dict),'Linha de catálogo inválida')
            t=r.get('stock'); need(isinstance(t,str) and re.fullmatch(r'[A-Z0-9.^]{1,20}',t) and t not in rows,'Ticker de catálogo inválido ou duplicado')
            px=optional_num(r.get('close')); vol=optional_num(r.get('volume')); cap=optional_num(r.get('market_cap'))
            rows[t]={'symbol':t,'name':str(r.get('name') or t)[:120],'price':px if px is not None and px>0 else None,'change_pct':optional_num(r.get('change')),'volume':vol if vol is not None and vol>=0 else None,'market_cap':cap if cap is not None and cap>=0 else None,'type':str(r.get('type') or '')[:24],'subtype':str(r.get('subType') or '')[:24],'sector':str(r.get('sector') or '')[:100]}
        if not p['hasNextPage']: break
        page+=1; need(page<=5,'Paginação excede limite de segurança')
    need(len(rows)==total,'Catálogo parcial; última versão íntegra preservada')
    return {'source':'brapi / listagem de ativos','url':CATALOG_DOC,'retrieved_at':iso(),'provider_requested_at':requested,'market_as_of':None,'complete':True,'coverage':'Todos os registros retornados por esta listagem do provedor; não certifica cobertura total da B3','total':total,'raw_sha256':hashes,'rows':list(rows.values())}

def normalize_history(rows,symbol,cutoff):
    need(isinstance(rows,list) and len(rows)<=15001,f'{symbol}: tamanho histórico inválido')
    out={}
    for r in rows:
        need(isinstance(r,dict),f'{symbol}: observação inválida')
        try: dt=datetime.fromtimestamp(r['date'],timezone.utc).astimezone(BRT).date()
        except (KeyError,TypeError,ValueError,OverflowError,OSError): raise MarketError(f'{symbol}: timestamp histórico inválido') from None
        # Date timestamps should represent a trading date in BRT; reject weekend
        # dates rather than silently shift them. No use of current-day partial bar.
        if dt>=cutoff: continue
        need(dt.weekday()<5,f'{symbol}: pregão em fim de semana; verificar fuso do provedor')
        key=dt.isoformat(); v=r.get('adjustedClose')
        need(numeric(v) and v>0,f'{symbol}: fechamento ajustado ausente/inválido em {key}')
        need(key not in out,f'{symbol}: pregão duplicado {key}')
        out[key]=v
    need(len(out)>=2,f'{symbol}: menos de 2 pregões completos')
    return dict(sorted(out.items()))

def get_history(symbol,cfg,cutoff,fetch=http_json):
    if cfg.history_provider=='brapi':
        p,h=fetch(BRAPI+'historical',{'symbols':symbol,'range':cfg.range,'interval':'1d','sortOrder':'asc','endDate':(cutoff-timedelta(days=1)).isoformat()},cfg.token or None)
        d=result_data(p,symbol)
        need(d.get('usedInterval')=='1d',f'{symbol}: intervalo diferente de 1d')
        bars=d.get('historicalDataPrice')
        need(isinstance(bars,list) and 2<=len(bars)<=15001,'Histórico incompleto')
        # Pending adjustment on the most recent completed bar only.
        dates=[datetime.fromtimestamp(b['date'],BRT).date() for b in bars]
        latest=max((dt for dt in dates if dt<cutoff),default=None)
        pending=None
        if latest and dates.count(latest)==1 and bars[dates.index(latest)].get('adjustedClose') is None and (cutoff-latest).days<=4:
            pending=latest.isoformat()
            bars=[bar for dt,bar in zip(dates,bars) if dt!=latest]
        values=normalize_history(bars,symbol,cutoff)
        return {'symbol':symbol,'pending_adjustment':pending,'source':'brapi v2 / adjustedClose','url':BRAPI_DOC,'price_basis':'adjusted_close','raw_sha256':h,'values':values}
    need(cfg.history_provider=='yahoo','Histórico desativado')
    try:
        import yfinance as yf
    except ImportError: raise MarketError('Instale requirements-market-yahoo.txt para uso pessoal autorizado') from None
    ys=symbol if symbol.startswith('^') else symbol+'.SA'
    try:
        months={'3mo':3,'6mo':6,'1y':12,'2y':24,'5y':60,'10y':120}[cfg.range]
        # Explicit end prevents use of the unfinished trading session.
        start=cutoff-timedelta(days=math.ceil(months*365.25/12))
        f=yf.download(ys,start=start.isoformat(),end=cutoff.isoformat(),interval='1d',auto_adjust=False,actions=False,threads=False,progress=False,multi_level_index=False,timeout=12)
        need(f is not None and 'Adj Close' in f.columns and len(f)>=2,f'{symbol}: série ajustada indisponível')
        s=f['Adj Close']; out={}
        for dt,x in s.items():
            k=dt.date().isoformat(); v=float(x)
            need(day(k)<cutoff and day(k).weekday()<5 and k not in out and numeric(v) and v>0,f'{symbol}: observação Yahoo inválida')
            out[k]=v
        out=dict(sorted(out.items()))
        return {'symbol':symbol,'source':'Yahoo Finance via yfinance / Adj Close (unofficial)','url':YAHOO_DOC,'price_basis':'adjusted_close','normalized_sha256':digest(out),'values':out}
    except MarketError: raise
    except Exception: raise MarketError(f'{symbol}: falha do adaptador Yahoo') from None

def extend_history(old,fresh,*,min_overlap=20,tolerance=1e-6):
    """Retain older adjusted prices only when overlap has the same return path.

    Old observations are rescaled to the fresh series at its first date. A
    constant multiplicative rescaling preserves historical returns, but is not
    independent corporate-action verification. Never bridge a missing calendar,
    mix providers or infer missing bars. A revision resets the rolling archive.
    """
    z=dict(fresh); b=fresh['values']; z['archive']={'status':'provider_window','fresh_observations':len(b),'observations':len(b),'normalized_sha256':digest(b),'overlap':0,'method':'fresh adjusted provider window'}
    if not old: return z
    a=old['values']; need(max(b)>=max(a),'Histórico regrediu em relação ao arquivo')
    if min(b)<=min(a): return z
    def reset(reason):
        z['archive'].update(status='reset',reason=reason,prior_normalized_sha256=digest(a)); return z
    if any(old.get(k)!=fresh.get(k) for k in ('symbol','source','price_basis','url')): return reset('Identidade, fonte ou ajuste mudou; séries não mescladas')
    common_start,common_end=min(b),min(max(a),max(b))
    ka=sorted(k for k in a if common_start<=k<=common_end);kb=sorted(k for k in b if common_start<=k<=common_end)
    if len(ka)<min_overlap or ka!=kb:return reset('Sobreposição insuficiente ou calendário divergente')
    if any(not numeric(a[k]) or not numeric(b[k]) or a[k]<=0 or b[k]<=0 for k in ka):return reset('Preço inválido na sobreposição')
    factor=b[ka[0]]/a[ka[0]]
    if not numeric(factor) or factor<=0 or max(abs(b[k]/a[k]/factor-1) for k in ka)>tolerance:return reset('Revisão não proporcional de preços ajustados; arquivo reiniciado')
    start=(day(max(b))-timedelta(days=3655)).isoformat()
    values={k:v*factor for k,v in a.items() if start<=k<min(b)};values.update(b);values=dict(sorted(values.items()))
    need(all(numeric(x) and x>0 for x in values.values()),'Arquivo ajustado inválido')
    z['values']=values;z['archive']={'status':'extended','method':'exact common calendar; proportional overlap within relative tolerance; older levels rescaled to fresh anchor','fresh_observations':len(b),'observations':len(values),'overlap':len(ka),'scale_factor':factor,'relative_tolerance':tolerance,'prior_normalized_sha256':digest(a),'normalized_sha256':digest(values),'anchor':ka[0]}
    return z

def get_cash(start,end,fetch=http_json):
    need(start<=end and (end-start).days<=3660,'Janela SGS fora do contrato')
    p,h=fetch(BCB,{'formato':'json','dataInicial':start.strftime('%d/%m/%Y'),'dataFinal':end.strftime('%d/%m/%Y')},None)
    need(isinstance(p,list),'Envelope SGS inválido'); out={}
    for r in p:
        try: k=datetime.strptime(r['data'],'%d/%m/%Y').date().isoformat(); v=float(r['valor'])/100
        except (KeyError,TypeError,ValueError): raise MarketError('Observação SGS inválida') from None
        need(start<=day(k)<=end and numeric(v) and -.01<v<.02 and k not in out,'SGS duplicado ou unidade/dado suspeito')
        out[k]=v
    need(bool(out),'SGS vazio')
    return {'source':'Banco Central do Brasil / SGS 11 / % ao dia ÷ 100','url':BCB_DOC,'raw_sha256':h,'values':dict(sorted(out.items()))}

def align_prices(series):
    need(bool(series) and all(x.get('price_basis')=='adjusted_close' for x in series),'Retornos exigem preços ajustados')
    assets=[s['symbol'] for s in series]; need(len(set(assets))==len(assets),'Ativos duplicados')
    maps=[s['values'] for s in series]
    need(all(len(x)>=2 for x in maps),'Histórico insuficiente')
    start=max(min(x) for x in maps); end=min(max(x) for x in maps)
    need(start<end,'Sem intervalo comum')
    dates=sorted({d for m in maps for d in m if start<=d<=end})
    missing={s:[d for d in dates if d not in m] for s,m in zip(assets,maps)}
    missing={s:len(d) for s,d in missing.items() if d}
    need(not missing,'Lacunas internas de pregão: '+', '.join(f'{s} ({n})' for s,n in missing.items()))
    # Check extreme jumps as possible bad splits; do not clip or impute.
    rows=[]
    for prev,d in zip(dates,dates[1:]):
        ret=[m[d]/m[prev]-1 for m in maps]
        need(all(numeric(v) and -0.65<=v<=0.65 for v in ret),f'Retorno extremo em {d}; revisar evento corporativo')
        rows.append({'date':d,'previous_date':prev,'r':ret})
    return assets,rows,{'first_price_date':start,'last_common_date':end,'per_asset':{s:{'start':min(m),'end':max(m),'observations':len(m)} for s,m in zip(assets,maps)},'method':'Common overlap; strict union calendar inside overlap; no fill or ticker substitution'}

def research_dataset(series,cash,cutoff):
    assets,rows,coverage=align_prices(series)
    c=cash['values']; need(bool(c),'Caixa indisponível')
    last=min(rows[-1]['date'],max(c))
    need((cutoff-day(last)).days<=7,'Histórico/SGS desatualizado (>7 dias corridos)')
    excluded=sum(x['date']>last for x in rows)
    eligible=[x for x in rows if x['date']<=last]
    need(all(x['date'] in c for x in eligible),'Lacuna interna SGS; não preenche caixa artificialmente')
    # Compound any extra SGS days between consecutive stock-market observations,
    # rather than silently discard interest on non-overlapping calendars.
    from bisect import bisect_right
    cdates=sorted(c)
    rows=[]
    for x in eligible:
        i,j=bisect_right(cdates,x['previous_date']),bisect_right(cdates,x['date'])
        accrued=math.prod(1+c[d] for d in cdates[i:j])-1
        need(numeric(accrued) and -.01<accrued<.1,'Caixa acumulado fora dos limites')
        rows.append({'date':x['date'],'r':x['r'],'cash':accrued})
    need(500<=len(rows)<=15000,f'{len(rows)} retornos comuns; Atlas exige pelo menos 500')
    # Avoid comparing assets with much older trailing series to recent quotes.
    need(all((cutoff-day(x['end'])).days<=7 for x in coverage['per_asset'].values()),'Ativo com histórico desatualizado')
    prov={'coverage':coverage,'cash_trailing_rows_excluded':excluded,'price_sources':[{k:v for k,v in x.items() if k!='values'} for x in series],'cash_source':{k:v for k,v in cash.items() if k!='values'},'cash_alignment':'Compound SGS rates in (previous price date, current price date]; require a cash observation on each market return date','point_in_time':False,'universe_selection':'Configurable present-day selection; survivorship bias possible','adjustment':'Provider adjusted closes, not independently reconciled','cutoff_exclusive':cutoff.isoformat(),'generated_at':iso()}
    data={'kind':'market_adjusted','label':'B3 · '+series[0]['source']+' · Selic SGS 11 · '+rows[-1]['date'],'assets':assets,'rows':rows,'source_provenance':prov}
    data['sha256']=digest({'assets':assets,'rows':rows}); data['manifest_sha256']=digest(prov)
    return data

def validate_research_integrity(r):
    """Validate normalized payload and manifest independently of freshness.

    Hashes detect inconsistent data, not provider authenticity or a malicious
    rewrite of all hashes. This gate never certifies point-in-time coverage.
    """
    need(isinstance(r,dict) and r.get('kind')=='market_adjusted','Tipo de dataset inválido')
    assets=r.get('assets'); rows=r.get('rows'); prov=r.get('source_provenance')
    need(isinstance(assets,list) and 1<=len(assets)<=20 and all(isinstance(x,str) and TICKER.fullmatch(x) for x in assets) and len(set(assets))==len(assets),'Universo de pesquisa inválido')
    need(isinstance(rows,list) and 500<=len(rows)<=15000 and isinstance(prov,dict),'Dimensão/proveniência inválida')
    last=None
    for x in rows:
        need(isinstance(x,dict) and set(x)=={'date','r','cash'},'Linha de retorno inválida')
        dt=day(x['date']);need(dt.isoformat()==x['date'] and dt.weekday()<5 and (last is None or dt>last and (dt-last).days<=14),'Calendário de retorno inválido')
        need(isinstance(x['r'],list) and len(x['r'])==len(assets) and all(numeric(v) and -.65<=v<=.65 for v in x['r']) and numeric(x['cash']) and -.01<x['cash']<.1,'Retorno inválido')
        last=dt
    need(prov.get('point_in_time') is False,'Não há certificação point-in-time neste adaptador')
    cutoff=day(prov.get('cutoff_exclusive'));need(0<(cutoff-last).days<=7,'Corte do histórico incompatível')
    sources=prov.get('price_sources');need(isinstance(sources,list) and all(isinstance(x,dict) and x.get('price_basis')=='adjusted_close' for x in sources) and [x.get('symbol') for x in sources]==assets,'Manifesto de preços não corresponde ao universo')
    coverage=prov.get('coverage');need(isinstance(coverage,dict) and isinstance(coverage.get('per_asset'),dict) and set(coverage['per_asset'])==set(assets) and day(coverage.get('first_price_date'))<day(rows[0]['date']) and day(coverage.get('last_common_date'))>=last,'Cobertura incompatível')
    need(isinstance(prov.get('cash_source'),dict),'Proveniência do caixa ausente')
    need(r.get('sha256')==digest({'assets':assets,'rows':rows}),'Hash de retornos divergente')
    need(r.get('manifest_sha256')==digest(prov),'Hash do manifesto divergente')
    return r

def cache_readiness(cache,cfg,*,as_of=None):
    """Data readiness, not a B3 exchange calendar or intraday SLA."""
    ref=as_of or today();quotes=cache.get('quotes') or {};status=cache.get('status') or {};coverage=[]
    for symbol in cfg.symbols:
        q=quotes.get(symbol);age=None;state='MISSING'
        if isinstance(q,dict):
            try:
                need(q.get('symbol')==symbol and numeric(q.get('price')) and q['price']>0 and q.get('unit') in ('BRL','points'),'Cotação inválida')
                d=day(q.get('as_of'));need(d.isoformat()==q.get('as_of'),'Data inválida');age=(ref-d).days
                state='FUTURE' if age<0 else 'SAME_LOCAL_DATE' if age==0 else 'PRIOR_DATE'
            except (MarketError,TypeError,ValueError,KeyError):state='INVALID';age=None
        coverage.append({'symbol':symbol,'state':state,'as_of':q.get('as_of') if isinstance(q,dict) and isinstance(q.get('as_of'),str) else None,'age_calendar_days':age,'last_attempt_failed':symbol in (status.get('quote_errors') or {})})
    r=cache.get('research');research={'state':'MISSING','as_of':None,'age_calendar_days':None,'integrity_verified':False,'configured_universe_match':False,'point_in_time_verified':False,'ready':False}
    if r is not None:
        try:
            validate_research_integrity(r);research['integrity_verified']=True;research['as_of']=r['rows'][-1]['date'];research['age_calendar_days']=(ref-day(research['as_of'])).days;research['configured_universe_match']=r['assets']==list(cfg.research)
            age=research['age_calendar_days'];research['state']='FUTURE' if age<=0 or day(r['source_provenance']['cutoff_exclusive'])>ref else 'STALE' if age>7 else 'UNIVERSE_MISMATCH' if not research['configured_universe_match'] else 'HISTORY_DISABLED' if cfg.history_provider=='none' else 'RECENT_EXPLORATORY';research['ready']=research['state']=='RECENT_EXPLORATORY'
        except (MarketError,TypeError,ValueError,KeyError,AttributeError):research['state']='INVALID'
    catalog=cache.get('catalog') or {}
    return {'as_of_local_date':ref.isoformat(),'quotes':coverage,'quote_count_configured':len(cfg.symbols),'same_date_count':sum(x['state']=='SAME_LOCAL_DATE' for x in coverage),'prior_date_count':sum(x['state']=='PRIOR_DATE' for x in coverage),'quote_failures':sum(x['last_attempt_failed'] for x in coverage),'research':research,'catalog':{'complete_provider_listing':catalog.get('complete') is True,'total':catalog.get('total'),'market_as_of_certified':False},'note':'Datas corridas em America/Sao_Paulo, não calendário oficial de pregões. Mesma data não certifica cotação em tempo real ou fechamento. Histórico recente permite apenas pesquisa exploratória.'}

def seed_cache():
    seed=json.loads((ROOT/'data/b3-seed.json').read_text())
    q={x['symbol']:dict(x,as_of=seed['as_of'],market_time=None,retrieved_at=None,published_at=seed['publication'],source=seed['source'],url=seed['url'],snapshot_type='published_close') for x in seed['quotes']}
    return {'schema':1,'quotes':q,'catalog':seed.get('catalog'),'histories':{},'research':None,'samples':seed['samples'],'status':{'quote_attempt_at':None,'history_attempt_at':None,'quote_errors':{},'history_errors':{},'research_status':'Não conectado. Amostra publicada não é série ajustada.'},'updated_at':None}

def read_cache(path):
    try:
        p=json.loads(Path(path).read_text())
        need(p.get('schema')==1 and isinstance(p.get('quotes'),dict) and isinstance(p.get('histories'),dict) and isinstance(p.get('status'),dict),'Cache incompatível')
        if p.get('research') is not None:
            try: validate_research_integrity(p['research'])
            except (MarketError,ValueError,TypeError,KeyError,AttributeError):
                p['research']=None;p['status']['research_error']='Cache de pesquisa inconsistente; dataset colocado em quarentena';p['status']['research_status']='Histórico não liberado; cotações preservadas'
        return p
    except (OSError,ValueError,MarketError,AttributeError): return seed_cache()

def atomic_json(path,value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); temp=None
    try:
        with tempfile.NamedTemporaryFile('wb',dir=path.parent,delete=False) as f:
            temp=Path(f.name); f.write(canonical(value)); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists(): temp.unlink()

def refresh(cache,cfg,*,quotes=True,history=True,fetch=http_json,history_get=get_history,cutoff=None):
    # All research components must be from the same successful refresh. Preserve
    # the prior complete artifact if any symbol/cash fails. Never blend versions.
    out=json.loads(json.dumps(cache)); s=out['status']; cutoff=cutoff or today()
    out['configuration']={'quote_symbols':list(cfg.symbols),'research_symbols':list(cfg.research),'history_provider':cfg.history_provider,'range':cfg.range,'quote_minutes':cfg.quote_minutes,'history_hours':cfg.history_hours,'authenticated':bool(cfg.token),'accumulate_history':cfg.accumulate}
    if quotes:
        s['quote_attempt_at']=iso(); s['quote_errors']={}
        try:
            out['catalog']=get_catalog(fetch); s['catalog_error']=None
        except Exception as e: s['catalog_error']=safe_error(e)
        for symbol in cfg.symbols:
            try:
                q=get_quote(symbol,cfg,fetch); old=out['quotes'].get(symbol)
                require_nonregressing_quote(q,old)
                out['quotes'][symbol]=q
            except Exception as e: s['quote_errors'][symbol]=safe_error(e)
    if history and cfg.history_provider!='none':
        s['history_attempt_at']=iso(); s['history_errors']={}; series=[]
        for symbol in cfg.research:
            try:
                z=history_get(symbol,cfg,cutoff,fetch)
                old=out['histories'].get(symbol)
                need(not old or max(z['values'])>=max(old['values']),f'{symbol}: histórico regrediu')
                if cfg.accumulate: z=extend_history(old,z)
                series.append(z); out['histories'][symbol]=z
            except Exception as e: s['history_errors'][symbol]=safe_error(e)
        try:
            need(len(series)==len(cfg.research),'Falha de coleta em pelo menos um ativo')
            assets,rows,coverage=align_prices(series)
            need(len(rows)>=500,f'{len(rows)} retornos comuns; janela insuficiente para Atlas (mínimo 500). Configure uma fonte/janela maior.')
            cash=get_cash(day(coverage['first_price_date'])+timedelta(days=1),day(rows[-1]['date']),fetch)
            ds=research_dataset(series,cash,cutoff); validate_research_integrity(ds)
            old=out.get('research')
            need(not old or old['assets']!=ds['assets'] or ds['rows'][-1]['date']>=old['rows'][-1]['date'],'Dataset novo regrediu em relação ao cache')
            out['research']=ds; s['research_status']='Dataset ajustado e alinhado; pronto para pesquisa exploratória'; s['research_success_at']=iso(); s['research_error']=None
        except Exception as e:
            s['research_error']=safe_error(e); s['research_status']='Último dataset preservado; nova coleta não validada' if out.get('research') else 'Backtest real indisponível; nenhum dado sintético usado como substituto'
    elif history: s['history_attempt_at']=iso(); s['research_status']='Histórico desativado pela configuração'
    out['updated_at']=iso()
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--cache',type=Path,default=ROOT/'data/market-cache.json'); p.add_argument('--quotes-only',action='store_true'); p.add_argument('--history-only',action='store_true'); a=p.parse_args()
    if a.quotes_only and a.history_only: p.error('Escolha somente uma modalidade')
    cfg=Config.from_env(); result=refresh(read_cache(a.cache),cfg,quotes=not a.history_only,history=not a.quotes_only); atomic_json(a.cache,result)
    print(json.dumps(result['status'],indent=2,ensure_ascii=False)); print('Cache:',a.cache)
    status=result['status']; raise SystemExit(int(bool((not a.history_only and (status['quote_errors'] or status.get('catalog_error'))) or (not a.quotes_only and cfg.history_provider!='none' and (status['history_errors'] or status.get('research_error'))))))
