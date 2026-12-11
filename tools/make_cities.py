"""City pages and downloadable tables, built from each region's meta.json (and health.json where there is one).

For every region folder in site/ that has a meta.json with cities:
  <region>/cities/index.html           all cities, latest year, links
  <region>/cities/<slug>/index.html    one page per city: numbers, text, a chart per pollutant, every year in a table
  <region>/data/cities.csv             every city and year in one table
  <region>/data/cities/<slug>.csv      one city
The pages read without JavaScript; two small scripts are added: sort.js (sortable tables) and /i18n.js (other languages). Regions that are still
previews (REGIONS[...]['index'] False) get noindex pages and stay out of the sitemap.

python3 tools/make_cities.py [site_dir]
"""
import csv, html, io, json, math, os, re, shutil, sys, unicodedata

SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site')
ORIGIN = 'https://airatlas.cc'
LE_PER_UG = 0.098          # years of life expectancy per µg/m³ PM2.5 above 5 (AQLI; Ebenstein et al. 2017)

POL = {   # key: name, long name, csv column, WHO 2021 annual (or peak-season) guideline, interim targets
    'pm':   dict(name='PM2.5', long='PM2.5, annual mean', col='pm25_ugm3', aqg=5, it=[10, 15, 25, 35]),
    'no2':  dict(name='NO₂', long='NO₂, annual mean', col='no2_ugm3', aqg=10, it=[20, 30, 40]),
    'pm10': dict(name='PM10', long='PM10, annual mean', col='pm10_ugm3', aqg=15, it=[20, 30, 50, 70]),
    'o3':   dict(name='Ozone', long='Ozone, summer peak season', col='o3_peak_season_ugm3', aqg=60, it=[70, 100]),
    'so2':  dict(name='SO₂', long='SO₂, annual mean', col='so2_ugm3', aqg=None, it=[]),
}
ORDER = ['pm', 'no2', 'pm10', 'o3', 'so2']

REGIONS = {
    'europe': dict(
        name='Europe', index=True, est={'emep'},
        src={'sat': 'satellite-based', 'emep': 'model', 'sat25': 'model + 2024 satellite pattern'},
        so2_mark=(20, 'EU limit for ecosystems'), std={},
        est_note='years estimated from a chemistry model and monitors: before satellite data, and the latest year for PM2.5 and NO₂ (the 2024 satellite pattern carried forward)'),
    'north-america': dict(
        name='North America', index=True, est={'meng', 'back'}, src=None,   # short labels read from the page (RG.srcs)
        so2_mark=None, std={'pm': (9, 'US standard'), 'no2': (101, 'US standard'), 'so2': (27, 'US secondary standard')},
        est_note='years reconstructed before satellite data (PM2.5 from Meng et al. 2019; NO₂ from the 2005 satellite pattern and monitor trends)'),
    'east-asia': dict(
        name='East Asia', index=False, en_only=True, est={'satu'}, cmp0=2014, src=None, so2_mark=(20, 'yearly level'), std={},
        est_note="years before China's national monitoring network (2014): mostly the satellite estimate alone, without monitor correction"),
}


# Official street-level maps published by the city or its air-quality agency (checked Nov 2026). Linked, not merged:
# they exist for a few cities only and for recent years, so drawing them on the map would make cities look unevenly polluted.
LOCAL = {
    'london': ('London Atmospheric Emissions Inventory (LAEI) 2022', 'https://data.london.gov.uk/dataset/london-atmospheric-emissions-inventory-laei-2022-2lg5g', 'Greater London Authority and TfL · NO₂, PM10 and PM2.5 at 20 m, 2022'),
    'paris': ('Airparif annual pollution maps', 'https://www.airparif.fr/surveiller-la-pollution/bilans-et-cartes-annuels-de-pollution', 'Airparif · NO₂, PM10 and PM2.5 across Île-de-France at high resolution, every year'),
    'brussels': ('IRCEL-CELINE high-resolution NO₂ maps', 'https://irceline.be/en/air-quality/measurements/nitrogen-dioxide/history/no2_anmean_rioifdm', 'Belgian Interregional Environment Agency (ATMO-Street model) · street-level NO₂ every year from 2017'),
    'antwerp': ('IRCEL-CELINE high-resolution NO₂ maps', 'https://irceline.be/en/air-quality/measurements/nitrogen-dioxide/history/no2_anmean_rioifdm', 'Belgian Interregional Environment Agency (ATMO-Street model) · street-level NO₂ every year from 2017'),
    'copenhagen': ('Luften på din vej (Air Quality at Your Street)', 'https://luftenpaadinvej.au.dk', 'Aarhus University · NO₂, PM2.5 and other pollutants for every address in Denmark'),
    'berlin': ('Umweltatlas Berlin: air pollution', 'https://www.berlin.de/umweltatlas/luft/immissionen/2025/kartenbeschreibung/', 'Berlin Senate · detailed city-wide map of several pollutants, 2025'),
    'helsinki': ('HSY annual air quality map', 'https://www.hsy.fi/en/air-quality-and-climate/information-for-urban-planning/annualairqualitymap/', 'Helsinki Region Environmental Services · NO₂, PM2.5 and PM10 at breathing height'),
    'oslo': ('Norwegian Environment Agency: NO₂ in Oslo', 'https://www.miljodirektoratet.no/ansvarsomrader/forurensning/luftkvalitet/lokal-luftkvalitet/nox/', 'Miljødirektoratet · modelled NO₂ maps for Oslo, 2018–2022'),
    'barcelona': ('Barcelona air quality maps', 'https://ajuntament.barcelona.cat/mapes-dades-ambientals/qualitataire/en/', 'Barcelona City Council and Public Health Agency · street-by-street NO₂, PM10 and PM2.5, yearly'),
    'vienna': ('Vienna NO₂ pollution maps', 'https://www.wien.gv.at/umwelt/luft-immissionsbelastung-karten', 'City of Vienna · modelled annual NO₂ maps'),
    'zurich': ('Canton of Zürich air pollution maps', 'https://www.zh.ch/de/umwelt-tiere/luft-strahlung/daten-karten.html', 'Canton of Zürich · measurements and modelled pollution maps'),
}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nav import nav_html, NAV_CSS, NAV_ON, FOOT_LINKS
FOOT = "<footer><span>© 2026 airatlas.cc</span>" + (FOOT_LINKS if NAV_ON else "") + "</footer>"


def slug(s):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFD', s.lower()))


def fold(s):
    """A sort key that ignores case and accents (Łódź sorts with L, Málaga with M)."""
    s = unicodedata.normalize('NFD', s.lower().replace('ł', 'l').replace('ø', 'o').replace('ß', 'ss'))
    return ''.join(ch for ch in s if not unicodedata.combining(ch))


def esc(s):
    return html.escape(str(s), quote=True)


def T(key, en, **a):
    """a sentence the page script can rewrite in another language: template `key` from /i18n/<lang>.json (c), filled
    with these arguments (numbers are localised; t_* names are translated, l_* lists translated and joined)"""
    return f'<span data-t="{key}" data-a="{esc(json.dumps(a, ensure_ascii=False))}">{en}</span>'


def le_arg(y):
    """life expectancy lost as a nested template, so each language can word the unit"""
    if y is None or y <= 0: return None
    if y < 1 / 24: return {'k': 'le_u', 'a': {}}
    m = round(y * 12)
    return {'k': 'le_m1', 'a': {}} if m == 1 else {'k': 'le_m', 'a': {'n': m}} if m < 12 else {'k': 'le_y', 'a': {'n': f'{y:.1f}'}}


def dv(x):
    """sort value for a table cell (data-v); empty when there is no value"""
    return '' if x is None else f'{x:g}'


def num(v):
    if v is None: return '–'
    return f'{v:.0f}' if abs(v) >= 10 else f'{v:.1f}'


