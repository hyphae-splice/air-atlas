"""Page scrolling: wheel on desktop, finger drags on a phone (the map and timeline must not trap the page),
and the timeline on touch: a vertical swipe scrolls without changing the year, a tap or sideways slide picks years."""
import asyncio
from playwright.async_api import async_playwright
URL = "http://localhost:8769/index.html"; R = []
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
async def drag(cdp, x, y0, y1, x1=None, steps=12):
    x1 = x if x1 is None else x1
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y0}]})
    for i in range(1, steps + 1):
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x + (x1 - x) * i / steps, 'y': y0 + (y1 - y0) * i / steps}]}); await asyncio.sleep(0.016)
    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1280, 'height': 860}); await pg.goto(URL); await pg.wait_for_timeout(3000)
        await pg.mouse.move(640, 150)
        for i in range(80): await pg.mouse.wheel(0, 400); await pg.wait_for_timeout(25)
        await pg.wait_for_timeout(600)
        check("desktop: the wheel reaches the bottom of the page", await pg.evaluate('scrollY+innerHeight>=document.documentElement.scrollHeight-2'))
        await pg.close()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True); pg = await ctx.new_page()
        await pg.goto(URL); await pg.wait_for_timeout(3500); cdp = await ctx.new_cdp_session(pg)
        n = 0
        while n < 80:
            r = await (await pg.query_selector('#mapbox')).bounding_box(); top, bot = r['y'], r['y'] + r['height']
            y = 700 if bot < 650 else (top - 20 if top > 140 else (800 if bot < 790 else None))
            if y is None: break
            await drag(cdp, 195, y, max(y - 500, 5)); await pg.wait_for_timeout(200); n += 1
            if await pg.evaluate('scrollY+innerHeight>=document.documentElement.scrollHeight-2'): break
        check("phone: finger drags off the map reach the bottom of the page", await pg.evaluate('scrollY+innerHeight>=document.documentElement.scrollHeight-2'))
        yr = lambda: pg.evaluate("document.getElementById('yearbig').textContent")
        await pg.evaluate("document.getElementById('scale').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        r = await (await pg.query_selector('#scalesvg')).bounding_box(); y = r['y'] + r['height'] / 2; y0 = await yr(); s0 = await pg.evaluate('scrollY')
        await drag(cdp, r['x'] + r['width'] * .3, y, y - 250); await pg.wait_for_timeout(500)
        check("phone: a vertical swipe on the timeline scrolls the page", await pg.evaluate('scrollY') - s0 > 100)
        check("phone: ... and leaves the year alone", await yr() == y0)
        await pg.evaluate("document.getElementById('scale').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(400)
        r = await (await pg.query_selector('#scalesvg')).bounding_box(); y = r['y'] + r['height'] / 2
        await drag(cdp, r['x'] + r['width'] * .2, y, y, steps=1); await pg.wait_for_timeout(400); a = await yr()
        check("phone: a tap on the timeline picks a year", a != y0)
        await drag(cdp, r['x'] + r['width'] * .2, y, y + 2, x1=r['x'] + r['width'] * .9, steps=14); await pg.wait_for_timeout(400)
        check("phone: a sideways slide scrubs the years", await yr() not in (a, None) and int(await yr()) > int(a))
        await b.close()
    print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
asyncio.run(main())
