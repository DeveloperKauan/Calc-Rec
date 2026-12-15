"""Offline Chromium tests. Secure origins may be blocked by the environment.
Native Web Crypto is tested in Node; a labelled SHA-256 bridge exercises upload UI
when Chromium is confined to an insecure about:blank origin. No network calls.
"""
from pathlib import Path
import json,os,hashlib
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];html=(R/'index.html').read_text();fixture=R/'reports/experiment-audit-synthetic-bundle.json';reference=json.loads((R/'data/experiment-audit-demo.json').read_text());checks=[]
with sync_playwright() as p:
    exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    for w,h in [(1440,1000),(390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h},accept_downloads=True);page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.set_content(html);page.locator('nav a[data-page="product"]').click();panel=page.locator('.experiment-audit-panel');panel.wait_for();assert 'Candidato à revisão humana' in panel.inner_text();assert '8.000' in panel.inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');checks.append(f'{w}: full synthetic audit and responsive layout')
        panel.locator('#audit-missing').click();assert 'Bloqueado: desfechos ausentes' in panel.inner_text();assert '675' in panel.inner_text();assert '21,01' in panel.inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');panel.screenshot(path=str(R/'reports'/f'v010-experiment-audit-{w}.png'));checks.append(f'{w}: selective missingness and blocked decision')
        with page.expect_download() as dl:panel.locator('#audit-export').click()
        out=json.loads(dl.value.path().read_text());assert out==reference['missing'];assert 'units' not in out;checks.append(f'{w}: aggregate export exact, no unit IDs')
        small=json.loads(fixture.read_text());small['units']=small['units'][:100];upload={'name':'small.json','mimeType':'application/json','buffer':json.dumps(small).encode()}
        panel.locator('#audit-prior').fill(reference['full']['plan_sha256']);panel.locator('#audit-file').set_input_files(upload)
        if not page.evaluate('!!window.crypto.subtle'):
            page.wait_for_function("document.querySelector('#audit-status')?.innerText.includes('Web Crypto indisponível')");assert panel.locator('#audit-export').is_disabled();checks.append(f'{w}: missing Web Crypto fails closed')
            page.expose_function('testSha256',lambda values:list(hashlib.sha256(bytes(values)).digest()))
            page.evaluate("Object.defineProperty(window.crypto,'subtle',{value:{digest:async(alg,bytes)=>new Uint8Array(await window.testSha256(Array.from(bytes))).buffer}})")
            panel.locator('#audit-file').set_input_files(upload)
        page.wait_for_function("document.querySelector('#audit-status')?.innerText.includes('ARQUIVO LOCAL')",timeout=20000);assert 'Bloqueado: amostra insuficiente' in panel.inner_text();checks.append(f'{w}: browser upload workflow (SHA-256 bridge if insecure origin)')
        panel.locator('#audit-prior').fill('0'*64);assert panel.locator('#audit-export').is_disabled();panel.locator('#audit-file').set_input_files(upload);page.wait_for_function("document.querySelector('#audit-status')?.innerText.includes('plano divergente')",timeout=20000);assert 'Bloqueado: plano divergente' in panel.inner_text();checks.append(f'{w}: prior hash change invalidates previous export and blocks mismatch')
        panel.locator('#audit-file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{"schema":1}'});page.wait_for_function("document.querySelector('#audit-status')?.innerText.includes('Arquivo recusado')");assert panel.locator('#audit-export').is_disabled();checks.append(f'{w}: invalid upload does not preserve prior report')
        page.locator('nav a[data-page="market"]').click();assert 'Prontidão do coletor não verificada' in page.locator('#b3-quality').inner_text();assert page.locator('#b3-use').is_disabled();assert not errors,errors;checks.append(f'{w}: offline data readiness gate');page.close()
    browser.close()
print('\n'.join(checks));print(f'{len(checks)} targeted v0.10 checks passed.')
