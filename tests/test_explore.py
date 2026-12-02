"""City pages: the region map is embedded (?embed) and shown straight away, framed on the city, at full content width;
"About this map" is a closed dropdown below it; the embedded page shows only the map.
python3 tests/test_explore.py   (repo site served on :8770)"""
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
            for u, frag in (('/europe/cities/paris/', 'no2-2024-paris~km=20'), ('/north-america/cities/chicago/', 'no2-2025-chicago~km=40')):
                pg = await b.new_page(viewport={'width': w, 'height': h}); errs = []; badr = []
                pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('response', lambda r: badr.append(r.url) if r.status >= 400 else None)
                await pg.goto(B + u); await pg.wait_for_timeout(1000)
                f = await pg.query_selector('iframe.xpf'); await f.scroll_into_view_if_needed(); await pg.wait_for_timeout(8000)
                chk(f is not None and (await f.get_attribute('src')).endswith('?embed#' + frag), f'{w} {u}: map embedded straight away ({frag})')
                chk(not await pg.query_selector('.xpgo'), f'{w} {u}: no "Explore" screen in front of it')
                bb = await f.bounding_box(); cw = await pg.evaluate("(m=>m.clientWidth-parseFloat(getComputedStyle(m).paddingLeft)-parseFloat(getComputedStyle(m).paddingRight))(document.querySelector('main'))")
                chk(bb['width'] >= cw - 2 and bb['height'] >= 400, f'{w} {u}: map fills the content width ({bb["width"]:.0f} of {cw:.0f}) and is {bb["height"]:.0f} px tall')
                fr = next(x for x in pg.frames if x != pg.main_frame)
                vis = await fr.evaluate("['sitebar','mast'].map(id=>{const e=document.getElementById(id)||document.querySelector('.'+id);return e?getComputedStyle(e).display:'none'})")
                chk(vis == ['none', 'none'], f'{w} {u}: embedded page shows only the map ({vis})')
                chk(await fr.evaluate("!!document.querySelector('.embfull')"), f'{w} {u}: link to the full map inside the embed')
                d = await pg.query_selector('details.smd')
                chk(d is not None and not await d.evaluate('e=>e.open') and (await d.inner_text()).strip().startswith('About this map'), f'{w} {u}: "About this map" dropdown, closed')
                await pg.click('details.smd summary'); await pg.wait_for_timeout(300)
                chk('Zoom with' in await d.inner_text(), f'{w} {u}: dropdown opens with the explanation')
                chk(not errs and not badr, f'{w} {u}: no errors or missing files {errs[:2]} {badr[:2]}')
                await pg.close()
        await b.close()
    print(f'{ok}/{ok + len(bad)} checks passed')

asyncio.run(main())
