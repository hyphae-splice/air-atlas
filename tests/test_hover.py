import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1280,'height':900},device_scale_factor=2); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8769/index.html?debug'); await pg.wait_for_timeout(3500)
        await pg.evaluate("document.getElementById('mapbox').scrollIntoView({block:'center'})")
        await pg.evaluate("window.__dbg.setInd('no2')"); await pg.wait_for_timeout(1500)
        await pg.evaluate("window.__dbg.zoomTo(10,16.37,48.21)"); await pg.wait_for_timeout(1500)   # Vienna
        bx=await (await pg.query_selector('#mapbox')).bounding_box(); out=[]
        for kind in ('traffic','industrial','^urban background','^suburban background','^rural','openaq'):
            r=await pg.evaluate(f"""(()=>{{const p=curProj(),W=document.getElementById('mapbox').clientWidth,H=document.getElementById('mapbox').clientHeight;
              const K='{kind}';const L=stationsNow().filter(x=>K==='openaq'?x[4]==='openaq':(x[4]!=='openaq'&&new RegExp(K).test(x[3])));
              for(const s of L){{const q=p([s[1],s[0]]);if(q&&q[0]>40&&q[0]<W-80&&q[1]>90&&q[1]<H-150)return [q,s]}}return null}})()""")
            if not r: out.append((kind,'none in view')); continue
            (x,y),s=r; await pg.mouse.move(bx['x']+x,bx['y']+y); await pg.wait_for_timeout(250)
            t=await pg.evaluate("document.querySelector('.tip').innerText"); out.append((kind,t.replace('\n',' | ')))
            if kind=='traffic': await (await pg.query_selector('#mapbox')).screenshot(path='/home/claude/work/hover_traffic.png')
        # plain map hover: no error line
        await pg.mouse.move(bx['x']+bx['width']*0.3,bx['y']+bx['height']*0.6); await pg.wait_for_timeout(250)
        out.append(('map',(await pg.evaluate("document.querySelector('.tip').innerText")).replace('\n',' | ')))
        print(json.dumps(out,indent=0,ensure_ascii=False)); print('errors',errs); await b.close()
asyncio.run(main())
