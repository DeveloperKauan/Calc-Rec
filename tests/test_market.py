"""Unit and integration checks. Provider responses below are synthetic fixtures."""
import json, sys, tempfile, unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import market_data as M

CUT=date(2026,12,2)

def dates(n,end=CUT-timedelta(days=1)):
    out=[]; d=end
    while len(out)<n:
        if d.weekday()<5: out.append(d.isoformat())
        d-=timedelta(days=1)
    return list(reversed(out))

def series(symbol='PETR4',n=550,end=CUT-timedelta(days=1),start=100):
    return {'symbol':symbol,'source':'TEST FIXTURE','url':M.BRAPI_DOC,'price_basis':'adjusted_close','values':{d:start*(1.001**i) for i,d in enumerate(dates(n,end))},'raw_sha256':'fixture'}

def cash_for(s):
    return {'source':'TEST FIXTURE / SGS','url':M.BCB_DOC,'raw_sha256':'fixture','values':{d:.0005 for d in s['values']}}

def quote(symbol='PETR4',price=42.,stamp='2026-12-01T21:50:00Z',changed=False,actual=None):
    return {'results':[{'requestedSymbol':symbol,'symbol':actual or symbol,'changed':changed,'data':{'shortName':'Fixture','currency':'BRL','regularMarketPrice':price,'regularMarketTime':stamp,'regularMarketChangePercent':1.2}}]}

def catalog_page(items,page=1,total=None,next=False):
    return {'stocks':[{'stock':s,'name':s,'close':15.2,'change':-1,'volume':100,'type':'stock','subType':'stock','sector':'Fixture'} for s in items], 'currentPage':page,'totalCount':total if total is not None else len(items),'hasNextPage':next,'requestedAt':'2026-12-01T21:00:00Z'}

