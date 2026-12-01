"""Option D (METHODS, "CAMS reanalysis as the starting map"): blend the CAMS European reanalysis into the starting maps of
NO2, PM10 and ozone, with one method across 1990-2025.

For pollutant k the starting map becomes F x A, where
  CAMS years (2013-2025):  A = sqrt(CAMS / F)   (the geometric-mean blend)
  earlier years:  A = R_k = exp(mean of log sqrt(CAMS / F) over 2013-2017, cell by cell; gaps filled from a smoothed copy)
so the earlier years get the average adjustment of the first CAMS years and the series has no step in 2013. (A first
version smoothed R over ~20 km; that left steps of 3-7 % at the cities, where CAMS differs from its surroundings.)
A is clipped to 1/3..3 and is 1 where either map is missing. PM2.5 is unchanged (the carry-back test did not improve
it); SO2 is unchanged (in the full rebuild its 1990s held-out error rose 12 % and CAMS ran ~20 % low from 2016).
Chosen by held-out tests on stations CAMS never saw (cams_cv.py, cams_cv_dist.py, cams_transfer.py).

Writes  dl/fin_ext_cams.npz  (fin_ext.npz with the four pollutants adjusted; build8.py reads it with FIN_EXT=...)
        dl/cams_A.npz        (A per pollutant and year on the 0.1 deg grid; build8.py applies it to the city values)
        dl/fine_cams/        (the 1 km NO2 maps x A, and links to the unchanged PM2.5 files; FINE_DIR=...)
"""
import os, numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
exec(open('/home/claude/europe-air-map/tools/build/cams_cv.py').read().split("out = {}")[0])   # F, cams(), regrid()
FIRST = {'no2': 2013, 'pm10': 2013, 'o3': 2013}
out = {k: F[k] for k in F.files}; A = {}
for k, y0 in FIRST.items():
    logs = {}
    for y in range(y0, 2026):
        c, _ = cams(k, y); f = F[f'{k}_{y}'].astype(np.float32)
        logs[y] = np.where(np.isfinite(f) & np.isfinite(c) & (f > 0) & (c > 0), 0.5 * np.log(np.clip(c / f, 1e-6, 1e6)), np.nan)
    m = np.nanmean([logs[y] for y in range(y0, y0 + 5)], 0); w = np.isfinite(m)
    Rs = gaussian_filter(np.nan_to_num(m), 2) / np.maximum(gaussian_filter(w.astype(float), 2), 1e-6)
    R = np.where(w, m, Rs)
    for y in range(1990, 2026):
        a = np.exp(np.nan_to_num(logs[y])) if y >= y0 else np.exp(R)
        a = np.clip(a, 1 / 3, 3).astype(np.float32); f = F[f'{k}_{y}'].astype(np.float32)
        a[~np.isfinite(f)] = 1; A[f'{k}_{y}'] = a
        out[f'{k}_{y}'] = (f * a).astype(F[f'{k}_{y}'].dtype)
    print(k, 'median A before/after', y0, round(float(np.median(np.exp(R)[w])), 3), round(float(np.nanmedian(np.exp(logs[2020]))), 3), flush=True)
np.savez_compressed(f'{DL}/fin_ext_cams.npz', **out)
np.savez_compressed(f'{DL}/cams_A.npz', **{k: v.astype(np.float16) for k, v in A.items()})
# 1 km NO2 x A (bilinear from the 0.1 deg cell centres 34.05 / -24.95 to the 0.01 deg centres 34.005 / -24.995)
os.makedirs(f'{DL}/fine_cams', exist_ok=True)
rr = (34.005 + 0.01 * np.arange(3600) - 34.05) / 0.1; cc = (-24.995 + 0.01 * np.arange(7000) + 24.95) / 0.1
for f_ in sorted(os.listdir(f'{DL}/fine')):
    src, dst = f'{DL}/fine/{f_}', f'{DL}/fine_cams/{f_}'
    if os.path.lexists(dst): os.remove(dst)
    k, y = f_[:-4].split('_'); y = int(y)
    if k != 'no2': os.symlink(src, dst); continue
    a = A[f'no2_{y}'].astype(np.float32); fine = np.load(src).astype(np.float32)
    up = np.empty_like(fine)
    for i0 in range(0, 3600, 400):                              # in strips, to keep memory down
        R_, C_ = np.meshgrid(rr[i0:i0 + 400], cc, indexing='ij')
        up[i0:i0 + 400] = map_coordinates(a, [R_, C_], order=1, mode='nearest')
    np.save(dst, (fine * up).astype(np.float16)); print('fine', f_, flush=True)
print('done')
