"""Buttons and labels in other languages: picked from the browser language, remembered, English untouched.
Run against a local server: python3 -m http.server 8770 in site/, then python3 tests/test_i18n.py"""
import asyncio, json, sys
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = 0; bad = []
def chk(c, m):
    global ok
    if c: ok += 1
    else: bad.append(m)

for l in ('de', 'fr', 'es', 'it', 'pl'):
    j = json.load(open(f'site/i18n/{l}.json'))
    chk(len(j['s']) > 80 and len(j['p']) >= 10, f'{l}.json has strings and templates')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        ctx = await b.new_context(viewport={'width': 1280, 'height': 900}, locale='de-DE'); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(B + '/europe/#pm-2019'); await pg.wait_for_timeout(3500)
        chk(await pg.evaluate("document.documentElement.lang") == 'de', 'German picked from the browser')
        chk('Ozon' in await pg.evaluate("[...document.querySelectorAll('.chip')].map(c=>c.textContent).join()"), 'chips translated')
        chk((await pg.evaluate("document.querySelector('.read span').textContent")).startswith('Mittel aus'), 'stat template translated')
        chk(await pg.evaluate("document.querySelector('[aria-label=\"Vergrößern\"]')!==null"), 'aria-label translated')
        await pg.click('.chip[data-k="no2"]'); await pg.wait_for_timeout(1200)
        chk('NO₂' in await pg.evaluate("document.getElementById('ranktitle').textContent") and 'Städte' in await pg.evaluate("document.getElementById('ranktitle').textContent"), 'labels written later are translated')
        await pg.select_option('#lang', 'fr'); await pg.wait_for_timeout(3500)
        chk(await pg.evaluate("document.documentElement.lang") == 'fr' and await pg.evaluate("localStorage.getItem('lang')") == 'fr', 'choice switches and is remembered')
        await ctx.close()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 900}, locale='es-MX'); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(B + '/north-america/'); await pg.wait_for_timeout(3500)
        chk(await pg.evaluate("[...document.querySelectorAll('#lang option')].map(o=>o.value).join()") == 'en,es,fr', 'North America offers en, es, fr')
        chk(await pg.evaluate("document.documentElement.lang") == 'es', 'Spanish on North America')
        await ctx.close()
        ctx = await b.new_context(viewport={'width': 1280, 'height': 900}, locale='ja-JP'); pg = await ctx.new_page(); req = []
        pg.on('request', lambda r: req.append(r.url))
        await pg.goto(B + '/europe/'); await pg.wait_for_timeout(2500)
        chk(await pg.evaluate("document.documentElement.lang") == 'en' and not any('i18n' in u for u in req), 'unsupported language falls back to English with no extra download')
        chk(not errs, f'page errors {errs}')
        await b.close()
asyncio.run(main())
print(f'{ok}/{ok + len(bad)} checks passed'); [print('FAIL', m) for m in bad]; sys.exit(1 if bad else 0)