class MarketTests(unittest.TestCase):
    def test_seed_actual_reference(self):
        x=M.seed_cache(); self.assertEqual(len(x['quotes']),9); self.assertEqual(x['quotes']['PETR4']['price'],41.79);self.assertEqual(x['quotes']['^BVSP']['price'],174631.18);self.assertEqual(x['quotes']['PETR4']['as_of'],'2026-12-01');self.assertIsNone(x['research']);self.assertEqual(x['catalog']['total'],45);self.assertFalse(x['catalog']['complete'])
    def test_config_rejects_invalid(self):
        for cfg in [dict(symbols=('https://evil',)),dict(symbols=('PETR4','PETR4')),dict(range='100y'),dict(quote_minutes=0),dict(history_provider='other')]:
            with self.subTest(cfg=cfg),self.assertRaises(M.MarketError): M.Config(**cfg)
    def test_result_exact_symbol(self):
        with self.assertRaises(M.MarketError): M.result_data(quote(changed=True,actual='PETR3'),'PETR4')
    def test_quote_valid_and_secret_not_exported(self):
        def fetch(base,params,token):
            self.assertEqual(base,M.BRAPI+'quote');self.assertEqual(token,'TOP_SECRET');self.assertEqual(params,{'symbols':'PETR4'});return quote(), 'hash'
        q=M.get_quote('PETR4',M.Config(token='TOP_SECRET'),fetch);self.assertEqual(q['as_of'],'2026-12-01');self.assertEqual(q['price'],42);self.assertNotIn('TOP_SECRET',json.dumps(q));self.assertEqual(q['snapshot_type'],'provider_quote_not_certified_close')
    def test_bad_quote_price(self):
        with self.assertRaises(M.MarketError): M.get_quote('PETR4',M.Config(),lambda *a:(quote(price=-1),'h'))
    def test_bad_quote_future(self):
        with self.assertRaises(M.MarketError): M.get_quote('PETR4',M.Config(),lambda *a:(quote(stamp='2099-01-01T15:00:00Z'),'h'))
    def test_quote_timestamp_required(self):
        with self.assertRaises(M.MarketError): M.get_quote('PETR4',M.Config(),lambda *a:(quote(stamp='2026-12-01T15:00:00'),'h'))
    def test_catalog_no_timestamp_invented(self):
        c=M.get_catalog(lambda base,p,t:(catalog_page(['PETR4','VALE3']),'hash'));self.assertEqual(c['total'],2);self.assertIsNone(c['market_as_of']);self.assertNotIn('as_of',c['rows'][0]);self.assertEqual(c['rows'][0]['price'],15.2)
    def test_catalog_multiple_pages(self):
        def fetch(base,p,t):
            self.assertIsNone(t);self.assertEqual(base,M.CATALOG_URL)
            return (catalog_page(['PETR4'],1,2,True) if p['page']==1 else catalog_page(['VALE3'],2,2,False),'hash')
        c=M.get_catalog(fetch);self.assertEqual(c['total'],2);self.assertEqual(len(c['raw_sha256']),2)
    def test_catalog_partial_rejected(self):
        with self.assertRaisesRegex(M.MarketError,'parcial'): M.get_catalog(lambda *a:(catalog_page(['PETR4'],1,2,False),'h'))
    def test_catalog_duplicate_rejected(self):
        with self.assertRaises(M.MarketError): M.get_catalog(lambda *a:(catalog_page(['PETR4','PETR4']),'h'))
    def test_catalog_null_not_zero(self):
        p=catalog_page(['PETR4']);p['stocks'][0].update(close=None,volume=-1,change=None)
        c=M.get_catalog(lambda *a:(p,'h'));self.assertIsNone(c['rows'][0]['price']);self.assertIsNone(c['rows'][0]['volume']);self.assertIsNone(c['rows'][0]['change_pct'])
    def bars(self):
        return [{'date':int(datetime.fromisoformat(d+'T03:00:00+00:00').timestamp()),'adjustedClose':100+i,'close':1000+i} for i,d in enumerate(['2026-11-27','2026-11-30','2026-12-01','2026-12-02'])]
    def test_adjusted_not_raw_and_exclude_partial(self):
        x=M.normalize_history(list(reversed(self.bars())),'PETR4',CUT);self.assertEqual(list(x),['2026-11-27','2026-11-30','2026-12-01']);self.assertEqual(x['2026-12-01'],102)
    def test_adjusted_missing_refused(self):
        rows=self.bars();rows[0]['adjustedClose']=None
        with self.assertRaisesRegex(M.MarketError,'ajustado'): M.normalize_history(rows,'PETR4',CUT)
    def test_duplicate_date_refused(self):
        rows=self.bars();rows.append(rows[0]);
        with self.assertRaisesRegex(M.MarketError,'duplicado'): M.normalize_history(rows,'PETR4',CUT)
    def test_history_interval_and_identity(self):
        def fetch(base,p,t):
            self.assertEqual(p['interval'],'1d');self.assertEqual(p['endDate'],'2026-12-01');return {'results':[{'requestedSymbol':'PETR4','symbol':'PETR4','changed':False,'data':{'usedInterval':'1d','historicalDataPrice':self.bars()}}]},'h'
        h=M.get_history('PETR4',M.Config(),CUT,fetch);self.assertEqual(h['price_basis'],'adjusted_close');self.assertEqual(len(h['values']),3)
    def test_bcb_cash_conversion(self):
        def fetch(base,p,t):
            self.assertEqual(base,M.BCB);self.assertIsNone(t);self.assertEqual(p['dataInicial'],'01/12/2026');return [{'data':'01/12/2026','valor':'0.050788'}],'h'
        c=M.get_cash(date(2026,12,1),date(2026,12,1),fetch);self.assertAlmostEqual(c['values']['2026-12-01'],.00050788,places=12)
    def test_alignment_no_imputation(self):
        a,b=series(),series('VALE3',530);assets,r,c=M.align_prices([a,b]);self.assertEqual(assets,['PETR4','VALE3']);self.assertEqual(len(r),529);self.assertEqual(c['first_price_date'],min(b['values']));self.assertAlmostEqual(r[0]['r'][0],.001)
    def test_internal_missing_refused(self):
        a,b=series(),series('VALE3');b['values'].pop(list(b['values'])[20]);
        with self.assertRaisesRegex(M.MarketError,'Lacunas'): M.align_prices([a,b])
    def test_extreme_returns_refused(self):
        a=series();k=list(a['values'])[20];a['values'][k]*=100
        with self.assertRaisesRegex(M.MarketError,'extremo'): M.align_prices([a])
    def test_dataset_strict_cash_and_provenance(self):
        a,b=series(),series('VALE3');c=cash_for(a);ds=M.research_dataset([a,b],c,CUT);self.assertEqual(len(ds['rows']),549);self.assertEqual(ds['kind'],'market_adjusted');self.assertAlmostEqual(ds['rows'][0]['cash'],.0005);self.assertFalse(ds['source_provenance']['point_in_time']);self.assertEqual(len(ds['sha256']),64)
    def test_cash_extra_day_compounded(self):
        a=series();c=cash_for(a);d=list(a['values']);fri=next(x for x in d[2:-2] if date.fromisoformat(x).weekday()==4);mon=(date.fromisoformat(fri)+timedelta(days=3)).isoformat();sat=(date.fromisoformat(fri)+timedelta(days=1)).isoformat();c['values'][sat]=.0005
        ds=M.research_dataset([a],c,CUT);r=next(x for x in ds['rows'] if x['date']==mon);self.assertAlmostEqual(r['cash'],1.0005**2-1)
    def test_cash_missing_refused(self):
        a=series();c=cash_for(a);c['values'].pop(list(c['values'])[10]);
        with self.assertRaisesRegex(M.MarketError,'SGS'): M.research_dataset([a],c,CUT)
    def test_cash_trailing_lag_explicit(self):
        a=series();c=cash_for(a);c['values'].pop(max(c['values']));ds=M.research_dataset([a],c,CUT);self.assertEqual(ds['source_provenance']['cash_trailing_rows_excluded'],1);self.assertEqual(len(ds['rows']),548)
    def test_short_series_refused(self):
        a=series(n=70)
        with self.assertRaisesRegex(M.MarketError,'500'): M.research_dataset([a],cash_for(a),CUT)
    def test_stale_history_refused(self):
        a=series(end=CUT-timedelta(days=20))
        with self.assertRaisesRegex(M.MarketError,'desatualizado'): M.research_dataset([a],cash_for(a),CUT)
    def test_cache_failure_never_synthetic(self):
        def fail(*a):raise M.MarketError('Fixture offline')
        old=M.seed_cache();cfg=M.Config(symbols=('PETR4',),research=('PETR4',));r=M.refresh(old,cfg,fetch=fail,cutoff=CUT);self.assertEqual(r['quotes'],old['quotes']);self.assertIsNone(r['research']);self.assertIn('PETR4',r['status']['quote_errors']);self.assertIn('PETR4',r['status']['history_errors']);self.assertIn('Fixture offline',r['status']['catalog_error']);self.assertIsNone(old['status']['quote_attempt_at'])
    def test_cache_not_regressed_by_old_quote(self):
        def fetch(base,p,t):return (catalog_page(['PETR4']),'h') if base==M.CATALOG_URL else (quote(stamp='2026-11-30T21:00:00Z'),'h')
        old=M.seed_cache();r=M.refresh(old,M.Config(symbols=('PETR4',)),history=False,fetch=fetch);self.assertEqual(r['quotes']['PETR4'],old['quotes']['PETR4']);self.assertEqual(r['catalog']['total'],1)
    def test_prior_complete_dataset_survives_failed_refresh(self):
        a=series();old=M.seed_cache();old['research']=M.research_dataset([a],cash_for(a),CUT);old['histories']['PETR4']=a
        def fail(*a):raise M.MarketError('Fixture failure')
        r=M.refresh(old,M.Config(symbols=('PETR4',),research=('PETR4',)),quotes=False,fetch=fail,history_get=fail,cutoff=CUT);self.assertEqual(r['research'],old['research']);self.assertEqual(r['histories']['PETR4'],a);self.assertIn('preservado',r['status']['research_status'])
    def test_refresh_full_flow_mock(self):
        cfg=M.Config(token='DO_NOT_EXPORT',symbols=('PETR4',),research=('PETR4','VALE3'),range='5y');a,b=series(),series('VALE3');ss={a['symbol']:a,b['symbol']:b}
        def fetch(base,p,t):
            if base==M.CATALOG_URL:return catalog_page(['PETR4','VALE3']),'catalog'
            if base==M.BRAPI+'quote':return quote(),'quote'
            if base==M.BCB:return [{'data':datetime.fromisoformat(d).strftime('%d/%m/%Y'),'valor':'0.05'} for d in list(a['values'])[1:]],'cash'
            raise AssertionError(base)
        r=M.refresh(M.seed_cache(),cfg,fetch=fetch,history_get=lambda symbol,*a:ss[symbol],cutoff=CUT);self.assertEqual(len(r['research']['rows']),549);self.assertEqual(r['quotes']['PETR4']['price'],42);self.assertIsNone(r['status']['research_error']);self.assertNotIn('DO_NOT_EXPORT',json.dumps(r));self.assertEqual(r['catalog']['total'],2)
    def test_atomic_cache_and_corrupt_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'sub'/'cache.json';x=M.seed_cache();M.atomic_json(p,x);self.assertEqual(M.read_cache(p),x);p.write_text('{corrupt');self.assertEqual(M.read_cache(p),x)
    def test_redact_unexpected_exception(self):
        self.assertNotIn('supersecret',M.safe_error(RuntimeError('supersecret')))

if __name__=='__main__':unittest.main()
