"""East Asia starting maps for PM10 and SO2 (as North America: PM10 derived from PM2.5, SO2 from monitors only).

  stage 1 (default):  base_pm10 = 1.6 x the corrected PM2.5 map (dl/ea/fin.npz), 1998-2025
                      base_so2  = a smooth regional level (Gaussian ~400 km weighted geometric mean of that year's background monitors;
                                  the year's median where none are near), so the correction adds only local detail and is
                                  not capped by a level set by Japan's many monitors; ea_export.py blanks it far from any monitor
  stage 2 (after ea_build.py has corrected PM10 with stage 1):  python3 ea_base2.py ratio
                      before 2015 China, and Japan in every year, have no PM10 monitors, so 1.6 would stand unchecked there.
                      R = the 2015-17 mean of corrected PM10 / PM2.5 (smoothed ~50 km, clipped 1.2-4); base_pm10(y < 2015)
                      = PM2.5(y) x R. Years from 2015 keep 1.6 x PM2.5 (China's ~1,000 monitors correct it directly).
Writes dl/ea/base_pm10.npz, base_so2.npz and (when st/o3.json exists) base_o3.npz, built like SO2 ({k}: years x 360 x 730 float32, years).
"""
import json, sys
import numpy as np
from scipy.ndimage import gaussian_filter

D = '/home/claude/dl/ea'
F = np.load(f'{D}/fin.npz')
Y = sorted(int(k[3:]) for k in F.files if k.startswith('pm_'))
land = np.isfinite(F[f'pm_{Y[-1]}'])
if len(sys.argv) > 1 and sys.argv[1] == 'ratio':
    with np.errstate(all='ignore'):
        r = np.nanmean([F[f'pm10_{y}'] / F[f'pm_{y}'] for y in (2015, 2016, 2017)], 0)
    m = np.isfinite(r); w = gaussian_filter(m.astype(float), 4.5); R = gaussian_filter(np.where(m, r, 0), 4.5) / np.maximum(w, 1e-6)
    R = np.clip(np.where(w > 0.05, R, 1.6), 1.2, 4)
    A = np.stack([F[f'pm_{y}'] * (R if y < 2015 else 1.6) for y in Y]).astype(np.float32)
    print('PM10/PM2.5 ratio (2015-17) percentiles 5/50/95:', np.round(np.nanpercentile(R[land], [5, 50, 95]), 2))
    np.savez_compressed(f'{D}/base_pm10.npz', pm10=A, years=np.array(Y), ratio=R.astype(np.float32))
else:
    np.savez_compressed(f'{D}/base_pm10.npz', pm10=np.stack([1.6 * F[f'pm_{y}'] for y in Y]).astype(np.float32), years=np.array(Y))
    for KK in ('so2', 'o3'):
        if not __import__('os').path.exists(f'{D}/st/{KK}.json'): continue
        st = json.load(open(f'{D}/st/{KK}.json')); S = st['s']; SY = sorted(int(y) for y in st['v'] if int(y) >= Y[0])
        out = []
        for y in SY:   # a smooth regional level: Gaussian (sigma ~400 km) weighted geometric mean of the background monitors
            L = [(S[i][0], S[i][1], x) for i, x in st['v'][str(y)] if S[i][3].endswith('background') and x > 0]
            if not L: out.append(np.full(land.shape, np.nan, np.float32)); continue
            sm = np.zeros(land.shape); w = np.zeros(land.shape)
            for la, lo, x in L:
                r, c = int(round((la - 18.05) / 0.1)), int(round((lo - 73.05) / 0.1))
                if 0 <= r < land.shape[0] and 0 <= c < land.shape[1]: sm[r, c] += np.log(x); w[r, c] += 1
            sig = (400 / 11.1, 400 / 9.1); S_, W_ = gaussian_filter(sm, sig, mode='constant'), gaussian_filter(w, sig, mode='constant')
            med = float(np.median([x for *_, x in L]))
            with np.errstate(all='ignore'): lvl = np.where(W_ > 1e-4, np.exp(S_ / W_), med)
            out.append(np.where(land, lvl, np.nan).astype(np.float32)); print(KK, y, len(L), 'monitors, median', round(med, 1))
        np.savez_compressed(f'{D}/base_{KK}.npz', **{KK: np.stack(out)}, years=np.array(SY))
