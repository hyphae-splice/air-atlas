"""Health toll at 1 km, with regional baseline mortality: each country's crude death rate (World Bank, per year) is spread over its
NUTS 3 regions in proportion to Eurostat regional crude death rates (2017-19, 2022-23 mean), keeping the national
population-weighted mean unchanged. Countries without NUTS data keep a single national rate.
Original note: Health toll at 1 km (as the EEA does): same risk functions and baseline as health.py, but exposure and population on the
0.01 deg grid. 1 km concentrations = the station-corrected 1 km maps (satellite years) or, before them, the first satellite
year's 1 km pattern scaled by the corrected 0.1 deg change. Population: GHSL 2020 at 1 km, scaled over time by World Bank totals."""
import json, numpy as np, os
from scipy.ndimage import zoom
import rasterio.features as rf
from rasterio.transform import from_origin
DL = '/home/claude/dl'; S = '/home/claude/site5'
exec(open('/home/claude/work/health.py').read().split("out = {'years'")[0])  # imports + constants
C = np.load(f'{DL}/fin_corr.npz'); WB = json.load(open(f'{DL}/worldbank.json')); PD = np.load(f'{DL}/popdens.npz')
U001 = np.clip((PD['p001'] - 100) / 400, 0, 1).astype(np.float32)
POP = (PD['p001'] * (1.112 * 1.112 * np.cos(np.radians(34.005 + 0.01 * np.arange(3600))))[:, None]).astype(np.float32)
g = json.load(open(f'{DL}/countries.geojson')); codes = sorted({f['properties']['ADM0_A3'] for f in g['features']}); idx = {c: i + 1 for i, c in enumerate(codes)}
R1 = rf.rasterize([(f['geometry'], idx[f['properties']['ADM0_A3']]) for f in g['features']], out_shape=(3600, 7000), transform=from_origin(-25, 70, 0.01, 0.01), fill=0, dtype='int16')[::-1]
def up(a, n):
    f = zoom(np.pad(a.astype(np.float32), 1, mode='edge'), n, order=1); off = n // 2; return f[off:off + 180 * n, off:off + 350 * n]
CH = json.load(open('/home/claude/work/validation_v8.json'))['chosen']
def Rfine(k, y):
    Rs = [C[f'R{j}_{k}_{y}'] for j in range(2) if f'R{j}_{k}_{y}' in C]
    return up(Rs[0], 20) if len(Rs) == 1 else (1 - U001) * up(Rs[0], 20) + U001 * up(Rs[1], 20)
FIRST = {'pm': 1998, 'no2': 2005}
def fine_corr(k, y):
    p = f"{os.environ.get('FINE_DIR', DL + '/fine')}/{k}_{y}.npy"
    if os.path.exists(p): return np.nan_to_num(np.load(p).astype(np.float32) * np.exp(Rfine(k, y)), nan=0.0)
    y0 = FIRST[k]; base = fine_corr(k, y0)  # earlier years: first satellite year's 1 km pattern x corrected 0.1 deg change
    with np.errstate(all='ignore'): ch = np.nan_to_num(C[f'{k}_{y}'].astype(np.float32) / C[f'{k}_{y0}'].astype(np.float32), nan=1.0, posinf=1.0)
    return base * up(ch.reshape(180, 2, 350, 2).mean((1, 3)), 20)  # 0.1 -> 0.2 deg, then bilinear to 1 km
masks = {c: (R1 == idx[c]) for c in EUR if c in idx}
cover = {c: float(POP[m].sum()) / (wb(c, 'SP.POP.TOTL', 2020) or 1) for c, m in masks.items()}
RATE = np.load(f'{DL}/eurostat/cdr_nuts3_001.npy'); FG = np.ones((3600, 7000), np.float32); regional = []
for c, m in masks.items():
    r = RATE[m]; w = POP[m]; ok = np.isfinite(r) & (w > 0)
    if ok.sum() < 50 or w[ok].sum() < 0.5 * max(w.sum(), 1): continue
    mean = float((r[ok] * w[ok]).sum() / w[ok].sum()); FG[m] = np.where(np.isfinite(r), r, mean) / mean; regional.append(c)
print('regional baseline for', len(regional), 'countries:', ' '.join(sorted(regional)), flush=True)
out = {'years': Y, 'method': __doc__, 'countries': {}, 'europe': {}, 'eu27': {}, 'cities': {}}
tot = {gr: {k: np.zeros((len(Y), 3)) for k in RR} for gr in ('europe', 'eu27')}
recs = {c: {'name': c, 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []} for c in masks if 0.5 < cover[c] < 1.5}
M = json.load(open(f'{S}/meta.json')); LA = 34.005 + 0.01 * np.arange(3600); LO = -24.995 + 0.01 * np.arange(7000); inv = {v: k for k, v in EUR.items()}
cmask = {}
for ci in M['cities']:
    if inv.get(ci['c']) is None: continue
    r0, c0 = int((ci['lat'] - 34.005) / 0.01), int((ci['lon'] + 24.995) / 0.01); sl = (slice(max(r0 - 20, 0), r0 + 21), slice(max(c0 - 30, 0), c0 + 31))
    dy = (LA[sl[0]][:, None] - ci['lat']) * 111.2; dx = (LO[sl[1]][None, :] - ci['lon']) * 111.2 * np.cos(np.radians(ci['lat'])); cmask[ci['n']] = (sl, dx * dx + dy * dy <= 225, inv[ci['c']])
    out['cities'][ci['n']] = {'pop': [], 'pm': [], 'no2': []}
for j, y in enumerate(Y):
    F1 = {k: fine_corr(k, y) for k in RR}
    for c, rec in recs.items():
        m = masks[c]; p = POP[m] * (wb(c, 'SP.POP.TOTL', y) or 0) / (wb(c, 'SP.POP.TOTL', 2020) or 1); base = p * (wb(c, 'SP.DYN.CDRT.IN', y) or 0) / 1000 * 0.95 * FG[m]
        rec['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items():
            Cf = F1[k][m]; rec['pwe_' + k].append(round(float((Cf * p).sum() / max(p.sum(), 1)), 2))
            d = [float((af(Cf, r, c0) * base).sum()) for r in (r0, r1, r2)]; rec[k].append([round(x) for x in d]); tot['europe'][k][j] += d
            if c in EU27: tot['eu27'][k][j] += d
    for n, (sl, mm, c3) in cmask.items():
        p = POP[sl][mm] * (wb(c3, 'SP.POP.TOTL', y) or 0) / (wb(c3, 'SP.POP.TOTL', 2020) or 1); base = p * (wb(c3, 'SP.DYN.CDRT.IN', y) or 0) / 1000 * 0.95 * FG[sl][mm]
        out['cities'][n]['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items(): out['cities'][n][k].append([round(float((af(F1[k][sl][mm], r, c0) * base).sum())) for r in (r0, r1, r2)])
    print(y, 'EU27 PM2.5', round(tot['eu27']['pm'][j][0]), flush=True)
out['countries'] = {EUR[c]: r for c, r in recs.items()}
for gr in tot: out[gr] = {k: [[round(x) for x in row] for row in v] for k, v in tot[gr].items()}
out['resolution'] = '1 km'
out['baseline'] = 'regional (Eurostat NUTS 3) within national World Bank totals'
json.dump(out, open(f'{S}/health.json', 'w'), separators=(',', ':'))
j = Y.index(2023); print('EU-27 2023 PM2.5:', out['eu27']['pm'][j], 'NO2:', out['eu27']['no2'][j], '| countries', len(recs), 'skipped', [c for c in masks if c not in recs])
