"""Yearly 1 km satellite NO2 around North America's 100 m windows, from the ACAG SatNO2 monthly 0.01 deg files
(dl/na/no2m, made by na_no2_extract.py): annual mean = mean of the months (at least 9 valid months).
2025 has no satellite file yet: like Europe (ext2025.py), it is 2024 x the 0.1 deg change of the site's NO2 map.
Writes /home/claude/dl/lur_na/sat.npz: for window i, s<i> = float16 (years 2005-2025, h, w) and g<i> = (row0, col0)
on the 0.01 deg grid whose row r is latitude 15.005 + 0.01 r and column c is longitude -129.995 + 0.01 c."""
import math, numpy as np
from scipy.ndimage import zoom
from lur_windows import windows, HALF
W = windows('north-america'); Y = list(range(2005, 2026)); M = 0.5   # margin in degrees around each window
box = []
for w in W:
    hx = (HALF + M) / math.cos(math.radians(w['lat']))
    r0 = int((w['lat'] - HALF - M - 15.005) / 0.01); r1 = int((w['lat'] + HALF + M - 15.005) / 0.01) + 1
    c0 = int((w['lon'] - hx + 129.995) / 0.01); c1 = int((w['lon'] + hx + 129.995) / 0.01) + 1
    box.append((max(r0, 0), min(r1, 4500), max(c0, 0), min(c1, 7000)))
S = [np.full((len(Y), b[1] - b[0], b[3] - b[2]), np.nan, np.float32) for b in box]
for k, y in enumerate(Y[:-1]):
    acc = [np.zeros(s.shape[1:], np.float64) for s in S]; n = [np.zeros(s.shape[1:], np.int16) for s in S]
    for m in range(1, 13):
        f = np.load(f'/home/claude/dl/na/no2m/{y}{m:02d}.npz')['fine']
        for i, (r0, r1, c0, c1) in enumerate(box):
            a = f[r0:r1, c0:c1].astype(np.float32); ok = np.isfinite(a); acc[i][ok] += a[ok]; n[i] += ok
    for i in range(len(S)):
        with np.errstate(all='ignore'): S[i][k] = np.where(n[i] >= 9, acc[i] / np.maximum(n[i], 1), np.nan)
    print(y, 'mean of window means', round(float(np.nanmean([np.nanmean(s[k]) for s in S])), 2), flush=True)
F = np.load('/home/claude/dl/na/fin.npz'); f24 = F['no2_2024'].astype(np.float32); f25 = F['no2_2025'].astype(np.float32)
with np.errstate(all='ignore'): ch = np.clip(np.nan_to_num(f25 / f24, nan=1.0, posinf=1.0, neginf=1.0), 0.2, 5)
up = zoom(np.pad(ch, 1, mode='edge'), 10, order=1)[5:5 + 4500, 5:5 + 7000]
for i, (r0, r1, c0, c1) in enumerate(box): S[i][-1] = S[i][-2] * up[r0:r1, c0:c1]
np.savez_compressed('/home/claude/dl/lur_na/sat.npz', years=np.array(Y), **{f's{i}': s.astype(np.float16) for i, s in enumerate(S)},
                    **{f'g{i}': np.array(b[::2]) for i, b in enumerate(box)})
print('saved', len(S), 'windows')
