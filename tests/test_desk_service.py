from pathlib import Path
import sys,tempfile,unittest,json
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from serve_market import Collector,make_handler
import market_data as M
import prepare_risk_replay as P
class DeskServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.c=Collector(M.Config(token='test-token',symbols=('PETR4',),research=('PETR4',)),Path(self.temp.name)/'cache.json')
    def quote(self,symbol='WEGE3',day='2026-12-01'):
        return dict(symbol=symbol,name='fixture',price=25.0,unit='BRL',as_of=day,market_time=day+'T21:50:00+00:00',retrieved_at='2026-12-02T00:00:00+00:00',source='test',url='https://example.com',snapshot_type='provider_quote_not_certified_close')
    def test_lookup_valid_ephemeral(self):
        with patch('serve_market.get_quote',return_value=self.quote()) as q,patch('serve_market.time.monotonic',return_value=1000):
            status,p=self.c.lookup('WEGE3');self.assertEqual(status,200);self.assertFalse(p['persistent']);q.assert_called_once_with('WEGE3',self.c.cfg)
            self.assertEqual(self.c.view()['quotes']['WEGE3']['price'],25.0);self.assertNotIn('WEGE3',self.c.cache['quotes']);self.assertEqual(self.c.lookup('VALE3')[0],429)
    def test_invalid_and_unauthed(self):
        with patch('serve_market.get_quote') as q:
            self.assertEqual(self.c.lookup('WEGE3&url=x')[0],400);self.assertEqual(self.c.lookup('^BVSP')[0],400)
            c=Collector(M.Config(symbols=('PETR4',),research=('PETR4',)),Path(self.temp.name)/'another.json');self.assertEqual(c.lookup('WEGE3')[0],403);q.assert_not_called()
    def test_nonregression_and_failure_preserve(self):
        with patch('serve_market.get_quote',return_value=self.quote()),patch('serve_market.time.monotonic',return_value=1000):self.assertEqual(self.c.lookup('WEGE3')[0],200)
        with patch('serve_market.get_quote',return_value=self.quote(day='2026-11-30')),patch('serve_market.time.monotonic',return_value=1020):self.assertEqual(self.c.lookup('WEGE3')[0],502)
        with patch('serve_market.get_quote',side_effect=M.MarketError('Sem conexão')),patch('serve_market.time.monotonic',return_value=1040):self.assertEqual(self.c.lookup('WEGE3')[0],502)
        self.assertEqual(self.c.view()['quotes']['WEGE3']['as_of'],'2026-12-01');self.assertFalse(self.c.lookup_busy)
    def test_running_blocks_lookups(self):
        self.c.running=True;self.assertEqual(self.c.lookup('WEGE3')[0],429)
    def test_http_origin_and_symbol(self):
        H=make_handler(self.c,8000)
        def req(path,headers):
            h=object.__new__(H);h.path=path;h.headers=headers;out=[];h.send_bytes=lambda b,mime,status=200:out.append((status,json.loads(b)));h.do_POST();return out[0]
        auth={'Host':'127.0.0.1:8000','Origin':'http://127.0.0.1:8000','X-DSL-Refresh':'1'}
        self.assertEqual(req('/api/quote?symbol=WEGE3',{**auth,'Origin':'https://evil.example'})[0],403)
        self.assertEqual(req('/api/quote?symbol=WEGE3&symbol=PETR4',auth)[0],400)
        self.assertEqual(req('/api/quote?bad=WEGE3',auth)[0],400)
        with patch('serve_market.get_quote',return_value=self.quote()),patch('serve_market.time.monotonic',return_value=1000):self.assertEqual(req('/api/quote?symbol=WEGE3',auth)[0],200)
    def test_fixture_derive_no_silent_missing_cash(self):
        prices=b'Price,Adj Close,Adj Close,Adj Close,Adj Close\nTicker,ITUB4.SA,PETR4.SA,VALE3.SA,^BVSP\nDate,,,,\n2023-01-02,10,20,30,40\n2023-01-03,11,20,27,44\n';factors=b'Date,Risk_Free\n2023-01-03,0.0005\n'
        first,last,rows,sums=P.derive(prices,factors);self.assertEqual(sums,[10000,0,-10000,10000,5000]);self.assertEqual(rows[0]['r'],[.1,0,-.1]);self.assertEqual(rows[0]['benchmark'],.1)
        with self.assertRaises(ValueError):P.derive(prices,b'Date,Risk_Free\n2023-01-02,0.0005\n')
    def test_blob_hash(self):
        self.assertEqual(P.git_blob(b''),'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391');p=Path(self.temp.name)/'file';p.write_bytes(b'not original')
        with self.assertRaises(ValueError):P.exact_bytes(p,P.PRICE_SHA)
if __name__=='__main__':unittest.main()
