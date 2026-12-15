import sys,unittest
from unittest.mock import patch
from datetime import date,datetime
from urllib.error import HTTPError
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import market_data as m
from community import assemble
from lob import replay

class Release(unittest.TestCase):
    def test_pending_edge(self):
        bars=[dict(date=datetime(2026,12,i,12,tzinfo=m.BRT).timestamp(),adjustedClose=100 if i!=14 else None) for i in (10,11,14)]
        def fetch(*args):return {'results':[dict(requestedSymbol='PETR4',symbol='PETR4',changed=False,data=dict(usedInterval='1d',historicalDataPrice=bars))]},'hash'
        h=m.get_history('PETR4',m.Config(),date(2026,12,15),fetch)
        self.assertEqual(h['pending_adjustment'],'2026-12-14')
        self.assertEqual(max(h['values']),'2026-12-11')
        bars[1]['adjustedClose']=None
        with self.assertRaises(m.MarketError):m.get_history('PETR4',m.Config(),date(2026,12,15),fetch)
    def test_backoff(self):
        with patch.object(m.OPENER,'open',side_effect=[HTTPError('https://example.org',429,'',{'Retry-After':'3'},None),1]),patch.object(m.time,'sleep') as delay:
            self.assertEqual(m.open_retry('x'),1)
            delay.assert_called_once_with(3)
    def test_no_auth_retry(self):
        with patch.object(m.OPENER,'open',side_effect=HTTPError('https://example.org',401,'',{},None)) as call:
            with self.assertRaises(HTTPError):m.open_retry('x')
            self.assertEqual(call.call_count,1)
    def test_queue_and_latency(self):
        e=[(0,101,50,99,40,1,99,40,1),(10000000,101,50,99,20,4,99,70,1),(90000000000,101,50,99,20,1,99,20,1)]
        times=[x[0] for x in e]
        self.assertAlmostEqual(replay(e,times,0,'join',100,0)[0],.3)
        self.assertEqual(replay(e,times,0,'join',100,25)[0],0)
        self.assertEqual(replay(e,times,0,'ioc',100,0)[0],.5)
    def test_census(self):
        unit='a'*32
        a=dict(unit=unit,assigned_at='2026-01-01T00:00:00Z',arm='A',observed_through='2026-01-02T00:00:00Z')
        click=dict(unit=unit,at=a['assigned_at'],event='community_click')
        def build(rows,events):return assemble(dict(followup_hours=24),rows,events,'2026-01-03T00:00:00Z')['units'][0]
        self.assertEqual(build([a],[click,click])['converted'],1)
        self.assertEqual(build([a],[dict(click,at=a['observed_through'])])['converted'],0)
        self.assertIsNone(build([dict(a,observed_through=a['assigned_at'])],[click])['converted'])
        with self.assertRaises(ValueError):build([a,a],[])
        with self.assertRaises(ValueError):build([a],[dict(click,email='redacted')])
