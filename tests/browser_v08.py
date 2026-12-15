"""Targeted browser regression for receipt and precise query math."""
from pathlib import Path
import json,os
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];html=(R/'index.html').read_text();checks=[]
with sync_playwright() as p:
    exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    for w,h in [(1440,1000),(390,844)]:
        errors=[];page=browser.new_page(viewport={'width':w,'height':h});page.set_default_timeout(7000);page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
        def nav(route):
            page.locator(f'nav a[data-page="{route}"]').click();page.wait_for_selector('.shell.'+route);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),route
        nav('nefin');panel=page.locator('.prospective-panel');assert 'REGISTRO CONGELADO' in panel.inner_text();assert 'Aguardando histórico' in panel.inner_text();assert '2026-11' in panel.inner_text();assert panel.locator('.prospective-month').count()==12;assert '0/12' in panel.inner_text();panel.screenshot(path=str(R/'reports'/f'v08-prospective-{w}.png'));checks.append(f'{w}: locked initial protocol, no fictional forecasts, responsive timeline')
        with page.expect_download() as dl:page.locator('#prospective-export').click()
        receipt=json.loads(dl.value.path().read_text());assert receipt['events']==json.loads((R/'data/prospective-registration.json').read_text())['events'];assert len(receipt['events'])==1;assert receipt['events'][0]['kind']=='INIT';assert receipt['status']['summary'] is None
        page.locator('#prospective-refresh').click();assert 'Exibindo apenas o recibo original' in page.locator('#prospective-service-status').inner_text();checks.append(f'{w}: offline refresh explicitly falls back to original receipt; exact export')
        nav('veritas');page.locator('#q').fill('FCO / Capex Petrobras 2025');page.locator('#question-form button').click();assert '177,15%' in page.locator('#results').inner_text();page.locator('#q').fill('Capex / FCO Petrobras 2025');page.locator('#question-form button').click();assert '56,45%' in page.locator('#results').inner_text();page.locator('#q').fill('lucro líquido Petrobras 2024');page.locator('#as-of').fill('2025-02-25');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text();page.locator('#as-of').fill('2025-02-26');page.locator('#question-form button').click();assert '36,6' in page.locator('#results').inner_text();page.locator('#q').fill('lucro líquido Petrobras 2025 em milhões');page.locator('#as-of').fill('');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text();checks.append(f'{w}: noncommutative ratios, publication boundary, unsupported scale')
        assert not errors,errors;page.close()
    browser.close()
print('\n'.join(checks));print(f'{len(checks)} targeted browser checks passed.')
