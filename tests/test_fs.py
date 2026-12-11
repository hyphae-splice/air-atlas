import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8769/index.html?debug'
DEV=[('desktop',dict(viewport={'width':1440,'height':900})),('laptop',dict(viewport={'width':1280,'height':720})),
     ('iphone',dict(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=3)),
     ('android',dict(viewport={'width':412,'height':915},has_touch=True,is_mobile=True,device_scale_factor=2.6)),
     ('ipad',dict(viewport={'width':820,'height':1180},has_touch=True,is_mobile=True,device_scale_factor=2))]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); R={}
        for name,opt in DEV:
            ctx=await b.new_context(**opt); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            if name=='iphone': await pg.add_init_script("Element.prototype.requestFullscreen=undefined;Element.prototype.webkitRequestFullscreen=undefined")
            await pg.goto(URL); await pg.wait_for_timeout(3500)
            r={'reads':await pg.evaluate("[...document.querySelectorAll('#reads .read')].map(e=>e.innerText.replace(/\\n/g,' | '))")}
            r['map_h_before']=round((await (await pg.query_selector('#mapbox')).bounding_box())['height'])
            (await pg.click('#zmore') if not await pg.is_visible('#fsb') and await pg.is_visible('#zmore') else None); await pg.wait_for_timeout(200); await pg.click('#fsb');   # phones: map buttons sit behind ⋯ await pg.wait_for_timeout(1200)
            bb=await (await pg.query_selector('#mapbox')).bounding_box()
            r['fs']=await pg.evaluate("[document.querySelector('.main').classList.contains('fs'),!!document.fullscreenElement]")
            r['map_in_fs']=[round(bb['width']),round(bb['height'])]
            r['side_visible']=await pg.evaluate("getComputedStyle(document.querySelector('.side')).display!=='none'")
            await pg.screenshot(path=f'/home/claude/work/fs_{name}.png')
            # drag still 1:1 in full screen
            T="(()=>{const t=d3.zoomTransform(document.getElementById('mapbox'));return [t.x,t.y]})()"
            t0=await pg.evaluate(T); x,y=bb['x']+bb['width']*.3,bb['y']+bb['height']*.4
            await pg.mouse.move(x,y);await pg.mouse.down()
            for i in range(1,21): await pg.mouse.move(x+4*i,y+2*i); await pg.wait_for_timeout(20)
            await pg.mouse.up(); await pg.wait_for_timeout(900); t1=await pg.evaluate(T); r['drag_fs']=[round(t1[0]-t0[0]),round(t1[1]-t0[1])]
            await pg.click('#sidetog'); await pg.wait_for_timeout(300); r['side_after_toggle']=await pg.evaluate("getComputedStyle(document.querySelector('.side')).display!=='none'")
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(900)
            r['after_esc']=await pg.evaluate("[document.querySelector('.main').classList.contains('fs'),!!document.fullscreenElement,document.documentElement.classList.contains('fs-lock')]")
            r['map_h_after']=round((await (await pg.query_selector('#mapbox')).bounding_box())['height'])
            r['errors']=errs; R[name]=r; await ctx.close()
        print(json.dumps(R,indent=1,ensure_ascii=False)); await b.close()
asyncio.run(main())
