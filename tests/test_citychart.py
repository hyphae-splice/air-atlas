"""Side-panel city chart: hover previews a year (line, dot and text) without changing the map; leaving restores the
map's year; a click and the arrow keys change the map year. Also: the Europe health chart has its source note and the
policy card's source sits under "What studies found".   python3 tests/test_citychart.py [base]"""
import asyncio, sys
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = []
def chk(c, m, x=''): ok.append(bool(c)); print('PASS' if c else 'FAIL', m, '' if c else x)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg, city in (('europe', 'london'), ('north-america', 'chicago')):
            pg = await b.new_page(viewport={'width': 1280, 'height': 900}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'{B}/{reg}/#no2-2024-{city}'); await pg.wait_for_timeout(3500)
            r = await pg.eval_on_selector('#citysvg', 'e=>{const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]}')
            x = await pg.evaluate("(()=>{const s=document.getElementById('citysvg');return s.getBoundingClientRect().left+s._c.xS(2010)})()")
            await pg.mouse.move(x, r[1] + r[3] / 2); await pg.wait_for_timeout(300)
            sub = await pg.text_content('#citysub'); yb = await pg.text_content('#yearbig')
            chk(sub.startswith('2010') and yb.strip() == '2024', f'{reg}: hover previews 2010, map stays on 2024', (sub[:30], yb))
            await pg.mouse.move(r[0] + r[2] / 2, r[1] - 80); await pg.wait_for_timeout(300)
            chk((await pg.text_content('#citysub')).startswith('2024'), f'{reg}: leaving the chart shows the map year again')
            await pg.mouse.click(x, r[1] + r[3] / 2); await pg.wait_for_timeout(800)
            chk((await pg.text_content('#yearbig')).strip() == '2010', f'{reg}: click selects 2010 on the map')
            await pg.focus('#citysvg'); await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(400)
            chk((await pg.text_content('#yearbig')).strip() == '2011', f'{reg}: → steps to the next year')
            await pg.evaluate("document.getElementById('hsvg').scrollIntoView()"); await pg.wait_for_timeout(2500)
            hn = await pg.text_content('#hnote'); chk(hn.startswith('Baseline death rates'), f'{reg}: health chart source note', hn)
            chk(not errs, f'{reg}: no page errors', errs); await pg.close()
        pg = await b.new_page(viewport={'width': 1280, 'height': 900})
        await pg.goto(f'{B}/europe/?debug'); await pg.wait_for_timeout(3000)
        await pg.evaluate("__dbg.openPol(__dbg.pols()[0])"); await pg.wait_for_timeout(800)
        order = await pg.evaluate("[...document.querySelectorAll('#pcard > p, #pcard > div')].map(e=>e.className||e.tagName)")
        chk('psrc' in order and ('px' not in order or order.index('psrc') < order.index('px')), 'policy card: source before "Our monitors"', order)
        await b.close()
    print(f'{sum(ok)}/{len(ok)} checks passed'); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
