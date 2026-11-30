"""Health toll for North America, with the same method as the Europe page (EEA approach, health.py / health1km_r.py).

AF = 1 - exp(-ln(RR)/10 * max(0, C - C0)); deaths = AF x baseline natural deaths, summed over 0.01 deg cells.
  PM2.5: RR 1.08 (95% CI 1.06-1.09) per 10 ug/m3, C0 = 5   (Chen & Hoek 2020)
  NO2:   RR 1.02 (95% CI 1.01-1.04) per 10 ug/m3, C0 = 10  (Huangfu & Atkinson 2020)
Concentrations: the station-corrected 0.1 deg maps (dl/na/fin.npz), bilinear to 0.01 deg; coastal cells take the nearest
land value. Population: GHSL GHS-POP 2020 at 0.01 deg (dl/na/popdens.npz), scaled over time by each country's World Bank
population. Baseline: World Bank crude death rate x 0.95 (natural causes). In the US the rate is spread over the states in
proportion to each state's crude death rate (CDC, all causes, 2015-2017 deaths / GHSL 2020 population), keeping the national
population-weighted mean unchanged; Canada and Mexico use one national rate.
PM2.5 and NO2 results overlap and must not be added.

python3 na_health.py [site/north-america]  ->  <out>/health.json
"""
import io, json, os, sys, urllib.request
import numpy as np
from scipy.ndimage import zoom, distance_transform_edt
import rasterio.features as rf
from rasterio.transform import from_origin

D = '/home/claude/dl/na'; DL = '/home/claude/dl'
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'north-america')
Y = list(range(1990, 2026)); RR = {'pm': (1.08, 1.06, 1.09, 5.0), 'no2': (1.02, 1.01, 1.04, 10.0)}
NAC = {'USA': 'US', 'CAN': 'CA', 'MEX': 'MX'}
NY, NX = 4500, 7000                       # 0.01 deg, 15-60 N, 130-60 W, row 0 = south
UA = {'User-Agent': 'airmaps.earth build (https://airmaps.earth)'}


def get(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r: open(path, 'wb').write(r.read())
    return path


# ---- World Bank population and crude death rate, 1990 onwards
wbp = f'{D}/worldbank.json'
if not os.path.exists(wbp):
    WB = {}
    for c in NAC:
        WB[c] = {}
        for ind in ('SP.POP.TOTL', 'SP.DYN.CDRT.IN'):
            u = f'https://api.worldbank.org/v2/country/{c}/indicator/{ind}?format=json&per_page=200&date=1990:2025'
            rows = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))[1]
            WB[c][ind] = {r['date']: r['value'] for r in rows if r['value'] is not None}
    json.dump(WB, open(wbp, 'w'))
WB = json.load(open(wbp))
def wb(c, ind, y):
    d = WB[c][ind]; ks = sorted(int(k) for k in d); yy = min(max(y, ks[0]), ks[-1]); return d[str(yy)]

# ---- grids
P = np.load(f'{D}/popdens.npz')['p001']
POP = (P * ((111.32 * 0.01) ** 2 * np.cos(np.radians(15.005 + 0.01 * np.arange(NY))))[:, None]).astype(np.float32)
TR = from_origin(-130, 60, 0.01, 0.01)
g0 = json.load(open(f'{DL}/ne_50m_admin0.geojson'))
R0 = rf.rasterize([(f['geometry'], i + 1) for i, f in enumerate(g0['features']) if f['properties']['ADM0_A3'] in NAC],
                  out_shape=(NY, NX), transform=TR, fill=0, dtype='int16')[::-1]
code_of = {i + 1: f['properties']['ADM0_A3'] for i, f in enumerate(g0['features']) if f['properties']['ADM0_A3'] in NAC}
CM = np.zeros((NY, NX), np.int8)          # 1 USA, 2 CAN, 3 MEX
for i, c in code_of.items(): CM[R0 == i] = list(NAC).index(c) + 1
masks = {c: CM == j + 1 for j, c in enumerate(NAC)}

# ---- US state baseline: crude death rate by state, relative to the national rate
g1 = json.load(open(get('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_1_states_provinces.geojson', f'{D}/ne_50m_admin1.geojson')))
states = [f for f in g1['features'] if f['properties'].get('adm0_a3') == 'USA']
RS = rf.rasterize([(f['geometry'], i + 1) for i, f in enumerate(states)], out_shape=(NY, NX), transform=TR, fill=0, dtype='int16')[::-1]
cdc = json.load(open(get('https://data.cdc.gov/resource/bi63-dtpu.json?cause_name=All%20causes&$limit=5000', f'{D}/cdc_all_causes_state.json')))
dth = {}
for r in cdc:
    if int(r['year']) in (2015, 2016, 2017) and r['state'] != 'United States': dth[r['state']] = dth.get(r['state'], 0) + float(r['deaths']) / 3
