"""Exercise new replay and semantic benchmark panels, downloads and mobile layout."""
from pathlib import Path
import csv, io, json, os
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];html=(R/'index.html').read_text();checks=[]
with sync_playwright() as p:
    exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    for w,h in [(1440,1000),(390,844)]:
        page=browser.new_page(viewport={'width':w,'height':h});page.set_default_timeout(7000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
        page.locator('nav a[data-page="nefin"]').click();panel=page.locator('.protocol-replay-panel');assert '283 meses' in panel.inner_text();assert '139/272' in panel.inner_text();assert '10,65%' in panel.inner_text();assert '11,26%' in panel.inner_text();panel.locator('summary').click();assert panel.locator('tbody').last.locator('tr').count()==22;assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');checks.append(f'{w}: replay panel, calendar cohorts, expanded layout')
        with page.expect_download() as dl:page.locator('#protocol-replay-json').click()
        out=json.loads(dl.value.path().read_text());assert out==json.loads((R/'data/protocol-replay.json').read_text());checks.append(f'{w}: exact full replay JSON export')
        with page.expect_download() as dl:page.locator('#protocol-replay-csv').click()
        data=list(csv.DictReader(io.StringIO(dl.value.path().read_text())));assert len(data)==283;assert data[0]['period']=='2003-02' and data[-1]['period']=='2026-08';assert float(data[0]['risk'])==out['records'][0]['returns']['risk'];checks.append(f'{w}: exact 283-month CSV export')
        panel.locator('summary').click();panel.screenshot(path=str(R/'reports'/f'v09-replay-{w}.png'))
        page.locator('nav a[data-page="veritas"]').click();panel=page.locator('.veritas-quality-panel');assert '140/140' in panel.inner_text() and '41/81' in panel.inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');panel.screenshot(path=str(R/'reports'/f'v09-veritas-{w}.png'));checks.append(f'{w}: semantic quality comparison, layout')
        with page.expect_download() as dl:page.locator('#veritas-quality-export').click()
        assert json.loads(dl.value.path().read_text())==json.loads((R/'data/veritas-benchmark-summary.json').read_text());checks.append(f'{w}: exact evaluation summary export')
        for q in ['Lucro líquido Petrobras 2025 + 10','Lucro líquido Petrobras 2025 e Itaú','Lucro líquido Petrobras 3T26 ajustado']:
            page.locator('#q').fill(q);page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text(),q
        page.locator('#q').fill('Lucro líquido Petrobras 2025');page.locator('#question-form button').click();assert '110,1' in page.locator('#results').inner_text();assert not errors,errors;checks.append(f'{w}: malformed/ambiguous questions refused; valid answer retained');page.close()
    browser.close()
print('\n'.join(checks));print(f'{len(checks)} targeted v09 browser checks passed.')
