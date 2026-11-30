"""Blank NO2 (and the AQI built from it) over the sea for the model years 1990-2004.

From 2005 the NO2 map is the satellite-based surface NO2, which covers land only, so the sea is empty. Before 2005 it is the
EMEP model, which covers the sea (ship lanes), scaled by the satellite/model ratio of 2005-06; at sea there is no satellite
value, so the ratio fell back to the land median (~1.9) and roughly doubled the ship-lane values. Rather than show a sea layer
that is both inflated and vanishes in 2005, the model years are cut to the area the satellite years cover.

Sea = no NO2 value in any of 2005, 2006 and 2007 at that pixel (same detail level). Applied to the stacked and per-year base
images (b/no2.png, b/no2/<y>.png, and the same for aqi) and the 5 km images (d1/no2_<y>.png, d1/aqi_<y>.png).
Run after split_base.py. Safe to re-run.

python3 no2_sea_mask.py <site/europe>"""
import os, sys
import numpy as np
from PIL import Image

S = sys.argv[1]; Y0, Y1, REF = 1990, 2004, (2005, 2006, 2007)
def load(p): return np.asarray(Image.open(p).convert('L')).copy()
def save(p, a): Image.fromarray(a, 'L').save(p, optimize=True)
out = {}
# base level, per-year files
sea = np.logical_and.reduce([load(f'{S}/b/no2/{y}.png') == 0 for y in REF])
for k in ('no2', 'aqi'):
    n = 0
    for y in range(Y0, Y1 + 1):
        p = f'{S}/b/{k}/{y}.png'; a = load(p); m = sea & (a > 0); n += int(m.sum()); a[m] = 0; save(p, a)
    # stacked image: year j in rows j*ny .. (j+1)*ny
    st = load(f'{S}/b/{k}.png'); ny = sea.shape[0]
    for j, y in enumerate(range(Y0, Y1 + 1)): st[j * ny:(j + 1) * ny][sea] = 0
    save(f'{S}/b/{k}.png', st); out[f'b/{k}'] = n
# 5 km level
sea1 = np.logical_and.reduce([load(f'{S}/d1/no2_{y}.png') == 0 for y in REF])
for k in ('no2', 'aqi'):
    n = 0
    for y in range(Y0, Y1 + 1):
        p = f'{S}/d1/{k}_{y}.png'
        if not os.path.exists(p): continue
        a = load(p); m = sea1 & (a > 0); n += int(m.sum()); a[m] = 0; save(p, a)
    out[f'd1/{k}'] = n
print('pixels blanked (summed over 1990-2004):', out)
