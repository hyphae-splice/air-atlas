"""City pages: the region map is embedded (?embed) and shown straight away, framed on the city, at full content width;
there is no "About this map" text below it; the embedded page shows only the map, on the standard background.
python3 tests/test_explore.py   (repo site served on :8770)"""
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import fixtures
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
        for w, h in ((1440, 900), (390, 844)):
            for u, frag in (('/europe/cities/paris/', 'no2-2025-paris~km=20'), ('/north-america/cities/chicago/', 'no2-2025-chicago~km=20')):
                pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []; badr = []
                await fixtures.prepare(pg, '/home/claude/europe-air-map/site')   # street-level tiles from the image host
                pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('response', lambda r: badr.append(r.url) if r.status >= 400 else None)
                await pg.goto(B + u); await pg.wait_for_timeout(1000)
                await (await pg.query_selector('.xpf')).scroll_into_view_if_needed()
                try: await pg.wait_for_selector('.xpf.on', timeout=20000)
                except Exception: pass
                await pg.wait_for_timeout(3000); f = await pg.query_selector('.xpf iframe')
                chk(f is not None and (await f.get_attribute('src')).endswith('?embed#' + frag), f'{w} {u}: map embedded once the page has loaded ({frag})')
                chk(await pg.evaluate("getComputedStyle(document.querySelector('.xpl')).opacity") == '0', f'{w} {u}: loading card gone once the map has drawn')
                chk(not await pg.query_selector('.xpgo'), f'{w} {u}: no "Explore" screen in front of it')
                bb = await f.bounding_box(); cw = await pg.evaluate("(m=>m.clientWidth-parseFloat(getComputedStyle(m).paddingLeft)-parseFloat(getComputedStyle(m).paddingRight))(document.querySelector('main'))")
                chk(bb['width'] >= cw - 2 and bb['height'] >= 400, f'{w} {u}: map fills the content width ({bb["width"]:.0f} of {cw:.0f}) and is {bb["height"]:.0f} px tall')
                fr = next(x for x in pg.frames if x != pg.main_frame)
                vis = await fr.evaluate("['sitebar','mast'].map(id=>{const e=document.getElementById(id)||document.querySelector('.'+id);return e?getComputedStyle(e).display:'none'})")
                chk(vis == ['none', 'none'], f'{w} {u}: embedded page shows only the map ({vis})')
                chk(await fr.evaluate("!!document.querySelector('.embfull')"), f'{w} {u}: link to the full map inside the embed')
                chk(await pg.query_selector('details.smd') is None and 'About this map' not in await pg.inner_text('main'), f'{w} {u}: no "About this map" section')
                chk(await fr.evaluate("document.getElementById('bgsw').dataset.bg") == 'std', f'{w} {u}: embedded map opens on the standard background')
                chk(await fr.evaluate("getComputedStyle(document.getElementById('yearbig')).display") == 'none', f'{w} {u}: no year label on the embedded map')
                chk(await fr.evaluate("getComputedStyle(document.getElementById('res')).display") == 'none', f'{w} {u}: no resolution label on the embedded map')
                btns = await pg.evaluate("[...document.querySelectorAll('.btns a')].map(a=>a.textContent)")
                chk(btns == ['Download CSV'] and await pg.evaluate("(()=>{const p=document.querySelector('.btns').previousElementSibling;return p.tagName==='DETAILS'||p.classList.contains('loclinks')})()"), f'{w} {u}: only the CSV button, at the bottom after "Show all years" and the local links ({btns})')
                await pg.click('main details summary'); await pg.wait_for_timeout(300)
                first = lambda: pg.evaluate("document.querySelector('table.sortable tbody tr td').textContent")
                y0 = await first(); await pg.click('table.sortable th:first-child button'); await pg.wait_for_timeout(200); y1 = await first()
                chk(y0 > y1, f'{w} {u}: year table sorts by clicking a heading ({y0} -> {y1})')
                await pg.click('table.sortable th:nth-child(3) button'); await pg.wait_for_timeout(200)
                v = await pg.evaluate("[...document.querySelectorAll('table.sortable tbody tr')].map(r=>r.cells[2].dataset.v).filter(x=>x!=='').map(Number)")
                chk(v == sorted(v, reverse=True), f'{w} {u}: a pollutant column sorts highest first')
                chk(not errs and not badr, f'{w} {u}: no errors or missing files {errs[:2]} {badr[:2]}')
                await pg.close()
        pg = await b.new_page(); await pg.goto(B + '/europe/cities/'); await pg.wait_for_timeout(800)
        btns = await pg.evaluate("[...document.querySelectorAll('.btns a')].map(a=>a.textContent)")
        chk(btns == ['Download all cities (CSV)'] and await pg.evaluate("document.querySelector('.btns').previousElementSibling.classList.contains('tw')"), f'city list: only the CSV button, below the table ({btns})')
        await b.close()
    print(f'{ok}/{ok + len(bad)} checks passed')

asyncio.run(main())
