"""Local application and automatic collector. Bind only to loopback.
Run: python tools/serve_market.py [--port 8000]
"""
import argparse, json, threading, time, webbrowser, os
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from market_data import Config, ROOT, BRT, atomic_json, canonical, now, read_cache, refresh, safe_error, TICKER, DEMO, get_quote, require_nonregressing_quote, cache_readiness
from market_journal import Journal
from factor_data import FactorStore
from nefin_market import NefinMarketStore, verify_raw
from prospective import Registry, report as protocol_report, ProtocolError
from audit_prospective import audit as audit_prospective

class Collector:
    def __init__(self, cfg, path):
        self.cfg=cfg; self.path=Path(path); self.journal=Journal(self.path.with_suffix(".sqlite3")); self.cache=self.journal.recover() or read_cache(path)
        self.lock=threading.Lock(); self.wake=threading.Event(); self.stop=threading.Event(); self.requested=False; self.running=False
        self.factors=FactorStore(self.path.parent/"factor-cache.json",int(os.environ.get("B3_FACTOR_HOURS","24")))
        self.nefin_market=NefinMarketStore(self.path.parent/"nefin-market-cache.json",int(os.environ.get("B3_FACTOR_HOURS","24")))
        self.prospective=Registry(self.path.parent/"private-state/prospective.sqlite3")
        self.prospective_boot_error=None
        self.prospective_genesis=json.loads((ROOT/'data/prospective-registration.json').read_text())['events'][0]
        try:
            if self.prospective.path.exists(): self.prospective.events()
            else: self.prospective.bootstrap(json.loads((ROOT/'data/prospective-registration.json').read_text()))
        except Exception as e:self.prospective_boot_error=safe_error(e)
        self.next_quote=0; self.next_history=0; self.last_manual=float("-inf")
        self.lookup_cache={}; self.lookup_busy=False; self.last_lookup=float("-inf")
    def view(self):
        with self.lock:
            quotes=dict(self.cache.get('quotes',{}))
            for symbol,q in self.lookup_cache.items():
                try: require_nonregressing_quote(q,quotes.get(symbol)); quotes[symbol]=q
                except Exception: pass
            return dict(self.cache, quotes=quotes, audit=self.journal.recent(), readiness=cache_readiness(dict(self.cache,quotes=quotes),self.cfg), service={'connected':True,'refresh_running':self.running,'quote_minutes':self.cfg.quote_minutes,'history_hours':self.cfg.history_hours,'automatic':True})
    def prospective_data(self):
        # For automatic prospective locks, require the newly archived source bytes,
        # not merely a legacy normalized cache. Retrospective studies stay usable.
        d=self.nefin_market.view().get('dataset')
        if not d:return None
        try:verify_raw(d,self.path.parent/'nefin-raw',require_live_cutoff=True);return d
        except Exception:return None
    def prospective_audit(self):
        if self.prospective_boot_error:return {'status':'BLOCKED','error':self.prospective_boot_error}
        try:return audit_prospective(self.prospective.events(),self.path.parent/'nefin-raw',registration=self.prospective_genesis)
        except Exception as e:return {'status':'BLOCKED','error':safe_error(e)}
    def prospective_view(self,export=False):
        if self.prospective_boot_error:return {'status':'BLOCKED','error':self.prospective_boot_error,'registered':False}
        try:
            events=self.prospective.events();status=protocol_report(events,now(),self.prospective_data())
            evidence_audit=audit_prospective(events,self.path.parent/'nefin-raw',registration=self.prospective_genesis)
            status['archive_audit']={k:evidence_audit[k] for k in ('status','source_events','source_events_reproduced','source_events_failed','independent_timestamp_verified')}
            if evidence_audit['status']=='BLOCKED':
                status['status']='BLOCKED';status['error']='Um ou mais arquivos históricos não foram reproduzidos. Registro preservado; previsões automáticas suspensas.';status['summary']=None
            return {'events':events,'status':status} if export else status
        except Exception as e:return {'status':'BLOCKED','error':safe_error(e),'registered':False}
    def prospective_loop(self):
        while not self.stop.is_set():
            if not self.prospective_boot_error:
                try:
                    q=self.prospective_audit()
                    if q['status']=='BLOCKED':raise ProtocolError('Historical archive audit failed; no new events committed')
                    self.prospective.tick(self.prospective_data())
                except Exception as e:print('Prospective protocol blocked:',safe_error(e),flush=True)
            self.stop.wait(300)
    def lookup(self,symbol):
        # Explicit, rate-limited lookup. The main collector schedule, research universe
        # and durable market journal are not modified. The result is ephemeral.
        if not isinstance(symbol,str) or not TICKER.fullmatch(symbol) or symbol in ('^BVSP','IFIX','IDIV','SMLL','IBXX'):
            return 400,{'error':'Ticker de ação/fundo inválido'}
        if not self.cfg.token and symbol not in DEMO:
            return 403,{'error':'Configure BRAPI_TOKEN no serviço para consultar tickers fora da demonstração'}
        with self.lock:
            t=time.monotonic()
            if self.lookup_busy or self.running or self.requested: return 429,{'error':'Coleta em andamento'}
            if t-self.last_lookup<15: return 429,{'error':'Aguarde 15 segundos entre consultas individuais'}
            self.lookup_busy=True; self.last_lookup=t
        try:
            q=get_quote(symbol,self.cfg)
            with self.lock:
                require_nonregressing_quote(q,self.cache.get('quotes',{}).get(symbol))
                require_nonregressing_quote(q,self.lookup_cache.get(symbol))
                self.lookup_cache.pop(symbol,None);self.lookup_cache[symbol]=q
                if len(self.lookup_cache)>100:self.lookup_cache.pop(next(iter(self.lookup_cache)))
            return 200,{'quote':q,'mode':'on_demand','persistent':False}
        except Exception as e:
            return 502,{'error':safe_error(e),'previous_preserved':True}
        finally:
            with self.lock:self.lookup_busy=False
    def trigger(self):
        with self.lock:
            if self.running or self.requested: return False,'Coleta já em andamento'
            if time.monotonic()-self.last_manual<60: return False,'Aguarde 60 segundos entre pedidos manuais'
            self.last_manual=time.monotonic(); self.requested=True; self.wake.set()
            return True,'Atualização solicitada'
    def loop(self):
        while not self.stop.is_set():
            with self.lock: lookup_active=self.lookup_busy
            if lookup_active:
                self.wake.wait(1); self.wake.clear(); continue
            with self.lock:
                if self.lookup_busy: continue
                t=time.monotonic(); manual=self.requested; self.requested=False
                q=manual or t>=self.next_quote; h=manual or t>=self.next_history
                # Poll quotes during local weekday market window; include late data.
                # One refresh on startup even outside the window; manual always allowed.
                local=now().astimezone(BRT); window=local.weekday()<5 and 10<=local.hour<=20
                if q and self.next_quote!=0 and not manual and not window:
                    q=False; self.next_quote=t+self.cfg.quote_minutes*60
                if h and self.cfg.history_provider=='none': h=False; self.next_history=t+self.cfg.history_hours*3600
                self.running=q or h
                cache=self.cache
            if q or h:
                try:
                    result=refresh(cache,self.cfg,quotes=q,history=h)
                    self.journal.record(result)
                    with self.lock: self.cache=result
                    atomic_json(self.path,result)
                    print('Coleta:',result['updated_at'],result['status']['research_status'],flush=True)
                except Exception as e:
                    print('Coleta não gravada:',safe_error(e),flush=True)
                finally:
                    with self.lock:
                        t=time.monotonic()
                        if q: self.next_quote=t+self.cfg.quote_minutes*60
                        if h: self.next_history=t+self.cfg.history_hours*3600
                        self.running=False
            self.wake.wait(15); self.wake.clear()


