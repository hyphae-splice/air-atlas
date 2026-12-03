"""Forecast tab: named "Forecast", day labels follow the visitor's own date, #live opens on today,
and a link to a forecast day keeps its offset from today.
python3 tests/test_forecast.py [base]   (repo site served on :8770 by default)"""
import asyncio, sys, datetime
from zoneinfo import ZoneInfo
from playwright.async_api import async_playwright
B = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://localhost:8770'
ok = 0; bad = []
def chk(c, m):
    global ok
    if c: ok += 1; print('PASS', m)
    else: bad.append(m); print('FAIL', m)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for reg, tz in (('europe', 'Europe/London'), ('north-america', 'America/Los_Angeles')):
            c = await b.new_context(timezone_id=tz, viewport={'width': 1440, 'height': 900}); pg = await c.new_page()
            today = datetime.datetime.now(ZoneInfo(tz)).date()
            await pg.goto(f'{B}/{reg}/#live'); await pg.wait_for_timeout(5000)
            chips = await pg.locator('button').all_inner_texts()
            chk(any(t.strip() == 'Forecast' for t in chips) and not any('Today &' in t for t in chips), f'{reg}: tab named Forecast')
            days = await pg.evaluate("fetch('live.json').then(r=>r.json()).then(j=>j.days)")
            big = await pg.locator('#yearbig').inner_text()
            if today.isoformat() in days:
                chk(big == 'Today', f"{reg} ({tz}, {today}): #live opens on Today ({big!r})")
                tom = today + datetime.timedelta(days=1)
                await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(3000); await pg.goto(f'{B}/{reg}/#live-plus1'); await pg.wait_for_timeout(4000)
                big = await pg.locator('#yearbig').inner_text()
                if tom.isoformat() in days:
                    chk(big == tom.strftime('%A'), f'{reg}: #live-plus1 opens tomorrow, {tom.strftime("%A")} ({big!r})')
                await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(3000); await pg.goto(f'{B}/{reg}/#live-yesterday'); await pg.wait_for_timeout(4000)
                big = await pg.locator('#yearbig').inner_text()
                chk(big == 'Yesterday', f'{reg}: #live-yesterday opens Yesterday ({big!r})')
            else:
                print('SKIP', reg, 'forecast file does not cover', today, days)
            await c.close()
        await b.close()
    print(f'\n{ok} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
asyncio.run(main())
