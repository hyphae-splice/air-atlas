"""Deepest zoom is about 5 m per screen pixel on laptop and phone; NO2 legend ticks are plain numbers with the WHO
guideline marked; northern cities get basemap tiles and labels.   python3 tests/test_zoom.py [base]"""
import asyncio, math, sys, re, collections
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = []
def chk(c, m, x=''): ok.append(bool(c)); print('PASS' if c else 'FAIL', m, '' if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg, lat in (('europe', 51.5), ('north-america', 41.9)):
            for w in (1280, 390):
                pg = await b.new_page(viewport={'width': w, 'height': 800})
                await pg.goto(f'{B}/{reg}/?debug#no2-2024'); await pg.wait_for_timeout(2500)
                lg = await pg.evaluate("[...document.querySelectorAll('em')].map(e=>e.textContent).filter(t=>/\\d/.test(t)).slice(0,4)")
                chk(lg == (['WHO 10', '20', '30', '40'] if w > 600 else ['10', '20', '30', '40']), f'{reg} {w}px: legend ticks', lg)
                for _ in range(16): await pg.click('#zin'); await pg.wait_for_timeout(100)
                await pg.wait_for_timeout(600); mpp = 111320 * math.cos(math.radians(lat)) / await pg.evaluate('__dbg.ppd()')
                chk(mpp < 7, f'{reg} {w}px: deepest zoom {mpp:.1f} m per pixel', mpp); await pg.close()
        pg = await b.new_page(viewport={'width': 1100, 'height': 900}); urls = []
        pg.on('request', lambda r: urls.append(r.url) if 'cartocdn' in r.url and 'only_labels' in r.url else None)
        await pg.goto(f'{B}/europe/cities/moscow/'); await pg.wait_for_timeout(6000)
        chk(len(urls) > 0, 'Moscow city map loads basemap labels', len(urls))
        await b.close()
    print(f'{sum(ok)}/{len(ok)} checks passed'); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
