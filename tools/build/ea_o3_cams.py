"""TESTED, NOT ADOPTED (10 Dec 2026): the monitors' smooth level, extended without blanking, predicted held-out areas better
(see docs/EAST_ASIA.md). Kept as a record.

East Asia ozone starting map from the CAMS global reanalysis (EAC4), replacing the monitor-only regional level, so the
map covers places far from any monitor (Mongolia, North Korea, western China, and China before its network).

  C_y   = CAMS peak-season ozone: the highest mean of 6 consecutive monthly means within year y (lowest model level, ug/m3),
          0.75 deg, bilinear to the 0.1 deg grid. 1998-2002 (before EAC4) use the 2003-05 mean pattern.
  a     = one scale factor from CAMS to our ozone metric (WHO peak-season mean of daily maximum 8-hour means, o3peak.py):
          exp(median log(monitor / C)) over all background monitors 2015-2024, when they cover the whole region.
          It is not refitted year by year, so years with monitors in only a few countries do not shift the whole region.
  base_o3(y): near monitors, the monitors' own smooth level as before (CAMS's pattern there made held-out errors worse:
          raw CAMS is ~+20 ug/m3 too high in Korea and Taiwan and ~-9 in China); far from monitors, CAMS x a x the smooth
          monitor/CAMS ratio, fading to a, blended by monitor weight (see layer()). ea_build.py then adds the local
          correction near monitors. The page labels the ozone map as monitors plus model.
Needs dl/ea/cams/cams_global_ea_<year>.npz (tools/cams_global.py <y0> <y1> dl/ea/cams ea).
python3 ea_o3_cams.py  ->  dl/ea/base_o3.npz (o3: years x 360 x 730, years), and prints the fit.
"""
import glob, json, os
import numpy as np
from scipy.interpolate import RegularGridInterpolator

D = '/home/claude/dl/ea'
F = np.load(f'{D}/fin.npz')
Y = sorted(int(k[3:]) for k in F.files if k.startswith('pm_'))
land = np.isfinite(F[f'pm_{Y[-1]}'])
LA = 18.05 + 0.1 * np.arange(360); LO = 73.05 + 0.1 * np.arange(730)
GG = np.stack(np.meshgrid(LA, LO, indexing='ij'), -1).reshape(-1, 2)


def peak(m):   # (12, ny, nx) monthly means -> best 6 consecutive months
    return np.max([m[i:i + 6].mean(0) for i in range(7)], 0)


C = {}
for f in sorted(glob.glob(f'{D}/cams/cams_global_ea_*.npz')):
    z = np.load(f); y = int(f[-8:-4])
    if z['o3'].shape[0] < 12: continue          # an incomplete year
    C[y] = RegularGridInterpolator((z['lat'], z['lon']), peak(z['o3']), bounds_error=False, fill_value=None)(GG).reshape(360, 730)
CY = sorted(C)
early = np.mean([C[y] for y in CY[:3]], 0)
late = np.mean([C[y] for y in CY[-3:]], 0)
def cams(y):
    if y in C: return C[y], 'cams'
    return (early, 'cams0') if y < CY[0] else (late, 'cams1')

st = json.load(open(f'{D}/st/o3.json')); S = st['s']
lr = []
for y in range(2015, 2025):
    if y not in C: continue
    for i, x in st['v'].get(str(y), []):
        if not S[i][3].endswith('background') or x <= 0: continue
        r, c = int(round((S[i][0] - 18.05) / 0.1)), int(round((S[i][1] - 73.05) / 0.1))
        if 0 <= r < 360 and 0 <= c < 730: lr.append(np.log(x / C[y][r, c]))
a = float(np.exp(np.median(lr)))
print(f'CAMS years {CY[0]}-{CY[-1]}; scale a = {a:.3f} from {len(lr)} monitor-years; spread of log ratio (IQR) '
      f'{np.subtract(*np.percentile(lr, [75, 25])):.3f}')
from scipy.ndimage import gaussian_filter
SIG = (400 / 11.1, 400 / 9.1)   # ~400 km, as the old monitor-only level


def layer(y, c, skip=()):
    """Base for year y: near monitors, the monitors' smooth level (the old base: ~400 km weighted geometric mean of
    background monitors); far from them, CAMS x a x the same smooth ratio of monitor / CAMS, which fades to a.
    Blend weight w = W / (W + W0), W the Gaussian monitor weight, W0 = 2% of its maximum."""
    sl = np.zeros((360, 730)); sr = np.zeros((360, 730)); w = np.zeros((360, 730))
    for i, x in st['v'].get(str(y), []):
        if not S[i][3].endswith('background') or x <= 0 or S[i][2] in skip: continue
        r, cc = int(round((S[i][0] - 18.05) / 0.1)), int(round((S[i][1] - 73.05) / 0.1))
        if 0 <= r < 360 and 0 <= cc < 730:
            sl[r, cc] += np.log(x); sr[r, cc] += np.log(x / (a * c[r, cc])); w[r, cc] += 1
    L_, R_, W_ = (gaussian_filter(v, SIG, mode='constant') for v in (sl, sr, w))
    W0 = W_.max() * 0.02 + 1e-9; wt = W_ / (W_ + W0)
    with np.errstate(all='ignore'):
        mon = np.where(W_ > 1e-6, L_ / np.maximum(W_, 1e-12), 0)            # log of the monitors' smooth level
    mod = np.log(a * c) + R_ / (W_ + W0)                                       # log of the adjusted model
    return np.exp(wt * mon + (1 - wt) * mod).astype(np.float32), wt


if __name__ == '__main__':
    out, how = [], {}
    for y in Y:
        c, h = cams(y); how[y] = h
        b, _ = layer(y, c)
        out.append(np.where(land, b, np.nan).astype(np.float32))
    np.savez_compressed(f'{D}/base_o3.npz', o3=np.stack(out), years=np.array(Y), scale=a,
                        how=np.array([how[y] for y in Y]))
    print('base_o3 written for', Y[0], '-', Y[-1], {h: sum(1 for v in how.values() if v == h) for h in set(how.values())})
