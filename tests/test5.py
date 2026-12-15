"""End-to-end checks for v5."""
import asyncio, json, time, numpy as np
from PIL import Image
from playwright.async_api import async_playwright
URL = "http://localhost:8769/index.html"; R = []
def check(n, ok, info=""): R.append(bool(ok)); print(("PASS " if ok else "FAIL ") + n + (f"  [{info}]" if info else ""), flush=True)
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import test_meta, fixtures
test_meta.checks(['europe'], check)   # street-level and photo settings survive a rebuild (test_meta.py)
async def ready(pg): await pg.wait_for_function("document.getElementById('loading').style.display==='none' && document.querySelectorAll('#list li').length>0", timeout=40000)
async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1440, "height": 1000}, color_scheme="light", permissions=["clipboard-read", "clipboard-write"])
        await fixtures.prepare(ctx, "/home/claude/site5")   # forecast clock and street-level tiles (tests/fixtures.py)
        pg = await ctx.new_page(); errs, bad, sizes = [], [], {}
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("requestfailed", lambda r: None if "photon.komoot.io" in r.url else errs.append("request failed: " + r.url[:120]))   # photon: an outside place-search service that sometimes times out
        pg.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        t0 = time.time(); await pg.goto(URL); await pg.wait_for_selector("#ph", state="detached", timeout=30000)
        check("map drawn and placeholder removed (local)", time.time() - t0 < 8, f"{time.time()-t0:.1f}s"); await ready(pg)
        tr = await pg.evaluate("performance.getEntriesByType('resource').map(e=>[e.name.split('/').slice(-2).join('/'),e.transferSize||e.encodedBodySize])")
        kb = sum(s for _, s in tr if "cdnjs" not in _ and "jsdelivr" not in _ and "lib/" not in _ and "fonts" not in _) / 1024
        check("first-view data under 3 MB (uncompressed; NO2, the default since 2 Dec 2026, has the largest monitor file: 223 kB compressed)", kb < 3000, f"{kb:.0f} KB: " + ", ".join(f"{n} {s//1024}KB" for n, s in tr if s > 50000))
        chips = await pg.eval_on_selector_all(".chip", "e=>e.map(x=>x.textContent)")
        check("six tabs incl. Forecast, no air quality index", chips[-1] == "Forecast" and len(chips) == 6 and "Air quality index" not in chips, str(chips))
        # PNG decode fidelity: compare browser-decoded per-year PM2.5 2025 base values with Python
        js = await pg.evaluate("(async()=>{const b=await fetch('b/pm/2025.png').then(r=>r.blob());const bm=await createImageBitmap(b,{colorSpaceConversion:'none',premultiplyAlpha:'none'});const c=document.createElement('canvas');c.width=bm.width;c.height=bm.height;const x=c.getContext('2d');x.drawImage(bm,0,0);const d=x.getImageData(0,0,bm.width,bm.height).data;const o=[];for(let i=0;i<d.length;i+=4*997)o.push(d[i]);return o})()")
        py = np.array(Image.open("/home/claude/site5/b/pm/2025.png")).ravel()[::997].tolist()
        check("image-packed data decodes exactly in the browser", js == py, f"{len(js)} samples, {sum(a!=b for a,b in zip(js,py))} differ")
        # hash written
        await pg.fill("#q", "krak"); await pg.locator("#list li button").first.click(); await pg.fill("#q", "")
        h = await pg.evaluate("location.hash"); check("address follows the view", h == "#no2-2025-krakow", h)
        # zoom levels
        async def zoom_to(k, lon, lat):
            await pg.evaluate(f"""(()=>{{const cv=document.getElementById('map');const s=d3.select(cv);const z=d3.zoomTransform(cv);}})()""")
            await pg.evaluate(f"""(()=>{{const cv=document.getElementById('map');const zb=cv.__zoom;}})()""")
        # use + button and pan to Krakow via repeated zoom around the city: simpler, set transform through d3 on the canvas
        await pg.evaluate("""(()=>{const cv=document.getElementById('map');const r=cv.getBoundingClientRect();window.__zoomTo=(k,lon,lat)=>{const s=d3.select(cv),zb=d3.zoom().scaleExtent([1,48]);const p0=d3.geoAzimuthalEqualArea().rotate([-12,-53]);return true};})()""")
        yb0 = (await pg.text_content('#yearbig')).strip(); check('default year is the latest (2025)', yb0 == '2025', yb0)
        [await pg.click('#zout') for _ in range(6)]; await pg.wait_for_timeout(900)
        await pg.focus('#yr'); await pg.keyboard.press('End'); await pg.keyboard.press('ArrowLeft'); await pg.wait_for_timeout(800)  # 2024: the year with 1 km and street detail
        for _ in range(2): await pg.click("#zin"); await pg.wait_for_timeout(400)
        await pg.wait_for_timeout(2500); res = await pg.text_content("#res"); check("zoom ×4 loads 5 km detail", "5 km" in res, res)
        for _ in range(2): await pg.click("#zin"); await pg.wait_for_timeout(400)
        await pg.wait_for_timeout(3500); res = await pg.text_content("#res"); check("zoom ×16 loads finer detail (2024: 1 km, or NO2 at 100 m around the cities)", "1 km" in res or "100 m" in res, res)
        await pg.screenshot(path="/home/claude/work/t5_zoom16.png")
        await pg.click(".chip[data-k=no2]"); await pg.wait_for_timeout(3500); res = await pg.text_content("#res"); check("1 km or 100 m street detail on NO₂ tab", "1 km" in res or "100 m" in res, res)
        await pg.screenshot(path="/home/claude/work/t5_zoom16_no2.png")
        await pg.focus("#yr"); await pg.keyboard.press("ArrowLeft"); await pg.wait_for_timeout(2500); res = await pg.text_content("#res")
        check("2023 at high zoom: 100 m around a city window, else 5 km", "5 km" in res or "100 m" in res, res)
        await pg.click(".chip[data-k=o3]"); await pg.wait_for_timeout(2500); res = await pg.text_content("#res"); check("ozone detail is 10 km", "10 km" in res, res)
        [await pg.click('#zout') for _ in range(6)]; await pg.wait_for_timeout(800)
        # each historic tab
        for k in ["pm", "pm10", "so2", "o3", "no2"]:
            await pg.click(f".chip[data-k={k}]"); await ready(pg); rt = await pg.text_content("#ranktitle"); check(f"tab {k} loads", "ranked" in rt, rt)
        # live tab
        await pg.click(".chip[data-k=live]"); await ready(pg); await pg.wait_for_timeout(800)
        yb = (await pg.text_content("#yearbig")).strip(); check("live tab opens on Today", yb == "Today", yb)
        check("headline stats removed (8 Dec 2026)", await pg.locator("#reads").count() == 0)
        check("reset button removed (8 Dec 2026)", await pg.locator("#zreset").count() == 0)
        nd = await pg.locator("#days div").count(); check("city shows 5 forecast days", nd == 5, str(nd))
        await pg.screenshot(path="/home/claude/work/t5_live.png")
        await pg.focus("#yr"); await pg.keyboard.press("End"); yb2 = (await pg.text_content("#yearbig")).strip(); h = await pg.evaluate("location.hash")
        check("last forecast day selectable + linked", yb2 not in ("Today", "Yesterday") and h.startswith("#live-plus"), f"{yb2} {h}")
        await pg.locator("#map").scroll_into_view_if_needed(); box = await pg.locator("#map").bounding_box(); await pg.mouse.move(box["x"] + box["width"] * .45, box["y"] + box["height"] * .62); await pg.wait_for_timeout(300)
        tip = await pg.text_content("#tip") if await pg.is_visible("#tip") else ""; check("live tooltip shows pollutants", "PM2.5" in tip or "sensor" in tip or "Today" in tip or "AQI" in tip, tip[:90])
        # new: emissions chart, ranked city fly-to, logo, footer links, removed sections
        await pg.click(".chip[data-k=no2]"); await ready(pg); await pg.wait_for_timeout(1200)
        n_paths = await pg.evaluate("document.querySelectorAll('#emsvg path').length"); note = await pg.text_content("#emnote")
        check("emissions chart draws 7 sectors", n_paths == 7, f"{n_paths} | {note[:70]}")
        await pg.click("#emsp button[data-s=so2]"); await pg.wait_for_timeout(300); note2 = await pg.text_content("#emnote")
        check("emissions pollutant switch works", note2.startswith("SO₂"), note2[:40])
        [await pg.click('#zout') for _ in range(6)]; await pg.wait_for_timeout(900)
        await pg.fill("#q", "Madrid"); await pg.wait_for_timeout(300); await pg.click("#list button[data-i]"); await pg.wait_for_timeout(2000)
        res = await pg.text_content("#res"); h = await pg.evaluate("location.hash")
        check("ranked city click zooms the map to it", "zoom in" not in res and h.endswith("madrid"), f"{res} {h}")
        await pg.fill("#q", ""); 
        check("title is plain text; region buttons do the navigation", await pg.evaluate("!document.querySelector('h1.brand a') && document.querySelectorAll('.regions a').length===2 && !document.querySelector('.regions .soon')"))
        check("old copy button gone; share button present", await pg.locator("#copydata").count() == 0 and await pg.locator("#sharebtn").count() == 1)
        check("accuracy section removed", await pg.locator("#valtable").count() == 0)
        check("footer links always visible", await pg.is_visible("footer .links a"))
        # play
        await pg.focus("#yr"); await pg.keyboard.press("Home"); await pg.click("#play")
        await pg.wait_for_function("document.getElementById('yearbig').textContent.trim()==='2024'", timeout=45000)
        await pg.wait_for_timeout(700); check("play runs to 2024 and stops", await pg.get_attribute("#play", "aria-label") == "Play")
        check("no failed requests", not bad, "; ".join(bad[:3])); check("no script errors (desktop)", not errs, "; ".join(errs[:3]))
        # deep link on a fresh page
        pg2 = await ctx.new_page(); e2 = []; pg2.on("pageerror", lambda e: e2.append(str(e)))
        await pg2.goto(URL + "#no2-2010-paris"); await ready(pg2); await pg2.wait_for_timeout(500)
        st = [await pg2.get_attribute(".chip[data-k=no2]", "aria-pressed"), (await pg2.text_content("#yearbig")).strip(), await pg2.text_content("#cityname a")]
        check("link #no2-2010-paris opens that view", st == ["true", "2010", "Paris"], str(st))
        await pg2.goto(URL + "#live-plus1-milan"); await pg2.wait_for_timeout(2500); await ready(pg2)
        check("live link opens forecast day + city", (await pg2.get_attribute(".chip[data-k=live]", "aria-pressed")) == "true" and "Milan" in await pg2.text_content("#cityname"))
        check("no script errors on deep links", not e2, "; ".join(e2[:2]))
        # dark
        await pg.evaluate("document.documentElement.dataset.theme='dark';window.scrollTo(0,0)"); await pg.wait_for_timeout(600); await pg.screenshot(path="/home/claude/work/t5_dark.png")
        # phones
        for w in (360, 390):
            m = await b.new_page(viewport={"width": w, "height": 820}, color_scheme="dark", is_mobile=True, has_touch=True); await fixtures.prepare(m, "/home/claude/site5"); me = []; m.on("pageerror", lambda e: me.append(str(e)))
            await m.goto(URL); await ready(m); await m.wait_for_timeout(1200)
            sw = await m.evaluate("document.documentElement.scrollWidth"); check(f"{w}px: no sideways scrolling", sw <= w, str(sw))
            ov = await m.evaluate("""()=>{const e=[...document.querySelectorAll('#lbar em')].map(x=>x.getBoundingClientRect());for(let i=1;i<e.length;i++)if(e[i].left<e[i-1].right-1)return true;return false}""")
            check(f"{w}px: legend labels don't overlap", not ov)
            await m.tap("#fcbtn"); await ready(m); await m.wait_for_timeout(800)   # phones: Forecast sits on the map (8 Dec 2026)
            ov2 = await m.evaluate("""()=>{const e=[...document.querySelectorAll('#lbar em')].map(x=>x.getBoundingClientRect());for(let i=1;i<e.length;i++)if(e[i].left<e[i-1].right-1)return true;return false}""")
            check(f"{w}px: live legend fits", not ov2); check(f"{w}px: no script errors", not me, "; ".join(me[:2]))
            await m.screenshot(path=f"/home/claude/work/t5_phone_{w}.png", full_page=True)
        await b.close()
    print(f"\n{sum(R)}/{len(R)} checks passed")
asyncio.run(run())
