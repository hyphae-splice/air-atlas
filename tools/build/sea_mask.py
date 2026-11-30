"""Cut early model years to the area the satellite years cover, so the sea doesn't switch off when satellite data starts.

General form of no2_sea_mask.py (Europe NO2 1990-2004). North America: PM2.5 1990-1997 comes from the Meng et al. 2019
reconstruction, which also covers the sea, while the satellite PM2.5 from 1998 covers land only; PM10 is made from the PM2.5
map, so it follows. Sea = no value in any reference year (same detail level). Applies to b/<k>/<y>.png, the stacked
b/<k>.png if there is one, and d1/<k>_<y>.png if present. Safe to re-run. Run after the export step.

python3 sea_mask.py <site/region> <keys, e.g. pm,pm10> <first year> <last year> <reference key> <reference years, e.g. 1998,1999,2000>
  North America:  python3 sea_mask.py site/north-america pm,pm10 1990 1997 pm 1998,1999,2000"""
import os, sys
import numpy as np
from PIL import Image

S, KS, Y0, Y1, RK, REF = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], [int(y) for y in sys.argv[6].split(',')]
def load(p): return np.asarray(Image.open(p).convert('L')).copy()
def save(p, a): Image.fromarray(a, 'L').save(p, optimize=True)
out = {}
sea = np.logical_and.reduce([load(f'{S}/b/{RK}/{y}.png') == 0 for y in REF])
for k in KS:
    n = 0
    for y in range(Y0, Y1 + 1):
        p = f'{S}/b/{k}/{y}.png'; a = load(p); m = sea & (a > 0); n += int(m.sum()); a[m] = 0; save(p, a)
    if os.path.exists(f'{S}/b/{k}.png'):
        st = load(f'{S}/b/{k}.png'); ny = sea.shape[0]; first = int(sorted(os.listdir(f'{S}/b/{k}'))[0][:4])
        for y in range(Y0, Y1 + 1): st[(y - first) * ny:(y - first + 1) * ny][sea] = 0
        save(f'{S}/b/{k}.png', st)
    out[f'b/{k}'] = n
if os.path.exists(f'{S}/d1/{RK}_{REF[0]}.png'):
    sea1 = np.logical_and.reduce([load(f'{S}/d1/{RK}_{y}.png') == 0 for y in REF])
    for k in KS:
        n = 0
        for y in range(Y0, Y1 + 1):
            p = f'{S}/d1/{k}_{y}.png'
            if not os.path.exists(p): continue
            a = load(p); m = sea1 & (a > 0); n += int(m.sum()); a[m] = 0; save(p, a)
        out[f'd1/{k}'] = n
print('pixels blanked:', out)
