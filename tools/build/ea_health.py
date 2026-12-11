"""Health toll for East Asia, with the same method as the Europe and North America pages (EEA approach, na_health.py).

AF = 1 - exp(-ln(RR)/10 * max(0, C - C0)); deaths = AF x baseline natural deaths, summed over 0.01 deg cells.
  PM2.5: RR 1.08 (95% CI 1.06-1.09) per 10 ug/m3, C0 = 5   (Chen & Hoek 2020)
  NO2:   RR 1.02 (95% CI 1.01-1.04) per 10 ug/m3, C0 = 10  (Huangfu & Atkinson 2020); from 2005 (satellite NO2 starts then)
Concentrations: the station-corrected 0.1 deg maps (dl/ea/fin.npz), bilinear to 0.01 deg; coastal cells take the nearest
land value. Population: GHSL GHS-POP 2020 at 0.01 deg (dl/ea/popdens.npz, ea_popdens.py), scaled over time by each
country's population. Baseline: crude death rate x 0.95 (natural causes), one national rate per country and year:
World Bank (China, Japan, South Korea, North Korea, Mongolia, Hong Kong, Macau); Taiwan from the Ministry of the Interior
(2024 Taiwan Health and Welfare Report, table 1: 2000, 2005, 2010, 2012-2023; years between are interpolated, earlier and
later years held). Not yet spread over provinces or prefectures, so places with a younger population than their country
(Tokyo, Shenzhen) are overestimated and older ones underestimated. PM2.5 and NO2 results overlap and must not be added.

python3 ea_health.py <site/east-asia>  ->  <out>/health.json (reads <out>/meta.json for the cities)
"""
import json, os, sys
import numpy as np
from scipy.ndimage import zoom, distance_transform_edt
import rasterio.features as rf
from rasterio.transform import from_origin

D = '/home/claude/dl/ea'; DL = '/home/claude/dl'
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'site', 'east-asia')
Y = list(range(2005, 2026))   # as the page (ea_export.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regionlib import RR   # EEA relative risks, shared
EAC = {'CHN': 'CN', 'HKG': 'HK', 'MAC': 'MO', 'TWN': 'TW', 'JPN': 'JP', 'KOR': 'KR', 'PRK': 'KP', 'MNG': 'MN'}
LA0, LO0, NY, NX = 18.0, 73.0, 3600, 7300   # 0.01 deg, row 0 = south; the 0.1 deg map grid has centres 18.05 / 73.05

# ---- population and crude death rate
WB = json.load(open(f'{D}/worldbank.json'))   # World Bank API: SP.POP.TOTL, SP.DYN.CDRT.IN, 1990 onwards
TW = {'SP.POP.TOTL': {2000: 22277e3, 2005: 22770e3, 2010: 23162e3, 2012: 23316e3, 2013: 23374e3, 2014: 23434e3, 2015: 23492e3,
                      2016: 23540e3, 2017: 23571e3, 2018: 23589e3, 2019: 23603e3, 2020: 23561e3, 2021: 23375e3, 2022: 23265e3, 2023: 23420e3},
      'SP.DYN.CDRT.IN': {2000: 5.7, 2005: 6.1, 2010: 6.3, 2012: 6.6, 2013: 6.7, 2014: 7.0, 2015: 7.0, 2016: 7.3, 2017: 7.3,
                         2018: 7.3, 2019: 7.5, 2020: 7.3, 2021: 7.8, 2022: 8.9, 2023: 8.8}}
def wb(c, ind, y):
    d = TW[ind] if c == 'TWN' else {int(k): v for k, v in WB[c][ind].items()}
    ks = sorted(d); return float(np.interp(y, ks, [d[k] for k in ks]))   # held flat outside the years given

# ---- grids
P0 = np.load(f'{D}/popdens.npz')['p001']
POP = (P0 * ((111.32 * 0.01) ** 2 * np.cos(np.radians(LA0 + 0.005 + 0.01 * np.arange(NY))))[:, None]).astype(np.float32); del P0
TR = from_origin(LO0, LA0 + NY * 0.01, 0.01, 0.01)
g0 = json.load(open(f'{DL}/ne_50m_admin0.geojson'))
feats = [f for f in g0['features'] if f['properties']['ADM0_A3'] in EAC]
CM = rf.rasterize([(f['geometry'], list(EAC).index(f['properties']['ADM0_A3']) + 1) for f in feats],
                  out_shape=(NY, NX), transform=TR, fill=0, dtype='uint8')[::-1].copy()
NC = len(EAC) + 1

