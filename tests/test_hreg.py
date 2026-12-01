"""North America health chart: Countries / States & provinces switch; Europe has none."""
import asyncio, sys
from playwright.async_api import async_playwright
B=sys.argv[1] if len(sys.argv)>1 else 'http://localhost:8770'
ok=0; bad=[]
def chk(c,m):
    global ok
    if c: ok+=1
    else: bad.append(m)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        pg=await b.new_page(viewport={'width':1280,'height':900}); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(B+'/north-america/#pm-2019'); await pg.wait_for_timeout(2500)
        await pg.evaluate("document.getElementById('health').scrollIntoView()"); await pg.wait_for_timeout(2500)
        chk(await pg.evaluate("!!document.getElementById('hlev')"),'switch present')
        n0=await pg.evaluate("document.querySelectorAll('#hbars div').length"); chk(n0>80,f'states & provinces by default ({n0})')
        await pg.click('#hlev button[data-l="r"]'); await pg.wait_for_timeout(300)
        n=await pg.evaluate("document.querySelectorAll('#hbars div').length"); chk(n>80,f'regions listed ({n})')
        chk(await pg.evaluate("document.getElementById('hbars').classList.contains('long')"),'scroll list')
        chk(await pg.evaluate("!document.getElementById('hbnote')"),'no note under the list (removed 1 Dec 2026)')
        chk(await pg.evaluate("document.querySelector('#hlev button[data-l=\"r\"]').getAttribute('aria-pressed')")=='true','aria-pressed')
        await pg.click('#hsp button[data-s="no2"]')
        await pg.wait_for_timeout(300)
        chk(await pg.evaluate("document.querySelectorAll('#hbars div').length")>80,'level kept on pollutant switch')
        await pg.click('#hlev button[data-l="c"]'); await pg.wait_for_timeout(300)
        chk(await pg.evaluate("document.querySelectorAll('#hbars div').length")==3,'back to countries')
        e=await b.new_page(viewport={'width':1280,'height':900}); e.on('pageerror',lambda x:errs.append(str(x)))
        await e.goto(B+'/europe/'); await e.wait_for_timeout(2500); await e.evaluate("document.getElementById('health').scrollIntoView()"); await e.wait_for_timeout(2500)
        chk(not await e.evaluate("!!document.getElementById('hlev')"),'no switch on Europe')
        chk(not errs,f'errors {errs}')
        await b.close()
asyncio.run(main())
print(f'{ok} ok'); [print('FAIL',m) for m in bad]; sys.exit(1 if bad else 0)
