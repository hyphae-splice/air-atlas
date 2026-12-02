"""Independent check of the London 100 m NO2 map against the Greater London Authority's LAEI 2022 concentration grid
(annual mean NO2 at 20 m from a dispersion model, Open Government Licence v3.0; data.london.gov.uk, dataset
"London Atmospheric Emissions Inventory (LAEI) 2022", file LAEI2022-Concentrations-Data-ASCII.zip).
Each of our 100 m cells is compared with the mean of the LAEI 20 m cells inside it (cells fully inside the LAEI area).
    python3 laei_check.py /home/claude/dl/laei/LAEI2022_V1_NO2.asc out_dir"""
import json, math, sys, os, numpy as np, pandas as pd
from pyproj import Transformer
asc, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
hdr = {}
with open(asc) as f:
    for _ in range(6): k, v = f.readline().split(); hdr[k.lower()] = float(v)
L = pd.read_csv(asc, sep=r'\s+', skiprows=6, header=None, dtype=np.float32, engine='c').values
L[L <= -9990] = np.nan; nr, nc = L.shape; x0, y0, cs = hdr['xllcorner'], hdr['yllcorner'], hdr['cellsize']
ytop = y0 + nr * cs
D = '/home/claude/dl/lur'; g = json.load(open(f'{D}/y/g0.json')); ny, nx = g['shape']
meta = json.load(open('/home/claude/site5/meta.json')); lo, hi = [l['q'] for l in meta['layers'] if l['id'] == 'no2'][0]
q = np.load(f'{D}/y/2022/0.npy').astype(float); ours = np.where(q > 0, lo * (hi / lo) ** ((q - 1) / 254), np.nan)
lat = g['lat0'] - (np.arange(ny) + 0.5) * g['dlat']; lon = g['lon0'] + (np.arange(nx) + 0.5) * g['dlon']
LA, LO = np.meshgrid(lat, lon, indexing='ij')
T = Transformer.from_crs('EPSG:4326', 'EPSG:27700', always_xy=True)
# corners of each 100 m cell in British National Grid -> mean of the LAEI 20 m cells whose centres fall inside
ref = np.full((ny, nx), np.nan); cover = np.zeros((ny, nx))
cx, cy = T.transform(LO, LA); hx = g['dlon'] * 111320 * np.cos(np.radians(LA)) / 2; hy = g['dlat'] * 111320 / 2
c0 = np.floor((cx - hx - x0) / cs + 0.5).astype(int); c1 = np.floor((cx + hx - x0) / cs + 0.5).astype(int)
r0 = np.floor((ytop - (cy + hy)) / cs + 0.5).astype(int); r1 = np.floor((ytop - (cy - hy)) / cs + 0.5).astype(int)
for i in range(ny):
    for j in range(nx):
        a, b, c, d = r0[i, j], r1[i, j], c0[i, j], c1[i, j]
        if a < 0 or c < 0 or b > nr or d > nc: continue
        blk = L[a:b, c:d]
        if blk.size and np.isfinite(blk).all(): ref[i, j] = blk.mean()
ok = np.isfinite(ref) & np.isfinite(ours); o, r = ours[ok], ref[ok]
def stats(o, r):
    e = o - r; return dict(n=int(len(o)), ours=round(float(o.mean()), 1), laei=round(float(r.mean()), 1), bias=round(float(e.mean()), 1),
                           rmse=round(float(np.sqrt((e**2).mean())), 1), r=round(float(np.corrcoef(o, r)[0, 1]), 3), r_log=round(float(np.corrcoef(np.log(o), np.log(r))[0, 1]), 3))
res = {'100 m cells': stats(o, r)}
# the same at 1 km (10 x 10 cells, all inside)
k = 10; H, W = ny // k * k, nx // k * k
A = ours[:H, :W].reshape(H // k, k, W // k, k); B = ref[:H, :W].reshape(H // k, k, W // k, k)
full = np.isfinite(A).all((1, 3)) & np.isfinite(B).all((1, 3)); res['1 km squares'] = stats(A.mean((1, 3))[full], B.mean((1, 3))[full])
# fine detail only: each cell minus its 1 km neighbourhood mean (how well street-scale contrasts match)
from scipy.ndimage import uniform_filter
def detail(a):
    m = np.isfinite(a); v = np.where(m, a, 0); return a - uniform_filter(v, 11) / np.maximum(uniform_filter(m.astype(float), 11), 1e-6)
do, dr = detail(ours)[ok], detail(ref)[ok]; res['street-scale detail (cell minus 1 km mean)'] = dict(r=round(float(np.corrcoef(do, dr)[0, 1]), 3), sd_ours=round(float(do.std()), 1), sd_laei=round(float(dr.std()), 1))
for nm, lo_, hi_ in (('LAEI below 20', 0, 20), ('LAEI 20-30', 20, 30), ('LAEI 30-40', 30, 40), ('LAEI 40 and above', 40, 999)):
    m = (r >= lo_) & (r < hi_)
    if m.sum(): res[nm] = stats(o[m], r[m])
json.dump(res, open(f'{out}/laei_check.json', 'w'), indent=1)
for kk, v in res.items(): print(kk, v)
np.savez_compressed(f'{out}/laei_london_2022.npz', ours=ours.astype(np.float32), laei=ref.astype(np.float32))