# ---- concentrations, 0.1 deg -> 0.01 deg
F = np.load(f'{D}/fin.npz')
def fine(k, y):
    if f'{k}_{y}' not in F.files: return None
    a = F[f'{k}_{y}'].astype(np.float32); bad = ~np.isfinite(a)
    if bad.all(): return None
    if bad.any():
        _, (ii, jj) = distance_transform_edt(bad, return_indices=True); a = a[ii, jj]   # coast: nearest land value
    f = zoom(np.pad(a, 1, mode='edge'), 10, order=1); return f[5:5 + NY, 5:5 + NX]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regionlib import af   # shared EEA attributable fraction

# ---- cities: cells within 15 km of the centre
meta = json.load(open(os.path.join(OUT, 'meta.json'))); cities = meta['cities']
LA = LA0 + 0.005 + 0.01 * np.arange(NY); LO = LO0 + 0.005 + 0.01 * np.arange(NX); cmask = {}
for ci in cities:
    r0, c0 = int((ci['lat'] - LA0) / 0.01), int((ci['lon'] - LO0) / 0.01)
    sl = (slice(max(r0 - 20, 0), r0 + 21), slice(max(c0 - 25, 0), c0 + 26))
    dy = (LA[sl[0]][:, None] - ci['lat']) * 111.2; dx = (LO[sl[1]][None, :] - ci['lon']) * 111.2 * np.cos(np.radians(ci['lat']))
    cmask[ci['n']] = (sl, dx * dx + dy * dy <= 225)

out = {'years': Y, 'method': __doc__, 'countries': {}, 'total': {}, 'cities': {n: {'pop': [], 'pm': [], 'no2': []} for n in cmask},
       'resolution': '1 km (from the 10 km maps)', 'baseline': 'national: World Bank crude death rates; Taiwan, Ministry of the Interior'}
recs = {c: {'name': c, 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []} for c in EAC}
tot = {k: [] for k in RR}
CMf = CM.ravel()
for j, y in enumerate(Y):
    ps = np.zeros(NC, np.float32); cd = np.zeros(NC, np.float32)
    for i, c in enumerate(EAC): ps[i + 1] = wb(c, 'SP.POP.TOTL', y) / wb(c, 'SP.POP.TOTL', 2020); cd[i + 1] = wb(c, 'SP.DYN.CDRT.IN', y)
    P = POP * ps[CM]; B = P * (cd[CM] / 1000 * 0.95); Pf = P.ravel()
    cpop = np.bincount(CMf, weights=Pf, minlength=NC)
    for i, c in enumerate(EAC): recs[c]['pop'].append(round(float(cpop[i + 1])))
    for k, (r0, r1, r2, c0) in RR.items():
        Cf = fine(k, y)
        if Cf is None:
            for c in EAC: recs[c]['pwe_' + k].append(None); recs[c][k].append(None)
            for n in cmask: out['cities'][n][k].append(None)
            tot[k].append(None); continue
        cw = np.bincount(CMf, weights=(Cf * P).ravel(), minlength=NC)
        dc = [np.bincount(CMf, weights=(af(Cf, rr, c0) * B).ravel(), minlength=NC) for rr in (r0, r1, r2)]
        for i, c in enumerate(EAC):
            recs[c]['pwe_' + k].append(round(float(cw[i + 1] / max(cpop[i + 1], 1)), 2)); recs[c][k].append([round(float(x[i + 1])) for x in dc])
        tot[k].append([round(float(x[1:].sum())) for x in dc])
        for n, (sl, mm) in cmask.items():
            out['cities'][n][k].append([round(float((af(Cf[sl][mm], r, c0) * B[sl][mm]).sum())) for r in (r0, r1, r2)])
        del Cf
    for n, (sl, mm) in cmask.items(): out['cities'][n]['pop'].append(round(float(P[sl][mm].sum())))
    print(y, 'PM2.5', {EAC[c]: recs[c]['pm'][-1][0] for c in recs}, 'NO2', tot['no2'][-1] and tot['no2'][-1][0], flush=True)
    del P, B
out['countries'] = {EAC[c]: r for c, r in recs.items()}
out['total'] = tot
json.dump(out, open(os.path.join(OUT, 'health.json'), 'w'), separators=(',', ':'))
j = Y.index(2019)
for c, r in out['countries'].items():
    print(c, 'pop', r['pop'][j], 'pw PM2.5', r['pwe_pm'][j], 'deaths 2019 PM2.5', r['pm'][j], 'NO2', r['no2'][j])
