"""Sharper 5 km map images for the years before the satellite record (NO2 1990-2004, PM2.5 1990-1997).

Before the satellite years these layers come from the EMEP model at 0.1 deg (about 7 x 11 km), and build8.py simply
doubled each cell into the 0.05 deg image, so towns show as hard-edged rectangles. This step gives those years the
fine pattern of the first three satellite years, scaled by the model's change, the same way the health figures
already do it (METHODS, health):

    image(y) = P x up(F(y)) / up(blockmean(P))

  P        mean of the station-corrected 0.05 deg images of the first three satellite years (read back from
           d1/<k>_<y>.png; NO2 2005-07, PM2.5 1998-2000)
  F(y)     the station-corrected 0.1 deg field of year y (dl/fin_corr.npz)
  up       bilinear from 0.1 to 0.05 deg, so the change itself has no block edges either

Three correction passes (x bilinear(F / cell mean)) restore each 0.1 deg cell's mean of the corrected field, so city values,
averages and health figures are unchanged; only the pattern inside the cell is new. Where P is missing (sea,
edges) the image is the bilinear field. Pixels that are empty in the current image stay empty (no2_sea_mask.py).
The air-quality index image is rebuilt from the new PM2.5 and NO2 with the 10 km PM10.

Run after no2_sea_mask.py:  python3 downscale_d1.py <site/europe> [fin_corr.npz]
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import zoom

S = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/site5'
FC = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/dl/fin_corr.npz'
M = json.load(open(f'{S}/meta.json')); Q = {l['id']: l['q'] for l in M['layers']}
Y = M['years']
Z = np.load(FC)
REF = {'no2': (2005, 2006, 2007), 'pm': (1998, 1999, 2000)}
BP = {'pm': [5, 10, 15, 25, 35, 50], 'pm10': [15, 20, 30, 50, 70, 100], 'no2': [10, 15, 20, 30, 40, 60]}; IX = [0, 50, 100, 150, 200, 250, 300]


def aqi(pm, no2, pm10):   # as build8.py
    st = np.stack([np.interp(np.nan_to_num(x, nan=-1), [0] + BP[k], IX) for k, x in (('pm', pm), ('no2', no2), ('pm10', pm10))])
    bad = ~(np.isfinite(pm) & np.isfinite(no2) & np.isfinite(pm10)); out = st.max(0).astype(np.float32); out[bad] = np.nan; return out


def q_log(v, k):   # as build8.py
    lo, hi = Q[k]
    with np.errstate(all='ignore'): r = np.round(np.log(np.clip(v, lo, hi) / lo) / np.log(hi / lo) * 254) + 1
    return np.where(np.isfinite(v), r, 0).astype(np.uint8)


def unq(a, k):
    lo, hi = Q[k]; v = lo * np.exp((a.astype(np.float32) - 1) / 254 * np.log(hi / lo)); v[a == 0] = np.nan; return v


def rd(k, y): return np.array(Image.open(f'{S}/d1/{k}_{y}.png'))
def png(a, p): Image.fromarray(a, 'L').save(p, 'PNG', optimize=True)
def block2(a):
    import warnings
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore'); return np.nanmean(a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2), axis=(1, 3))


def up(a):   # 0.1 -> 0.05 deg, bilinear on cell centres, NaN-aware
    m = np.isfinite(a); v = np.where(m, a, 0).astype(np.float64)
    with np.errstate(all='ignore'):
        r = zoom(v, 2, order=1, mode='nearest', grid_mode=True) / zoom(m.astype(np.float64), 2, order=1, mode='nearest', grid_mode=True)
    r[~np.repeat(np.repeat(m, 2, 0), 2, 1)] = np.nan
    return r.astype(np.float32)


P = {}
for k, ry in REF.items():
    with np.errstate(all='ignore'), __import__('warnings').catch_warnings():
        __import__('warnings').simplefilter('ignore'); P[k] = np.nanmean([unq(rd(k, y), k) for y in ry], axis=0)
    PB = block2(P[k]); P[k + '_b'] = PB
new = {}
for y in Y:
    out = {}
    for k, ry in REF.items():
        if y >= ry[0]: continue
        F = Z[f'{k}_{y}'].astype(np.float32)
        fb = up(F)
        with np.errstate(all='ignore'): r = fb / up(P[k + '_b'])   # ratio of the two smooth fields (smoothing a ratio of cells spreads outliers)
        img = np.where(np.isfinite(P[k]) & np.isfinite(r), P[k] * r, fb)
        for _ in range(3):                               # restore the 0.1 deg cell means after the smoothing
            with np.errstate(all='ignore'): c = F / block2(img)
            c = np.where(np.isfinite(c), np.clip(c, 0.67, 1.5), 1); img = img * up(c)
            img = np.where(np.isfinite(img), img, fb)
        img[rd(k, y) == 0] = np.nan                     # keep the current land / sea cut
        out[k] = img
    if not out: continue
    pm = out.get('pm', unq(rd('pm', y), 'pm')); no2 = out.get('no2', unq(rd('no2', y), 'no2'))
    pm10 = np.repeat(np.repeat(Z[f'pm10_{y}'].astype(np.float32), 2, 0), 2, 1)
    a = aqi(pm, no2, pm10); a[rd('aqi', y) == 0] = np.nan; out['aqi'] = a
    for k, v in out.items(): png(q_log(v, k), f'{S}/d1/{k}_{y}.png')
    # check: the 0.1 deg cell means stay close to the corrected field
    for k in REF:
        if k in out and k != 'aqi':
            F = Z[f'{k}_{y}'].astype(np.float32); B = block2(unq(q_log(out[k], k), k)); m = np.isfinite(F) & np.isfinite(B) & (F > 0)
            new.setdefault(k, []).append((y, float(np.median(np.abs(B[m] / F[m] - 1)))))
for k, v in new.items(): print(k, 'years', v[0][0], '-', v[-1][0], '; median |cell mean change| %.1f%%' % (100 * max(e for _, e in v)))
