"""Optional offline browser smoke test. Requires playwright + Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, json
R=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    errors=[];tests=[]
    for viewport in [dict(width=1440,height=1000),dict(width=390,height=844)]:
        page=browser.new_page(viewport=viewport,device_scale_factor=1)
        page.set_default_timeout(10000);page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content((R/"index.html").read_text(encoding="utf-8"))
        for route in ['overview','market','desk','risk','atlas','portfolio','evidence','nefin','veritas','product','causal','execution']:
            if route!='overview':page.locator(f'nav a[data-page="{route}"]').click()
            page.wait_for_selector('.shell.'+route)
            assert page.locator('.error').count()==0,(route,page.locator('.error').all_text_contents())
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),f'Overflow: {route} {viewport}'
            if route=='desk':
                assert 'DEMONSTRAÇÃO FICTÍCIA' in page.locator('.notice').first.inner_text()
                assert '27,03' in page.locator('#desk-valuation').inner_text()
                page.locator('#desk-version').click();assert 'Revisão registrada' in page.locator('#desk-status').inner_text()
                assert page.locator('#desk-history tbody tr').count()==1
                with page.expect_download() as dl:page.locator('#desk-md').click()
                assert dl.value.suggested_filename=='tese-DEMO.md'
                page.locator('[data-desk-ticker="PETR4"]').click()
                assert page.evaluate("window.EQUITIES.stocks.PETR4.price.toFixed(2).replace('.',',')") in page.locator('#desk-quotes').inner_text()
                assert '39,80' in page.locator('.desk-grid').inner_text()
                assert page.locator('#desk-fcfe-0').input_value()==''
                assert 'Valuation aguardando premissas' in page.locator('#desk-valuation').inner_text()
                assert page.locator('#export').is_disabled()
                page.locator('#desk-note-hypothesis').fill('<img src=x onerror=alert(1)> tese de teste')
                page.locator('#desk-save').click();assert 'Rascunho salvo' in page.locator('#desk-status').inner_text()
                page.locator('[data-desk-ticker="DEMO"]').click()
                assert '27,03' in page.locator('#desk-valuation').inner_text()
                page.locator('#desk-fcfe-1').fill('3.5');assert page.locator('#export').is_disabled()
                page.locator('#desk-run').click();assert '31,54' in page.locator('#desk-valuation').inner_text()
                assert page.locator('#export').is_enabled()
                page.locator('#desk-discard').click()
                assert page.locator('#desk-shelf button[data-desk-ticker="PETR4"]').count()==1
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=str(R/'reports'/('desk-desktop.png' if viewport['width']==1440 else 'desk-mobile.png')),full_page=True)
            if route=='risk':
                assert 'AMOSTRA HISTÓRICA CONGELADA' in page.locator('.notice').first.inner_text()
                assert '217,14' in page.locator('#results').inner_text()
                assert '281,38' in page.locator('#results').inner_text()
                page.locator('#rk-conf').select_option('99');page.locator('#run').click()
                assert 'menos de 10' in page.locator('#results').inner_text()
                page.locator('#rk-conf').select_option('95');page.locator('#rk-horizon').select_option('5');page.locator('#run').click()
                assert '348 janelas' in page.locator('#results').inner_text()
                page.locator('#rk-w-0').fill('90');page.locator('#run').click();assert page.locator('.error').count()==1
                page.locator('#rk-w-0').fill('30');page.locator('#rk-horizon').select_option('1');page.locator('#run').click();assert page.locator('.error').count()==0
                page.locator('#rk-file').set_input_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'date,cash,PETR4\n2023-01-01,,.1'})
                page.wait_for_function("document.getElementById('rk-source-status').textContent.includes('CSV recusado')")
                assert '217,14' in page.locator('#results').inner_text()
                with page.expect_download() as dl:page.locator('#rk-md').click()
                assert dl.value.suggested_filename=='risk-desk-report.md'
                page.evaluate('window.scrollTo(0,0)')
                page.screenshot(path=str(R/'reports'/('risk-desktop.png' if viewport['width']==1440 else 'risk-mobile.png')),full_page=True)
            if route=='evidence':
                assert '15' in page.locator('#results .metric').first.inner_text()
                assert '31.758' in page.locator('#results').inner_text() or '31.7' in page.locator('#results').inner_text()
                assert page.locator('#factor-export').is_disabled()
                assert '0,080' in page.locator('#ev-daily-study').inner_text()
                assert 'Pesquisa mensal indisponível' in page.locator('#factor-results').inner_text()
                page.screenshot(path=str(R/'reports'/('evidence-desktop.png' if viewport['width']==1440 else 'evidence-mobile.png')),full_page=True)
                page.locator('#ev-start').fill('2016');page.locator('#run').click();assert '10' in page.locator('#results .metric').first.inner_text()
                page.locator('#ev-equity').fill('95');page.locator('#ev-equity').dispatch_event('input');assert page.locator('#ev-realestate').input_value()=='5';assert page.locator('#ev-cash').inner_text()=='CDI: 0%'
                fixture='period,MKT,SMB,HML,WML,IML,RF\n'+'\n'.join(f'{2018+i//12}-{1+i%12:02},'+','.join(str(.01*((i+j)%7-3)) for j in range(5))+',.005' for i in range(48))
                page.locator('#factor-csv').set_input_files({'name':'test-fixture.csv','mimeType':'text/csv','buffer':fixture.encode()})
                page.wait_for_function("!document.getElementById('factor-export').disabled")
                assert 'CSV LOCAL / ORIGEM NÃO VERIFICADA' in page.locator('#factor-results').inner_text()
                assert '48' in page.locator('#factor-results .metric').first.inner_text()
                page.locator('#factor-csv').set_input_files({'name':'invalid.csv','mimeType':'text/csv','buffer':b'period,MKT\n2019-01,0.01'})
                page.wait_for_function("document.getElementById('factor-status').textContent.includes('CSV recusado')")
                assert not page.locator('#factor-export').is_disabled()
                page.locator('#factor-lag').select_option('6');assert page.locator('#factor-results .error').count()==0
            if route=='nefin':
                assert '6.367' in page.locator('#nefin-coverage').inner_text()
                assert '62' in page.locator('#results .metric').first.inner_text()
                assert 'RMS24' in page.locator('#results').inner_text()
                assert 'Caixa superou' in page.locator('#results').inner_text()
                assert page.locator('#nm-live').is_disabled()
                page.screenshot(path=str(R/'reports'/('nefin-desktop.png' if viewport['width']==1440 else 'nefin-mobile.png')),full_page=True)
                page.locator('#nm-target').fill('8');page.locator('#run').click();assert page.locator('.error').count()==0
                page.locator('#nm-refresh').click();page.wait_for_function('!nefinBusy');assert 'Base congelada preservada' in page.locator('#nm-status').inner_text()
                assert 'RMS24' in page.locator('#results').inner_text()
            if route=='market':
                assert '174.631,18' in page.locator('#b3-summary').inner_text()
                assert '41,79' in page.locator('#b3-rows').inner_text()
                assert page.locator('#b3-use').is_disabled()
                assert page.locator('#b3-rows tbody tr').count()==9
                page.locator('#b3-catalog-tab').click()
                assert '45 ativos na amostra' in page.locator('#b3-rows').inner_text()
                assert page.locator('#b3-rows tbody tr').count()==25
                page.locator('#b3-next').click();assert page.locator('#b3-rows tbody tr').count()==20
                page.locator('#b3-type').select_option('bdr');assert page.locator('#b3-rows tbody tr').count()==2
                page.locator('#b3-type').select_option('all')
                page.locator('#b3-search').fill('VALE3');assert page.locator('#b3-rows tbody tr').count()==1
                page.locator('#b3-search').fill('');page.locator('#b3-watch-tab').click()
                page.locator('[data-ticker="VALE3"]').click();assert '57,09' in page.locator('#b3-history').inner_text()
                page.locator('[data-ticker="PETR4"]').click()
                page.screenshot(path=str(R/'reports'/('market-desktop.png' if viewport['width']==1440 else 'market-mobile.png')),full_page=True)
                page.locator('#b3-catalog-tab').click();page.screenshot(path=str(R/'reports'/('catalog-desktop.png' if viewport['width']==1440 else 'catalog-mobile.png')),full_page=True);page.locator('#b3-watch-tab').click()
            if route=='atlas':
                assert 'vol. realizada' in page.locator('#results').inner_text().lower()
                page.locator('#target').fill('8');page.locator('#run').click();assert page.locator('.error').count()==0
                if viewport['width']==1440:page.screenshot(path=str(R/'reports'/'atlas-desktop.png'),full_page=True)
            if route=='portfolio':
                assert 'DEMONSTRAÇÃO SINTÉTICA' in page.locator('#portfolio-source').inner_text()
                assert 'Minimum variance' in page.locator('#results').inner_text()
                assert 'Curva de patrimônio fora da amostra' in page.locator('#results').inner_text()
                assert page.locator('#p-b3').is_disabled()
                page.locator('#p-cap').fill('60');page.locator('#p-cost').fill('20');page.locator('#run').click();assert page.locator('.error').count()==0
                page.locator('#p-cap').fill('40');page.locator('#p-cost').fill('10');page.locator('#run').click();assert page.locator('.error').count()==0
                page.screenshot(path=str(R/'reports'/('portfolio-desktop.png' if viewport['width']==1440 else 'portfolio-mobile.png')),full_page=True)
            if route=='veritas':
                assert '110,1' in page.locator('#results').inner_text()
                page.locator('[data-question="2"]').click();assert '56,45%' in page.locator('#results').inner_text()
                page.locator('[data-question="4"]').click();assert 'ABSTAIN' in page.locator('#results').inner_text()
                page.locator('[data-question="3"]').click();assert '38,4' in page.locator('#results').inner_text()
                page.locator('[data-question="5"]').click();assert '39,8' in page.locator('#results').inner_text() and '2026Q3' in page.locator('#results').inner_text()
                page.locator('[data-question="6"]').click();assert '3,5' in page.locator('#results').inner_text() and '2026Q3' in page.locator('#results').inner_text()
                page.locator('#q').fill('Dívida líquida Vale 3T26');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text()
                if viewport['width']==1440:page.locator('[data-question="5"]').click();page.screenshot(path=str(R/'reports'/'veritas-quarter-desktop.png'),full_page=True)
                page.locator('#q').fill('Cotação PETR4');page.locator('#question-form button').click();assert page.evaluate("window.EQUITIES.stocks.PETR4.price.toFixed(2).replace('.',',')") in page.locator('#results').inner_text() and page.evaluate("eqISO(window.EQUITIES.stocks.PETR4.date)") in page.locator('#results').inner_text()
                page.locator('#q').fill('Cotação MGLU3');page.locator('#question-form button').click();assert page.evaluate("eqISO(window.EQUITIES.stocks.MGLU3.date)") in page.locator('#results').inner_text()
                page.locator('#q').fill('Cotação ZZZZ3');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text()
            if route=='product':
                assert 'SHIP CANDIDATE' in page.locator('#results').inner_text()
                page.locator('#scenario').select_option('srm');assert 'INVALID' in page.locator('#results').inner_text()
                page.locator('#scenario').select_option('harm');assert 'STOP' in page.locator('#results').inner_text()
                page.locator('#scenario').select_option('small');assert 'WAIT' in page.locator('#results').inner_text()
                page.locator('#scenario').select_option('healthy')
                if viewport['width']==390:page.screenshot(path=str(R/'reports'/'product-mobile.png'),full_page=True)
            if route=='causal':
                assert 'EVIDENCE CANDIDATE' in page.locator('#results').inner_text()
                assert 'DEMONSTRAÇÃO SINTÉTICA' in page.locator('#causal-source').inner_text()
                page.locator('#causal-scenario').select_option('imbalance');assert 'INVALID' in page.locator('#results').inner_text()
                page.locator('#causal-scenario').select_option('correlated')
                page.locator('#causal-complete').uncheck();page.locator('#run').click();assert 'WAIT' in page.locator('#results').inner_text()
                page.locator('#causal-complete').check();page.locator('#run').click();assert 'EVIDENCE CANDIDATE' in page.locator('#results').inner_text()
                page.screenshot(path=str(R/'reports'/('causal-desktop.png' if viewport['width']==1440 else 'causal-mobile.png')),full_page=True)
            if route=='execution':
                assert 'TWAP' in page.locator('#results').inner_text()
                assert 'Policy selection / independent holdout' in page.locator('#results').inner_text()
                if viewport['width']==1440:page.screenshot(path=str(R/'reports'/'execution-policy-desktop.png'),full_page=True)
                page.locator('#liq').select_option('thin');page.locator('#qty').fill('4000');page.locator('#run').click();assert page.locator('.error').count()==0
            if route=='overview' and viewport['width']==1440:page.screenshot(path=str(R/'reports'/'overview-desktop.png'),full_page=True)
            if route=='overview' and viewport['width']==390:page.screenshot(path=str(R/'reports'/'overview-mobile.png'),full_page=True)
            tests.append(f'{route} at {viewport["width"]}px: PASS');print(tests[-1],flush=True)
        page.close()
    page=browser.new_page(viewport={'width':390,'height':844})
    page.set_default_timeout(10000);page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((R/'index.html').read_text(encoding='utf-8'))
    page.locator('nav a[data-page="market"]').click()
    page.evaluate('''()=>{window.fetch=async()=>{throw Error('offline fixture')}}''')
    page.locator('#b3-refresh').click();page.wait_for_function('!b3Busy')
    assert '41,79' in page.locator('#b3-rows').inner_text()
    assert 'Não foi possível' in page.locator('#b3-status').inner_text()
    tests.append('Provider failure: published snapshot and sample retained; no invented prices: PASS')
    page.evaluate('''()=>{window.fetch=async function(url){let u=new URL(url);let p=u.searchParams;let sym=p.get('symbols');let obj;if(u.pathname==='/api/quote/list'){let rows=Array.from({length:61},(_,i)=>({stock:'T'+String(i).padStart(4,'0'),name:'Fixture '+i,close:10+i,change:i-30,volume:100+i,type:i%2?'stock':'fund',subType:i%2?'stock':'fii'}));obj={stocks:rows,currentPage:1,totalCount:61,hasNextPage:false}}else{obj={results:[{requestedSymbol:sym,symbol:sym,changed:false,data:{shortName:'Fixture',regularMarketPrice:42.1,currency:'BRL',regularMarketTime:'2026-12-01T21:55:00Z',regularMarketChangePercent:1}}]}}return new Response(JSON.stringify(obj),{status:200,headers:{'Content-Type':'application/json'}})}}''')
    page.locator('#b3-refresh').click();page.wait_for_function('!b3Busy')
    assert '42,10' in page.locator('#b3-rows').inner_text()
    page.locator('#b3-catalog-tab').click();assert '61 registros retornados' in page.locator('#b3-rows').inner_text()
    page.locator('#b3-type').select_option('fii');assert page.locator('#b3-rows tbody tr').count()==25
    page.locator('#b3-next').click();assert page.locator('#b3-rows tbody tr').count()==6
    tests.append('Browser API fixture: quote replacement, full catalog, filter and pagination: PASS')
    # Inject a valid research fixture through the same dataset handoff used by the local service.
    page.evaluate('''() => {let d=E.syntheticMarket(74,550);let end=new Date(Date.now()-86400000);while(end.getUTCDay()===0||end.getUTCDay()===6)end.setUTCDate(end.getUTCDate()-1);let days=[];for(let i=0;i<550;){if(end.getUTCDay()!==0&&end.getUTCDay()!==6){days.push(end.toISOString().slice(0,10));i++}end.setUTCDate(end.getUTCDate()-1)}days.reverse();d.rows.forEach((r,i)=>r.date=days[i]);d.kind='market_adjusted';d.label='TEST FIXTURE — not real data';d.sha256='fixture';d.source_provenance={point_in_time:false};b3cache.research=d;b3ApplyAtlas();b3RenderMarket()}''')
    assert page.locator('#b3-use').is_enabled();page.locator('#b3-use').click();page.wait_for_selector('.shell.atlas');assert 'PESQUISA COM DADOS DE MERCADO' in page.locator('#market-source-status').inner_text();assert 'TEST FIXTURE' in page.locator('#market-label').inner_text();assert page.locator('.error').count()==0
    page.locator('nav a[data-page="portfolio"]').click();page.wait_for_selector('.shell.portfolio');assert 'HISTÓRICO AJUSTADO' in page.locator('#portfolio-source').inner_text();assert page.locator('.error').count()==0
    page.locator('#p-demo').click();assert 'DEMONSTRAÇÃO SINTÉTICA' in page.locator('#portfolio-source').inner_text();page.locator('#p-b3').click();assert 'HISTÓRICO AJUSTADO' in page.locator('#portfolio-source').inner_text();assert page.locator('.error').count()==0
    tests.append('Portfolio real-data handoff and explicit synthetic fallback (synthetic integration fixture): PASS')
    page.locator('nav a[data-page="atlas"]').click()
    page.locator('#market-reset').click();assert 'DEMONSTRAÇÃO SINTÉTICA' in page.locator('#market-source-status').inner_text()
    tests.append('Atlas dataset gate and explicit synthetic reset (synthetic integration fixture): PASS')
    page.locator('nav a[data-page="market"]').click()
    page.locator('#b3-watch-tab').click();page.locator('[data-ticker="PETR4"]').click();page.locator('#b3-desk').click();page.wait_for_selector('.shell.desk')
    assert page.locator('#desk-ticker').input_value()=='PETR4'
    # Browser-only individual request failure must not change the registered quote.
    page.evaluate("()=>{window.fetch=async()=>{throw Error('network test')}}")
    before=page.locator('#desk-price').input_value()
    page.locator('#desk-queryquote').click();page.wait_for_function('!deskLookupBusy')
    assert 'preservado' in page.locator('#desk-lookup-status').inner_text()
    assert page.locator('#desk-price').input_value()==before
    tests.append('Market to thesis; individual quote failure preserves pinned price: PASS')
    page.close()
    # The sandbox blocks navigation even to intercepted localhost. Test hydration,
    # backup and restore using an injected Storage contract, not real browser storage.
    def storage_page(initial=None):
        page=browser.new_page(viewport={'width':390,'height':844})
        page.set_default_timeout(10000);page.on('pageerror',lambda e:errors.append(str(e)))
        fixture="<script>window.__store="+json.dumps(initial or {})+";Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem(k){return Object.hasOwn(window.__store,k)?window.__store[k]:null},setItem(k,v){window.__store[k]=String(v)},removeItem(k){delete window.__store[k]}}});</script>"
        html=(R/'index.html').read_text();page.set_content(html.replace('</head>',fixture+'</head>',1));return page
    page=storage_page();page.locator('nav a[data-page="desk"]').click();page.wait_for_selector('.shell.desk')
    page.locator('[data-desk-ticker="PETR4"]').first.click();page.locator('#desk-note-hypothesis').fill('Local-only research note');page.locator('#desk-review').fill('2026-12-01');page.locator('#desk-save').click()
    assert 'Armazenamento local neste navegador' in page.locator('#desk-status').inner_text()
    with page.expect_download() as dl:page.locator('#desk-backup').click()
    backup=dl.value.path().read_bytes();stored=page.evaluate('window.__store');page.close()
    page=storage_page(stored);page.locator('nav a[data-page="desk"]').click();page.wait_for_selector('.shell.desk');page.locator('#desk-shelf [data-desk-ticker="PETR4"]').click();assert page.locator('#desk-note-hypothesis').input_value()=='Local-only research note'
    page.locator('#desk-note-hypothesis').fill('Altered');page.locator('#desk-save').click();page.locator('#desk-restore').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':backup});page.wait_for_function("document.getElementById('desk-status').textContent.includes('Backup restaurado')")
    assert page.locator('#desk-note-hypothesis').input_value()=='Local-only research note'
    tests.append('Storage contract fixture: hydration in fresh page, JSON backup and restore: PASS (real origin not exercised)')
    page.close()
    browser.close()
    assert not errors,errors
    print('\n'.join(tests));print('No uncaught JavaScript errors; no horizontal page overflow.')
