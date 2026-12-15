"""Market archive and journal regression tests. All generated series are fixtures."""
import json,sys,tempfile,sqlite3,unittest
from datetime import timedelta
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import market_data as M
from market_journal import Journal
from serve_market import Collector
from test_market import CUT,series,dates,cash_for

class ArchiveTests(unittest.TestCase):
    def pair(self):
        a=series(n=540,end=CUT-timedelta(days=15)); all_dates=dates(550); vals={d:100*1.001**i for i,d in enumerate(all_dates)}
        a['values']={d:vals[d] for d in list(vals)[:-10]}; b=dict(a,values={d:vals[d]*.5 for d in list(vals)[-65:]});return a,b
    def test_proportional_overlap_extension(self):
        a,b=self.pair();x=M.extend_history(a,b);self.assertEqual(x['archive']['status'],'extended');self.assertEqual(len(x['values']),550);self.assertAlmostEqual(x['archive']['scale_factor'],.5);self.assertEqual(x['archive']['normalized_sha256'],M.digest(x['values']));self.assertEqual(a['values'][min(a['values'])],100)
        self.assertTrue(all(abs(v-0.001)<1e-10 for v in [y['r'][0] for y in M.align_prices([x])[1]]))
    def test_revision_resets_not_bridged(self):
        a,b=self.pair();b['values'][list(b['values'])[10]]*=1.01;x=M.extend_history(a,b);self.assertEqual(x['archive']['status'],'reset');self.assertEqual(x['values'],b['values']);self.assertIn('Revisão',x['archive']['reason'])
    def test_missing_overlap_resets(self):
        a,b=self.pair();b['values'].pop(list(b['values'])[5]);x=M.extend_history(a,b);self.assertEqual(x['archive']['status'],'reset');self.assertIn('calendário',x['archive']['reason'])
    def test_provider_change_resets(self):
        a,b=self.pair();b['source']='NEW PROVIDER';self.assertEqual(M.extend_history(a,b)['archive']['status'],'reset')
    def test_new_full_window_supersedes_old(self):
        a,b=self.pair();b['values']={d:100+i for i,d in enumerate(dates(600))};x=M.extend_history(a,b);self.assertEqual(x['archive']['status'],'provider_window');self.assertEqual(len(x['values']),600)
    def test_nonoverlapping_window_resets(self):
        a,b=self.pair();b['values']={d:10+i for i,d in enumerate(dates(5))};self.assertEqual(M.extend_history(a,b)['archive']['status'],'reset')
    def test_archive_can_pass_existing_gate_with_cash(self):
        a,b=self.pair();x=M.extend_history(a,b);d=M.research_dataset([x],cash_for(x),CUT);self.assertEqual(len(d['rows']),549);self.assertEqual(d['source_provenance']['price_sources'][0]['archive']['status'],'extended')
    def test_disabled_archive_config(self):
        self.assertFalse(M.Config(accumulate=False).accumulate)

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'cache.sqlite3';self.j=Journal(self.path,retain=3)
    def test_roundtrip_hash_and_summary(self):
        x=M.seed_cache();h=self.j.record(x);self.assertEqual(h,M.digest(x));self.assertEqual(self.j.recover(),x);q=self.j.recent();self.assertEqual(q['retained'],1);self.assertEqual(q['attempts'][0]['quote_count'],9)
    def test_corrupt_latest_falls_back(self):
        x=M.seed_cache();self.j.record(x);y=json.loads(json.dumps(x));y['updated_at']='new';self.j.record(y)
        with closing(sqlite3.connect(self.path)) as c, c:c.execute('UPDATE snapshots SET payload=? WHERE id=(SELECT MAX(id) FROM snapshots)',(b'corrupt',))
        self.assertEqual(self.j.recover(),x)
    def test_retention_bounded(self):
        for i in range(5):x=M.seed_cache();x['updated_at']=str(i);self.j.record(x)
        self.assertEqual(self.j.recent()['retained'],3);self.assertEqual(self.j.recover()['updated_at'],'4')
    def test_reject_dataset_hash_mismatch(self):
        x=M.seed_cache();self.j.record(x);a=series();r=M.research_dataset([a],cash_for(a),CUT);r['rows'][0]['cash']=.009;x['research']=r;self.j.record(x);self.assertIsNone(self.j.recover()['research'])
    def test_collector_recover_without_json_cache(self):
        x=M.seed_cache();x['updated_at']='journal-fixture';self.j.record(x);c=Collector(M.Config(),Path(self.tmp.name)/'cache.json');self.assertEqual(c.view()['updated_at'],'journal-fixture');self.assertEqual(c.view()['audit']['retained'],1)
if __name__=='__main__':unittest.main()
