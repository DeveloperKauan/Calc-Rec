"""Cache integrity and readiness regressions; no live market access."""
import sys,json,unittest,tempfile,copy
from pathlib import Path
from datetime import timedelta
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import market_data as M
from market_journal import Journal
from serve_market import Collector,make_handler
from test_market import CUT,series,cash_for

class Readiness(unittest.TestCase):
    def setUp(self):
        self.cfg=M.Config(symbols=('PETR4','VALE3'),research=('PETR4',));self.x=M.seed_cache();a=series();self.x['research']=M.research_dataset([a],cash_for(a),CUT)
    def ready(self,cache=None,cfg=None,day=None):return M.cache_readiness(cache or self.x,cfg or self.cfg,as_of=day or CUT)
    def test_valid_recent_exploratory(self):
        x=self.ready();self.assertEqual(x['research']['state'],'RECENT_EXPLORATORY');self.assertTrue(x['research']['ready']);self.assertFalse(x['research']['point_in_time_verified'])
    def test_prior_day_not_live(self):
        x=self.ready();self.assertEqual(x['same_date_count'],0);self.assertEqual(x['prior_date_count'],2)
    def test_same_day_not_realtime_certification(self):
        x=copy.deepcopy(self.x);x['quotes']['PETR4']['as_of']=CUT.isoformat();r=self.ready(x);self.assertEqual(r['same_date_count'],1);self.assertIn('não certifica',r['note'])
    def test_stale_not_ready(self):
        r=self.ready(day=CUT+timedelta(days=20))['research'];self.assertEqual(r['state'],'STALE');self.assertFalse(r['ready']);self.assertTrue(r['integrity_verified'])
    def test_future_not_ready(self):self.assertEqual(self.ready(day=CUT-timedelta(days=20))['research']['state'],'FUTURE')
    def test_universe_changed_not_ready(self):
        r=self.ready(cfg=M.Config(research=('VALE3',)))['research'];self.assertEqual(r['state'],'UNIVERSE_MISMATCH');self.assertFalse(r['ready'])
    def test_disabled_provider(self):self.assertEqual(self.ready(cfg=M.Config(research=('PETR4',),history_provider='none'))['research']['state'],'HISTORY_DISABLED')
    def test_modified_return_hash(self):
        self.x['research']['rows'][0]['cash']+=.001;self.assertEqual(self.ready()['research']['state'],'INVALID')
    def test_modified_manifest_hash(self):
        self.x['research']['source_provenance']['universe_selection']='changed';self.assertEqual(self.ready()['research']['state'],'INVALID')
    def test_invalid_calendar_even_with_recomputed_hash(self):
        d=self.x['research'];d['rows'][1]['date']=d['rows'][0]['date'];d['sha256']=M.digest({'assets':d['assets'],'rows':d['rows']});self.assertEqual(self.ready()['research']['state'],'INVALID')
    def test_manifest_universe_even_with_recomputed_hash(self):
        d=self.x['research'];d['source_provenance']['price_sources'][0]['symbol']='VALE3';d['manifest_sha256']=M.digest(d['source_provenance']);self.assertEqual(self.ready()['research']['state'],'INVALID')
    def test_quote_failure_retained_and_missing_distinct(self):
        self.x['status']['quote_errors']={'PETR4':'offline'};self.x['quotes'].pop('VALE3');r=self.ready();self.assertEqual(r['quotes'][0]['state'],'PRIOR_DATE');self.assertTrue(r['quotes'][0]['last_attempt_failed']);self.assertEqual(r['quotes'][1]['state'],'MISSING')
    def test_read_cache_quarantine_preserves_quotes(self):
        with tempfile.TemporaryDirectory() as t:
            self.x['research']['manifest_sha256']='bad';p=Path(t)/'cache.json';M.atomic_json(p,self.x);r=M.read_cache(p);self.assertIsNone(r['research']);self.assertEqual(r['quotes'],self.x['quotes']);self.assertIn('quarentena',r['status']['research_error'])
    def test_journal_invalid_manifest_recovers_prior(self):
        with tempfile.TemporaryDirectory() as t:
            j=Journal(Path(t)/'cache.sqlite3');j.record(self.x);b=copy.deepcopy(self.x);b['research']['manifest_sha256']='bad';j.record(b);self.assertEqual(j.recover(),self.x)
    def test_health_endpoint_distinct_from_readiness(self):
        with tempfile.TemporaryDirectory() as t:
            c=Collector(self.cfg,Path(t)/'cache.json');H=make_handler(c,8000);r=object.__new__(H);r.headers={'Host':'127.0.0.1:8000'};out=[];r.send_bytes=lambda b,mime,status=200:out.append(json.loads(b));r.path='/api/health';r.do_GET();self.assertEqual(out[0]['status'],'ok');self.assertFalse(out[0]['research_ready']);r.path='/api/data-readiness';r.do_GET();self.assertEqual(out[1],out[0]['data_readiness'])
if __name__=='__main__':unittest.main()
