"""North America: emissions panel, wildfire layer (burned area and active fires) and WHO line descriptions.
Run against a local server: python3 -m http.server 8770 in site/, then python3 tests/test_na_panels.py"""
import asyncio, json, sys
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = 0; bad = []
def chk(c, m):
    global ok
    if c: ok += 1
    else: bad.append(m)

# data files in the format the page reads
for y in (2001, 2023, 2025):
    a = json.load(open(f'site/north-america/fires/{y}.json'))
    chk(isinstance(a, list) and a and not isinstance(a[0], list) and len(a) % 3 == 0, f'fires/{y}.json is a flat list of triples')
c = json.load(open('site/north-america/ceds.json'))
chk(set(c['c']) == {'US', 'CA', 'MX'} and len(c['sectors']) == 7, 'ceds.json has US, CA, MX and seven sectors')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        pg = await b.new_page(viewport={'width': 1440, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(B + '/north-america/#pm-2023-calgary'); await pg.wait_for_timeout(3000)
        await pg.evaluate("document.getElementById('emis').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(1200)
        chk(await pg.evaluate("!document.getElementById('emis').hidden && document.querySelectorAll('#emsvg path').length>=7"), 'emissions chart drawn')
        chk('Canada' in await pg.evaluate("document.getElementById('emtitle').textContent"), 'emissions title names Canada')
        bx = await (await pg.query_selector('#emsvg')).bounding_box()
        await pg.mouse.move(bx['x'] + bx['width'] * .5, bx['y'] + 30); await pg.wait_for_timeout(200)
        chk('%' in await pg.evaluate("document.getElementById('emtip').innerText"), 'emissions hover shows shares')
        await pg.evaluate("window.scrollTo(0,0)")
        await pg.click('#firebtn'); await pg.wait_for_timeout(2500)
        chk('Burned land in 2023' in await pg.evaluate("document.getElementById('firenote').textContent"), 'burned-area note')
        t = await pg.evaluate("[...document.querySelectorAll('#scalesvg text.whol title')].map(x=>x.textContent)")
        chk(any(x.startswith('WHO air quality guideline') for x in t) and any('interim target' in x for x in t), 'WHO line descriptions')
        chk(not errs, f'page errors {errs}')
        await b.close()
asyncio.run(main())
print(f'{ok}/{ok + len(bad)} checks passed'); [print('FAIL', m) for m in bad]; sys.exit(1 if bad else 0)
