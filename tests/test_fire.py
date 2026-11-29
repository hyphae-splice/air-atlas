import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1280,'height':900},device_scale_factor=1); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8769/index.html?debug#pm-2022~fire'); await pg.wait_for_timeout(5000)
        await pg.evaluate("document.getElementById('mapbox').scrollIntoView({block:'center'})")
        r={'pressed':await pg.evaluate("document.getElementById('firebtn').getAttribute('aria-pressed')"),'note':await pg.evaluate("document.getElementById('firenote').innerText"),'hash':await pg.evaluate('location.hash')}
        await pg.evaluate("window.__dbg.zoomTo(4,-7.5,40.5)"); await pg.wait_for_timeout(2500)   # Portugal / Spain 2022
        await (await pg.query_selector('#mapbox')).screenshot(path='/home/claude/work/fire_2022.png')
        # hover a burned cell
        hov=await pg.evaluate("""(()=>{const p=curProj(),F=window.__dbg.fires(),rows=F.FIREY[2022],g=F.FIREH.grid;rows.sort((a,b)=>b[2]-a[2]);for(const [rr,c,v] of rows){const xy=p([g.lon0+(c+.5)*g.d,g.lat0+(rr+.5)*g.d]);if(xy&&xy[0]>60&&xy[1]>100&&xy[0]<1000&&xy[1]<600)return xy}return null})()""")
        bx=await (await pg.query_selector('#mapbox')).bounding_box()
        if hov: await pg.mouse.move(bx['x']+hov[0],bx['y']+hov[1]); await pg.wait_for_timeout(300); r['hover']=(await pg.evaluate("document.querySelector('.tip').innerText")).replace('\n',' | ')
        # Today tab with active fires
        await pg.click('.chip[data-k="live"]'); await pg.wait_for_timeout(4000); r['live_note']=await pg.evaluate("document.getElementById('firenote').innerText")
        await pg.evaluate("window.__dbg.zoomTo(1.6,10,45)"); await pg.wait_for_timeout(1500)
        await (await pg.query_selector('#mapbox')).screenshot(path='/home/claude/work/fire_live.png')
        await pg.click('#firebtn'); await pg.wait_for_timeout(300); r['off_hash']=await pg.evaluate('location.hash'); r['errors']=errs
        print(json.dumps(r,indent=1,ensure_ascii=False)); await b.close()
asyncio.run(main())