def le_text(y):
    if y is None or y <= 0: return None
    if y < 1 / 24: return 'under a month'
    m = round(y * 12)
    return f'{m} month{"s" if m > 1 else ""}' if m < 12 else f'{y:.1f} years'


def country_names(page):
    """Country names as the map page uses them: the shared CN table, then the region's own RG.cn."""
    m = re.search(r'CN=\{([^}]*)\}', page); cn = dict(re.findall(r"(\w+):'([^']*)'", m.group(1))) if m else {}
    r = re.search(r'<script[^>]*\bid="region"[^>]*>(.*?)</script>', page, re.S)
    rg = json.loads(r.group(1)) if r else {}
    cn.update(rg.get('cn', {}))
    return {k: re.sub(r'^the ', '', v) for k, v in cn.items()}, rg


def series_src(meta, k, region, rg):
    L = next((l for l in meta['layers'] if l['id'] == k), None)
    src = list(L.get('src', [])) if L else []
    src += [src[-1] if src else ''] * (len(meta['years']) - len(src))
    if region == 'europe' and k in ('pm', 'no2'):      # the map labels 2025 as model + 2024 satellite pattern
        return src, [('sat25' if y > 2024 else s) for s, y in zip(src, meta['years'])]
    return src, src


def chart(years, vals, src, est, p, std=None, mark=None, w=340, h=150):
    """Small static SVG line chart: dashed where the year is estimated, the WHO guideline as a green dashed line."""
    L, R, T, B = 34, 10, 12, 22
    pts = [(y, v) for y, v in zip(years, vals) if v is not None]
    if not pts: return '<p class="nod">No values for this pollutant here.</p>'
    refs = [r for r in [p['aqg'], std[0] if std else None, mark[0] if mark else None] if r]
    lo = 30 if p['col'].startswith('o3') else 0
    hi = max([v for _, v in pts] + refs) * 1.12
    if p['col'].startswith('o3'): lo = min(lo, min(v for _, v in pts) * 0.9)
    y0, y1 = years[0], years[-1]
    X = lambda y: L + (y - y0) / (y1 - y0) * (w - L - R)
    Y = lambda v: h - B - (v - lo) / (hi - lo) * (h - B - T)
    step = [s for s in (1, 2, 2.5, 5, 10, 20, 25, 50, 100) if (hi - lo) / s <= 4][0]
    g = []
    t = math.ceil(lo / step) * step
    while t <= hi:
        g.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" class="gl"/><text x="{L - 5}" y="{Y(t) + 4:.1f}" text-anchor="end">{t:g}</text>')
        t += step
    for yy in (y0, 2000, 2010, 2020, y1):
        if y0 <= yy <= y1 and (yy in (y0, y1) or (X(yy) - X(y0) > 30 and X(y1) - X(yy) > 30)):
            anc = 'start' if yy == y0 else 'end' if yy == y1 else 'middle'
            g.append(f'<text x="{X(yy):.1f}" y="{h - 6}" text-anchor="{anc}">{yy}</text>')
    def ref(v, label, cls):
        if v is None or v > hi: return
        right = cls == 'who'     # WHO label on the right, standards on the left, so close lines never overprint
        g.append(f'<line x1="{L}" x2="{w - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="{cls}"/><text x="{w - R if right else L + 4}" y="{Y(v) - 3:.1f}" text-anchor="{"end" if right else "start"}" class="{cls}t">{esc(label)}</text>')
    ref(p['aqg'], f"WHO {p['aqg']}" if p['aqg'] else '', 'who')
    if std: ref(std[0], f'{std[1]} {std[0]}', 'std')
    if mark: ref(mark[0], f'{mark[1]} {mark[0]}', 'std')
    # line, split into solid (measured/satellite) and dashed (estimated) runs
    segs, cur, cur_est = [], [], None
    prev = None
    for y, v, s in zip(years, vals, src):
        e = s in est
        if v is None:
            if cur: segs.append((cur_est, cur)); cur = []
            prev = None; continue
        if cur and e != cur_est:
            segs.append((cur_est, cur)); cur = [prev] if prev else []
        cur_est = e; cur.append((y, v)); prev = (y, v)
    if cur: segs.append((cur_est, cur))
    for e, s in segs:
        if len(s) < 2: continue
        d = 'M' + 'L'.join(f'{X(y):.1f},{Y(v):.1f}' for y, v in s)
        g.append(f'<path d="{d}" class="ln{" est" if e else ""}"/>')
    ly, lv = pts[-1]
    g.append(f'<circle cx="{X(ly):.1f}" cy="{Y(lv):.1f}" r="3.5" class="pt"/>')
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(p["long"])}, {years[0]}–{years[-1]}">{"".join(g)}</svg>'


