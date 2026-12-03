"""Windows for the extra 10 m photo tiles (tlhx): every 100 m NO₂ window (meta.json d3.cities) that the city 10 m tiles
(tlh) do not already cover, on exactly the NO₂ window's grid (28 km square), so photo and NO₂ line up.

    python3 tools/build/tlhx_windows.py [--years 2017,...]   -> data/tlhx_<region>.json, meta.json tlhx {w, years}

data/tlhx_<region>.json: {id: {lat0, lat1, lon0, lon1, nx: 834, ny: 834}}, id = the NO₂ window id. photos_more.py
(--only tlhx:<years>, PHOTO_TLHX=<that file>) exports each window as 3 x 3 tiles of 834 px (~10 m) to
<region prefix>tlhx/<year>/<id>_<row><col>.avif, colour-matched to that year's Timelapse photo (2022 for 2023-25).
meta.json tlhx.years lists the years the page may load; set it once a year is on R2: --set north-america:2024,2025
(one region) or --years 2017,...,2025 (both)."""
import json, os, sys
import numpy as np

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
METAS = {'europe': ['/home/claude/site5/meta.json', os.path.join(REPO, 'site/europe/meta.json')],
         'north-america': [os.path.join(REPO, 'site/north-america/meta.json')]}
years = None; per = {}
if '--years' in sys.argv:
    years = [int(y) for y in sys.argv[sys.argv.index('--years') + 1].split(',') if y]
for a in sys.argv:          # --set north-america:2024,2025 sets one region's years
    if ':' in a and a.split(':')[0] in METAS: per[a.split(':')[0]] = [int(y) for y in a.split(':')[1].split(',') if y]

for reg, paths in METAS.items():
    m = json.load(open(paths[-1]))
    if reg == 'europe':
        H = [[c['lat0'], c['lat1'], c['lon0'], c['lon1']] for c in m['tlc']['cities'].values()]
    else:
        H = m['tlw']['w'][:len(m['tlh']['c'])]
    out = {}
    for k, d in m['d3']['cities'].items():
        lat0, lon0 = d['lat0'], d['lon0']; lat1 = lat0 + d['ny'] * d['dlat']; lon1 = lon0 + d['nx'] * d['dlon']
        la = lat0 + (np.arange(20) + .5) / 20 * (lat1 - lat0); lo = lon0 + (np.arange(20) + .5) / 20 * (lon1 - lon0)
        LA, LO = np.meshgrid(la, lo)
        cov = np.mean(np.any([(LA >= b[0]) & (LA <= b[1]) & (LO >= b[2]) & (LO <= b[3]) for b in H], axis=0))
        if cov < 0.9:
            out[k] = dict(lat0=round(lat0, 6), lat1=round(lat1, 6), lon0=round(lon0, 6), lon1=round(lon1, 6), nx=834, ny=834)
    json.dump(out, open(os.path.join(REPO, 'data', f'tlhx_{reg}.json'), 'w'))
    for p in paths:
        if not os.path.exists(p): continue
        mm = json.load(open(p)); old = (mm.get('tlhx') or {}).get('years', [])
        ys = per.get(reg, years if years is not None else old)
        mm['tlhx'] = {'w': {k: [v['lat0'], v['lat1'], v['lon0'], v['lon1']] for k, v in out.items()}, 'years': sorted(ys)}
        json.dump(mm, open(p, 'w'), separators=(',', ':'))
    print(reg, len(m['d3']['cities']), 'NO₂ windows,', len(out), 'need 10 m tiles; years', ys)
