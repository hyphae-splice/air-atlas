"""100 m street-level NO2 for every year: zoomed in on a city window, each year from 2005 shows the 100 m layer,
earlier years fall back; values change from year to year; the extra windows (no city page) work too.
    python3 tests/test_d3years.py [base]"""
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import fixtures
import asyncio, sys
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = []
def chk(c, m, x=''): ok.append(bool(c)); print('PASS' if c else 'FAIL', m, x if not c else '')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg, city, lat, lon, extra in (('europe', 'london', 51.507, -0.128, ('Leeds', 53.7965, -1.5479)), ('north-america', 'chicago', 41.85, -87.65, None)):
            pg = await b.new_page(viewport={'width': 1200, 'height': 800}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            if 'localhost' in B: await fixtures.prepare(pg, '/home/claude/europe-air-map/site')   # street-level tiles kept only on the live site
            async def at(y, la, lo):
                await pg.goto(f'{B}/{reg}/?debug#no2-{y}-{city}~km=20'); await pg.wait_for_timeout(2500)
                await pg.evaluate(f'__dbg.zoomTo(30,{lo},{la})'); await pg.wait_for_timeout(3500)
                return (await pg.text_content('#res')).strip(), await pg.evaluate(f'pointVal({la},{lo})')
            ys = await pg.goto(f'{B}/{reg}/') and await pg.evaluate("fetch('meta.json').then(r=>r.json()).then(m=>m.d3.years)")
            chk(ys and ys[0] == 2005 and ys[-1] == 2025, f'{reg}: 100 m years 2005–2025', ys)
            vals = {}
            for y in (2005, 2012, 2024, 2025):
                r, v = await at(y, lat, lon); vals[y] = v
                chk('100 m' in r, f'{reg} {city} {y}: 100 m layer shown', r)
            chk(vals[2005] and vals[2024] and vals[2005] > vals[2024], f'{reg} {city}: NO2 lower in 2024 than 2005 at the centre', vals)
            r, _ = await at(2000, lat, lon); chk('100 m' not in r, f'{reg} {city} 2000: no 100 m layer before 2005', r)
            if extra:
                r, v = await at(2015, extra[1], extra[2]); chk('100 m' in r and v, f'{reg} {extra[0]} (extra window) 2015: 100 m layer', (r, v))
            chk(not errs, f'{reg}: no page errors', errs)
            await pg.close()
        await b.close()
    print(f'{sum(ok)}/{len(ok)} checks passed'); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
