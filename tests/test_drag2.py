import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8769/index.html?debug'
T="(()=>{const t=d3.zoomTransform(document.getElementById('mapbox'));return [t.x,t.y,t.k]})()"
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); R={}
        # desktop: flick, wheel focal point, button, click on map still selects
        pg=await b.new_page(viewport={'width':1280,'height':900}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(3500)
        bx=await (await pg.query_selector('#mapbox')).bounding_box(); cx,cy=bx['x']+bx['width']*.45,bx['y']+bx['height']*.55
        t0=await pg.evaluate(T); await pg.mouse.move(cx,cy); await pg.mouse.down()
        for i in range(1,6): await pg.mouse.move(cx+24*i,cy); await pg.wait_for_timeout(8)
        await pg.mouse.up(); await pg.wait_for_timeout(80); tm=await pg.evaluate(T); await pg.wait_for_timeout(1200); t1=await pg.evaluate(T)
        R['flick_desktop']={'during_release':round(tm[0]-t0[0]),'final':round(t1[0]-t0[0]),'dragged':120}
        # wheel zoom: the map point under the cursor must stay put
        await pg.evaluate("window.__dbg.zoomTo(1,10,50)"); await pg.wait_for_timeout(500)
        a=await pg.evaluate(T); px,py=cx-bx['x'],cy-bx['y']; wx,wy=(px-a[0])/a[2],(py-a[1])/a[2]
        await pg.mouse.move(cx,cy)
        for _ in range(3): await pg.mouse.wheel(0,-300); await pg.wait_for_timeout(120)
        await pg.wait_for_timeout(600); c=await pg.evaluate(T)
        R['wheel']={'k':round(c[2],2),'point_drift_px':round(abs(wx*c[2]+c[0]-px)+abs(wy*c[2]+c[1]-py),1)}
        bg0=await pg.evaluate("document.getElementById('bgsw').dataset.bg"); await pg.click('#bgsw'); await pg.wait_for_timeout(400)
        R['bg_button']=[bg0,await pg.evaluate("document.getElementById('bgsw').dataset.bg"),await pg.evaluate("document.getElementById('bgsw').title")]
        k0=(await pg.evaluate(T))[2]; await pg.click('#zin'); await pg.wait_for_timeout(500); R['zoom_in_button']=round((await pg.evaluate(T))[2]/k0,2)
        R['errors']=errs; await pg.close()
        # phone: pinch zoom with two fingers + flick
        ctx=await b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=3); pg=await ctx.new_page(); cdp=await ctx.new_cdp_session(pg)
        await pg.goto(URL); await pg.wait_for_timeout(3500); await pg.evaluate("document.getElementById('map').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
        bx=await (await pg.query_selector('#mapbox')).bounding_box(); cx,cy=bx['x']+bx['width']/2,bx['y']+bx['height']/2
        a=await pg.evaluate(T)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':cx-30,'y':cy,'id':1},{'x':cx+30,'y':cy,'id':2}]})
        for i in range(1,16): await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':cx-30-4*i,'y':cy,'id':1},{'x':cx+30+4*i,'y':cy,'id':2}]}); await pg.wait_for_timeout(16)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); await pg.wait_for_timeout(800); c=await pg.evaluate(T)
        R['pinch_phone']={'zoom_factor':round(c[2]/a[2],2),'expected':2.0}
        t0=await pg.evaluate(T)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':cx,'y':cy}]})
        for i in range(1,6): await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':cx-20*i,'y':cy}]}); await pg.wait_for_timeout(8)
        await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); await pg.wait_for_timeout(1200); t1=await pg.evaluate(T)
        R['flick_phone']={'final':round(t1[0]-t0[0]),'dragged':-100}
        # page still scrolls when swiping outside the map
        y0=await pg.evaluate('scrollY'); await pg.mouse.wheel(0,400); await pg.wait_for_timeout(300); R['page_scroll_outside_map']=await pg.evaluate('scrollY')!=y0
        print(json.dumps(R,indent=1)); await b.close()
asyncio.run(main())
