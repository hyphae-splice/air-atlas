"""Bug sweep (4 Dec 2026): both regions x six languages x desktop and phone. On each: every tab, the Forecast
controls (hour, NO2 switch, play), a city from the ranking, keyboard steps on the timeline, an address change and
the back button. Records script errors, failed requests (place search excluded: not reachable from the workspace),
freezes (the page not answering within 8 s), empty legend or big label, and visible English text that has a
translation (left untranslated).
    python3 tests/review_sweep.py [base] [region ...]"""
import asyncio, json, sys, os
from playwright.async_api import async_playwright
B = sys.argv[1].rstrip('/') if len(sys.argv) > 1 and sys.argv[1].startswith('http') else 'http://localhost:8770'
REGS = [a for a in sys.argv[1:] if not a.startswith('http')] or ['europe', 'north-america']
LANGS = ['en', 'de', 'fr', 'es', 'it', 'pl']
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')
TR = {l: json.load(open(os.path.join(SITE, 'i18n', f'{l}.json')))['s'] for l in LANGS if l != 'en'}
issues = []

async def alive(pg):
    try: return await asyncio.wait_for(pg.evaluate('1'), 8) == 1
    except Exception: return False

async def visible_texts(pg):
    return await pg.evaluate("""()=>{const out=new Set(),w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
      while((n=w.nextNode())){const t=n.nodeValue.trim();if(!t||t.length<3)continue;const e=n.parentElement;if(!e||e.closest('script,style,#lang,.links,.lic,.refs,ol'))continue;
       const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;const cs=getComputedStyle(e);if(cs.visibility==='hidden'||cs.display==='none')continue;out.add(t)}return [...out]}""")

async def run(b, reg, lang, w):
    tag = f'{reg} {lang} {w}px'; ctx = await b.new_context(viewport={'width': w, 'height': 900}, is_mobile=w < 600, has_touch=w < 600)
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('script: ' + str(e)[:160]))
    pg.on('console', lambda m: errs.append('console: ' + m.text[:160]) if m.type == 'error' and 'ERR_CONNECTION' not in m.text and 'photon' not in m.text else None)
    pg.on('requestfailed', lambda r: errs.append('request: ' + r.url[:120]) if 'photon.komoot' not in r.url and 'cloudflareinsights' not in r.url else None)
    def bad(m): issues.append(f'{tag}: {m}')
    q = '' if lang == 'en' else f'?lang={lang}'
    await pg.goto(f'{B}/{reg}/{q}'); await pg.wait_for_timeout(4500)
    untr = set()
    chips = await pg.evaluate("[...document.querySelectorAll('.chip[data-k]')].filter(c=>c.offsetParent).map(c=>c.dataset.k)")
    for k in chips:
        await pg.evaluate(f"document.querySelector('.chip[data-k={k}]').click()"); await pg.wait_for_timeout(2200)
        if not await alive(pg): bad(f'froze after the {k} tab'); await ctx.close(); return
        st = await pg.evaluate("[document.getElementById('lgt').textContent,document.getElementById('yearbig').textContent,getComputedStyle(document.getElementById('days')).display,getComputedStyle(document.getElementById('lvseg')).display]")
        if not st[0].strip() or not st[1].strip(): bad(f'{k}: empty legend or big label {st[:2]}')
        if k != 'live' and (st[2] != 'none' or st[3] != 'none'): bad(f'{k}: forecast-only parts visible ({st[2]}, {st[3]})')
        if lang != 'en':
            for t in await visible_texts(pg):
                if t in TR[lang] and TR[lang][t] != t: untr.add(t)
        if k == 'live':
            sc = pg.locator('#scalesvg'); await sc.scroll_into_view_if_needed(); bb = await sc.bounding_box()
            if bb: await pg.mouse.click(bb['x'] + bb['width'] * .45, bb['y'] + bb['height'] * .5); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.querySelector('#lvseg button[data-v=no2]').click()"); await pg.wait_for_timeout(1500)
            await pg.evaluate("document.getElementById('play').click()"); await pg.wait_for_timeout(1500); await pg.evaluate("document.getElementById('play').click()")
            if not await alive(pg): bad('froze in the Forecast controls'); await ctx.close(); return
            if lang != 'en':
                for t in await visible_texts(pg):
                    if t in TR[lang] and TR[lang][t] != t: untr.add(t)
            await pg.evaluate("document.querySelector('#lvseg button[data-v=eaqi]').click()")
    # a city from the ranking, keyboard steps, address and back
    await pg.evaluate("document.querySelector('.chip[data-k=no2]').click()"); await pg.wait_for_timeout(1500)
    r = await pg.evaluate("(()=>{const a=document.querySelector('#rank li, #rank button, .rank li');if(a){a.click();return a.textContent.trim().slice(0,30)}return null})()")
    await pg.wait_for_timeout(1500)
    if r is None: bad('no ranking list entry to click')
    await pg.focus('#yr'); [await pg.keyboard.press(k) for k in ('ArrowLeft', 'ArrowLeft', 'ArrowRight', 'Home', 'End')]; await pg.wait_for_timeout(800)
    await pg.evaluate("location.hash='#pm-2010'"); await pg.wait_for_timeout(1800); h1 = await pg.locator('#yearbig').inner_text()
    await pg.go_back(); await pg.wait_for_timeout(1800)
    if h1.strip() != '2010': bad(f'address #pm-2010 shows {h1!r}')
    if not await alive(pg): bad('froze after keyboard / back')
    if lang != 'en':
        for t in await visible_texts(pg):
            if t in TR[lang] and TR[lang][t] != t: untr.add(t)
    if untr: bad(f'untranslated: {sorted(untr)[:12]}')
    for e in dict.fromkeys(errs): bad(e)
    await ctx.close()

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg in REGS:
            for lang in LANGS:
                for w in (1400, 390):
                    try: await asyncio.wait_for(run(b, reg, lang, w), 150)
                    except Exception as e: issues.append(f'{reg} {lang} {w}px: sweep error {type(e).__name__} {str(e)[:120]}')
                    print(f'done {reg} {lang} {w}', flush=True)
        await b.close()
    print('\n'.join(['ISSUES:'] + issues) if issues else 'no issues'); sys.exit(1 if issues else 0)
asyncio.run(main())
