"""Loading in pieces (15 Dec 2026): the 5-10 km detail comes as 10 degree tiles for the view, and monitoring stations
as the station list plus the year on screen.

- Zooming into Milan on PM10 fetches tiles only (no whole-region image), under 100 kB, and the detail label says 10 km.
- The tiled picture is filled in: no hole where a tile should be (the pixel at the view centre has colour).
- The first visit fetches st/no2/s.json and st/no2/<year>.json, not st/no2.json; changing the year fetches that year.
- A tile drawn with ?gpu=1 matches ?gpu=0 (the GPU texture is updated as tiles arrive).
python3 tests/test_tiles.py [base url, default http://localhost:8770]
"""
import io, sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

B = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770').rstrip('/')
R = []
def check(name, ok): R.append(ok); print(('PASS ' if ok else 'FAIL ') + name)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    shots = {}
    for gpu in ('0', '1'):
        pg = b.new_page(viewport={'width': 1200, 'height': 800}); req = []
        pg.on('requestfinished', lambda r: req.append(r))
        pg.goto(f'{B}/europe/?gpu={gpu}#pm10-2019-milan'); pg.wait_for_timeout(3000)
        for _ in range(4): pg.click('#zin'); pg.wait_for_timeout(300)
        pg.wait_for_timeout(4000)
        d1 = [r for r in req if '/d1/' in r.url]
        shots[gpu] = np.array(Image.open(io.BytesIO(pg.locator('#map').screenshot())).convert('RGB')).astype(int)
        if gpu == '0':
            check('zoomed PM10 fetches tiles only', bool(d1) and all('/d1/pm10/' in r.url for r in d1))
            kb = sum(r.sizes()['responseBodySize'] for r in d1 if '/2019/' in r.url) / 1e3
            check(f'the view\'s tiles are small ({kb:.0f} kB < 100)', 0 < kb < 100)
            check('detail label says 10 km', '10 km' in pg.text_content('#res'))
            c = shots[gpu][shots[gpu].shape[0] // 2 + 40, shots[gpu].shape[1] // 2 + 40]
            check('the view centre is coloured', not (abs(c[0] - c[1]) < 6 and abs(c[1] - c[2]) < 6))
        pg.close()
    d = np.abs(shots['0'] - shots['1']).max(2)
    check(f'GPU matches JavaScript on tiles ({(d > 30).sum()} pixels far apart)', (d > 30).sum() == 0)

    pg = b.new_page(viewport={'width': 1440, 'height': 900}); st = []
    pg.on('requestfinished', lambda r: st.append(r.url.split('/europe/')[-1]) if '/st/' in r.url else None)
    pg.goto(f'{B}/europe/#no2-2024-paris'); pg.wait_for_timeout(3500)
    check('first visit: station list and one year', sorted(st) == ['st/no2/2024.json', 'st/no2/s.json'])
    pg.goto(f'{B}/europe/#no2-2016-paris'); pg.wait_for_timeout(2500)
    check('another year fetches that year', 'st/no2/2016.json' in st)
    b.close()

print(f'{sum(R)}/{len(R)} checks passed'); sys.exit(0 if all(R) else 1)
