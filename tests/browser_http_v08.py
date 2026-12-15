"""Real loopback HTTP, Chromium localStorage and registry endpoints; no external fetch."""
from pathlib import Path
import tempfile,sys,json,threading,os,urllib.request,urllib.error
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
from serve_market import Collector,make_handler,ThreadingHTTPServer
from market_data import Config
checks=[]
with tempfile.TemporaryDirectory() as td:
    c=Collector(Config(symbols=('PETR4',),research=('PETR4',)),Path(td)/'cache.json')
    server=ThreadingHTTPServer(('127.0.0.1',0),make_handler(c,0));port=server.server_address[1];server.RequestHandlerClass=make_handler(c,port);th=threading.Thread(target=server.serve_forever,daemon=True);th.start();url=f'http://127.0.0.1:{port}'
    try:
        with urllib.request.urlopen(url+'/api/prospective',timeout=5) as r:status=json.load(r);assert status['registered'];assert len(status['months'])==12
        with urllib.request.urlopen(url+'/api/prospective/export',timeout=5) as r:receipt=json.load(r);assert len(receipt['events'])==1;assert status['head_sha256']==receipt['events'][0]['hash']
        with urllib.request.urlopen(url+'/api/prospective/audit',timeout=5) as r:audit=json.load(r);assert audit['status']=='REGISTRATION_ONLY';assert audit['source_events']==0;assert audit['head_sha256']==status['head_sha256'];assert audit['independent_timestamp_verified'] is False
        checks.append('Actual loopback HTTP GET: status, export and archive audit agree')
        print('PASS:',checks[-1],flush=True)
        if '--service-only' in sys.argv:
            print('Service-only run; browser HTTP not tested.',flush=True)
            raise SystemExit(0)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox','--no-proxy-server'])
            context=browser.new_context(viewport={'width':390,'height':844});page=context.new_page();page.set_default_timeout(9000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url+'/#nefin',wait_until='domcontentloaded',timeout=9000);page.wait_for_function("document.getElementById('prospective-content')?.innerText.includes('SERVIÇO LOCAL')")
            with page.expect_download() as dl:page.locator('#prospective-export').click()
            out=json.loads(dl.value.path().read_text());assert out['events']==receipt['events'];assert out['status']['head_sha256']==receipt['status']['head_sha256'];checks.append('Actual Chromium HTTP: live registry panel and download')
            page.locator('nav a[data-page="desk"]').click();page.wait_for_selector('.shell.desk');page.locator('[data-desk-ticker="PETR4"]').click();page.locator('#desk-note-hypothesis').fill('HTTP persistence fixture, not a real investment thesis');page.locator('#desk-save').click();assert 'Rascunho salvo' in page.locator('#desk-status').inner_text();assert page.evaluate('localStorage.length')>0
            page.reload(wait_until='domcontentloaded');page.wait_for_selector('.shell.desk');page.locator('[data-desk-ticker="PETR4"]').first.click();assert 'HTTP persistence fixture' in page.locator('#desk-note-hypothesis').input_value();checks.append('Actual HTTP origin: localStorage survives reload')
            with page.expect_download() as dl:page.locator('#desk-backup').click()
            backup=dl.value.path().read_bytes();page.close();page=context.new_page();page.goto(url+'/#desk',wait_until='domcontentloaded');page.wait_for_selector('.shell.desk');page.locator('[data-desk-ticker="PETR4"]').first.click();assert 'HTTP persistence fixture' in page.locator('#desk-note-hypothesis').input_value();page.locator('#desk-note-hypothesis').fill('Changed fixture');page.locator('#desk-save').click();page.locator('#desk-restore').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});page.wait_for_function("document.getElementById('desk-status').textContent.includes('Backup restaurado')");assert 'HTTP persistence fixture' in page.locator('#desk-note-hypothesis').input_value();checks.append('Actual HTTP origin: new page hydration, backup and restore')
            assert not errors,errors;context.close();browser.close()
    finally:server.shutdown();server.server_close()
print('\n'.join(checks));print(f'{len(checks)} real loopback integration checks passed; no external API calls.')
