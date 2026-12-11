"""Health toll for North America, with the same method as the Europe page (EEA approach, health.py / health1km_r.py).

AF = 1 - exp(-ln(RR)/10 * max(0, C - C0)); deaths = AF x baseline natural deaths, summed over 0.01 deg cells.
  PM2.5: RR 1.08 (95% CI 1.06-1.09) per 10 ug/m3, C0 = 5   (Chen & Hoek 2020)
  NO2:   RR 1.02 (95% CI 1.01-1.04) per 10 ug/m3, C0 = 10  (Huangfu & Atkinson 2020)
Concentrations: the station-corrected 0.1 deg maps (dl/na/fin.npz), bilinear to 0.01 deg; coastal cells take the nearest
land value. Population: GHSL GHS-POP 2020 at 0.01 deg (dl/na/popdens.npz), scaled over time by each country's World Bank
population. Baseline: World Bank crude death rate x 0.95 (natural causes). In the US the rate is spread over the states in
proportion to each state's crude death rate (CDC, all causes, 2015-2017 deaths / GHSL 2020 population), keeping the national
population-weighted mean unchanged; Canadian provinces (Statistics Canada) and Mexican states (INEGI) the same way.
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
Y = list(range(1990, 2026))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regionlib import RR   # EEA relative risks, shared
NAC = {'USA': 'US', 'CAN': 'CA', 'MEX': 'MX'}
NY, NX = 4500, 7000                       # 0.01 deg, 15-60 N, 130-60 W, row 0 = south
UA = {'User-Agent': 'airatlas.cc build (https://airatlas.cc)'}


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

# ---- regional baseline: each state's / province's crude death rate relative to its country's, from national statistics;
# within each country the population-weighted mean is kept at 1, so the World Bank national rate still sets the total.
#   US: CDC all-cause deaths by state 2015-2017 over GHSL population; Canada: Statistics Canada table 13-10-0710-01, crude
#   rate 2015-2019; Mexico: INEGI EDR 2023, crude rate by state of residence (bulletin 661/24, chart 4).
A1 = json.load(open(get('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson', f'{D}/ne_10m_admin1.geojson')))
SHOW = {'Distrito Federal': 'Mexico City', 'México': 'State of Mexico', 'Québec': 'Quebec'}
MXN = {'Distrito Federal': 'Ciudad de México', 'Coahuila': 'Coahuila de Zaragoza', 'Michoacán': 'Michoacán de Ocampo', 'Veracruz': 'Veracruz de Ignacio de la Llave'}
REG = [(f['properties']['adm0_a3'], f['properties']['name'], f) for f in A1['features'] if f['properties'].get('adm0_a3') in NAC and f['properties'].get('name')]
RS = rf.rasterize([(f['geometry'], i + 1) for i, (_, _, f) in enumerate(REG)], out_shape=(NY, NX), transform=TR, fill=0, dtype='int16')[::-1]
RS = np.where(CM > 0, RS, 0).astype(np.int16)                       # only cells inside the three countries
NR = len(REG) + 1; rpop = np.bincount(RS.ravel(), weights=POP.ravel(), minlength=NR)
cdc = json.load(open(get('https://data.cdc.gov/resource/bi63-dtpu.json?cause_name=All%20causes&$limit=5000', f'{D}/cdc_all_causes_state.json')))
dth = {}
for r in cdc:
    if int(r['year']) in (2015, 2016, 2017) and r['state'] != 'United States': dth[r['state']] = dth.get(r['state'], 0) + float(r['deaths']) / 3
CA = json.load(open(f'{D}/ca_prov_cdr.json'))['rates']; MX = json.load(open(f'{D}/mx_state_cdr_2023.json'))['per100k']
rate = np.full(NR, np.nan)
for i, (c, n, _) in enumerate(REG):
    if rpop[i + 1] < 1000: continue
    if c == 'USA' and n in dth: rate[i + 1] = dth[n] / rpop[i + 1] * 1000
    elif c == 'CAN':
        r = CA.get(SHOW.get(n, n), {}); v = [r[str(y)] for y in range(2015, 2020) if str(y) in r]
        if v: rate[i + 1] = float(np.mean(v))
    elif c == 'MEX' and MXN.get(n, n) in MX: rate[i + 1] = MX[MXN.get(n, n)] / 100
rcountry = np.array([0] + [list(NAC).index(c) + 1 for c, _, _ in REG])
fac = np.ones(NR)
for j, c in enumerate(NAC):
    sel = (rcountry == j + 1) & np.isfinite(rate)
    mean = float((rate[sel] * rpop[sel]).sum() / rpop[sel].sum())
    fac[sel] = rate[sel] / mean
    print(f'{c}: regional baseline for {sel.sum()} of {(rcountry == j + 1).sum()} regions, range {fac[sel].min():.2f}-{fac[sel].max():.2f}', flush=True)
FG = fac[RS].astype(np.float32)
for j, c in enumerate(NAC):                                          # exact: country population-weighted mean of FG = 1
    m = masks[c]; w = POP[m]; FG[m] /= float((FG[m] * w).sum() / w.sum())

# ---- concentrations, 0.1 deg -> 0.01 deg
F = np.load(f'{D}/fin.npz')
def fine(k, y):
    a = F[f'{k}_{y}'].astype(np.float32); bad = ~np.isfinite(a)
    if bad.any():
        _, (ii, jj) = distance_transform_edt(bad, return_indices=True); a = a[ii, jj]   # coast: nearest land value
    f = zoom(np.pad(a, 1, mode='edge'), 10, order=1); return f[5:5 + NY, 5:5 + NX]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regionlib import af   # shared EEA attributable fraction

# ---- cities: cells within 15 km of the centre
sys.path.insert(0, os.path.dirname(__file__)); from na_cities import CITIES
meta = json.load(open(os.path.join(OUT, 'meta.json'))); cities = meta['cities']
LA = 15.005 + 0.01 * np.arange(NY); LO = -129.995 + 0.01 * np.arange(NX); cmask = {}
for ci in cities:
    r0, c0 = int((ci['lat'] - 15.005) / 0.01), int((ci['lon'] + 129.995) / 0.01); sl = (slice(max(r0 - 20, 0), r0 + 21), slice(max(c0 - 25, 0), c0 + 26))
    dy = (LA[sl[0]][:, None] - ci['lat']) * 111.2; dx = (LO[sl[1]][None, :] - ci['lon']) * 111.2 * np.cos(np.radians(ci['lat']))
    c3 = {v: k for k, v in NAC.items()}.get(ci['c'])
    if c3: cmask[ci['n']] = (sl, dx * dx + dy * dy <= 225, c3)

out = {'years': Y, 'method': __doc__, 'countries': {}, 'total': {}, 'regions': {}, 'cities': {n: {'pop': [], 'pm': [], 'no2': []} for n in cmask},
       'resolution': '1 km (from the 10 km maps)', 'baseline': 'regional: US states (CDC), Canadian provinces (Statistics Canada), Mexican states (INEGI), within World Bank national rates'}
recs = {c: {'name': c, 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []} for c in NAC}
regs = {i + 1: {'c': NAC[c], 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []} for i, (c, n, _) in enumerate(REG) if rpop[i + 1] >= 1000}
tot = {k: np.zeros((len(Y), 3)) for k in RR}
CMf = CM.ravel(); RSf = RS.ravel()
for j, y in enumerate(Y):
    Fk = {k: fine(k, y) for k in RR}
    ps = np.zeros(4, np.float32); cd = np.zeros(4, np.float32)
    for i, c in enumerate(NAC): ps[i + 1] = wb(c, 'SP.POP.TOTL', y) / wb(c, 'SP.POP.TOTL', 2020); cd[i + 1] = wb(c, 'SP.DYN.CDRT.IN', y)
    P = POP * ps[CM]; B = P * cd[CM] / 1000 * 0.95 * FG; Pf = P.ravel()
    cpop = np.bincount(CMf, weights=Pf, minlength=4); rp = np.bincount(RSf, weights=Pf, minlength=NR)
    for i, c in enumerate(NAC): recs[c]['pop'].append(round(float(cpop[i + 1])))
    for r in regs: regs[r]['pop'].append(round(float(rp[r])))
    for k, (r0, r1, r2, c0) in RR.items():
        Cf = Fk[k]; CP = (Cf * P).ravel()
        cw = np.bincount(CMf, weights=CP, minlength=4); rw = np.bincount(RSf, weights=CP, minlength=NR)
        dc = []; dr = []
        for rr in (r0, r1, r2):
            Df = (af(Cf, rr, c0) * B).ravel(); dc.append(np.bincount(CMf, weights=Df, minlength=4)); dr.append(np.bincount(RSf, weights=Df, minlength=NR))
        for i, c in enumerate(NAC):
            recs[c]['pwe_' + k].append(round(float(cw[i + 1] / max(cpop[i + 1], 1)), 2)); d = [float(x[i + 1]) for x in dc]
            recs[c][k].append([round(x) for x in d]); tot[k][j] += d
        for r in regs:
            regs[r]['pwe_' + k].append(round(float(rw[r] / max(rp[r], 1)), 2)); regs[r][k].append([round(float(x[r])) for x in dr])
    for k in ('pm10', 'o3', 'so2'):                                   # the other pollutants: state averages only
        if f'{k}_{y}' not in F.files: continue
        rw = np.bincount(RSf, weights=(fine(k, y) * P).ravel(), minlength=NR)
        for r in regs: regs[r].setdefault('pwe_' + k, []).append(round(float(rw[r] / max(rp[r], 1)), 2))
    for n, (sl, mm, c3) in cmask.items():
        p = P[sl][mm]; b = B[sl][mm]
        out['cities'][n]['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items(): out['cities'][n][k].append([round(float((af(Fk[k][sl][mm], r, c0) * b).sum())) for r in (r0, r1, r2)])
    print(y, 'PM2.5', {c: recs[c]['pm'][-1][0] for c in recs}, 'NO2', round(tot['no2'][j][0]), flush=True)
out['regions'] = {SHOW.get(REG[r - 1][1], REG[r - 1][1]): {kk: vv for kk, vv in v.items() if kk not in ('pwe_pm10', 'pwe_o3', 'pwe_so2')} for r, v in regs.items()}
# state and province averages for the map hover: regions.json (population-weighted means, every pollutant and year)
# and regions.png, the state index of each 0.1 deg map cell (0 = none), first row = south, like the map layers
from PIL import Image
order = sorted(regs); ix = {r: i + 1 for i, r in enumerate(order)}
grid = np.zeros_like(RS[5::10, 5::10], dtype=np.uint8); g01 = RS[5::10, 5::10]
for r in order: grid[g01 == r] = ix[r]
Image.fromarray(grid).save(os.path.join(OUT, 'regions.png'), optimize=True)
json.dump({'years': Y, 'note': 'population-weighted mean of the station-corrected maps (GHSL population)',
           'names': [SHOW.get(REG[r - 1][1], REG[r - 1][1]) for r in order], 'c': [regs[r]['c'] for r in order],
           'v': {k: [regs[r].get('pwe_' + k, []) for r in order] for k in ('pm', 'no2', 'pm10', 'o3', 'so2')}},
          open(os.path.join(OUT, 'regions.json'), 'w'), separators=(',', ':'))
out['countries'] = {NAC[c]: r for c, r in recs.items()}
out['total'] = {k: [[round(x) for x in row] for row in v] for k, v in tot.items()}
json.dump(out, open(os.path.join(OUT, 'health.json'), 'w'), separators=(',', ':'))
for c, r in out['countries'].items():
    j = Y.index(2019); print(c, 'pop', r['pop'][j], 'pw PM2.5', r['pwe_pm'][j], 'deaths 2019 PM2.5', r['pm'][j], 'NO2', r['no2'][j])
