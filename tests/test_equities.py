"""Independently check the published join, denominators and rolling windows."""
import gzip
import json
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from equities import trailing, validate


class EquityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(gzip.decompress((ROOT / 'data/equities.json.gz').read_bytes()))

    def test_calendar(self):
        validate(self.d)
        days = self.d['days']
        self.assertLess(date.fromisoformat(days[-1]), date.fromisoformat(self.d['asof']))
        for ticker, s in self.d['stocks'].items():
            with self.subTest(ticker=ticker):
                ticks = s['ticks'] or list(range(s['offset'], s['offset'] + len(s['chart'])))
                self.assertEqual(ticks, sorted(set(ticks)))
                self.assertEqual(len(ticks), len(s['chart']))
                self.assertEqual(bool(s['price']), bool(ticks))
                if ticks:
                    self.assertGreaterEqual(min(ticks), 0)
                    self.assertEqual(days[ticks[-1]], s['date'])
                if len(ticks)<2 or ticks[-1]-ticks[-2]>1:
                    self.assertIsNone(s['change'])

    def test_prefix_and_units(self):
        s = self.d['stocks']
        self.assertEqual(s['PETR3']['id'], '33000167000101')
        self.assertEqual(s['PETR3']['id'], s['PETR4']['id'])
        self.assertNotEqual(s['PETR3']['isin'], s['PETR4']['isin'])
        self.assertEqual(s['BBAS3']['id'], '00000000000191')
        self.assertEqual(s['TUPY3']['id'], '84683374000149')
        self.assertEqual(s['TAEE11']['multiple'], 3)

    def test_capital_scale(self):
        issuers = self.d['issuers']
        for i in issuers.values():
            if i.get('outstanding'):
                count = i['outstanding']
                self.assertIn(i['shareScale'], (1, 1000))
                self.assertEqual(count, i['latest']['shares'] * i['shareScale'])
                self.assertTrue(.85 <= count / i['capital'][2] <= 1.03)
        for t in ['ITUB4', 'PETR4', 'VALE3']:
            self.assertGreater(issuers[self.d['stocks'][t]['id']]['outstanding'], 10**9)

    def test_all_rolling_values(self):
        for c, item in self.d['issuers'].items():
            f = item['ttm']
            if not f:
                continue
            with self.subTest(cnpj=c):
                days = (date.fromisoformat(f['end']) - date.fromisoformat(f['start'])).days
                self.assertTrue(360 <= days <= 370)
                self.assertEqual(f['end'], item['latest']['end'])
                data = {r['doc']: r for r in item['inputs']}
                self.assertEqual(set(data), set(f['refs']))
                for r in data.values():
                    self.assertLessEqual(r['received'], self.d['asof'])
                rows = [data[k] for k in f['refs']]
                if len(rows)==3:
                    current, year, prev = rows
                    self.assertEqual(year['start'], prev['start'])
                    self.assertEqual(date.fromisoformat(current['start']), date.fromisoformat(year['end']) + timedelta(days=1))
                    self.assertEqual(f['start'], (date.fromisoformat(prev['end']) + timedelta(days=1)).isoformat())
                for metric in ('rev','owner','net','gross','ebit'):
                    x = [r[metric] for r in rows]
                    expected = None if None in x else x[0] if len(x)==1 else x[0] - x[2] + x[1]
                    self.assertEqual(f[metric], expected)

    def test_reject_incompatible_scope_and_missing_baseline(self):
        year = dict(kind='dfp',start='2025-01-01',end='2025-12-31',scope='con')
        current = dict(kind='itr',start='2026-01-01',end='2026-09-30',scope='con')
        prior = dict(kind='itr',start='2025-01-01',end='2025-09-30',scope='ind')
        self.assertIsNone(trailing([year, current]))
        self.assertIsNone(trailing([prior, year, current]))