def make_handler(c,port):
    class Handler(BaseHTTPRequestHandler):
        timeout=10
        def allowed(self):
            return (not hasattr(self.headers,'get_all') or len(self.headers.get_all('Host',[]))==1) and self.headers.get('Host') in (f'localhost:{port}',f'127.0.0.1:{port}')
        def send_bytes(self,b,mime,status=200):
            self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(b)))
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Cross-Origin-Resource-Policy','same-origin'); self.end_headers()
            self.wfile.write(b)
        def js(self,p,status=200): self.send_bytes(canonical(p),'application/json; charset=utf-8',status)
        def do_GET(self):
            if not self.allowed(): return self.js({'error':'Host não autorizado'},403)
            path=urlsplit(self.path).path
            if path in ('/','/index.html'):
                return self.send_bytes((ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
            if path=='/api/market': return self.js(c.view())
            if path=='/api/factors': return self.js(c.factors.view())
            if path=='/api/nefin-market': return self.js(c.nefin_market.view())
            if path=='/api/prospective/audit': return self.js(c.prospective_audit())
            if path in ('/api/prospective','/api/prospective/export'): return self.js(c.prospective_view(export=path.endswith('/export')))
            if path=='/api/data-readiness': return self.js(c.view()['readiness'])
            if path=='/api/health':
                v=c.view();return self.js({'status':'ok','collector_running':v['service']['refresh_running'],'cache_updated_at':v.get('updated_at'),'journal_retained':v['audit']['retained'],'research_ready':v['readiness']['research']['ready'],'data_readiness':v['readiness'],'note':'Process health only; data_readiness distinguishes calendar age, integrity and configured universe; not provider availability or real-time certification'})
            return self.js({'error':'Rota não encontrada'},404)
        def do_POST(self):
            if not self.allowed(): return self.js({'error':'Host não autorizado'},403)
            parsed=urlsplit(self.path)
            if parsed.path not in ('/api/refresh','/api/quote'): return self.js({'error':'Rota não encontrada'},404)
            origins=(f'http://localhost:{port}',f'http://127.0.0.1:{port}')
            if self.headers.get('Origin') not in origins or self.headers.get('X-DSL-Refresh')!='1': return self.js({'error':'Origem não autorizada'},403)
            if 'Transfer-Encoding' in self.headers or (hasattr(self.headers,'get_all') and len(self.headers.get_all('Content-Length',[]))>1) or self.headers.get('Content-Length','0')!='0': return self.js({'error':'Corpo não permitido'},400)
            if parsed.path=='/api/quote':
                try: params=parse_qs(parsed.query,strict_parsing=True,max_num_fields=2)
                except ValueError: return self.js({'error':'Consulta inválida'},400)
                if set(params)!= {'symbol'} or len(params['symbol'])!=1: return self.js({'error':'Informe um único ticker'},400)
                status,payload=c.lookup(params['symbol'][0]); return self.js(payload,status)
            ok,msg=c.trigger(); return self.js({'accepted':ok,'message':msg},202 if ok else 429)
        def log_message(self,format,*args):
            if self.path.startswith('/api/market'): return
            super().log_message(format,*args)
    return Handler

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--port',type=int,default=8000); p.add_argument('--cache',type=Path,default=ROOT/'data/market-cache.json'); p.add_argument('--open',action='store_true'); p.add_argument('--container-listen',action='store_true',help='For Docker with host port bound to loopback only'); a=p.parse_args()
    if not 1024<=a.port<=65535: p.error('Porta entre 1024 e 65535')
    cfg=Config.from_env(); c=Collector(cfg,a.cache); server=ThreadingHTTPServer(('0.0.0.0' if a.container_listen else '127.0.0.1',a.port),make_handler(c,a.port)); server.daemon_threads=True
    threading.Thread(target=c.loop,daemon=True).start(); threading.Thread(target=c.factors.loop,daemon=True).start(); threading.Thread(target=c.nefin_market.loop,daemon=True).start(); threading.Thread(target=c.prospective_loop,daemon=True).start(); url=f'http://127.0.0.1:{a.port}/#market'
    print(f'Decision Systems Lab: {url}\nColeta automática: {cfg.quote_minutes} min (janela de mercado), histórico {cfg.history_hours} h. Ctrl+C para parar.',flush=True)
    if a.open: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: c.stop.set(); c.wake.set(); c.factors.stop.set(); c.nefin_market.stop.set(); server.server_close()
if __name__=='__main__': main()
