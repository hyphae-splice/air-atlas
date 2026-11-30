import asyncio, json, random
from playwright.async_api import async_playwright
random.seed(4)
async def run(b,name,opt):
    ctx=await b.new_context(**opt); pg=await ctx.new_page(); errs=[]; cons=[]; bad=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200])); pg.on('console',lambda m: cons.append(m.text[:160]) if m.type=='error' else None)
    pg.on('response',lambda r: bad.append(f'{r.status} {r.url[-60:]}') if r.status>=400 and 'localhost' in r.url else None)
    await pg.goto('http://localhost:8769/index.html?debug'); await pg.wait_for_timeout(4000)
    await pg.evaluate("document.getElementById('mapbox').scrollIntoView({block:'center'})")
    tabs=['pm','no2','pm10','o3','so2','live']; steps=[]
    for i in range(40):
        a=random.choice(['tab','year','fire','cmp','fs','bg','zoom','city','play','hover','share'])
        try:
            if a=='tab':
                k=random.choice(tabs)
                if not await pg.evaluate("!!document.querySelector('.main.fs')"): await pg.click(f'.chip[data-k="{k}"]'); steps.append(k)   # full screen covers the chips
            elif a=='year':
                await pg.focus('#yr'); await pg.keyboard.press(random.choice(['ArrowLeft','ArrowRight','Home','End']))
            elif a=='fire': await pg.click('#firebtn')
            elif a=='cmp':
                steps.append('cmp')
                if await pg.is_visible('#cmpbtn'): await pg.click('#cmpbtn')
            elif a=='fs': await pg.click('#fsb'); steps.append('fs')
            elif a=='bg': await pg.click('#bgsw')
            elif a=='zoom': await pg.evaluate(f"window.__dbg.zoomTo({random.choice([1,3,8,20,70])},{random.uniform(-8,30)},{random.uniform(38,60)})")
            elif a=='city':
                el=await pg.query_selector('#list li')
                if el and await el.is_visible(): await el.click()   # hidden in full screen
            elif a=='play': await pg.click('#play'); await pg.wait_for_timeout(700); await pg.click('#play')
            elif a=='hover':
                bx=await (await pg.query_selector('#mapbox')).bounding_box(); await pg.mouse.move(bx['x']+bx['width']*random.random(),bx['y']+bx['height']*random.random())
            elif a=='share': await pg.click('#sharebtn'); await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(250)
        except Exception as e: errs.append(f'step {a} after {steps[-3:]}: {str(e)[:700]}')
        if await pg.evaluate("!!document.querySelector('.main.fs')") and random.random()<.3: await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(1500)
    st=await pg.evaluate("({hash:location.hash,cmpVisible:!document.getElementById('cmpbar').hidden,ind:document.querySelector('.chip[aria-pressed=true]')?.dataset.k,yearbig:document.getElementById('yearbig').textContent})")
    await ctx.close(); return {'errors':errs,'console':cons[:6],'http_errors':sorted(set(bad))[:8],'end_state':st}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); R={}
        R['desktop']=await run(b,'d',dict(viewport={'width':1280,'height':900}))
        R['phone']=await run(b,'p',dict(viewport={'width':390,'height':844},has_touch=True,is_mobile=True))
        R['dark']=await run(b,'k',dict(viewport={'width':1280,'height':900},color_scheme='dark'))
        print(json.dumps(R,indent=1,ensure_ascii=False)); await b.close()
asyncio.run(main())
