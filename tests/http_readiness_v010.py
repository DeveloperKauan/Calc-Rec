"""Actual loopback HTTP smoke: readiness is not process health. No provider calls."""
import json,sys,tempfile,threading,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve_market import Collector,make_handler,ThreadingHTTPServer
from market_data import Config
with tempfile.TemporaryDirectory() as d:
    c=Collector(Config(symbols=('PETR4','VALE3'),research=('PETR4',)),Path(d)/'market-cache.json');server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(c,0));port=server.server_address[1];server.RequestHandlerClass=make_handler(c,port);threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{port}'
    try:
        def get(path):
            with urllib.request.urlopen(url+path,timeout=5) as r:return json.load(r)
        h=get('/api/health');r=get('/api/data-readiness');m=get('/api/market');assert h['status']=='ok' and h['research_ready'] is False;assert h['data_readiness']==r==m['readiness'];assert r['research']['state']=='MISSING';assert len(r['quotes'])==2;assert r['catalog']['market_as_of_certified'] is False;print('PASS: /api/health, /api/data-readiness, /api/market agree; no live certification.')
        try:urllib.request.urlopen(urllib.request.Request(url+'/api/data-readiness',headers={'Host':'example.test'}),timeout=5);raise AssertionError('unauthorized host accepted')
        except urllib.error.HTTPError as e:assert e.code==403;print('PASS: invalid Host refused.')
    finally:server.shutdown();server.server_close()
