"""City pages: the poster opens the embedded region map (?embed) in place, framed on the city; the embedded page shows only
the map. python3 tests/test_explore.py   (repo site served on :8770)"""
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
                await pg.goto(B + u); await pg.wait_for_timeout(1200)
                a = await pg.query_selector('.xpgo')
                chk(a is not None and (await a.get_attribute('href')).endswith('#' + frag), f'{w} {u}: poster links to the full map ({frag})')
                await a.click(); await pg.wait_for_timeout(8000)
                f = await pg.query_selector('iframe.xpf')
                chk(f is not None and '?embed#' in (await f.get_attribute('src')), f'{w} {u}: embedded map opens in place')
                bb = await f.bounding_box(); cw = await pg.evaluate("(m=>m.clientWidth-parseFloat(getComputedStyle(m).paddingLeft)-parseFloat(getComputedStyle(m).paddingRight))(document.querySelector('main'))")
                chk(bb['width'] >= cw - 2 and bb['height'] >= 400, f'{w} {u}: map fills the content width ({bb["width"]:.0f} of {cw}) and is {bb["height"]:.0f} px tall')
                fr = next(x for x in pg.frames if x != pg.main_frame)
                vis = await fr.evaluate("['sitebar','mast'].map(id=>{const e=document.getElementById(id)||document.querySelector('.'+id);return e?getComputedStyle(e).display:'none'})")
                chk(vis == ['none', 'none'], f'{w} {u}: embedded page shows only the map ({vis})')
                chk(await fr.evaluate("!!document.querySelector('.embfull')"), f'{w} {u}: link to the full map inside the embed')
                chk(await pg.evaluate("document.querySelector('figure.xp').classList.contains('live') && getComputedStyle(document.querySelector('.xpz')).display!=='none'"), f'{w} {u}: caption switches to zoom help')
                chk(not errs and not badr, f'{w} {u}: no errors or missing files {errs[:2]} {badr[:2]}')
                await pg.close()
        await b.close()
    print(f'{ok}/{ok + len(bad)} checks passed')

asyncio.run(main())
