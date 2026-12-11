"""GPU colouring (WebGL 2) gives the same picture as the JavaScript path.

Each view is drawn twice, with ?gpu=0 (JavaScript, rasterRows) and ?gpu=1 (forced GPU: headless Chromium has software
WebGL, which the page otherwise leaves off), and the map area is compared pixel by pixel. Rounding differs a little
between the two (32-bit floats on the GPU), so a pixel may land on the neighbouring colour step: allowed are up to 0.2 %
of pixels differing at all and up to 20 pixels differing by more than a faint shade (sum of RGB differences > 6);
none may differ by more than 30. Views cover the whole map, a city with 1 km tiles, 100 m street-level windows, the split
view, another pollutant and North America. Also checks that, without ?gpu=1, software WebGL is not used.

python3 tests/test_gpu.py [base url, default http://localhost:8770]
"""
import asyncio, io, os, sys
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fixtures

B = next((a for a in sys.argv[1:] if a.startswith('http')), 'http://localhost:8770').rstrip('/')
SITE = '/home/claude/europe-air-map/site'
VIEWS = [('/europe/', '#no2-2024'), ('/europe/', '#pm-2010-paris'), ('/europe/', '#no2-2024-milan~v=45.47,9.19,30'),
         ('/europe/', '#no2-2024-milan~v=45.47,9.19,30~cmp=2005'), ('/europe/', '#pm10-2015-krakow~v=50.06,19.94,12'),
         ('/north-america/', '#no2-2024-newyork~v=40.71,-74.0,30')]
R = []
def check(n, ok, info=''): R.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + n + (f'  [{info}]' if info else ''), flush=True)


async def shot(b, url):
    pg = await b.new_page(viewport={'width': 1200, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:150]))
    await fixtures.prepare(pg, SITE)
    await pg.goto(url); await pg.wait_for_timeout(9000)
    png = await (await pg.query_selector('#mapbox')).screenshot(); used = await pg.evaluate("typeof GPUC!=='undefined'&&!!GPUC")
    await pg.close(); return np.asarray(Image.open(io.BytesIO(png)).convert('RGB')).astype(int), errs, used


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for path, h in VIEWS:
            a, e1, _ = await shot(b, f'{B}{path}?gpu=0{h}'); g, e2, used = await shot(b, f'{B}{path}?gpu=1{h}')
            d = np.abs(a - g).sum(2); n0, n6, n30 = int((d > 0).sum()), int((d > 6).sum()), int((d > 30).sum())
            check(f'{path}{h}: GPU matches JavaScript', used and not e1 and not e2 and n0 <= d.size * .002 and n6 <= 20 and n30 == 0,
                  f'differing {n0} px, >6: {n6}, >30: {n30}; errors {e1 + e2}; gpu on {used}')
        _, _, used = await shot(b, f'{B}/europe/#no2-2024')
        check('software WebGL is left off unless forced', not used)
        await b.close()
    print(f'{sum(R)}/{len(R)} checks passed'); sys.exit(0 if all(R) else 1)

asyncio.run(main())
