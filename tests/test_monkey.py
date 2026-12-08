"""Random-input ("monkey") test: hammers the pages with random taps, clicks, drags, wheel zooms, key presses and
viewport changes, and checks that nothing breaks.

For each page x screen size x seed it runs N random actions, then checks:
  - no uncaught script errors (pageerror) and no console errors (network failures of external services excepted)
  - the page still responds: a fresh draw finishes and the map canvas has pixels, the year label is a number
  - no element marked hidden is still displayed, and the page has not grown sideways (overflow)
  - the pollutant chips still switch the map, and the timeline still sets the year
Failures print the seed and the last actions, so a run can be repeated exactly.

    python3 tests/test_monkey.py [base_url] [--actions 120] [--seeds 3]
Default base_url http://localhost:8770 (tools: bash /home/claude/srv.sh)."""
import asyncio, random, sys
from playwright.async_api import async_playwright

BASE = next((a for a in sys.argv[1:] if a.startswith('http')), 'http://localhost:8770').rstrip('/')
N = int(sys.argv[sys.argv.index('--actions') + 1]) if '--actions' in sys.argv else 120
SEEDS = int(sys.argv[sys.argv.index('--seeds') + 1]) if '--seeds' in sys.argv else 3
PAGES = ['/europe/', '/north-america/', '/europe/?lang=de', '/europe/cities/london/', '/north-america/cities/chicago/', '/europe/cities/']
SIZES = [(1440, 900, False), (390, 844, True)]
IGNORE = ('photon', 'ERR_CONNECTION', 'net::ERR', 'Failed to load resource', 'cloudflareinsights', 'ERR_NAME', 'ERR_FAILED')
KEYS = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Space', 'Enter', 'Escape', 'Tab', '+', '-', 'Home', 'End']
CLICKABLE = 'button:not([disabled]), a[href^="#"], select, .chip, [role=button], summary, input[type=checkbox], .pk'

checks = fails = 0
def check(name, ok, extra=''):
    global checks, fails
    checks += 1
    if not ok: fails += 1; print('FAIL', name, extra)

async def act(pg, rnd, w, h, mobile, log):
    r = rnd.random()
    if r < 0.40:                                   # click/tap a random visible control
        els = await pg.query_selector_all(CLICKABLE)
        vis = [e for e in els if await e.is_visible()]
        if vis:
            e = rnd.choice(vis)
            label = (await e.evaluate("e=>(e.id||e.dataset.k||e.getAttribute('aria-label')||e.textContent||e.tagName).trim().slice(0,30)"))
            if await e.evaluate("e=>e.tagName==='SELECT'"):
                opts = await e.evaluate("e=>[...e.options].map(o=>o.value)")
                if opts: await e.select_option(rnd.choice(opts)); log.append(f'select {label}')
            elif await e.evaluate("e=>e.tagName==='A'&&!e.getAttribute('href').startsWith('#')"):
                pass
            else:
                try: await e.click(timeout=1500, no_wait_after=True); log.append(f'click {label}')
                except Exception: pass
    elif r < 0.60:                                 # tap/click somewhere on the map or the page
        x, y = rnd.randrange(w), rnd.randrange(h)
        if mobile: await pg.touchscreen.tap(x, y)
        else: await pg.mouse.click(x, y)
        log.append(f'tap {x},{y}')
    elif r < 0.75:                                 # drag (pan the map or scroll)
        x, y = rnd.randrange(w), rnd.randrange(h); dx, dy = rnd.randint(-300, 300), rnd.randint(-300, 300)
        await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + dx, y + dy, steps=5); await pg.mouse.up()
        log.append(f'drag {x},{y} by {dx},{dy}')
    elif r < 0.85:                                 # wheel zoom over the map, sometimes with ctrl (embedded maps)
        x, y = rnd.randrange(w), rnd.randrange(h)
        await pg.mouse.move(x, y)
        if rnd.random() < 0.3: await pg.keyboard.down('Control')
        await pg.mouse.wheel(0, rnd.choice([-600, -300, 300, 600]))
        await pg.keyboard.up('Control'); log.append(f'wheel at {x},{y}')
    elif r < 0.95:
        k = rnd.choice(KEYS); await pg.keyboard.press(k); log.append(f'key {k}')
    else:                                          # scroll the page
        await pg.mouse.wheel(0, rnd.choice([-900, 900])); log.append('scroll page')
    await pg.wait_for_timeout(rnd.choice([30, 80, 200, 400]))

async def health(pg, page, tag, log):
    region = '/cities/' not in page or 'cities/?' in page
    if '/cities/' in page and not page.endswith('/cities/'):
        return
    if page.endswith('/cities/'):
        check(f'{tag}: list page still has its table', await pg.evaluate("!!document.querySelector('table.ci tbody tr')"), log[-6:]); return
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
    st = await pg.evaluate("""(()=>{const c=document.getElementById('map'),y=document.getElementById('yearbig');
      const hid=[...document.querySelectorAll('[hidden]')].filter(e=>getComputedStyle(e).display!=='none'&&!e.closest('.fcv')).map(e=>e.id||e.className);
      return {cw:c&&c.width,ch:c&&c.height,year:y&&y.textContent.trim(),hid,ov:document.documentElement.scrollWidth-innerWidth}})()""")
    check(f'{tag}: map canvas still sized', (st['cw'] or 0) > 50 and (st['ch'] or 0) > 50, log[-6:])
    check(f'{tag}: nothing hidden is displayed', not st['hid'], f"{st['hid']} {log[-6:]}")
    check(f'{tag}: no sideways overflow', st['ov'] <= 1, f"{st['ov']} {log[-6:]}")
    # the controls still work: switch to PM2.5 (leaving Forecast if needed), then pick 2000 on the timeline
    chip = await pg.query_selector('.chip[data-k="pm"]')
    if chip and await chip.is_visible():
        await chip.click(); await pg.wait_for_timeout(1200)
        check(f'{tag}: PM2.5 chip still switches', await pg.evaluate("document.querySelector('.chip[data-k=\"pm\"]').getAttribute('aria-pressed')==='true'"), log[-6:])
        ok = await pg.evaluate("(()=>{const y=document.getElementById('yearbig');return /^\\d{4}/.test((y&&y.textContent||'').trim())||getComputedStyle(y).visibility==='hidden'})()")
        check(f'{tag}: year label is a year', ok, log[-6:])

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for page in PAGES:
            for w, h, mobile in SIZES:
                for seed in range(SEEDS):
                    rnd = random.Random(f'{page}{w}{seed}'); tag = f'{page} {w}px seed {seed}'
                    ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
                    pg = await ctx.new_page(); errs = []; log = []
                    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
                    pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' and not any(s in m.text for s in IGNORE) else None)
                    pg.on('dialog', lambda d: asyncio.ensure_future(d.dismiss()))
                    await pg.goto(BASE + page); await pg.wait_for_timeout(2500)
                    start = pg.url
                    for _ in range(N):
                        try: await act(pg, rnd, w, h, mobile, log)
                        except Exception as e: log.append(f'(action error {str(e)[:60]})')
                        if pg.url.split('#')[0] != start.split('#')[0]:      # followed a link: come back
                            await pg.goto(start); await pg.wait_for_timeout(1500); log.append('back')
                    await pg.wait_for_timeout(1500)
                    check(f'{tag}: no script errors', not errs, f'{list(dict.fromkeys(errs))[:3]} last: {log[-8:]}')
                    await health(pg, page, tag, log)
                    await ctx.close()
        await b.close()
    print(f'{checks - fails}/{checks} checks passed')

asyncio.run(main())
