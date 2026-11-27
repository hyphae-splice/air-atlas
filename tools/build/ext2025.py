"""2025 starting fields (before station correction), same rules as the model years:
field_2025 = EMEP_2025 x smoothed(field_2024 / EMEP_2024), cell by cell. For PM2.5 and NO2 this carries the 2024 satellite
pattern; for PM10 and ozone it carries the station calibration; SO2 stays raw EMEP (ratio 1).
Also 1 km fields for PM2.5/NO2 (fine_2024 x the 0.1 deg change) and uncorrected city values for 2025.
Writes /home/claude/dl/fin_ext.npz (fin.npz + 2025), fine/{pm,no2}_2025.npy, /home/claude/dl/city2025.json"""
import json, numpy as np, xarray as xr
from scipy.ndimage import gaussian_filter, zoom
DL = '/home/claude/dl'; F = dict(np.load(f'{DL}/fin.npz')); PPB_NO2, PPB_O3 = 1.88, 1.96
def emep(y):
    d = xr.open_dataset(f'{DL}/emep/year_{y}.nc'); g = lambda v: d[v].values[0].astype(np.float32)
    m = xr.open_dataset(f'{DL}/emep/month_{y}.nc').SURF_MAXO3.values * PPB_O3
    return {'pm': g('SURF_ug_PM25'), 'pm10': g('SURF_ug_PM10'), 'no2': g('SURF_ppb_NO2') * PPB_NO2, 'so2': g('SURF_ug_SO2'),
            'o3': np.stack([m[i:i + 6].mean(0) for i in range(7)]).max(0).astype(np.float32)}
def nsmooth(a, s):
    m = np.isfinite(a); v = np.where(m, a, 0.0); num = gaussian_filter(v, s); den = gaussian_filter(m.astype(float), s)
    with np.errstate(all='ignore'): return np.where(den > 0.05, num / den, np.nan)
E24, E25 = emep(2024), emep(2025); out = {}
for k in ('pm', 'no2', 'pm10', 'o3', 'so2'):
    f24 = F[f'{k}_2024'].astype(np.float32)
    with np.errstate(all='ignore'): lr = nsmooth(np.log(f24 / E24[k]), 0.7)
    f25 = E25[k] * np.exp(np.nan_to_num(lr, nan=0.0)); f25[~np.isfinite(f24)] = np.nan; out[k] = f25
    F[f'{k}_2025'] = f25.astype(np.float16)
    print(k, '2024 mean', round(float(np.nanmean(f24)), 2), '-> 2025', round(float(np.nanmean(f25)), 2), '| EMEP change', round(float(np.nanmean(E25[k]) / np.nanmean(E24[k]) - 1) * 100, 1), '%')
np.savez_compressed(f'{DL}/fin_ext.npz', **F)
for k in ('pm', 'no2'):
    fine24 = np.load(f'{DL}/fine/{k}_2024.npy').astype(np.float32)
    with np.errstate(all='ignore'): ch = np.clip(np.nan_to_num(out[k] / F[f'{k}_2024'].astype(np.float32), nan=1.0, posinf=1.0, neginf=1.0), 0.2, 5)
    up = zoom(np.pad(ch, 1, mode='edge'), 10, order=1)[5:5 + 3600, 5:5 + 7000]
    np.save(f'{DL}/fine/{k}_2025.npy', (fine24 * up).astype(np.float16))
# uncorrected city values: 2024 value x local change of the 0.1 deg field
M0 = json.load(open('/home/claude/site5_bak_v7/meta.json')); cv = {}
for c in M0['cities']:
    r, cc = int(round((c['lat'] - 34.05) / 0.1)), int(round((c['lon'] + 24.95) / 0.1)); v = {}
    for k in ('pm', 'no2', 'pm10', 'o3', 'so2'):
        a24 = np.nanmean(F[f'{k}_2024'][max(r - 1, 0):r + 2, max(cc - 1, 0):cc + 2].astype(np.float32)); a25 = np.nanmean(out[k][max(r - 1, 0):r + 2, max(cc - 1, 0):cc + 2])
        b = c['v'][k][-1]; v[k] = None if b is None or not np.isfinite(a24 * a25) else round(float(b * a25 / a24), 1)
    cv[c['n']] = v
json.dump(cv, open(f'{DL}/city2025.json', 'w')); print('done')
