"""Ozone fill for the parts of the US and Canada far from any ozone monitor (most of northern Canada; Canada before its
monitors join in 2005), which were blank. Used by na_export.py only beyond 150 km from a monitor, fully beyond 350 km;
near monitors the map is unchanged (flat base + station correction, na_build.py). Mexico and Central America stay
blank far from monitors: nothing tested predicted Mexico City's ozone from US monitors (all fills 34-67 ug/m3 too low).

  C_y  = CAMS EAC4 peak season (best 6-month run of monthly means, dl/na/base_all.npz o3_<y>; 2003-05 mean before 2003)
  a    = exp(median log(monitor / C)) over background monitors 2010-2024 (one scale from CAMS to the WHO MDA8 metric)
  fill = C_y x a x exp(~400 km Gaussian mean of log(monitor / (a C_y)) at that year's background monitors, fading to 0
         where the monitor weight is under ~2% of its maximum)

Chosen by leaving whole areas' monitors out, 2010-24 (typical error, ug/m3: flat median / monitors' smooth level /
this CAMS fill / CAMS x a): Canada north of 50 N 10.9 / 8.7 / 9.2 / 10.7; all Canada 12.7 / 7.6 / 7.0 / 8.9; US interior
West 16.3 / 5.8 / 6.7 / 28.6; Texas + Louisiana 9.9 / 8.1 / 6.8 / 9.8; Florida 10.5 / 6.9 / 5.8 / 9.5.

python3 na_o3_fill.py  ->  dl/na/o3_fill.npz (o3_<year>: 450 x 700 float32, row 0 = south), scale a
"""
import json
import numpy as np
from scipy.ndimage import gaussian_filter

D = '/home/claude/dl/na'
LA0, LO0, NY, NX = 15.05, -129.95, 450, 700
SIG = (400 / 11.1, 400 / 8.5)   # ~400 km at 40 N
st = json.load(open(f'{D}/st/o3.json')); S = st['s']
B = np.load(f'{D}/base_all.npz')
Y = sorted(int(k[3:]) for k in B.files if k.startswith('o3_'))


def cells(y):
    for i, x in st['v'].get(str(y), []):
        if not S[i][3].endswith('background') or not x or x <= 0: continue
        r, c = int(round((S[i][0] - LA0) / 0.1)), int(round((S[i][1] - LO0) / 0.1))
        if 0 <= r < NY and 0 <= c < NX: yield r, c, x


lr = [np.log(x / B[f'o3_{y}'][r, c]) for y in range(2010, 2025) for r, c, x in cells(y) if B[f'o3_{y}'][r, c] > 0]
a = float(np.exp(np.median(lr)))
out = {}
for y in Y:
    C = B[f'o3_{y}'].astype(np.float64); sr = np.zeros((NY, NX)); w = np.zeros((NY, NX))
    for r, c, x in cells(y):
        if C[r, c] > 0: sr[r, c] += np.log(x / (a * C[r, c])); w[r, c] += 1
    R_, W_ = gaussian_filter(sr, SIG, mode='constant'), gaussian_filter(w, SIG, mode='constant')
    out[f'o3_{y}'] = (a * C * np.exp(R_ / (W_ + W_.max() * 0.02 + 1e-9))).astype(np.float32)
np.savez_compressed(f'{D}/o3_fill.npz', scale=a, **out)
print('scale a', round(a, 3), 'years', Y[0], '-', Y[-1], {y: round(float(np.nanmean(out[f'o3_{y}'])), 1) for y in (1990, 2005, 2015, 2025)})
