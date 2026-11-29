import asyncio, sys, json
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8769/index.html?debug'
DEV = [('desktop-mouse', dict(viewport={'width':1280,'height':900})),
       ('iphone-touch', dict(viewport={'width':390,'height':844}, has_touch=True, is_mobile=True, device_scale_factor=3)),
       ('android-touch', dict(viewport={'width':412,'height':915}, has_touch=True, is_mobile=True, device_scale_factor=2.6)),
       ('ipad-touch', dict(viewport={'width':820,'height':1180}, has_touch=True, is_mobile=True, device_scale_factor=2)),
       ('laptop-trackpad', dict(viewport={'width':1440,'height':900}))]
T = "(()=>{const t=d3.zoomTransform(document.getElementById('map'));return [t.x,t.y,t.k]})()"
async def drag_mouse(pg, x, y, dx, dy, steps=25):
    await pg.mouse.move(x, y); await pg.mouse.down()
    for i in range(1, steps+1): await pg.mouse.move(x+dx*i/steps, y+dy*i/steps); await pg.wait_for_timeout(16)
    await pg.mouse.up()
async def drag_touch(pg, cdp, x, y, dx, dy, steps=25):
    await cdp.send('Input.dispatchTouchEvent', {'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    for i in range(1, steps+1):
        await cdp.send('Input.dispatchTouchEvent', {'type':'touchMove','touchPoints':[{'x':x+dx*i/steps,'y':y+dy*i/steps}]}); await pg.wait_for_timeout(16)
    await cdp.send('Input.dispatchTouchEvent', {'type':'touchEnd','touchPoints':[]})
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); res = {}
        for name, opt in DEV:
            ctx = await b.new_context(**opt); pg = await ctx.new_page(); cdp = await ctx.new_cdp_session(pg)
            await pg.goto(URL); await pg.wait_for_timeout(3500)
            box = await (await pg.query_selector('#map')).bounding_box()
            await pg.evaluate("document.getElementById('map').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
            box = await (await pg.query_selector('#map')).bounding_box()
            cx, cy = box['x']+box['width']*.45, box['y']+box['height']*.55
            out = []
            for k in (1, 6):   # at full view and zoomed in
                if k > 1: await pg.evaluate(f"window.__dbg&&window.__dbg.zoomTo({k},10,50)"); await pg.wait_for_timeout(800)
                t0 = await pg.evaluate(T)
                if 'touch' in name: await drag_touch(pg, cdp, cx, cy, 120, 60)
                else: await drag_mouse(pg, cx, cy, 120, 60)
                await pg.wait_for_timeout(700); t1 = await pg.evaluate(T)
                out.append({'k':k,'moved':[round(t1[0]-t0[0]),round(t1[1]-t0[1])],'want':[120,60]})
            res[name] = out; await ctx.close()
        print(json.dumps(res)); await b.close()
asyncio.run(main())
