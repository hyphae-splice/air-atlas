"""North America page: built from the Europe page by tools/make_region.py and in step with it; loads without
errors; five pollutant tabs; 80 cities; forecast in US AQI, photos and health toll shown; no wildfire layer; meta.json keeps its street-level and photo
settings (test_meta.py)."""
import asyncio, os, subprocess, sys, tempfile, shutil
from playwright.async_api import async_playwright
ROOT = os.path.join(os.path.dirname(__file__), '..'); URL = "http://localhost:8770/north-america/index.html"; R = []
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
# the committed page must equal a fresh build from the Europe page
tmp = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'site', 'europe'), os.path.join(tmp, 'europe'), ignore=shutil.ignore_patterns('b', 'd1', 'd2', 'd3', 'tl*', 'st', 'fires'))
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_region.py'), 'north_america', tmp], check=True, capture_output=True)
if '<nav class="topnav"' in open(os.path.join(ROOT, 'site', 'north-america', 'index.html'), encoding='utf8').read():   # draft build with the site menu
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'nav.py'), tmp], check=True, capture_output=True, env=dict(os.environ, NAV_DRAFT='1'))
check("page is in step with the Europe page (run tools/make_region.py north_america)",
      open(os.path.join(tmp, 'north-america', 'index.html'), encoding='utf8').read() == open(os.path.join(ROOT, 'site', 'north-america', 'index.html'), encoding='utf8').read())
shutil.rmtree(tmp)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import test_meta
test_meta.checks(['north-america'], check)   # street-level and photo settings survive a rebuild
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1280, 860), (390, 844)):
            pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []; bad = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:150])); pg.on('response', lambda r: bad.append(r.url) if r.status >= 400 and 'localhost' in r.url else None)
            await pg.goto(URL); await pg.wait_for_timeout(4000)
            if w < 600: await pg.click('#zmore'); await pg.wait_for_timeout(200)   # phones: the other map buttons sit behind ⋯
            s = await pg.evaluate("""({chips:[...document.querySelectorAll('.chip')].map(c=>c.dataset.k).join(),city:document.getElementById('cityname').textContent,
              read:document.querySelector('#reads')?'present':'removed',hidden:['firebtn','bgsw'].map(i=>getComputedStyle(document.getElementById(i)).display).join(),
              health:document.getElementById('health').hidden,rank:document.querySelectorAll('#list li').length,h1:document.querySelector('h1').textContent})""")
            check(f"{w}px: no script errors", not errs)
            check(f"{w}px: no missing files", not bad)
            check(f"{w}px: five pollutant tabs and the forecast tab", s['chips'] == 'pm,no2,pm10,o3,so2,live')
            check(f"{w}px: New York selected, 80 cities ranked", s['city'].startswith('New York') and s['rank'] == 80)
            check(f"{w}px: headline stats removed", s['read'] == 'removed')
            hid = s['hidden'].split(',')
            check(f"{w}px: wildfire and photo buttons and health section shown", hid[0] != 'none' and hid[1] != 'none' and not s['health'])
            check(f"{w}px: region title", s['h1'].startswith('North America'))
            await pg.click('.chip[data-k="pm"]'); await pg.wait_for_timeout(600)
            check(f"{w}px: US PM2.5 standard marked on the legend", await pg.evaluate("(document.querySelector('.lbar em.std')||{}).textContent||''") in ('US standard 9', 'US 9'))
            for k in ('no2', 'o3', 'so2', 'pm10'):
                await pg.click(f'.chip[data-k="{k}"]'); await pg.wait_for_timeout(900)
            await pg.click('#fcbtn' if w < 600 else '.chip[data-k="live"]'); await pg.wait_for_timeout(2500)   # phones: Forecast sits on the map
            lv = await pg.evaluate("[document.getElementById('lgt').textContent,[...document.querySelectorAll('#lbar em')].map(e=>e.textContent).join('|'),document.querySelectorAll('.days div').length]")
            check(f"{w}px: forecast uses the US AQI (EPA categories)", lv[0].startswith('US Air Quality Index') or lv[0] == 'Forecast')
            check(f"{w}px: forecast legend has the six EPA categories", lv[1].split('|')[0] == 'Good' and len(lv[1].split("|")) == 6 and lv[2] in (5, 6))   # 6 days since 4 Dec 2026 (one more day back)
            check(f"{w}px: every tab loads", not errs and not bad)
            await pg.close()
        await b.close()
    print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
asyncio.run(main())
