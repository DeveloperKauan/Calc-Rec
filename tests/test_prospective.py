import sys,tempfile,unittest,json,sqlite3,copy,concurrent.futures,math
from datetime import datetime, timezone
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import prospective as P
from market_data import digest

def time(s):return datetime.fromisoformat(s+'T12:00:00+00:00')
def dataset(end,at,patch=None):
    rows=[{'period':P.label(i),'market':.015+((i%7)-3)*.008,'cash':.008,'days':20} for i in range(P.index('2001-01'),P.index(end)+1)]
    if patch:
        for r in rows:
            if r['period'] in patch:r['market']=patch[r['period']]
    return {'kind':'nefin_official_daily_aggregated','source':P.URL,'retrieved_at':at.isoformat(),'rows':rows,'sha256':digest(rows),'raw_sha256':'a'*64}
class ProspectiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'journal.db';self.r=P.Registry(self.path);self.start=time('2026-12-02');self.r.init(self.start)
    def test_initial_protocol(self):
        q=self.r.status(clock=self.start);self.assertEqual(q['months'][0]['state'],'WAITING_FOR_HISTORY');self.assertEqual(q['event_count'],1);self.assertIsNone(q['summary']);self.assertEqual(q['months'][0]['required_through'],'2026-11')
    def test_not_early_or_backfilled(self):
        q=self.r.tick(dataset('2026-11',self.start),self.start);self.assertEqual(q['months'][0]['state'],'LOCKED');self.assertEqual(q['months'][1]['state'],'SCHEDULED')
        t=time('2027-02-02');q=self.r.tick(dataset('2027-01',t),t);self.assertEqual([r['state'] for r in q['months'][:3]],['OBSERVED','MISSED','LOCKED']);self.assertIsNone(q['summary'])
    def test_stale_and_bad_source_blocks(self):
        d=dataset('2026-08',self.start);self.assertEqual(self.r.tick(d,self.start)['months'][0]['state'],'WAITING_FOR_HISTORY');d=dataset('2026-11',self.start);d['kind']='nefin_mirror_frozen';self.assertEqual(self.r.tick(d,self.start)['event_count'],1)
    def test_hash_mismatch_and_future(self):
        d=dataset('2026-11',self.start);d['rows'][-1]['market']+=.01;self.assertEqual(self.r.tick(d,self.start)['event_count'],1);d=dataset('2026-11',time('2026-12-03'));self.assertEqual(self.r.tick(d,self.start)['event_count'],1)
    def test_only_lagged_data(self):
        d=dataset('2026-11',self.start);self.r.tick(d,self.start);e=self.r.events()[1];self.assertEqual(len(e['payload']['history']),24);self.assertEqual(e['payload']['history'][-1]['period'],'2026-11');self.assertEqual(e['payload']['history'][0]['period'],'2024-12');self.assertEqual(e['payload']['forecast'],P.forecast(e['payload']['history']))
    def test_missing_forecast_never_backfilled(self):
        self.r.tick(None,time('2027-01-01'));t=time('2027-02-02');q=self.r.tick(dataset('2027-01',t),t);self.assertEqual(q['months'][0]['state'],'MISSED');self.assertNotIn('returns',q['months'][0]);self.assertNotIn('weight',q['months'][0])
    def test_idempotent_and_no_rewrite(self):
        d=dataset('2026-11',self.start);self.r.tick(d,self.start);e=self.r.events();self.r.tick(dataset('2026-11',time('2026-12-03'),{'2026-11':.5}),time('2026-12-03'));self.assertEqual(self.r.events(),e)
    def test_revision_retains_first_outcome(self):
        self.r.tick(dataset('2026-11',self.start),self.start);t=time('2027-02-02');q=self.r.tick(dataset('2027-01',t),t);first=q['months'][0]['returns'];t2=time('2027-02-03');q=self.r.tick(dataset('2027-01',t2,{'2027-01':.13}),t2);self.assertEqual(q['months'][0]['returns'],first);self.assertEqual(q['months'][0]['revisions'],1);self.r.tick(dataset('2027-01',t),t2);self.assertEqual(self.r.status(clock=t2)['months'][0]['revisions'],1)
    def test_external_receipt_bootstrap(self):
        receipt={'events':self.r.events()};p=P.Registry(Path(self.tmp.name)/'new.db');p.bootstrap(receipt,self.start);self.assertEqual(p.events(),receipt['events']);p.bootstrap(receipt,self.start);self.assertEqual(len(p.events()),1)
        self.r.tick(dataset('2026-11',self.start),self.start)
        with self.assertRaises(P.ProtocolError):p.bootstrap({'events':self.r.events()},self.start)
    def test_tamper_and_semantic_rehash(self):
        self.r.tick(dataset('2026-11',self.start),self.start);e=copy.deepcopy(self.r.events());e[1]['payload']['forecast']['weight']=.11
        with self.assertRaises(P.ProtocolError):P.verify(e)
        e[1]['hash']=digest({k:v for k,v in e[1].items() if k!='hash'})
        with self.assertRaises(P.ProtocolError):P.verify(e)
        e=copy.deepcopy(self.r.events());e[1]['payload']['history'][0]['market']=.9;e[1]['payload']['forecast']=P.forecast(e[1]['payload']['history']);e[1]['hash']=digest({k:v for k,v in e[1].items() if k!='hash'})
        with self.assertRaises(P.ProtocolError):P.verify(e)
    def test_actual_database_tamper(self):
        c=sqlite3.connect(self.path);s=json.loads(c.execute('select body from events').fetchone()[0]);s['payload']['protocol']['months']=5;c.execute('update events set body=?',(json.dumps(s),));c.commit();c.close()
        with self.assertRaises(P.ProtocolError):self.r.events()
    def test_concurrent_tick(self):
        d=dataset('2026-11',self.start)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:list(e.map(lambda _:self.r.tick(d,self.start),range(5)))
        self.assertEqual(len(self.r.events()),2)
    def test_clock_regression(self):
        with self.assertRaises(P.ProtocolError):self.r.tick(None,time('2026-12-01'))
    def test_all_months_required_and_final_score(self):
        for m in range(14):
            i=P.index('2026-12')+m;t=time(P.label(i)+'-02');d=dataset(P.label(i-1),t);q=self.r.tick(d,t)
            if m<13:self.assertIsNone(q['summary'])
        self.assertEqual(q['status'],'COMPLETE_DESCRIPTIVE');self.assertEqual(q['summary']['n'],12);self.assertEqual(len([x for x in q['months'] if x['state']=='OBSERVED']),12);self.assertAlmostEqual(q['summary']['compound']['cash'],1.008**12-1,places=13)
    def test_incomplete_no_score(self):
        q=self.r.tick(None,time('2028-01-02'));self.assertEqual(q['status'],'INCOMPLETE_NO_SCORE');self.assertIsNone(q['summary']);self.assertTrue(all(x['state']=='MISSED' for x in q['months']))
    def test_cash_and_cost_accounting(self):
        self.assertAlmostEqual(P.net_return(0.,.1,.01),.01,places=14);self.assertAlmostEqual(P.net_return(1.,.1,.01),(1-.001)**2*1.1-1,places=14);self.assertAlmostEqual(P.net_return(.5,.1,.01,0),.055,places=14)
    def test_late_registration(self):
        p=P.Registry(Path(self.tmp.name)/'late.db')
        with self.assertRaises(P.ProtocolError):p.init(time('2027-01-01'))
if __name__=='__main__':unittest.main()
