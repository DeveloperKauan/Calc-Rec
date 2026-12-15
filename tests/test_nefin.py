"""Collector fixtures: no network calls, no synthetic data promoted in runtime."""
import sys,tempfile,json,math,unittest,csv,io,hashlib
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import nefin_market as N,factor_data as F,market_data as M,factor_study as S

def daily_fixture(end=date(2026,9,8),start=date(2001,1,1)):
    d=start;lines=['"",Date,Rm_minus_Rf,SMB,HML,WML,IML,Risk_Free'];i=0
    while d<=end:
        if d.weekday()<5:
            i+=1;lines.append(f'{i},{d.isoformat()},0.001,0.0002,0.0001,0.0003,0.0004,0.0005')
        d+=timedelta(days=1)
    return ('\n'.join(lines)+'\n').encode()

def monthly_fixture(n=48):
    return ('year,month,Rm_minus_Rf,SMB,HML,WML,IML,Risk_Free\n'+'\n'.join(f'{2018+i//12},{i%12+1},0.02,0.01,-0.01,0.03,-0.02,0.005' for i in range(n))+'\n').encode()

class NefinTests(unittest.TestCase):
    def test_daily_aggregation(self):
        raw=daily_fixture();rows,meta=N.parse_daily(raw,'2026-09');self.assertEqual(len(rows),308);self.assertEqual(rows[0]['period'],'2001-01');self.assertEqual(rows[-1]['period'],'2026-08');self.assertGreater(meta['raw_rows'],meta['included_days']);self.assertEqual(meta['raw_sha256'],hashlib.sha256(raw).hexdigest())
        for r in rows[:3]:self.assertAlmostEqual(r['market'],1.0015**r['days']-1,places=7);self.assertAlmostEqual(r['cash'],1.0005**r['days']-1,places=7)
    def test_truncated_boundary_months_excluded(self):
        rows,_=N.parse_daily(daily_fixture(end=date(2026,8,10),start=date(2001,1,15)),'2026-09');self.assertEqual(rows[0]['period'],'2001-02');self.assertEqual(rows[-1]['period'],'2026-07')
    def test_invalid_daily_file(self):
        raw=daily_fixture();ls=raw.splitlines();bad=[b'error',b'\n'.join(ls[:10]),b'\n'.join(ls[:10]+[ls[9]]+ls[10:]),b'\n'.join(ls[:10]+ls[25:]),raw.replace(b',0.001,',b',NaN,',1),raw.replace(b',0.0005',b',-0.005',1)]
        for a in bad:
            with self.subTest(a=a[:80]):
                with self.assertRaises(M.MarketError):N.parse_daily(a,'2026-09')
    def test_daily_refresh_keeps_last_valid(self):
        first=N.refresh(N.blank(),lambda:daily_fixture(),'2026-09');self.assertIsNone(first['error']);self.assertEqual(len(first['dataset']['rows']),308)
        for loader in (lambda:b'HTML error',lambda:daily_fixture(end=date(2026,7,31)),lambda:daily_fixture(start=date(2001,2,1))):
            x=N.refresh(first,loader,'2026-09');self.assertIsNotNone(x['error']);self.assertEqual(x['dataset'],first['dataset'])
        revised=N.refresh(first,lambda:daily_fixture().replace(b',0.001,',b',0.002,',1),'2026-09');self.assertIsNone(revised['error']);self.assertEqual(revised['dataset']['revised_overlap_months'],1)
    def test_cache_hash_integrity(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'x.json';x=N.refresh(N.blank(),lambda:daily_fixture(),'2026-09');M.atomic_json(path,x);self.assertEqual(N.read(path)['dataset'],x['dataset']);x['dataset']['rows'][2]['market']+=.01;M.atomic_json(path,x);self.assertIsNone(N.read(path)['dataset'])
    def test_raw_archive_deduplicates_and_verifies(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)/'nefin-raw';raw=daily_fixture();one=N.refresh(N.blank(),lambda:raw,'2026-09',folder);self.assertIsNone(one['error']);d=one['dataset'];p=N.verify_raw(d,folder);self.assertEqual(p.read_bytes(),raw);two=N.refresh(one,lambda:raw,'2026-09',folder);self.assertIsNone(two['error']);self.assertEqual(len(list(folder.glob('*.csv'))),1)
            cache=Path(t)/'cache.json';M.atomic_json(cache,two);self.assertEqual(N.read(cache)['dataset']['raw_archive'],d['raw_archive']);p.write_bytes(b'corrupt');self.assertIsNone(N.read(cache)['dataset']);three=N.refresh(two,lambda:raw,'2026-09',folder);self.assertIsNotNone(three['error']);self.assertEqual(three['dataset'],two['dataset'])
    def test_raw_archive_quota_and_invalid_data(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);raw=daily_fixture()
            with self.assertRaises(M.MarketError):N.archive_raw(raw,folder,quota=len(raw)-1)
            self.assertEqual(list(folder.glob('*.csv')),[]);d=N.refresh(N.blank(),lambda:b'invalid','2026-09',folder);self.assertIsNotNone(d['error']);self.assertEqual(list(folder.glob('*.csv')),[])
    def test_frozen_blob_rejects_changed_file(self):
        with self.assertRaises(M.MarketError):N.verify_frozen(daily_fixture())
    def test_store_failure_preserves_cache(self):
        with tempfile.TemporaryDirectory() as t:
            store=N.NefinMarketStore(Path(t)/'c.json',24);fixture=N.refresh(N.blank(),lambda:daily_fixture(),'2026-09');store.cache=fixture
            with patch('nefin_market.refresh',return_value=dict(fixture,error='offline')):self.assertFalse(store.collect());self.assertEqual(store.view()['dataset'],fixture['dataset']);self.assertFalse(store.view()['running'])
    def test_factor_inference_holm(self):
        D=json.loads((ROOT/'data/nefin-factor-daily-study.json').read_text());p=D['periods'][0];self.assertEqual(p['n'],6362);r=p['results'];self.assertEqual(len(r),6);out=S.holm([S.inference(x['factor'],x['mean'],x['vol'],x['se']) for x in r])
        # libm erfc can differ by a few ULPs between glibc builds.
        import math
        for got,want in zip(out,r,strict=True):
            self.assertEqual(got.keys(),want.keys())
            for key,value in want.items():
                if key in ('p','holm') and value is not None:
                    self.assertLessEqual(abs(got[key]-value),4*math.ulp(value))
                else:self.assertEqual(got[key],value)
        self.assertTrue(all(x['holm']>.05 for x in r[:5]));self.assertAlmostEqual(r[3]['holm'],.07989017,places=7)
    def test_hac_against_statsmodels(self):
        import numpy as np, statsmodels.api as sm
        rng=np.random.default_rng(911);e=rng.normal(0,.01,600);a=e[1:]+.5*e[:-1];m,v,se=S.hac(a,5);fit=sm.OLS(a,np.ones((len(a),1))).fit(cov_type='HAC',cov_kwds={'maxlags':5,'use_correction':False});self.assertAlmostEqual(m,252*fit.params[0],places=12);self.assertAlmostEqual(se,252*fit.bse[0],places=12)

class MonthlyFactorTests(unittest.TestCase):
    def test_parse_and_units(self):
        raw=monthly_fixture();r=F.parse(raw,'2022-01');self.assertEqual(len(r),48);self.assertEqual(r[0]['period'],'2018-01');self.assertEqual(r[0]['MKT'],.02)
    def test_fail_closed(self):
        for raw in (b'html',monthly_fixture(3),monthly_fixture().replace(b',0.02,',b',2,',1),monthly_fixture().replace(b'2018,2,',b'2018,1,',1)):
            with self.assertRaises(M.MarketError):F.parse(raw,'2022-01')
        with self.assertRaises(M.MarketError):F.parse(monthly_fixture(),'2021-12')
    def test_retain_previous_on_error_and_regression(self):
        x=F.refresh(F.blank(),lambda:monthly_fixture(),'2022-01');self.assertIsNone(x['error']);self.assertEqual(x['dataset']['rows'][-1]['period'],'2021-12')
        for raw in (b'bad',monthly_fixture(47)):
            y=F.refresh(x,lambda:raw,'2022-01');self.assertEqual(y['dataset'],x['dataset']);self.assertIsNotNone(y['error'])
        z=F.refresh(x,lambda:monthly_fixture().replace(b',0.02,',b',0.01,',1),'2022-01');self.assertEqual(z['dataset']['revised_overlap_months'],1)
    def test_cache(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.json';x=F.refresh(F.blank(),lambda:monthly_fixture(),'2022-01');M.atomic_json(p,x);self.assertEqual(F.read(p)['dataset'],x['dataset']);x['dataset']['rows'][2]['MKT']=0.4;M.atomic_json(p,x);self.assertIsNone(F.read(p)['dataset'])
