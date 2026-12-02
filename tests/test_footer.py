"""Every region page ends at its footer (no blank space below it), also after the lazy sections have loaded.
    python3 tests/test_footer.py [base]"""
import asyncio, sys
from playwright.async_api import async_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8770'
ok = []
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg in ('europe', 'north-america'):
            for w in (1280, 390):
                pg = await b.new_page(viewport={'width': w, 'height': 800})
                await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(3500)
                await pg.evaluate('window.scrollTo(0,document.body.scrollHeight)'); await pg.wait_for_timeout(2500)
                h, f = await pg.evaluate("[document.documentElement.scrollHeight, Math.round(document.querySelector('footer').getBoundingClientRect().bottom+scrollY)]")
                ok.append(h - f <= 2); print('PASS' if ok[-1] else 'FAIL', f'{reg} {w}px: page ends at the footer', '' if ok[-1] else (h, f))
                await pg.close()
        await b.close()
    print(f'{sum(ok)}/{len(ok)} checks passed'); sys.exit(0 if all(ok) else 1)
asyncio.run(main())
