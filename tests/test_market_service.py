"""Service contracts tested without opening a listener or using external APIs."""
from pathlib import Path
import sys, tempfile, unittest, json
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import market_data as M
from serve_market import Collector, make_handler

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.c=Collector(M.Config(symbols=('PETR4',),research=('PETR4',)),Path(self.tmp.name)/'cache.json')
    def test_boot_uses_published_cache(self):
        x=self.c.view();self.assertTrue(x['service']['connected']);self.assertTrue(x['service']['automatic']);self.assertEqual(x['quotes']['PETR4']['price'],41.79);self.assertIsNone(x['research'])
    def test_manual_duplicate_protected(self):
        with patch('serve_market.time.monotonic',return_value=1000):
            ok,msg=self.c.trigger();self.assertTrue(ok);self.assertTrue(self.c.requested);self.assertTrue(self.c.wake.is_set());self.assertFalse(self.c.trigger()[0])
    def test_manual_rate_limit(self):
        with patch('serve_market.time.monotonic',return_value=1000):self.assertTrue(self.c.trigger()[0])
        self.c.requested=False
        with patch('serve_market.time.monotonic',return_value=1030):self.assertFalse(self.c.trigger()[0])
        with patch('serve_market.time.monotonic',return_value=1061):self.assertTrue(self.c.trigger()[0])
    def test_running_blocks_manual(self):
        self.c.running=True;self.assertFalse(self.c.trigger()[0]);self.assertTrue(self.c.view()['service']['refresh_running'])
    def test_prospective_registry_bootstrap_and_export(self):
        status=self.c.prospective_view();out=self.c.prospective_view(export=True)
        self.assertTrue(status['registered']);self.assertEqual(status['head_sha256'],out['events'][0]['hash']);self.assertEqual(len(out['events']),1);self.assertIsNone(status['summary']);self.assertEqual(len(status['months']),12)
        self.assertIsNone(self.c.prospective_data())
        self.c.nefin_market.cache={'dataset':{'kind':'nefin_official_daily_aggregated'}}
        self.assertIsNone(self.c.prospective_data())
    def test_http_contract_without_socket(self):
        H=make_handler(self.c,8000)
        def req(method,path,headers):
            r=object.__new__(H);r.path=path;r.headers=headers;out=[];r.send_bytes=lambda b,mime,status=200:out.append((status,mime,b))
            getattr(r,'do_'+method)();return out[0]
        status,mime,b=req('GET','/api/market',{'Host':'127.0.0.1:8000'});self.assertEqual(status,200);self.assertTrue(json.loads(b)['service']['connected'])
        self.assertTrue(json.loads(req('GET','/api/factors',{'Host':'127.0.0.1:8000'})[2])['automatic'])
        self.assertTrue(json.loads(req('GET','/api/nefin-market',{'Host':'127.0.0.1:8000'})[2])['automatic'])
        self.assertEqual(req('GET','/api/nefin-market',{'Host':'evil.example'})[0],403)
        self.assertTrue(json.loads(req('GET','/api/prospective',{'Host':'127.0.0.1:8000'})[2])['registered'])
        self.assertEqual(len(json.loads(req('GET','/api/prospective/export',{'Host':'127.0.0.1:8000'})[2])['events']),1)
        self.assertEqual(req('POST','/api/prospective',{'Host':'127.0.0.1:8000'})[0],404)
        self.assertEqual(req('GET','/data/facts.json',{'Host':'127.0.0.1:8000'})[0],404)
        self.assertEqual(req('GET','/api/market',{'Host':'evil.example'})[0],403)
        self.assertEqual(req('POST','/api/refresh',{'Host':'127.0.0.1:8000','Origin':'https://evil.example','X-DSL-Refresh':'1'})[0],403)
        with patch('serve_market.time.monotonic',return_value=1000):
            self.assertEqual(req('POST','/api/refresh',{'Host':'127.0.0.1:8000','Origin':'http://127.0.0.1:8000','X-DSL-Refresh':'1'})[0],202)
            self.assertEqual(req('POST','/api/refresh',{'Host':'127.0.0.1:8000','Origin':'http://127.0.0.1:8000','X-DSL-Refresh':'1'})[0],429)

if __name__=='__main__': unittest.main()
