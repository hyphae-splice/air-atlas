import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); R={}
        for name,opt in (('desktop',dict(viewport={'width':1280,'height':900})),('phone',dict(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=3))):
            ctx=await b.new_context(accept_downloads=True,permissions=['clipboard-read','clipboard-write'],**opt); pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto('http://localhost:8769/index.html?debug#no2-2024'); await pg.wait_for_timeout(4000)
            await pg.evaluate("document.getElementById('mapbox').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(300)
            r={}
            if name == 'phone': await pg.click('#zmore'); await pg.wait_for_timeout(200)   # phones: behind ⋯
            await pg.click('#splitbtn'); await pg.wait_for_timeout(1500)
            r['cmp_hash']=await pg.evaluate('location.hash'); r['bar_visible']=await pg.evaluate("!document.getElementById('cmpbar').hidden")
            h=await (await pg.query_selector('.cmph')).bounding_box(); bx=await (await pg.query_selector('#mapbox')).bounding_box()
            await pg.mouse.move(h['x']+18,h['y']+18); await pg.mouse.down(); await pg.mouse.move(bx['x']+bx['width']*0.7,h['y']+18,steps=8); await pg.mouse.up(); await pg.wait_for_timeout(600)
            r['divider_at']=round(await pg.evaluate("parseFloat(document.getElementById('cmpbar').style.left)/document.getElementById('mapbox').clientWidth"),2)
            T="(()=>{const t=d3.zoomTransform(document.getElementById('mapbox'));return [t.x,t.y]})()"; r['map_moved_by_divider']=await pg.evaluate(T)
            await (await pg.query_selector('#mapbox')).screenshot(path=f'/home/claude/work/cmp_{name}.png')
            await pg.select_option('#cmpsel','2005'); await pg.wait_for_timeout(800); r['cmp_after_select']=await pg.evaluate('location.hash')
            await pg.click('#sharebtn'); await pg.wait_for_timeout(200); r['menu_open']=await pg.evaluate("!document.getElementById('sharemenu').hidden")
            await pg.click('#sharemenu [data-a=copy]'); await pg.wait_for_timeout(400)
            try: r['copied']=await pg.evaluate('navigator.clipboard.readText()')
            except Exception as e: r['copied']='n/a '+str(e)[:40]
            await pg.click('#sharebtn'); await pg.wait_for_timeout(200)
            async with pg.expect_download(timeout=15000) as dl: await pg.click('#sharemenu [data-a=png]')
            d=await dl.value; path=f'/home/claude/work/share_{name}.png'; await d.save_as(path); r['png']=d.suggested_filename
            # open the copied link in a new page: view restored?
            if r['copied'].startswith('http'):
                p2=await ctx.new_page(); await p2.goto(r['copied'].replace('index.html','index.html?debug') if '?debug' not in r['copied'] else r['copied']); await p2.wait_for_timeout(4000)
                r['reopened_hash']=await p2.evaluate('location.hash'); r['reopened_cmp']=await p2.evaluate("!document.getElementById('cmpbar').hidden"); r['reopened_zoom']=round(await p2.evaluate("d3.zoomTransform(document.getElementById('mapbox')).k"),2)
            r['errors']=errs; R[name]=r; await ctx.close()
        print(json.dumps(R,indent=1,ensure_ascii=False)); await b.close()
asyncio.run(main())