CSS = (NAV_CSS + ".bc{display:block;margin:22px 0 2px;font-size:13.5px}.bc a{color:var(--mute)}" if NAV_ON else "") + """@font-face{font-family:Geist;src:url(/europe/lib/geist.woff2) format("woff2");font-weight:100 900;font-display:swap}
:root{color-scheme:light dark;--bg:light-dark(#e9eaec,#141517);--panel:light-dark(#f6f6f7,#1b1d20);--ink:light-dark(#0d0e10,#ecedef);--mute:light-dark(#5b5f66,#9a9ea6);--rule:light-dark(#cfd1d5,#2c2f34);--ptr:#ff4f00;--who:light-dark(#2f9e44,#51cf66)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Geist,system-ui,sans-serif}
a{color:inherit;text-underline-offset:3px}.sitebar{padding:0 max(3vw,14px);border-bottom:1px solid var(--rule)}
.sbw{max-width:1440px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:18px;height:50px}
.logo{display:flex;align-items:center;gap:8px;flex:none;font-weight:600;font-size:16px;letter-spacing:-.01em;color:var(--ink);text-decoration:none}.logo .mk{width:17px;height:17px;flex:none;display:block}footer a{color:inherit}
.crumb{font-size:13.5px;color:var(--mute);min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.sbr{display:flex;align-items:center;gap:12px;min-width:0}.lang{font:inherit;font-size:12.5px;font-weight:600;letter-spacing:.03em;border:1px solid var(--rule);border-radius:999px;padding:4px 8px;background:transparent;color:var(--mute);cursor:pointer;line-height:1.4;flex:none}.lang:hover{color:var(--ink)}main{max-width:calc(1440px + 2 * max(3vw,14px));margin:0 auto;padding:28px max(3vw,14px) 60px}
h1{font-weight:500;font-size:clamp(28px,4vw,44px);line-height:1.08;margin:0 0 14px}h1 .cc{color:var(--mute);font-size:.5em;font-weight:400;margin-left:.45em;white-space:nowrap}h2{font-weight:500;font-size:22px;margin:40px 0 12px}
.sub{color:var(--mute);margin:0 0 22px}.lead{font-size:18px;max-width:68ch}.btns{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 6px}
.btn{display:inline-block;padding:8px 14px;border:1px solid var(--rule);border-radius:999px;background:var(--panel);text-decoration:none;font-size:14.5px}.btn.pri{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:22px 0}.btns-end{margin:28px 0 6px}.loclinks{margin:4px 0 0;padding-left:20px}.loclinks li{margin:6px 0}.colpick{display:none}@media(max-width:600px){.stat:last-child:nth-child(odd){grid-column:1/-1}.colpick{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--mute);margin:0 0 10px}.colpick select{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--rule);border-radius:8px;padding:6px 8px}table.ci tr>:not(:first-child){display:none}table.ci[data-col="2"] tr>:nth-child(2){display:table-cell}table.ci[data-col="3"] tr>:nth-child(3){display:table-cell}table.ci[data-col="4"] tr>:nth-child(4){display:table-cell}table.ci[data-col="5"] tr>:nth-child(5){display:table-cell}table.ci[data-col="6"] tr>:nth-child(6){display:table-cell}table.ci td[data-c2]::after{content:" " attr(data-c2);font-size:12px;color:var(--mute)}table.ci[data-col="2"] td[data-c2]::after{content:none}}
.stat{background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:12px 14px}.stat b{display:block;font-size:26px;font-weight:600;line-height:1.1}.stat span{font-size:13.5px;color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px}.card{background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:12px 14px}
.card h3{font-weight:500;font-size:16px;margin:0 0 2px}.card p{margin:0 0 6px;font-size:13.5px;color:var(--mute)}
svg{width:100%;height:auto;display:block}svg text{font:10.5px Geist,system-ui,sans-serif;fill:var(--mute)}.gl{stroke:var(--rule)}
.ln{fill:none;stroke:var(--ink);stroke-width:1.8}.ln.est{stroke-dasharray:4 3}.pt{fill:var(--ptr)}.who{stroke:var(--who);stroke-dasharray:4 3}.whot{fill:var(--who)}.std{stroke:var(--mute);stroke-dasharray:2 3}.stdt{fill:var(--mute)}
table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:5px 8px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}th:first-child,td:first-child,.ci th:nth-child(2),.ci td:nth-child(2){text-align:left}
th{font-weight:500;color:var(--mute)}.tw{overflow-x:auto;background:var(--panel);border:1px solid var(--rule);border-radius:10px;padding:4px 8px}
.note{font-size:13.5px;color:var(--mute);max-width:75ch}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
th button{font:inherit;color:inherit;background:none;border:0;padding:2px 0;cursor:pointer;display:inline-flex;align-items:center;gap:4px}
th button:hover,th button:focus-visible{color:var(--ink)}th button::after{content:'↕';opacity:.35;font-size:.9em}
th[aria-sort=ascending] button::after{content:'↑';opacity:1;color:var(--ptr)}th[aria-sort=descending] button::after{content:'↓';opacity:1;color:var(--ptr)}
th[aria-sort] button{color:var(--ink)}details summary{cursor:pointer}.nod{color:var(--mute);font-size:14px}
footer{max-width:calc(1440px + 2 * max(3vw,14px));margin:0 auto;padding:20px max(3vw,14px) 40px;border-top:1px solid var(--rule);font-size:13.5px;color:var(--mute)}.sm{margin:0 0 8px}.sm img{display:block;width:100%;max-width:560px;height:auto;border-radius:8px;border:1px solid var(--rule)}.sm figcaption{max-width:560px;font-size:13px;color:var(--mute);margin-top:6px}.sm .key{height:8px;border-radius:4px}.sm .ticks{position:relative;height:16px;font-size:11px;margin-bottom:4px}.sm .ticks span{position:absolute;transform:translateX(-50%)}.sm .ticks span:first-child{transform:none}.sm .ticks span:last-child{transform:translateX(-100%)}.sm.live{display:block}.xpf{position:relative;display:block;width:100%;height:clamp(420px,72vh,780px);border:1px solid var(--rule);border-radius:8px;background:var(--panel);overflow:hidden}.xpf iframe{position:absolute;inset:0;width:100%;height:100%;border:0;opacity:0;transition:opacity .35s}.xpf.on iframe{opacity:1}.xpl{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;color:var(--mute);font-size:14px;transition:opacity .35s}.xpf.on .xpl{opacity:0;pointer-events:none}.xpm{margin:0}.xps{width:30px;height:30px;border-radius:50%;border:3px solid var(--rule);border-top-color:#ec6b33;animation:xps 0.9s linear infinite}.xpf:not(.busy) .xps{animation:none;border-top-color:var(--rule)}@keyframes xps{to{transform:rotate(360deg)}}@media (prefers-reduced-motion:reduce){.xps{animation-duration:2.4s}}.xpb{font:inherit;font-size:15px;padding:10px 18px;border-radius:999px;border:1px solid var(--ink);background:var(--ink);color:var(--panel);cursor:pointer}.xpb[hidden]{display:none}
@media(min-width:900px){.sm{display:grid;grid-template-columns:minmax(0,560px) minmax(0,46ch);gap:24px;align-items:end}.sm figcaption{margin:0}}@media(max-width:600px){.sbw{gap:8px;height:46px}.logo{font-size:15px}}@media(max-width:360px){.sitebar{padding:0 10px}}"""


