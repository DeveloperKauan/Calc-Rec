"""Exercise production HTML, enforced CSP, persistent storage and real browser crypto."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
engine=os.getenv('ENGINE','chromium')
with sync_playwright() as p:
    b=getattr(p,engine).launch(executable_path=os.getenv('CHROMIUM_PATH') if engine=='chromium' else None)
    for width in [320,390,1440]:
        page=b.new_page(viewport={'width':width,'height':850})
        page.set_default_timeout(5500)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        # Exercise both a transport failure and a provider refusing requests.
        # During the repeated-navigation scenario use a deterministic HTTP response.
        # WebKit reports interrupted cross-origin retries as page errors on reload.
        def fixture(route):
            if route.request.is_navigation_request():
                route.fulfill(path=root/'dist/index.html',content_type='text/html; charset=utf-8')
            elif width==390 and route.request.url.startswith('https://brapi.dev/'):
                route.fulfill(status=429,headers={'Access-Control-Allow-Origin':'*'},body='Rate limited')
            else:
                route.abort()
        page.route('**/*',fixture)
        page.goto('https://test.invalid/')
        # Finish the fallback, including network retries, before navigating away.
        page.evaluate('''async () => {
            for (let i=0; i<100 && (b3Busy || eqBusy); i++)
                await new Promise(resolve=>setTimeout(resolve,50));
            if (b3Busy || eqBusy) throw Error('Fallback did not settle');
        }''')
        assert page.evaluate('isSecureContext && !!crypto.subtle')
        assert page.evaluate('eqValid(window.EQUITIES)')
        if width==390:
            assert page.evaluate("eqStock('PETR4').price>0")
            page.click('#eq-pin')
            assert page.locator('[data-review="PETR4"]').count()==1
            page.evaluate('''()=>{
              const data=JSON.parse(localStorage.getItem("dsl-last-observation-1"));
              for(const k of ["last","checked"]){
                data.PETR4[k].date=eq.days.at(-2);
                data.PETR4[k].price=42;
                data.PETR4[k].filing="TEST v1";
              }
              localStorage.setItem("dsl-last-observation-1",JSON.stringify(data))
            }''')
            assert page.evaluate("Object.keys(b3cache.status.quote_errors).length===4")
            assert 'Cópia local' in page.inner_text('#sync')
            for _ in range(2):
                page.reload()
                assert 'Novo balanço' in page.inner_text('[data-review="PETR4"]')
                assert '42,00' in page.inner_text('[data-review="PETR4"]')
            page.click('[data-review="PETR4"]')
            page.click('#rule-save')
            assert 'Novo balanço' not in page.inner_text('[data-review="PETR4"]')
            page.click('#eq-pin')
            page.click('[data-jump="review"]')
            page.fill('#rule-price','-4')
            page.click('#rule-save')
            assert 'positivo' in page.inner_text('#review-message')
            page.fill('#rule-price','999999')
            page.fill('#rule-note','Crescimento <img src=x> vs. pares')
            page.click('#rule-save')
            assert 'salva' in page.inner_text('#review-message')
            page.reload()
            page.click('[data-watch="flags"]')
            page.click('.tape [data-stock="PETR4"]')
            assert page.input_value('#rule-note')=='Crescimento <img src=x> vs. pares'
            assert page.locator('#reading img').count()==0
            page.click('#rule-delete')
            page.click('[data-watch="watch"]')
            page.click('[data-jump="reports"]')
            assert 'Lucro líquido' in page.inner_text('#reading')
            page.click('[data-profile="read"]')
            with page.expect_download() as memo: page.click('#memo')
            content=memo.value.path().read_text()
            assert 'PETR4' in content and 'SHA256' in content
            page.click('#show-peers')
            assert page.evaluate("segmentPeers('PETR4').every(t=>eqInfo(t).sector===eqInfo('PETR4').sector && eqStock(t).id!==eqStock('PETR4').id)")
            assert page.locator('[data-load="PETR3"]').count()==0
            page.click('[data-mode="diverge"]')
            assert page.evaluate("""Array.from(document.querySelectorAll('[data-load]')).every(b=>sessionReturn(b.dataset.load,21)<0&&latestGrowth(b.dataset.load,'net').growth>0)""")
            page.click('[data-mode="all"]')
        assert page.evaluate('Object.keys(eq.stocks).length >= 400')
        page.fill('#eq-q','Itaú')
        assert 'ITUB4' in page.inner_text('#eq-results')
        page.fill('#eq-q','BPAC11')
        assert page.locator('[data-load]').count()==1
        page.click('[data-load="BPAC11"]')
        assert 'BPAC11' in page.inner_text('.eq-id')
        page.locator('#equity-home details summary').click()
        page.set_input_files('#eq-file',dict(name='wrong.csv',mimeType='text/csv',buffer=b'ticker;data;preco\nBPAC11;2099-12-31;100'))
        page.wait_for_selector('#eq-error:not(:empty)')
        assert page.evaluate('Object.keys(overlay).length')==0
        stamp=page.evaluate('eqISO(eq.days.at(-1))')
        page.set_input_files('#eq-file',dict(name='quotes.csv',mimeType='text/csv',buffer=f'ticker;data;preco\nBPAC11;{stamp};70,55'.encode()))
        page.wait_for_selector('.eq-price:has-text("70,55")')
        assert page.evaluate("fundamentals('BPAC11').price===70.55")
        page.locator('#equity-home details summary').click()
        page.click('#eq-reset')
        assert page.evaluate("fundamentals('BPAC11').price===eq.stocks.BPAC11.price")
        page.locator('#open-company').click()
        page.fill('#ticker-search','WEG')
        page.keyboard.press('Enter')
        assert page.inner_text('#company h2')=='WEGE3'
        page.click('[data-metric="2"]')
        page.select_option('#peer','PETR4')
        assert page.locator('.comparison').count()==5
        assert page.evaluate("document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth+1")
        page.select_option('#eq-add','ITUB4')
        page.select_option('#eq-add','BPAC11')
        assert page.locator('#eq-peer-chart polyline').count()==4
        page.click('#eq-peer-chart [data-span="252"]')
        page.locator('#eq-peer-chart svg').press('ArrowLeft')
        assert 'BPAC11' in page.inner_text('#eq-peer-chart output')
        page.click('#pin')
        with page.expect_download() as dl: page.click('#company-export')
        assert 'PETR4' in dl.value.suggested_filename
        page.reload()
        assert 'WEGE3' in page.locator('.tape button').first.inner_text()
        page.keyboard.press('/')
        page.click('#thesis')
        page.wait_for_selector('.shell.desk')
        assert page.input_value('#desk-ticker')=='WEGE3'
        assert not errors,errors
        page.close()
    b.close()
print(engine,'PASS 3 viewports: secure-origin fixture, CSP, comparison, pins, JSON, thesis')
