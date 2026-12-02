from playwright.sync_api import sync_playwright
ok=0;bad=[]
def chk(n,c):
    global ok
    print(('PASS ' if c else 'FAIL ')+n); ok+=bool(c)
    if not c: bad.append(n)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1440,'height':950}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://localhost:8769/index.html?debug#pm-2025'); pg.wait_for_timeout(4500)
    n=pg.locator('#scalesvg .pk').count(); chk(f'PM2.5 timeline shows policy markers ({n})', n>=4)
    chk('map source chip gone', pg.locator('#srcchip').count()==0)
    chk('side-panel health line gone', pg.locator('#cityhealth').count()==0)
    chk('AQI/Today text gone', pg.get_by_text('Today & forecast',exact=True).count()==0 or pg.locator('h3:has-text("Today")').count()==0)
    chk('How the map is built gone', pg.locator('h3:has-text("How the map is built")').count()==0)
    chk('"How to read this map" sits under the map, closed', pg.locator('#howto summary h2:has-text("How to read this map")').count()==1 and not pg.evaluate("document.getElementById('howto').open"))
    # click the Krakow marker
    idx=pg.evaluate("__dbg.pols().findIndex(p=>p.id==='krakow')")
    pg.locator(f'#scalesvg .pk[data-p="{idx}"]').click(); pg.wait_for_timeout(1800)
    chk('card opens', pg.locator('#pcard').is_visible())
    chk('card names policy', 'Kraków' in pg.inner_text('#pcard'))
    chk('year jumps to 2019', pg.evaluate('__dbg.st().frame')==2019)
    pg.screenshot(path='/home/claude/shot_pol_krakow.png')
    # next policy across layer switch
    pg.evaluate("__dbg.openPol(__dbg.pols().find(p=>p.id==='ukcoal'))"); pg.wait_for_timeout(2500)
    chk('SO2 policy switches layer to SO2', pg.evaluate('__dbg.st().ind')=='so2')
    chk('UK card shows map-based measurement', 'Our map' in pg.inner_text('#pcard'))
    pg.screenshot(path='/home/claude/shot_pol_uk.png')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    chk('Escape closes card', not pg.locator('#pcard').is_visible())
    n2=pg.locator('#scalesvg .pk').count(); chk(f'SO2 timeline markers ({n2})', n2>=6)
    pg.locator('#scale').screenshot(path='/home/claude/shot_scale.png')
    chk('no script errors', not errs); print(errs[:3])
    m=b.new_page(viewport={'width':390,'height':844}); m.on('pageerror',lambda e:errs.append(str(e)))
    m.goto('http://localhost:8769/index.html?debug#pm-2025'); m.wait_for_timeout(4000)
    m.evaluate("__dbg.openPol(__dbg.pols().find(p=>p.id==='ulez'))"); m.wait_for_timeout(2500)
    chk('mobile: card fits width', m.evaluate("document.getElementById('pcard').getBoundingClientRect().right<=390"))
    chk('mobile: no sideways scroll', m.evaluate('document.documentElement.scrollWidth<=390'))
    m.locator('#mapbox').screenshot(path='/home/claude/shot_pol_mob.png')
    m.locator('#pollutants').screenshot(path='/home/claude/shot_poll_mob.png')
    pg.locator('#pollutants').screenshot(path='/home/claude/shot_poll2.png')
    b.close()
print(f'{ok} passed; failed: {bad}')
