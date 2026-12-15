"""Targeted v0.7 browser integration; local set_content, not a hosted/iOS test."""
import json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]; html=(R/'index.html').read_text(); checks=[]
with sync_playwright() as p:
    exe=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=p.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox'])
    for w,h in [(1440,1000),(390,844)]:
        errors=[];page=browser.new_page(viewport={'width':w,'height':h});page.set_default_timeout(10000);page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html)
        def nav(route):
            page.locator(f'nav a[data-page="{route}"]').click();page.wait_for_selector('.shell.'+route);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),route
        def passed(what):checks.append(f'{w}px: {what}: PASS')
        nav('risk');panel=page.locator('.panel').filter(has=page.get_by_role('heading',name='Risk model validation',exact=True));assert 'Cauda insuficiente' in panel.inner_text();assert '5 / 124' in panel.inner_text();assert page.evaluate('current.risk.forecast_validation.stats.k')==5
        panel.scroll_into_view_if_needed();panel.screenshot(path=str(R/'reports'/f'v07-risk-validation-{w}.png'))
        with page.expect_download() as dl:page.locator('#export').click()
        r=json.loads(dl.value.path().read_text());assert r['release']==json.loads((R/'package.json').read_text())['version'] and len(r['forecast_validation']['test'])==124
        page.locator('#rk-conf').select_option('99');page.locator('#run').click();assert '1,2' in panel.inner_text();assert page.evaluate('current.risk.forecast_validation.confidence')==.99
        passed('risk model selection, chronological export and confidence change')
        nav('veritas');page.locator('#q').fill('Petrobras lucro líquido 3T26');page.locator('#as-of').fill('2026-11-09');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text()
        page.locator('#as-of').fill('2026-11-10');page.locator('#question-form button').click();assert '39,8' in page.locator('#results').inner_text();assert 'Corte: 2026-11-10' in page.locator('#results').inner_text();page.locator('#q').fill('Cotação PETR4');page.locator('#question-form button').click();assert 'ABSTAIN' in page.locator('#results').inner_text();page.locator('#as-of').fill('');page.locator('#question-form button').click();assert page.evaluate("window.EQUITIES.stocks.PETR4.price.toFixed(2).replace('.',',')") in page.locator('#results').inner_text()
        passed('as-of gate, date boundary and market history refusal')
        nav('product');assert 'Candidato à revisão humana' in page.locator('#sq-results').inner_text();page.locator('#sq-integrity').uncheck();page.locator('#sq-form button[type=submit]').click();assert 'Bloqueado: integridade' in page.locator('#sq-results').inner_text();page.locator('#sq-data').fill('nA,nB,cA,cB,gA,gB\n1,1,1,1,0,0');page.locator('#sq-form button[type=submit]').click();assert page.locator('#sq-export').is_disabled();assert 'fora do tamanho planejado' in page.locator('#sq-results').inner_text();page.locator('#sq-reset').click();assert 'Candidato à revisão humana' in page.locator('#sq-results').inner_text();with_export=page.locator('#sq-export');assert not with_export.is_disabled()
        with page.expect_download() as dl:with_export.click()
        exp=json.loads(dl.value.path().read_text());assert exp['kind']=='synthetic' and exp['results'][1]['decision']=='CANDIDATE_REVIEW'
        page.locator('.v7-sequential').screenshot(path=str(R/'reports'/f'v07-experiment-{w}.png'));passed('interim experiment integrity, invalid counts, reset and export')
        nav('desk');frag=page.locator('.panel').filter(has=page.get_by_role('heading',name='Fragilidade às probabilidades',exact=True));assert 'Massa mínima' in frag.inner_text();assert page.evaluate('current.desk.result.probabilityFragility.intervals.length')==6;frag.screenshot(path=str(R/'reports'/f'v07-valuation-{w}.png'));passed('valuation probability sensitivity')
        nav('execution');rob=page.locator('.panel').filter(has=page.get_by_role('heading',name='Robust policy research',exact=True));assert 'Gate simulado de conclusão atingido' in rob.inner_text();assert page.evaluate('current.execution.robust.holdout.length')==3;page.locator('#completion-target').fill('99');page.locator('#run').click();assert 'Nenhuma política robusta elegível' in rob.inner_text();assert page.evaluate('current.execution.robust.selected') is None
        page.locator('#completion-target').fill('95');page.locator('#run').click();rob.screenshot(path=str(R/'reports'/f'v07-execution-{w}.png'));passed('robust execution stress gates and infeasible mandate')
        assert not errors,errors;page.close()
    browser.close()
print('\n'.join(checks));print(f'{len(checks)} targeted checks; no uncaught JavaScript errors.')
