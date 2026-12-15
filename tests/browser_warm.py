import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
R=Path(__file__).resolve().parents[1];html=(R/'index.html').read_text();routes='overview market desk risk atlas portfolio evidence nefin veritas product causal execution'.split();out=R/'reports/ui-warm';out.mkdir(parents=True,exist_ok=True);errs=[];tests=[]
with sync_playwright() as p:
 b=getattr(p,os.getenv('ENGINE','chromium')).launch(executable_path=os.getenv('CHROMIUM_PATH') if os.getenv('ENGINE','chromium')=='chromium' else None,headless=True)
 for w,h in [(1440,1000),(390,844),(320,800)]:
  page=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1);page.on('pageerror',lambda e:errs.append(str(e)));page.set_default_timeout(6000);page.set_content(html);page.wait_for_selector('.terminal-chart');page.wait_for_timeout(350)
  for name in routes:
   if name!='overview':page.locator(f'nav a[data-page="{name}"]').click();page.wait_for_selector(f'.shell.{name}')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(w,name,page.evaluate('document.documentElement.scrollWidth'))
   assert page.locator('.error').count()==0,(w,name,page.locator('.error').all_text_contents());tests.append((w,name))
   if name in ['overview','market','atlas','desk'] and w!=320:page.screenshot(path=str(out/f'{name}-{w}.png'),full_page=(name=='overview'))
  page.locator('nav a[data-page="overview"]').click()
  page.wait_for_selector('.terminal-chart')
  page.evaluate("Promise.all(document.getAnimations().filter(a=>a.effect.getComputedTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))")
  value=page.locator('.overview-chart-value strong')
  original=value.inner_text()
  period=page.locator('[data-overview-period="12"]')
  period.click()
  expect(period).to_have_attribute('aria-pressed','true')
  expect(page.locator('.overview-chart-foot span').last).to_have_text('2025-09 a 2026-08')
  expect(value).not_to_have_text(original)
  cash=page.locator('[data-overview-series="cash"]')
  cash.click()
  expect(cash).to_have_attribute('aria-pressed','true')
  expect(value).not_to_have_text(original)
  page.close()
 b.close()
assert not errs,errs
print('PASS',len(tests),'route and overflow checks across 3 viewports; range and strategy switching in all 3; no browser errors')
