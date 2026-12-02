"""Station history: clicking a monitoring station opens its full yearly record; Escape and switching pollutant close it.
Also checks that the station files hold one value per station per year."""
import asyncio, json, os, collections
from playwright.async_api import async_playwright
URL = "http://localhost:8769/index.html?debug#pm-2025"; R = []   # PM2.5: the station checks use its monitors
ST = os.environ.get('ST_DIR', '/home/claude/site5/st')
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
for k in ('pm', 'pm10', 'no2', 'o3', 'so2'):
    d = json.load(open(f'{ST}/{k}.json'))
    check(f"{k}: one value per station per year", all(max(collections.Counter(i for i, _ in v).values(), default=1) == 1 for v in d['v'].values()))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1280, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        await pg.evaluate("document.getElementById('mapbox').scrollIntoView({block:'center'})")
        await pg.evaluate("__dbg.zoomTo(8,4.35,50.85)"); await pg.wait_for_timeout(2500)   # Brussels
        cands = await pg.evaluate("""(()=>{const p=curProj(),bx=document.getElementById('mapbox');return stationsNow().map(s=>p([s[1],s[0]])).filter(xy=>xy&&xy[0]>40&&xy[1]>60&&xy[0]<bx.clientWidth-80&&xy[1]<bx.clientHeight-140)})()""")
        r = await (await pg.query_selector('#map')).bounding_box(); tip = ''; opened = False
        for xy in cands[:20]:
            await pg.mouse.move(r['x'] + xy[0], r['y'] + xy[1]); await pg.wait_for_timeout(150)
            tip = await pg.evaluate("document.querySelector('.tip').innerText")
            await pg.mouse.click(r['x'] + xy[0], r['y'] + xy[1]); await pg.wait_for_timeout(350)
            if not await pg.evaluate("document.getElementById('pcard').hidden"): opened = True; break
        check("station tooltip says it can be clicked", 'full record' in tip)
        check("clicking a station opens its history", opened)
        txt = await pg.evaluate("document.getElementById('pcard').innerText")
        check("card names the data source and year count", 'data:' in txt.lower() and 'of data' in txt.lower())
        check("card has a chart with one point per year", await pg.evaluate("(()=>{const c=[...document.querySelectorAll('#pcard svg circle')].map(c=>c.getAttribute('cx'));return c.length>0&&new Set(c).size===c.length})()"))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
        check("Escape closes it", await pg.evaluate("document.getElementById('pcard').hidden"))
        await pg.evaluate("(()=>{const s=__dbg.stdata('pm');openStation(s.s.length-1)})()")
        await pg.click('.chip[data-k="no2"]'); await pg.wait_for_timeout(600)
        check("switching pollutant closes it", await pg.evaluate("document.getElementById('pcard').hidden"))
        check("no script errors", not errs)
        await b.close()
    print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
asyncio.run(main())
