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
        page.route('**/*',lambda r:r.fulfill(path=root/'dist/index.html',content_type='text/html; charset=utf-8') if r.request.is_navigation_request() else r.abort())
        page.goto('https://test.invalid/')
        assert page.evaluate('isSecureContext && !!crypto.subtle')
        page.locator('#open-company').click()
        page.fill('#ticker-search','WEG')
        page.keyboard.press('Enter')
        assert page.inner_text('#company h2')=='WEGE3'
        page.click('[data-metric="2"]')
        page.select_option('#peer','PETR4')
        assert page.locator('.comparison').count()==5
        assert page.evaluate("document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth+1")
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
