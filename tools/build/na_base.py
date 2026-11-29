"""North America base maps for the station correction, all five pollutants, 1990-2025, 0.1 deg
(450 x 700, cell centres 15.05..59.95 N, -129.95..-60.05 E, rows south -> north).

pm    satellite PM2.5 (ACAG V6, 1998-2024) and the joined Meng et al. maps (1990-1997)
no2   satellite NO2 (ACAG SatNO2, 2005-2024) and the 2005 pattern carried back (1990-2004)
pm10  PM2.5 map x local PM10/PM2.5 ratio (na_pm10.py)
o3    CAMS EAC4 (0.75 deg, 2003-2024), peak season: the highest six-month running mean of the
      monthly means (the WHO measure uses daily 8-hour maxima, which EAC4 monthly means don't
      have; the station correction absorbs the difference). 1990-2002: 2003-2005 mean pattern.
so2   CAMS EAC4 annual mean, 1990-2002: the 2003 pattern.
2025 for every pollutant: the latest map (the station correction carries the change).
Also writes flat maps (the median of background monitors that year) for o3 and so2, so the
cross-validation can test whether CAMS adds anything over monitors alone.

python3 na_base.py  ->  dl/na/base_all.npz ({k}_{y}), dl/na/base_flat.npz
"""
import json
import numpy as np
from scipy.ndimage import map_coordinates

D = '/home/claude/dl/na'
Y = list(range(1990, 2026))
lat = 15.05 + 0.1 * np.arange(450)
lon = -129.95 + 0.1 * np.arange(700)


def regrid(a, la, lo):
    r = (lat - la[0]) / (la[1] - la[0])
    c = (lon - lo[0]) / (lo[1] - lo[0])
    R, C = np.meshgrid(r, c, indexing='ij')
    return map_coordinates(a.astype(np.float64), [R, C], order=1, mode='nearest').astype(np.float32)


out = {}
sat = np.load(f'{D}/sat_pm25_0p1.npz'); early = np.load(f'{D}/pm25_early_joined.npz')
for y in Y:
    yy = min(y, 2024)
    out[f'pm_{y}'] = (early[f'pm_{yy}'] if yy < 1998 else sat[f'pm_{yy}']).astype(np.float32)
sn = np.load(f'{D}/sat_no2_0p1.npz'); ne = np.load(f'{D}/no2_early.npz')
for y in Y:
    yy = min(y, 2024)
    out[f'no2_{y}'] = (ne[f'no2_{yy}'] if yy < 2005 else sn[f'no2_{yy}']).astype(np.float32)
p10 = np.load(f'{D}/pm10_base.npz')
for y in Y:
    out[f'pm10_{y}'] = p10[f'pm10_{min(y, 2024)}'].astype(np.float32)

o3, so2 = {}, {}
for y in range(2003, 2025):
    z = np.load(f'{D}/eac4/{y}.npz')
    m = z['o3']
    run6 = np.stack([m[i:i + 6].mean(0) for i in range(7)])     # Jan-Jun ... Jul-Dec
    o3[y] = regrid(run6.max(0), z['lat'], z['lon'])
    so2[y] = regrid(z['so2'].mean(0), z['lat'], z['lon'])
o3_early = np.mean([o3[y] for y in (2003, 2004, 2005)], 0)
o3_late = np.mean([o3[y] for y in (2022, 2023, 2024)], 0)
for y in Y:
    out[f'o3_{y}'] = o3[y] if y in o3 else (o3_early if y < 2003 else o3_late)
    out[f'so2_{y}'] = so2[y] if y in so2 else (so2[2003] if y < 2003 else so2[2024])
np.savez_compressed(f'{D}/base_all.npz', **out)

flat = {}
for k in ('o3', 'so2'):
    st = json.load(open(f'{D}/st/{k}.json'))
    for y in Y:
        v = [x for i, x in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and x and x > 0]
        flat[f'{k}_{y}'] = np.full((450, 700), np.median(v) if v else np.nan, np.float32)
np.savez_compressed(f'{D}/base_flat.npz', **flat)
for k in ('pm', 'no2', 'pm10', 'o3', 'so2'):
    print(k, {y: round(float(np.nanmean(out[f'{k}_{y}'])), 2) for y in (1990, 2003, 2015, 2024, 2025)})