FG = np.ones((NY, NX), np.float32); us = masks['USA']; tot_d = sum(dth.values()); tot_p = float(POP[us].sum()); used = 0
for i, f in enumerate(states):
    n = f['properties']['name']; m = RS == i + 1
    if n not in dth or not m.any(): continue
    pp = float(POP[m].sum())
    if pp < 1000: continue
    FG[m] = (dth[n] / tot_d) / (pp / tot_p); used += 1
w = POP[us]; FG[us] /= float((FG[us] * w).sum() / w.sum())     # national population-weighted mean stays 1
print(f'US state baseline from {used} states; range {FG[us][w > 0].min():.2f}-{FG[us][w > 0].max():.2f}', flush=True)

# ---- concentrations, 0.1 deg -> 0.01 deg
F = np.load(f'{D}/fin.npz')
def fine(k, y):
    a = F[f'{k}_{y}'].astype(np.float32); bad = ~np.isfinite(a)
    if bad.any():
        _, (ii, jj) = distance_transform_edt(bad, return_indices=True); a = a[ii, jj]   # coast: nearest land value
    f = zoom(np.pad(a, 1, mode='edge'), 10, order=1); return f[5:5 + NY, 5:5 + NX]
def af(Cf, rr, c0): return 1 - np.exp(-np.log(rr) / 10 * np.clip(Cf - c0, 0, None))

# ---- cities: cells within 15 km of the centre
sys.path.insert(0, os.path.dirname(__file__)); from na_cities import CITIES
meta = json.load(open(os.path.join(OUT, 'meta.json'))); cities = meta['cities']
LA = 15.005 + 0.01 * np.arange(NY); LO = -129.995 + 0.01 * np.arange(NX); cmask = {}
for ci in cities:
    r0, c0 = int((ci['lat'] - 15.005) / 0.01), int((ci['lon'] + 129.995) / 0.01); sl = (slice(max(r0 - 20, 0), r0 + 21), slice(max(c0 - 25, 0), c0 + 26))
    dy = (LA[sl[0]][:, None] - ci['lat']) * 111.2; dx = (LO[sl[1]][None, :] - ci['lon']) * 111.2 * np.cos(np.radians(ci['lat']))
    c3 = {v: k for k, v in NAC.items()}.get(ci['c'])
    if c3: cmask[ci['n']] = (sl, dx * dx + dy * dy <= 225, c3)

out = {'years': Y, 'method': __doc__, 'countries': {}, 'total': {}, 'cities': {n: {'pop': [], 'pm': [], 'no2': []} for n in cmask},
       'resolution': '1 km (from the 10 km maps)', 'baseline': 'national (World Bank); US by state (CDC)'}
recs = {c: {'name': c, 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []} for c in NAC}
tot = {k: np.zeros((len(Y), 3)) for k in RR}
for j, y in enumerate(Y):
    Fk = {k: fine(k, y) for k in RR}
    for c, rec in recs.items():
        m = masks[c]; p = POP[m] * wb(c, 'SP.POP.TOTL', y) / wb(c, 'SP.POP.TOTL', 2020); base = p * wb(c, 'SP.DYN.CDRT.IN', y) / 1000 * 0.95 * FG[m]
        rec['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items():
            Cf = Fk[k][m]; rec['pwe_' + k].append(round(float((Cf * p).sum() / max(p.sum(), 1)), 2))
            d = [float((af(Cf, r, c0) * base).sum()) for r in (r0, r1, r2)]; rec[k].append([round(x) for x in d]); tot[k][j] += d
    for n, (sl, mm, c3) in cmask.items():
        p = POP[sl][mm] * wb(c3, 'SP.POP.TOTL', y) / wb(c3, 'SP.POP.TOTL', 2020); base = p * wb(c3, 'SP.DYN.CDRT.IN', y) / 1000 * 0.95 * FG[sl][mm]
        out['cities'][n]['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items(): out['cities'][n][k].append([round(float((af(Fk[k][sl][mm], r, c0) * base).sum())) for r in (r0, r1, r2)])
    print(y, 'PM2.5', {c: recs[c]['pm'][-1][0] for c in recs}, 'NO2', round(tot['no2'][j][0]), flush=True)
out['countries'] = {NAC[c]: r for c, r in recs.items()}
out['total'] = {k: [[round(x) for x in row] for row in v] for k, v in tot.items()}
json.dump(out, open(os.path.join(OUT, 'health.json'), 'w'), separators=(',', ':'))
for c, r in out['countries'].items():
    j = Y.index(2019); print(c, 'pop', r['pop'][j], 'pw PM2.5', r['pwe_pm'][j], 'deaths 2019 PM2.5', r['pm'][j], 'NO2', r['no2'][j])
