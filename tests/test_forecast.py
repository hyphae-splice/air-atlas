"""Forecast tab: named "Forecast", day labels follow the visitor's own date, #live opens on today,
and a link to a forecast day keeps its offset from today. Since 3 Dec 2026 (hourly CAMS files): a bar on the timeline
picks an hour (~h= in the address), Escape goes back to the whole day, the Index/NO₂ switch changes the map (~no2),
the side panel has the hourly chart, ▶ plays the hours, and both regions show official monitors.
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
                if days.index(today.isoformat()) > 0:   # North America's file can start on a western visitor's today
                    await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(3000); await pg.goto(f'{B}/{reg}/#live-yesterday'); await pg.wait_for_timeout(4000)
                    big = await pg.locator('#yearbig').inner_text()
                    chk(big == 'Yesterday', f'{reg}: #live-yesterday opens Yesterday ({big!r})')
            else:
                print('SKIP', reg, 'forecast file does not cover', today, days)
            # hourly view
            await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(3000); await pg.goto(f'{B}/{reg}/#live-today'); await pg.wait_for_timeout(4000)
            v2 = await pg.evaluate("fetch('live.json').then(r=>r.json()).then(j=>j.v)")
            if v2 == 2:
                await pg.locator('#scalesvg').scroll_into_view_if_needed(); bb = await pg.locator('#scalesvg').bounding_box()
                await pg.mouse.click(bb['x'] + bb['width'] * 0.47, bb['y'] + bb['height'] * 0.55); await pg.wait_for_timeout(2500)
                big = await pg.locator('#yearbig').inner_text(); h = await pg.evaluate('location.hash')
                chk(':' in big and '~h=' in h, f'{reg}: a bar on the timeline picks an hour ({big!r}, {h})')
                n = await pg.locator('#hrsvg rect').count(); chk(n > 100, f'{reg}: side panel has the hourly chart ({n} bars)')
                await pg.focus('#yr'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(1500)
                big = await pg.locator('#yearbig').inner_text(); chk(':' not in big and '~h=' not in await pg.evaluate('location.hash'), f'{reg}: Escape shows the whole day again ({big!r})')
                await pg.click('#lvseg button[data-v=no2]'); await pg.wait_for_timeout(2000)
                lg = await pg.locator('#lgt').inner_text(); chk(lg.startswith('NO₂ forecast') and '~no2' in await pg.evaluate('location.hash'), f'{reg}: the NO₂ switch changes the map ({lg!r})')
                await pg.click('#lvseg button[data-v=eaqi]'); await pg.wait_for_timeout(1000)
                await pg.click('#play'); await pg.wait_for_timeout(600); a1 = await pg.locator('#yearbig').inner_text(); await pg.wait_for_timeout(2500); a2 = await pg.locator('#yearbig').inner_text(); await pg.click('#play')
                chk(a1 != a2 and ':' in a2, f'{reg}: ▶ plays hour by hour ({a1!r} -> {a2!r})')
                ns = await pg.evaluate("fetch('stations_now.json').then(r=>r.json()).then(j=>j.stations.length).catch(()=>0)")
                chk(ns > 500, f'{reg}: official monitors for today ({ns})')
                lvh = await pg.locator('#lvseg').is_visible(); await pg.click('.chip[data-k=no2]'); await pg.wait_for_timeout(1500)
                chk(lvh and not await pg.locator('#lvseg').is_visible(), f'{reg}: the switch shows only on the Forecast tab')
                # 4 Dec 2026: the day boxes really disappear on other tabs (their display:grid used to beat the hidden attribute)
                await pg.goto(f'{B}/{reg}/'); await pg.wait_for_timeout(2500); await pg.goto(f'{B}/{reg}/#live-today-' + ('paris' if reg == 'europe' else 'chicago')); await pg.wait_for_timeout(4000)
                await pg.click('.chip[data-k=no2]'); await pg.wait_for_timeout(2000)
                d = await pg.evaluate("getComputedStyle(document.getElementById('days')).display+'/'+getComputedStyle(document.getElementById('hrs')).display")
                chk(d == 'none/none', f'{reg}: day boxes and hourly chart gone on another tab ({d})')
            else: print('SKIP hourly checks: forecast file is the older daily version')
            await c.close()
        # 4 Dec 2026: German Forecast tab froze (the translator flipped '9,206' and '9.206' for ever)
        c = await b.new_context(viewport={'width': 1440, 'height': 900}); pg = await c.new_page()
        await pg.goto(f'{B}/europe/?lang=de#no2-2025'); await pg.wait_for_timeout(4000)
        await pg.evaluate("setTimeout(()=>document.querySelector('.chip[data-k=live]').click(),10)"); await asyncio.sleep(4)
        try: big = await asyncio.wait_for(pg.evaluate("document.getElementById('yearbig').textContent"), 8)
        except Exception: big = 'frozen'
        chk(big == 'Heute', f'German Forecast tab responds ({big!r})'); await c.close()
        await b.close()
    print(f'\n{ok} passed, {len(bad)} failed'); sys.exit(1 if bad else 0)
asyncio.run(main())
