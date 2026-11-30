"""Health toll chart: moving the pointer (or a finger, sideways) shows that year's estimate and range; leaving hides it."""
import asyncio
from playwright.async_api import async_playwright
URL = "http://localhost:8769/index.html"; R = []
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1280, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.getElementById('health').scrollIntoView()"); await pg.wait_for_timeout(2500)
        r = await (await pg.query_selector('#hsvg')).bounding_box(); lab = lambda: pg.evaluate("[...document.querySelectorAll('#hsvg text tspan')].map(t=>t.textContent).join('')")
        await pg.mouse.move(r['x'] + 2, r['y'] + r['height'] / 2); await pg.wait_for_timeout(150); a = await lab()
        await pg.mouse.move(r['x'] + r['width'] - 2, r['y'] + r['height'] / 2); await pg.wait_for_timeout(150); z = await lab()
        check("left edge shows the first year with its range", a.startswith('1990: ') and '–' in a)
        check("right edge shows the last year", z.split(':')[0].isdigit() and int(z.split(':')[0]) >= 2024)
        await pg.mouse.move(r['x'] + r['width'] / 2, r['y'] - 100); await pg.wait_for_timeout(150)
        check("leaving the chart hides the readout", await pg.evaluate("getComputedStyle(document.querySelector('#hsvg g')).display") == 'none')
        check("no script errors", not errs)
        await b.close()
    print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
asyncio.run(main())