def page(title, desc, canon, body, robots, crumbs, depth, ld, cur=''):
    up = '../' * depth
    head_robots = '<meta name="robots" content="noindex">' if not robots else ''
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">{head_robots}
<link rel="canonical" href="{canon}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{canon}"><meta property="og:type" content="website"><meta property="og:site_name" content="Air Atlas">
<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2064%2064'%3E%3Cdefs%3E%3CclipPath%20id='cL'%3E%3Ccircle%20cx='32'%20cy='32'%20r='29.35'/%3E%3C/clipPath%3E%3Cfilter%20id='bL'%20x='-10%25'%20y='-10%25'%20width='120%25'%20height='120%25'%3E%3CfeGaussianBlur%20stdDeviation='3.6'/%3E%3C/filter%3E%3C/defs%3E%3Cg%20clip-path='url(%23cL)'%3E%3Cg%20filter='url(%23bL)'%20transform='rotate(30%2032%2032)'%3E%3Crect%20x='-8'%20y='-8'%20width='80'%20height='80'%20fill='%231f7a55'/%3E%3Ccircle%20cx='32'%20cy='27.20'%20r='25.20'%20fill='%235dbb6c'/%3E%3Ccircle%20cx='32'%20cy='23.00'%20r='21.00'%20fill='%23d4d64a'/%3E%3Ccircle%20cx='32'%20cy='18.80'%20r='16.80'%20fill='%23f6b93b'/%3E%3Ccircle%20cx='32'%20cy='14.60'%20r='12.60'%20fill='%23ec6b33'/%3E%3Ccircle%20cx='32'%20cy='10.40'%20r='8.40'%20fill='%23c92f3f'/%3E%3Ccircle%20cx='32'%20cy='6.20'%20r='4.20'%20fill='%238c2b7c'/%3E%3C/g%3E%3C/g%3E%3Ccircle%20cx='32'%20cy='32'%20r='29.35'%20fill='none'%20stroke='%23111'%20stroke-width='1.3'/%3E%3C/svg%3E"><style>{CSS.replace('../../lib/', up + 'lib/')}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(',', ':'))}</script>
</head><body><header class="sitebar"><div class="sbw"><a class="logo" href="/"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" class="mk" aria-hidden="true"><defs><clipPath id="ck"><circle cx="32" cy="32" r="29.35"/></clipPath><filter id="bk" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="3.6"/></filter></defs><g clip-path="url(#ck)"><g filter="url(#bk)" transform="rotate(30 32 32)"><rect x="-8" y="-8" width="80" height="80" fill="#1f7a55"/><circle cx="32" cy="27.20" r="25.20" fill="#5dbb6c"/><circle cx="32" cy="23.00" r="21.00" fill="#d4d64a"/><circle cx="32" cy="18.80" r="16.80" fill="#f6b93b"/><circle cx="32" cy="14.60" r="12.60" fill="#ec6b33"/><circle cx="32" cy="10.40" r="8.40" fill="#c92f3f"/><circle cx="32" cy="6.20" r="4.20" fill="#8c2b7c"/></g></g><circle cx="32" cy="32" r="29.35" fill="none" stroke="#111" stroke-width="1.3"/></svg>airatlas.cc</a><div class="sbr">{"" if NAV_ON else f'<nav class="crumb" aria-label="Breadcrumb">{crumbs}</nav>'}{nav_html(cur) if NAV_ON else ""}{"" if REGIONS.get(cur.split("/")[0], {}).get("en_only") else LANG_MENU}</div></div></header>
<main id="main">{f'<nav class="crumb bc" aria-label="Breadcrumb">{crumbs}</nav>' if NAV_ON and crumbs else ""}{body}</main>
{FOOT}<script src="/i18n.js" defer></script><script src="/mapload.js" defer></script>
</body></html>
"""


def build(region):
    R = REGIONS[region]; base = os.path.join(SITE, region)
    try: POLS = json.loads(re.search(r'id="poldata">(.*?)</script>', open(os.path.join(base, 'index.html'), encoding='utf8').read(), re.S).group(1))
    except Exception: POLS = []
    mp = os.path.join(base, 'meta.json')
    if not os.path.exists(mp): return None
    meta = json.load(open(mp)); years = meta['years']; cities = meta['cities']
    pagehtml = open(os.path.join(base, 'index.html'), encoding='utf8').read()
    CN, rg = country_names(pagehtml)
    srcl = R['src'] or {k: v.lower() for k, v in rg.get('srcs', {}).items()}
    health = json.load(open(os.path.join(base, 'health.json'))) if os.path.exists(os.path.join(base, 'health.json')) else None
    hy = health['years'] if health else []
    keys = [k for k in ORDER if all(k in c['v'] for c in cities)]
    SS = {k: series_src(meta, k, region, rg) for k in keys}; SRC = {k: v[0] for k, v in SS.items()}; LAB = {k: v[1] for k, v in SS.items()}
    last = years[-1]; j_last = len(years) - 1
    for d in ('cities', 'data/cities'):
        p = os.path.join(base, d)
        if os.path.isdir(p): shutil.rmtree(p)
        os.makedirs(p)
    slugs = [slug(c['n']) for c in cities]
    assert len(set(slugs)) == len(slugs), 'two cities share a slug'
    rank_pm = sorted(range(len(cities)), key=lambda i: -(cities[i]['v']['pm'][j_last] or -1))
    rank_of = {i: r + 1 for r, i in enumerate(rank_pm)}
    # ---------- tables ----------
    cols = ['city', 'country', 'lat', 'lon', 'year'] + [x for k in keys for x in (POL[k]['col'], POL[k]['col'].replace('_ugm3', '_method'))]
    cols += ['life_expectancy_lost_years']
    if health: cols += ['population_within_15km', 'pm25_early_deaths', 'pm25_early_deaths_low', 'pm25_early_deaths_high', 'no2_early_deaths', 'no2_early_deaths_low', 'no2_early_deaths_high']
    def rows(c):
        h = health['cities'].get(c['n']) if health else None
        for j, y in enumerate(years):
            r = [c['n'], CN.get(c['c'], c['c']), c['lat'], c['lon'], y]
            for k in keys:
                v = c['v'][k][j]; r += [v if v is not None else '', srcl.get(LAB[k][j], LAB[k][j]) if v is not None else '']
            pm = c['v']['pm'][j]; r.append(round(max(0, pm - 5) * LE_PER_UG, 2) if pm is not None else '')
            if health:
                hj = hy.index(y) if (h and y in hy) else None
                r += ([h['pop'][hj]] + (h['pm'][hj] or [''] * 3) + (h['no2'][hj] or [''] * 3)) if hj is not None else [''] * 7   # NO2 can be null (East Asia before 2005)
            yield r
    allbuf = io.StringIO(); wa = csv.writer(allbuf, lineterminator='\n'); wa.writerow(cols)
    for c, s in zip(cities, slugs):
        buf = io.StringIO(); w = csv.writer(buf, lineterminator='\n'); w.writerow(cols)
        for r in rows(c): w.writerow(r); wa.writerow(r)
        open(os.path.join(base, 'data/cities', s + '.csv'), 'w', encoding='utf8').write(buf.getvalue())
    open(os.path.join(base, 'data/cities.csv'), 'w', encoding='utf8').write(allbuf.getvalue())
    # ---------- city pages ----------
    rel = f'/{region}/'
    n = len(cities)
    def ld_dataset(name, desc, url, csvurl, spatial=None):
        d = {'@context': 'https://schema.org', '@type': 'Dataset', 'name': name, 'description': desc, 'url': url,
             'license': 'https://creativecommons.org/licenses/by/4.0/', 'isAccessibleForFree': True,
             'creator': {'@type': 'Organization', 'name': 'Air Atlas', 'url': ORIGIN + '/'}, 'citation': 'Air Atlas (airatlas.cc), CC BY 4.0',
             'temporalCoverage': f'{years[0]}/{years[-1]}', 'variableMeasured': [POL[k]['long'] for k in keys],
             'distribution': [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': csvurl}]}
        if spatial: d['spatialCoverage'] = {'@type': 'Place', 'name': spatial[0], 'geo': {'@type': 'GeoCoordinates', 'latitude': spatial[1], 'longitude': spatial[2]}}
        return d
    for i, (c, s) in enumerate(zip(cities, slugs)):
        cname, country = c['n'], CN.get(c['c'], c['c'])
        V = c['v']; pm = V['pm'][j_last]; no2 = V['no2'][j_last]
        J0 = next((j for j, y_ in enumerate(years) if y_ >= R.get('cmp0', 0)), 0)   # changes are measured from this year (East Asia: 2014, when monitors correct the maps)
        first_pm = next((j for j, v in enumerate(V['pm']) if v is not None and j >= J0), None)
        def chg(k):
            a = next((j for j, v in enumerate(V[k]) if v is not None and j >= J0), None); z = V[k][j_last]
            if a is None or z is None or a == j_last: return None, None
            return years[a], round((z / V[k][a] - 1) * 100)
        txt = []; rest = []   # the lead keeps two sentences (PM2.5, life expectancy); the cards below carry the other numbers
        if pm is not None:
            y0, pc = chg('pm')
            key = 'pm_' + ('over' if pm > 5 else 'within') + ('' if pc is None else '_lower' if pc < 0 else '_higher')
            txt.append(T(key, f'In {last}, PM2.5 in {esc(cname)} averaged <b>{num(pm)} µg/m³</b>, '
                       + (f'{pm / 5:.1f} times the WHO guideline of 5 µg/m³' if pm > 5 else 'within the WHO guideline of 5 µg/m³')
                       + (f', {abs(pc)}% {"lower" if pc < 0 else "higher"} than in {y0}' if pc is not None else '') + '.',
                       year=last, t_city=cname, v=num(pm), ratio=f'{pm / 5:.1f}', pct=abs(pc) if pc is not None else 0, y0=y0))
            rest.append(T('rank', f'That is the {ordinal(rank_of[i])} highest of the {n} cities on the {esc(R["name"])} map.',
                         rank=rank_of[i], n=n, t_region=R['name']))
        if no2 is not None:
            y0, pc = chg('no2')
            key = 'no2_' + ('over' if no2 > 10 else 'within') + ('' if pc is None else '_lower' if pc < 0 else '_higher')
            (txt if pm is None else rest).append(T(key, f'NO₂, mostly from traffic, averaged <b>{num(no2)} µg/m³</b>'
                       + (f' against a guideline of 10' if no2 > 10 else ', within the guideline of 10')
                       + (f', {abs(pc)}% {"lower" if pc < 0 else "higher"} than in {y0}' if pc is not None else '') + '.',
                       v=num(no2), pct=abs(pc) if pc is not None else 0, y0=y0))
        le = le_text(max(0, pm - 5) * LE_PER_UG) if pm is not None else None
        if le: txt.append(T('le', f'At that PM2.5 level, people living here lose about <b>{le} of life expectancy</b> on average, compared with air that meets the WHO guideline.',
                            le=le_arg(max(0, pm - 5) * LE_PER_UG)))
        cs = change_sentence(dict(c, v={k_: v_[J0:] for k_, v_ in c['v'].items()}), years[J0:], keys, POLS) if J0 else change_sentence(c, years, keys, POLS)
        if cs: txt.append(cs)
        h = health['cities'].get(cname) if health else None
        hd = None
        if h and last in hy:
            hj = hy.index(last); d = h['pm'][hj]; hd = d
            if d[0] > 0:
                rest.append(T('deaths', f'Among the {h["pop"][hj] / 1e6:.1f} million people within 15 km, about <b>{fmtk(d[0])} early deaths a year</b> (range {fmtk(d[1])}–{fmtk(d[2])}) are linked to PM2.5 above the WHO guideline, by the European Environment Agency’s method.',
                             pop=f'{h["pop"][hj] / 1e6:.1f}', d=fmtk(d[0]), lo=fmtk(d[1]), hi=fmtk(d[2])))
        stats = []
        if pm is not None: stats.append((f'{num(pm)}', f'PM2.5 in {last}, µg/m³ (WHO: 5)'))
        if no2 is not None: stats.append((f'{num(no2)}', f'NO₂ in {last}, µg/m³ (WHO: 10)'))
        if first_pm is not None and pm is not None and first_pm < j_last:
            pc = round((pm / V['pm'][first_pm] - 1) * 100); stats.append((f'{"+" if pc > 0 else "−" if pc < 0 else ""}{abs(pc)}%', f'PM2.5 change since {years[first_pm]}'))
        first_no2 = next((j for j, v in enumerate(V['no2']) if v is not None and j >= J0), None)   # NO2, as on the map (4 Dec 2026; was life expectancy, still in the text)
        if first_no2 is not None and no2 is not None and first_no2 < j_last:
            nc = round((no2 / V['no2'][first_no2] - 1) * 100); stats.append((f'{"+" if nc > 0 else "−" if nc < 0 else ""}{abs(nc)}%', f'NO₂ change since {years[first_no2]}'))
        if hd and hd[0] > 0: stats.append((fmtk(hd[0]), f'early deaths a year within 15 km'))
        cards = []
        for k in keys:
            p = POL[k]; v = V[k][j_last]
            mark = R['so2_mark'] if k == 'so2' else None
            sub = (f'{last}: {num(v)} µg/m³' if v is not None else f'No value for {last}')
            if k == 'so2': sub += ' · WHO sets only a 24-hour level (40)'
            elif v is not None and p['aqg']: sub += f' · {v / p["aqg"]:.1f}× the WHO guideline'
            cards.append(f'<div class="card"><h3>{esc(p["long"])}</h3><p>{sub}</p>{chart(years, V[k], SRC[k], R["est"], p, R["std"].get(k), mark)}</div>')
        th = ''.join(f'<th scope="col" data-type="num">{esc(POL[k]["name"])}</th>' for k in keys) + '<th scope="col" data-type="num">Life exp. lost (yrs)</th>' + ('<th scope="col" data-type="num">Early deaths (PM2.5)</th>' if h else '')
        trs = []
        for j in range(len(years) - 1, -1, -1):
            y = years[j]; tds = ''.join(f'<td data-v="{dv(V[k][j])}">{num(V[k][j])}</td>' for k in keys)
            pmj = V['pm'][j]; tds += f'<td data-v="{dv(round(max(0, pmj - 5) * LE_PER_UG, 3))}">{max(0, pmj - 5) * LE_PER_UG:.1f}</td>' if pmj is not None else '<td data-v="">–</td>'
            if h: tds += (f'<td data-v="{h["pm"][hy.index(y)][0]}">{fmtk(h["pm"][hy.index(y)][0])}</td>' if y in hy else '<td data-v="">–</td>')
            trs.append(f'<tr><td data-v="{y}">{y}</td>{tds}</tr>')
        estn = [POL[k]['name'] for k in keys if any(s_ in R['est'] for s_ in SRC[k])]
        allest = [POL[k]['name'] for k in keys if all(s_ in R['est'] for s_ in SRC[k])]
        notes = []
        if estn: notes.append(T('est_' + region.replace('-', '_') + ('_all' if allest else ''), f'Dashed lines and * in the table: {R["est_note"]}' + (f' (every year for {", ".join(allest)})' if allest else '') + '.', l_all=allest))
        canon = f'{ORIGIN}{rel}cities/{s}/'
        body = f"""<h1>{esc(cname)}<span class="cc" data-cc="{c['c']}">{esc(country)}</span></h1>
<p class="lead">{' '.join(txt)}</p>
<div class="stats">{''.join(f'<div class="stat"><b>{a}</b><span>{esc(b)}</span></div>' for a, b in stats)}</div>
{street_html(base, s, cname, meta, i, rg, last)}<h2>Every pollutant since {years[0]}</h2><div class="grid">{''.join(cards)}</div>
{('<p class="note">' + T('nomon', 'Values are for the area around the city centre, from the same maps as the main page. No monitor within 100 km reports data we can use, so here they are satellite and model estimates without a local correction, and less certain than for cities with monitors nearby.') + '</p>') if nomon(base, c) else ''}
{local_html(base, s, cname, has100(meta, i))}<details><summary>Show all {len(years)} years</summary><div class="tw"><table class="sortable"><caption class="vh">Every year. Select a column heading to sort.</caption><thead><tr><th scope="col" data-type="num" aria-sort="descending">Year</th>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table></div></details>
<div class="btns btns-end"><a class="btn" href="../../data/cities/{s}.csv" download>Download CSV</a></div>
<script src="../sort.js" defer></script>"""
        desc = f'Air pollution in {cname}, {country}, every year {years[0]}–{last}: PM2.5, NO₂, PM10, ozone and SO₂ against WHO guidelines, life expectancy lost, free CSV.'
        ld = ld_dataset(f'Air quality in {cname}, {years[0]}–{last}', desc, canon, f'{ORIGIN}{rel}data/cities/{s}.csv', (cname, c['lat'], c['lon']))
        crumbs = f'<a href="../../">{esc(R["name"])}</a> › <a href="../">Cities</a> › {esc(cname)}'
        os.makedirs(os.path.join(base, 'cities', s))
        open(os.path.join(base, 'cities', s, 'index.html'), 'w', encoding='utf8').write(
            page(f'{cname} air pollution since {years[0]} - Air Atlas', desc, canon, body, R['index'], crumbs, 2, ld, cur=region + '/cities'))
    # ---------- index ----------
    order = sorted(range(n), key=lambda i: (fold(cities[i]['n']), CN.get(cities[i]['c'], '')))   # A–Z by city
    trs = []
    for i in order:
        c = cities[i]; V = c['v']; pm = V['pm'][j_last]
        pc = None
        a = next((j for j, v in enumerate(V['pm']) if v is not None), None)
        if a is not None and pm is not None and a < j_last: pc = round((pm / V['pm'][a] - 1) * 100)
        no2 = V['no2'][j_last]; le = max(0, pm - 5) * LE_PER_UG if pm is not None else None
        trs.append(f'<tr><td data-c2="{c['c']}"><a href="{slugs[i]}/">{esc(c["n"])}</a></td><td data-cc="{c['c']}">{esc(CN.get(c["c"], c["c"]))}</td><td data-v="{dv(pm)}">{num(pm)}</td><td data-v="{dv(no2)}">{num(no2)}</td>'
                   f'<td data-v="{dv(pc)}">{"–" if pc is None else ("+" if pc > 0 else "−" if pc < 0 else "") + str(abs(pc)) + "%"}</td><td data-v="{dv(round(le, 3) if le is not None else None)}">{(T('lev', le_text(le), le=le_arg(le)) if le_text(le) else "none") if le is not None else "–"}</td></tr>')
    canon = f'{ORIGIN}{rel}cities/'
    desc = f'Air quality in {n} {R["name"]} cities, {years[0]}–{last}: PM2.5, NO₂, PM10, ozone and SO₂ year by year, with free CSV downloads.'
    body = f"""<h1>{n} cities in {esc(R['name'])}, {years[0]}–{last}</h1><p class="sub">Each city’s air since {years[0]}: five pollutants against the WHO guidelines, the health toll and a street-level NO₂ map</p>
<label class="colpick">Show <select id="colpick"><option value="3">PM2.5 {last}</option><option value="4">NO₂ {last}</option><option value="5">PM2.5 since {years[0]}</option><option value="6">Life exp. lost</option><option value="2">Country</option></select></label>
<div class="tw"><table class="ci sortable" data-col="3"><caption class="vh">{n} cities. Select a column heading to sort.</caption><thead><tr><th scope="col" aria-sort="ascending">City</th><th scope="col">Country</th><th scope="col" data-type="num">PM2.5 {last}</th><th scope="col" data-type="num">NO₂ {last}</th><th scope="col" data-type="num">PM2.5 since {years[0]}</th><th scope="col" data-type="num">Life exp. lost</th></tr></thead><tbody>{''.join(trs)}</tbody></table></div>
<div class="btns"><a class="btn" href="../data/cities.csv" download>Download all cities (CSV)</a></div>
<p class="note">µg/m³. WHO 2021 guidelines: PM2.5 5, NO₂ 10.</p>"""
    ld = ld_dataset(f'Air quality in {n} {R["name"]} cities, {years[0]}–{last}', desc, canon, f'{ORIGIN}{rel}data/cities.csv')
    crumbs = f'<a href="../">{esc(R["name"])}</a> › Cities'
    open(os.path.join(base, 'cities', 'sort.js'), 'w', encoding='utf8').write(SORT_JS)
    body += '<script src="sort.js" defer></script>'
    open(os.path.join(base, 'cities', 'index.html'), 'w', encoding='utf8').write(page(f'{R["name"]} cities: air pollution since {years[0]} - Air Atlas', desc, canon, body, R['index'], crumbs, 1, ld, cur=region + '/cities'))
    print(f'{region}: {n} city pages, {n} city CSVs, cities.csv ({os.path.getsize(os.path.join(base, "data/cities.csv")) // 1024} kB)')
    if R['index']:
        for i in order:
            c = cities[i]; ALL.append((c['n'], f'{rel}cities/{slugs[i]}/', CN.get(c['c'], c['c']), c['c'], R['name'], region, c['v']['pm'][j_last], c['v']['no2'][j_last], last))
    return [f'{ORIGIN}{rel}cities/'] + [f'{ORIGIN}{rel}cities/{s}/' for s in slugs] if R['index'] else []


LANGS = [("en", "English"), ("de", "Deutsch"), ("fr", "Français"), ("es", "Español"), ("it", "Italiano"), ("pl", "Polski")]
# the language menu: i18n.js marks the current language and reloads the page when another is picked
LANG_MENU = '<select id="lang" class="lang" aria-label="Language">' + ''.join(f'<option value="{c}" lang="{c}" title="{n}">{c.upper()}</option>' for c, n in LANGS) + '</select>'

SORT_JS = r"""/* Sortable tables: turns each column heading into a button. Numbers sort by the cell's data-v; empty values go last.
   Names sort in the page's language, and again after the page has been translated (event 'i18n'). */
{ const sel = document.getElementById('colpick'), t = document.querySelector('table.ci');   /* phones: one value column at a time */
  if (sel && t) sel.addEventListener('change', () => { t.dataset.col = sel.value; }); }
document.querySelectorAll('table.sortable').forEach(t => {
  const hs = [...t.tHead.rows[0].cells], body = t.tBodies[0];
  const cmp = (a, b) => a.localeCompare(b, document.documentElement.lang || 'en', { sensitivity: 'base' });
  const sortBy = (i, dir) => {
      const th = hs[i], num = th.dataset.type === 'num';
      hs.forEach(h => h.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir);
      const key = r => { const c = r.cells[i]; if (!num) return c.textContent.trim(); return c.dataset.v === '' ? null : +c.dataset.v; };
      const name = r => r.cells[0].textContent.trim();
      [...body.rows].sort((a, z) => {
        const x = key(a), y = key(z);
        if (x === null || y === null) return x === y ? cmp(name(a), name(z)) : x === null ? 1 : -1;
        const d = num ? x - y : cmp(x, y);
        return (dir === 'ascending' ? d : -d) || cmp(name(a), name(z));
      }).forEach(r => body.appendChild(r));
  };
  hs.forEach((th, i) => {
    const b = document.createElement('button'); b.type = 'button';
    while (th.firstChild) b.appendChild(th.firstChild);
    th.appendChild(b);
    b.addEventListener('click', () => {
      const num = th.dataset.type === 'num', cur = th.getAttribute('aria-sort');
      sortBy(i, cur === 'descending' ? 'ascending' : cur === 'ascending' ? 'descending' : (num ? 'descending' : 'ascending'));
    });
  });
  document.addEventListener('i18n', () => { const i = hs.findIndex(h => h.hasAttribute('aria-sort')); if (i >= 0 && !hs[i].dataset.type) sortBy(i, hs[i].getAttribute('aria-sort')); });
});
"""


NO2_STOPS = [(0, '#1f7a55'), (10, '#5dbb6c'), (20, '#f6b93b'), (30, '#ec6b33'), (40, '#c92f3f'), (60, '#8c2b7c')]



# ---------- how the air has changed (unique per city) and local links (8 Dec 2026) ----------
EU_JOIN = {**{c: 1958 for c in ('BE', 'DE', 'FR', 'IT', 'LU', 'NL')}, **{c: 1973 for c in ('DK', 'IE', 'GB')}, 'GR': 1981, 'ES': 1986, 'PT': 1986,
           **{c: 1995 for c in ('AT', 'FI', 'SE')}, **{c: 2004 for c in ('CY', 'CZ', 'EE', 'HU', 'LV', 'LT', 'MT', 'PL', 'SK', 'SI')}, 'BG': 2007, 'RO': 2007, 'HR': 2013}
EU_LEFT = {'GB': 2020}
CALIFORNIA = {'Los Angeles', 'San Francisco', 'Riverside', 'San Diego', 'Sacramento', 'San Jose', 'Fresno'}
ONTARIO = {'Toronto', 'Ottawa'}
PNAME = {'pm': 'PM2.5', 'no2': 'NO₂', 'so2': 'SO₂', 'pm10': 'PM10'}


def policy_applies(p, c, y):
    """does policy marker p (from the region page) apply to city c ({'n','c','lat','lon'}) in year y?"""
    w = p['where']; cc = c['c']; n = c['n']
    names = [fold(x.strip()) for x in re.split(r',| and ', w)]
    if fold(n) in names: return 3                                    # the city itself
    if w == 'EU': return 1 if EU_JOIN.get(cc, 9999) <= y < EU_LEFT.get(cc, 9999) else 0
    if w == 'Europe': return 1
    if w == 'Great Britain': return 2 if cc == 'GB' and n != 'Belfast' else 0
    if w == 'Spain': return 2 if cc == 'ES' else 0
    if w == 'United States': return 2 if cc == 'US' else 0
    if w == 'United States and Canada': return 2 if cc in ('US', 'CA') else 0
    if w == 'Eastern US': return 2 if cc == 'US' and c['lon'] > -95 else 0
    if w == 'California': return 2 if cc == 'US' and n in CALIFORNIA else 0
    if w == 'Ontario': return 2 if cc == 'CA' and n in ONTARIO else 0
    return 0                                                         # seas, other cities


def change_sentence(c, years, keys, pols):
    """the pollutant that changed most since its first year, the steepest five-year fall, and a policy from that time"""
    # a policy for this city itself: what has happened since
    last = years[-1]
    for p in sorted(pols, key=lambda p: -p['y']):
        if policy_applies(p, c, p['y']) != 3: continue
        for k in ('no2', 'pm', 'pm10', 'so2'):
            if k not in p['pol'] or k not in keys: continue
            v = c['v'][k]; yb = max(p['y'] - 1, years[0])
            if yb not in years or v[years.index(yb)] in (None, 0) or v[-1] is None: continue
            pc = round((v[-1] / v[years.index(yb)] - 1) * 100)
            if yb == p['y']:
                return T('chg_city0' + ('' if pc < 0 else '_up'), f'Since “{esc(p["t"])}” in {p["y"]}, {PNAME[k]} here has gone {"down" if pc < 0 else "up"} {abs(pc)}%, to {num(v[-1])} µg/m³ in {last}.',
                         t_policy=p['t'], py=p['y'], pol=PNAME[k], pct=abs(pc), v=num(v[-1]), year=last)
            return T('chg_city' + ('' if pc < 0 else '_up'), f'{PNAME[k]} here is {abs(pc)}% {"lower" if pc < 0 else "higher"} than in {yb}, the year before “{esc(p["t"])}” ({p["y"]}): {num(v[years.index(yb)])} µg/m³ then, {num(v[-1])} in {last}.',
                     t_policy=p['t'], py=p['y'], pol=PNAME[k], pct=abs(pc), yb=yb, a=num(v[years.index(yb)]), v=num(v[-1]), year=last)
    best = None
    pref = [k for k in ('pm', 'no2') if k in keys]
    for k in pref + [k for k in keys if k not in pref and k in PNAME]:
        if best is not None and k not in pref and abs(best[1]) >= 25: break   # SO2 / PM10 only if PM2.5 and NO2 barely changed
        v = c['v'].get(k) or []
        idx = [j for j, x in enumerate(v) if x is not None]
        if len(idx) < 10 or not v[idx[0]]: continue
        pc = (v[idx[-1]] / v[idx[0]] - 1) * 100
        if best is None or abs(pc) > abs(best[1]): best = (k, pc, idx)
    if best is None or abs(best[1]) < 10: return None
    k, pc, idx = best; v = c['v'][k]; y0 = years[idx[0]]
    if pc > 0:
        return T('chg_rise', f'The biggest change here is in {PNAME[k]}: up {round(pc)}% since {y0}.', pol=PNAME[k], pct=round(pc), y0=y0)
    drops = [(v[j] - v[j + 5]) / v[j] for j in idx if j + 5 in idx and v[j]]
    js = [j for j in idx if j + 5 in idx and v[j]]
    j = js[max(range(len(drops)), key=lambda i: drops[i])] if drops else idx[0]
    s0, s1 = years[j], years[j + 5] if j + 5 < len(years) else years[-1]
    cand = []
    for p in pols:
        if k not in p['pol'] or not (s0 - 1 <= p['y'] <= s1 - 1): continue
        sc = policy_applies(p, c, p['y'])
        if sc: cand.append((sc, -abs(p['y'] - s0), p))
    if cand:
        p = max(cand, key=lambda t: (t[0], t[1]))[2]
        return T('chg_fall_pol', f'The biggest change here is in {PNAME[k]}: down {abs(round(pc))}% since {y0}, with the steepest fall between {s0} and {s1}, around the time of “{esc(p["t"])}” ({p["y"]}).',
                 pol=PNAME[k], pct=abs(round(pc)), y0=y0, s0=s0, s1=s1, t_policy=p['t'], py=p['y'])
    return T('chg_fall', f'The biggest change here is in {PNAME[k]}: down {abs(round(pc))}% since {y0}, with the steepest fall between {s0} and {s1}.',
             pol=PNAME[k], pct=abs(round(pc)), y0=y0, s0=s0, s1=s1)


LOCAL = {   # official national air quality information (each link checked on 8 Dec 2026)
 'GB': ('UK-AIR (Defra)', 'https://uk-air.defra.gov.uk/'), 'IE': ('EPA Ireland', 'https://airquality.ie/'),
 'DE': ('Umweltbundesamt', 'https://www.umweltbundesamt.de/en/data/air/air-data'), 'FR': ('Atmo France', 'https://www.atmo-france.org/'),
 'ES': ('Índice de Calidad del Aire (MITECO)', 'https://ica.miteco.es/'), 'IT': ('ISPRA', 'https://www.isprambiente.gov.it/en/activities/air'),
 'NL': ('Luchtmeetnet (RIVM)', 'https://www.luchtmeetnet.nl/'), 'BE': ('IRCEL-CELINE', 'https://www.irceline.be/en'),
 'AT': ('Umweltbundesamt Austria', 'https://www.umweltbundesamt.at/luft'), 'CH': ('Federal Office for the Environment (FOEN)', 'https://www.bafu.admin.ch/bafu/en/home/topics/air.html'),
 'PL': ('GIOŚ air quality portal', 'https://powietrze.gios.gov.pl/pjp/home?lang=en'), 'CZ': ('Czech Hydrometeorological Institute', 'https://www.chmi.cz/'),
 'SK': ('SHMÚ', 'https://www.shmu.sk/en/?page=1&id=oko_imis'), 'HU': ('Hungarian air quality network', 'https://legszennyezettseg.met.hu/'),
 'SE': ('SMHI air quality data', 'https://www.smhi.se/data/miljo/luftmiljodata'), 'NO': ('Luftkvalitet.info', 'https://luftkvalitet.info/'),
 'DK': ('DCE, Aarhus University', 'https://envs.au.dk/en/research-areas/air-pollution-emissions-and-effects'), 'FI': ('Finnish Meteorological Institute', 'https://www.ilmatieteenlaitos.fi/ilmanlaatu'),
 'PT': ('QualAr (APA)', 'https://qualar.apambiente.pt/'), 'RO': ('Calitate Aer', 'https://www.calitateaer.ro/'),
 'HR': ('Kvaliteta zraka', 'https://iszz.azo.hr/iskzl/'), 'SI': ('ARSO', 'https://www.arso.gov.si/en/air/'),
 'LV': ('LVĢMC', 'https://videscentrs.lvgmc.lv/'), 'EE': ('Ohuseire', 'https://www.ohuseire.ee/'),
 'CY': ('Cyprus air quality', 'https://www.airquality.dli.mlsi.gov.cy/'), 'IS': ('Loftgæði (Environment Agency of Iceland)', 'https://loftgaedi.is/'),
 'US': ('AirNow', 'https://www.airnow.gov/'), 'PR': ('AirNow', 'https://www.airnow.gov/'),
 'CA': ('Air Quality Health Index (Environment Canada)', 'https://weather.gc.ca/mainmenu/airquality_menu_e.html'), 'MX': ('SINAICA (INECC)', 'https://sinaica.inecc.gob.mx/'),
}
EEA_AQI = ('European Air Quality Index (EEA)', 'https://airindex.eea.europa.eu/AQI/index.html')


def local_links(c, region):
    L = []
    if c['c'] in LOCAL: L.append(LOCAL[c['c']])
    if region == 'europe': L.append(EEA_AQI)
    if not L: return ''
    items = ''.join(f'<li><a href="{u}" rel="noopener">{esc(n)}</a></li>' for n, u in L)
    return f'<h2>{T("loc_h", "Local air quality information")}</h2><p class="note">{T("loc_p", "Live readings, alerts and advice come from the official networks:")}</p><ul class="loclinks">{items}</ul>'


def map_frame(href, title):
    """the region map embedded in the page (?embed), framed on the city"""
    # a placeholder: /mapload.js adds the iframe once the page has loaded and the map is near the screen
    return (f'<div class="xpf" data-src="{esc(href.replace("#", "?embed#", 1))}" data-title="{esc(title)}">'
            '<div class="xpl"><span class="xps" aria-hidden="true"></span><p class="xpm">Loading the map…</p>'
            '<button class="xpb" type="button" hidden>Show the interactive map</button></div></div>')


_ST = {}
def nomon(base, c, r=100):
    """no NO2 and no PM2.5 monitor (any year) within r km: the city's values carry no local station correction"""
    if base not in _ST:
        pts = []
        for k in ('no2', 'pm'):
            f = os.path.join(base, 'st', f'{k}.json')
            if os.path.exists(f):
                st = json.load(open(f)); used = {i for L in st['v'].values() for i, v in L}; pts += [st['s'][i][:2] for i in used]
        _ST[base] = pts
    kx = 111 * math.cos(math.radians(c['lat']))
    return not any(math.hypot((la - c['lat']) * 111, (lo - c['lon']) * kx) < r for la, lo in _ST[base])


def has100(meta, i):
    """does the region map have a 100 m street-level NO2 window for city i?"""
    return i is not None and str(i) in (meta or {}).get('d3', {}).get('cities', {})


def street_html(base, s, cname, meta=None, i=None, rg=None, last=None):
    """the interactive map at the top of each city page: cities with a 100 m window open on the street-level NO2
    estimate of its latest year, others on their latest NO2 year at 1 km"""
    if not has100(meta, i):
        if i is None: return ''
        return (f'<figure class="sm xp live">' + map_frame(f'../../#no2-{last}-{s}~km=40', f'Interactive air quality map of {cname}') + '</figure>')
    d3 = meta['d3']; d3y = max(d3.get('years') or [d3.get('year', 2024)])
    return (f'<figure class="sm xp live">' + map_frame(f'../../#no2-{d3y}-{s}~km=20', f'Interactive street-level NO₂ map of {cname}') + '</figure>')


def local_html(base, s, cname, has=False):
    if s not in LOCAL: return ''
    name, url, what = LOCAL[s]
    return (('' if has else '<h2>Street by street</h2>') + f'<p class="note">{"" if has else T("local_1km", f"This page and the map show {esc(cname)} at 1–10 km, the same way for every city.", t_city=cname) + " "}'
            f'<span>For measured detail on individual streets, see the city\'s own official map:</span> '
            f'<a href="{esc(url)}" rel="noopener">{esc(name)}</a>. <span>{esc(what)}</span>.</p>')


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


def fmtk(v):
    return f'{v:,.0f}' if v < 10000 else f'{v / 1000:.0f} thousand'


def sitemap(urls):
    """Keep the hand-written entries; replace the generated city block."""
    p = os.path.join(SITE, 'sitemap.xml'); t = open(p, encoding='utf8').read()
    t = re.sub(r'\s*<!-- cities -->.*?<!-- /cities -->', '', t, flags=re.S)
    m = re.search(r'<lastmod>([^<]+)</lastmod>', t); lm = f'<lastmod>{m.group(1)}</lastmod>' if m else ''   # same date as the map page
    block = '\n<!-- cities -->' + ''.join(f'\n<url><loc>{u}</loc>{lm}</url>' for u in urls) + '\n<!-- /cities -->'
    t = t.replace('</urlset>', block + '\n</urlset>')
    open(p, 'w', encoding='utf8').write(t)


ALL = []   # every city on a listed region's map, for /cities/ (draft menu)


def build_all():
    """/cities/: every city of the listed regions on one sortable page, with a filter box"""
    rows = sorted(ALL, key=lambda r: (fold(r[0]), r[2]))
    lasts = sorted({r[8] for r in rows})
    trs = ''.join(f'<tr><td><a href="{u}">{esc(n)}</a></td><td data-cc="{cc}">{esc(cn)}</td><td>{esc(rn)}</td><td data-v="{dv(pm)}">{num(pm)}</td><td data-v="{dv(no2)}">{num(no2)}</td></tr>'
                  for n, u, cn, cc, rn, _, pm, no2, _ in rows)
    regs = sorted({(r[5], r[4]) for r in rows}, key=lambda x: list(REGIONS).index(x[0]))
    yl = lasts[-1] if len(lasts) == 1 else f'{lasts[0]}–{lasts[-1]}'
    desc = f'Air quality in {len(rows)} cities across ' + ' and '.join(n for _, n in regs) + ': PM2.5 and NO₂ against the WHO guidelines, with a page and CSV for every city.'
    body = f"""<h1>All {len(rows)} cities</h1><p class="sub">Every city on the maps, A–Z. Select a city for its air since 1990, or a column heading to sort.</p>
<div class="filt"><input id="cityq" type="search" placeholder="Filter by city or country" aria-label="Filter cities" autocomplete="off"><span id="cityn" aria-live="polite"></span></div>
<div class="tw"><table class="ci sortable" id="allc"><caption class="vh">{len(rows)} cities. Select a column heading to sort.</caption><thead><tr><th scope="col" aria-sort="ascending">City</th><th scope="col">Country</th><th scope="col">Region</th><th scope="col" data-type="num">PM2.5 {yl}</th><th scope="col" data-type="num">NO₂ {yl}</th></tr></thead><tbody>{trs}</tbody></table></div>
<div class="btns">""" + ''.join(f'<a class="btn" href="/{s}/data/cities.csv" download>{esc(n)} cities (CSV)</a>' for s, n in regs) + """</div>
<p class="note">Annual means, µg/m³, latest year. WHO 2021 guidelines: PM2.5 5, NO₂ 10.</p>
<script src="sort.js" defer></script><script src="filter.js" defer></script>"""
    css = '<style>.filt{display:flex;align-items:center;gap:12px;margin:14px 0 6px}.filt input{font:inherit;font-size:16px;flex:0 1 340px;padding:9px 12px;border:1px solid var(--rule);border-radius:6px;background:var(--panel);color:var(--ink)}.filt span{font-size:13.5px;color:var(--mute)}#allc th:nth-child(3),#allc td:nth-child(3){text-align:left}</style>'
    d = os.path.join(SITE, 'cities'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'sort.js'), 'w', encoding='utf8').write(SORT_JS)
    open(os.path.join(d, 'filter.js'), 'w', encoding='utf8').write(FILTER_JS)
    ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': f'All {len(rows)} cities - Air Atlas', 'url': f'{ORIGIN}/cities/'}
    open(os.path.join(d, 'index.html'), 'w', encoding='utf8').write(page(f'All {len(rows)} cities: air pollution since 1990 - Air Atlas', desc, f'{ORIGIN}/cities/', css + body, True, '', 1, ld, cur='cities'))
    print(f'all cities: {len(rows)}')
    return [f'{ORIGIN}/cities/']


FILTER_JS = r"""/* filter the all-cities table by city or country as you type (accents ignored) */
(function () {
  var q = document.getElementById('cityq'), n = document.getElementById('cityn'), t = document.getElementById('allc'); if (!q || !t) return;
  var f = function (s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
  var rows = [].slice.call(t.tBodies[0].rows).map(function (r) { return [r, f(r.cells[0].textContent + ' ' + r.cells[1].textContent + ' ' + r.cells[2].textContent)]; });
  function go() { var v = f(q.value.trim()), k = 0; rows.forEach(function (x) { var on = !v || x[1].indexOf(v) >= 0; x[0].hidden = !on; if (on) k++; }); n.textContent = v ? k + (k === 1 ? ' city' : ' cities') : ''; }
  q.addEventListener('input', go); go();
})();
"""


if __name__ == '__main__':
    urls = []
    for r in REGIONS:
        u = build(r)
        if u: urls += u
    if NAV_ON: urls += build_all()
    sitemap(urls)
