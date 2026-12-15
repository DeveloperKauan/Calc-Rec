import copy, json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import nefin_market as N, market_data as M, prospective as P, protocol_replay as Q
from audit_prospective import audit
from test_nefin import daily_fixture
from test_prospective import time
from serve_market import Collector

class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=Path(self.t.name);self.folder=self.root/'nefin-raw';self.clock=time('2026-12-02')
        self.raw=daily_fixture(end=date(2026,11,30))
        with patch('nefin_market.iso',return_value=self.clock.isoformat()):
            self.d=N.refresh(N.blank(),lambda:self.raw,None,self.folder)['dataset']
        self.r=P.Registry(self.root/'test.db');self.r.init(self.clock)
    def test_exact_reaggregation(self):
        self.assertEqual(N.verify_raw(self.d,self.folder,require_live_cutoff=True).read_bytes(),self.raw)
        self.assertEqual(self.d['aggregation_cutoff'],'2026-12')
    def test_rehashed_rows_rejected(self):
        d=copy.deepcopy(self.d);d['rows'][-1]['market']+=.01;d['sha256']=M.digest(d['rows'])
        with self.assertRaises(M.MarketError):N.verify_raw(d,self.folder)
    def test_truncated_rehashed_rows_rejected(self):
        d=copy.deepcopy(self.d);d['rows']=d['rows'][:-1];d['sha256']=M.digest(d['rows'])
        with self.assertRaises(M.MarketError):N.verify_raw(d,self.folder)
    def test_fake_meta_and_date_rejected(self):
        for key,value in [('raw_rows',1),('included_days',1),('raw_coverage',['2001-01-01','2026-11-29']),('retrieved_at','2026-11-01T00:00:00+00:00'),('aggregation_cutoff','2027-01')]:
            with self.subTest(key=key):
                d=dict(self.d,**{key:value})
                with self.assertRaises(M.MarketError):N.verify_raw(d,self.folder)
    def test_current_cutoff_gate(self):
        d=copy.deepcopy(self.d);d['aggregation_cutoff']='2026-11';d['rows']=d['rows'][:-1];d['sha256']=M.digest(d['rows']);d['included_days']=sum(x['days'] for x in d['rows'])
        N.verify_raw(d,self.folder)
        with self.assertRaises(M.MarketError):N.verify_raw(d,self.folder,require_live_cutoff=True)
    def test_legacy_reproduce(self):
        d=dict(self.d);d.pop('aggregation_cutoff');N.verify_raw(d,self.folder,require_live_cutoff=True)
    def test_registration_only_and_anchor(self):
        e=self.r.events();q=audit(e,self.folder,[(1,e[0]['hash'])],registration=e[0]);self.assertEqual(q['status'],'REGISTRATION_ONLY');self.assertFalse(q['independent_timestamp_verified']);self.assertTrue(q['checkpoints'][0]['match'])
        self.assertEqual(audit(e,self.folder,[(1,'0'*64)])['status'],'BLOCKED')
        self.assertEqual(audit(e,self.folder,[(2,e[0]['hash'])])['status'],'BLOCKED')
    def test_different_genesis_rejected(self):
        e=self.r.events();other=P.Registry(self.root/'other.db');other.init(time('2026-12-01'))
        with self.assertRaises(ValueError):audit(e,self.folder,registration=other.events()[0])
    def test_archived_events_reproduced_and_missing_blocks(self):
        self.r.tick(self.d,self.clock);e=self.r.events();q=audit(e,self.folder,[(1,e[0]['hash']),(2,e[1]['hash'])]);self.assertEqual(q['status'],'ARCHIVES_REPRODUCED');self.assertEqual(q['source_events_reproduced'],1)
        (self.folder/self.d['raw_archive']).unlink();q=audit(e,self.folder);self.assertEqual(q['status'],'BLOCKED');self.assertEqual(q['source_events_failed'],1)
    def test_semantically_rehashed_event_fails_raw_verification(self):
        d=copy.deepcopy(self.d);d['rows'][-1]['market']+=.01;d['sha256']=M.digest(d['rows']);self.r.tick(d,self.clock)
        self.assertEqual(audit(self.r.events(),self.folder)['status'],'BLOCKED')
    def test_collector_blocks_modified_rows(self):
        c=Collector(M.Config(),self.root/'cache.json');c.nefin_market.cache={'dataset':self.d};self.assertIsNotNone(c.prospective_data());d=copy.deepcopy(self.d);d['rows'][-1]['market']+=.02;d['sha256']=M.digest(d['rows']);c.nefin_market.cache={'dataset':d};self.assertIsNone(c.prospective_data())
    def test_service_reports_missing_historical_archive(self):
        c=Collector(M.Config(),self.root/'cache.json');c.nefin_market.cache={'dataset':self.d};c.prospective.tick(self.d,self.clock.replace(hour=23));q=c.prospective_audit();self.assertEqual(q['status'],'ARCHIVES_REPRODUCED');(self.folder/self.d['raw_archive']).unlink();s=c.prospective_view();self.assertEqual(s['status'],'BLOCKED');self.assertIsNone(s['summary'])

class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.d,cls.rows,cls.h=Q.load_frozen();cls.report=Q.report();cls.recs=cls.report['records']
    def test_full_coverage_and_method(self):
        self.assertEqual(len(self.rows),308);self.assertEqual(len(self.recs),283);self.assertEqual(self.recs[0]['period'],'2003-02');self.assertEqual(self.recs[0]['history_last'],'2002-12');self.assertEqual(self.recs[-1]['period'],'2026-08');self.assertEqual(self.report['kind'],'RETROSPECTIVE_METHOD_MATCHED_NOT_PROSPECTIVE');self.assertEqual(self.report['protocol'],P.PROTOCOL)
    def test_signal_and_returns_match_frozen_engine(self):
        for t,r in enumerate(self.recs,25):
            self.assertEqual(r['weight'],P.forecast(self.rows[t-25:t-1])['weight']);self.assertEqual(r['returns'],P.outcomes(r['weight'],self.rows[t]))
    def test_future_changes_do_not_change_past_or_current_weight(self):
        t=100;rows=copy.deepcopy(self.rows);rows[t]['market']+=.1;rows[t-1]['market']-=.1
        other=Q.replay(rows);self.assertEqual(other[:t-26],self.recs[:t-26]);self.assertEqual(other[t-25]['weight'],self.recs[t-25]['weight']);self.assertNotEqual(other[t-25]['returns'],self.recs[t-25]['returns'])
    def test_cohorts_and_rolling_account_for_all_months(self):
        self.assertEqual(len(self.report['calendar_years']),22);self.assertEqual(len(self.report['partial_years']),2);self.assertEqual(12*22+sum(x['n'] for x in self.report['partial_years']),283);self.assertEqual(self.report['rolling_12m']['n'],272)
        for k in ('risk_minus_cash','risk_minus_market'):
            x=self.report['rolling_12m'][k];self.assertEqual(x['positive']+x['negative']+x['zero'],272)
    def test_report_byte_reproduction(self):
        self.assertEqual(self.report,json.loads((R/'data/protocol-replay.json').read_text()))
    def test_original_registration_is_unchanged(self):
        self.assertEqual(P.engine_sha(),'5553bb12dd61f9c104cae0a3cbf95d5ac3d3c746fc899bb640147180f195c1e4');self.assertEqual(self.report['receipt_head_sha256'],'ccadb89c7693070145bc2a32e5ab72831a7af68f3809570072903c9a59f3c4de')

if __name__=='__main__':unittest.main()
