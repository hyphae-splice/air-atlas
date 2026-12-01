"""airatlas.cc/ picks the region by browser time zone (or the last region chosen with the region buttons);
the time-lapse hides monitor squares and keeps city dots; North America's health list defaults to states and
ends level with the chart. python3 tests/test_tz_play.py   (repo site served on :8770)"""
import asyncio
from playwright.async_api import async_playwright
B = 'http://localhost:8770'
ok = 0; bad = []
def chk(c, m):
    global ok
    if c: ok += 1; print('PASS', m)
    else: bad.append(m); print('FAIL', m)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for tz, want in (('America/Chicago', 'north-america'), ('America/Mexico_City', 'north-america'), ('America/Toronto', 'north-america'),
                         ('Europe/London', 'europe'), ('Asia/Tokyo', 'europe')):
            c = await b.new_context(timezone_id=tz); pg = await c.new_page()
            await pg.goto(B + '/'); await pg.wait_for_url(f'**/{want}/**', timeout=15000)
            chk(f'/{want}/' in pg.url, f'{tz} opens {want}'); await c.close()
        c = await b.new_context(timezone_id='America/Chicago'); pg = await c.new_page()
        await pg.goto(B + '/?x=1#no2-2019'); await pg.wait_for_url('**/north-america/**')
        chk(pg.url.endswith('/north-america/?x=1#no2-2019'), 'query and hash carried over')
        await pg.wait_for_timeout(2000); await pg.click('nav.regions a[href="/europe/"]'); await pg.wait_for_url('**/europe/**')
        await pg.goto(B + '/'); await pg.wait_for_url('**/europe/**')
        chk('/europe/' in pg.url, 'region chosen with the buttons is remembered over the time zone')
        await c.close()

        errs = []
        c = await b.new_context(viewport={'width': 1280, 'height': 900}); pg = await c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(B + '/europe/#no2-2000'); await pg.wait_for_timeout(4000)
        n0 = await pg.evaluate('stationsNow().length')
        await pg.click('#play'); await pg.wait_for_timeout(1500)
        chk(await pg.get_attribute('#play','aria-label') == 'Pause' and await pg.evaluate('stationsNow().length') == 0 and n0 > 0, f'monitors hidden while playing ({n0} before)')
        await pg.click('#play'); await pg.wait_for_timeout(800)
        chk(await pg.get_attribute('#play','aria-label') == 'Play' and await pg.evaluate('stationsNow().length > 0'), 'monitors back on pause')
        chk(not errs, f'no script errors {errs[:2]}')

        pg2 = await c.new_page(); await pg2.goto(B + '/north-america/'); await pg2.wait_for_timeout(2000)
        el = await pg2.query_selector('.hgrid'); await el.scroll_into_view_if_needed(); await pg2.wait_for_timeout(3000)
        chk(await pg2.evaluate("document.querySelector('#hlev [aria-pressed=true]').dataset.l") == 'r', 'states & provinces is the default')
        chk(await pg2.evaluate("!document.getElementById('hbnote')"), 'no note under the list')
        d = await pg2.evaluate("""(()=>{const b=document.getElementById('hbars'),l=b.closest('.hgrid').firstElementChild;
            return Math.max(...[...l.children].map(e=>e.offsetParent?e.getBoundingClientRect().bottom:0))-b.getBoundingClientRect().bottom})()""")
        chk(abs(d) < 3, f'list ends level with the chart column ({d:.1f} px)')
        await c.close(); await b.close()
    print(f'{ok}/{ok + len(bad)} checks passed')

asyncio.run(main())
