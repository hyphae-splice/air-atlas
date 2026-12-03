"""Do extra inputs improve the 100 m NO2 model? Same cross-validation as lur_build.py (5 folds of whole windows),
the same station-years (<dir>/train.parquet), with and without:
  GHSL  - built-up fraction at 100 m / 300 m / 1 km, non-residential fraction, built volume, building height, for the
          station's year (interpolated between the 5-yearly epochs): lets the model see cities grow over time
  LU    - distance to airport runways/taxiways/aprons and to power plants, pier length within 1 km, industrial land
          share within 300 m and 1 km (Overture)
    python3 lur_extra_test.py <region>   -> <dir>/extra_test.json"""
import json, math, os, sys, numpy as np, pandas as pd, shapely
from scipy.ndimage import uniform_filter, convolve, map_coordinates
sys.argv = [sys.argv[0], sys.argv[1], 'cv']; import lur_build as L
D = L.D; df = pd.read_parquet(f'{D}/train.parquet'); CACHED = os.path.exists(f'{D}/train_extra.parquet'); EP = np.array([2005, 2010, 2015, 2020, 2025])
def disk(n): y, x = np.mgrid[-n:n + 1, -n:n + 1]; k = (x * x + y * y <= n * n).astype(np.float32); return k / k.sum()
K1 = disk(10)
G = {k: np.full(len(df), np.nan) for k in ('gS100', 'gS300', 'gS1000', 'gN300', 'gN1000', 'gV300', 'gV1000', 'gH300')}
U = {k: np.full(len(df), np.nan) for k in ('dAir', 'dPow', 'pier1k', 'ind300', 'ind1000')}
for i, g in ([] if CACHED else df.groupby('city')):
    idx = g.index.values; lat = g.lat.values; lon = g.lon.values; yr = g.year.values
    z = np.load(f'{D}/ghsl_{i}.npz'); x0, y0, dx, dy = z['geo']; r = (y0 - lat) / dy - 0.5; c = (lon - x0) / dx - 0.5
    sm = lambda a, k: convolve(a, k, mode='nearest') if k is not None else a
    for nm, arr, scale in (('S', z['s'], 1e4), ('N', z['n'], 1e4), ('V', z['v'], 1e4)):
        for sz, ker in ((100, None), (300, np.ones((3, 3), np.float32) / 9), (1000, K1)):
            key = f'g{nm}{sz}'
            if key not in G: continue
            per = np.stack([map_coordinates(sm(a / scale, ker), [r, c], order=1, mode='nearest') for a in arr])   # epochs x stations
            w = np.clip(np.interp(yr, EP, np.arange(len(EP))), 0, len(EP) - 1); lo_ = np.floor(w).astype(int); hi_ = np.minimum(lo_ + 1, len(EP) - 1); f = w - lo_
            G[key][idx] = per[lo_, np.arange(len(yr))] * (1 - f) + per[hi_, np.arange(len(yr))] * f
    G['gH300'][idx] = map_coordinates(sm(z['h'], np.ones((3, 3), np.float32) / 9), [r, c], order=1, mode='nearest')
    lu = pd.read_parquet(f'{D}/lu_{i}.parquet'); la0 = L.C[i]['lat']; lo0 = L.C[i]['lon']; kx = 111320 * math.cos(math.radians(la0)); ky = 110574
    tf = lambda geoms: shapely.transform(geoms, lambda xy: np.column_stack([(xy[:, 0] - lo0) * kx, (xy[:, 1] - la0) * ky]))
    pts = shapely.points((lon - lo0) * kx, (lat - la0) * ky)
    geo = {k: tf(shapely.from_wkb(lu.g[lu.kind == k].values)) for k in ('airport', 'power_plant', 'pier', 'industrial')}
    for key, kind, cap in (('dAir', 'airport', 15000), ('dPow', 'power_plant', 20000)):
        a = geo[kind]; U[key][idx] = np.minimum(shapely.distance(shapely.union_all(a), pts), cap) if len(a) else cap
    pier = shapely.union_all(geo['pier']) if len(geo['pier']) else None
    U['pier1k'][idx] = [shapely.length(shapely.intersection(shapely.boundary(pier) if pier.geom_type.endswith('Polygon') else pier, shapely.buffer(p, 1000))) if pier is not None else 0 for p in pts]
    ind = shapely.union_all(shapely.make_valid(geo['industrial'])) if len(geo['industrial']) else None
    for key, rad in (('ind300', 300), ('ind1000', 1000)):
        U[key][idx] = [shapely.area(shapely.intersection(ind, shapely.buffer(p, rad))) / (math.pi * rad * rad) if ind is not None else 0 for p in pts]
    print('window', i, L.C[i]['n'], len(g), flush=True)
if CACHED: df = pd.read_parquet(f'{D}/train_extra.parquet')
else:
    for k, v in {**G, **U}.items(): df[k] = v
    df.to_parquet(f'{D}/train_extra.parquet')
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold
base = [c for c in L.FEATS(df) if c not in G and c not in U]; y = np.log(df.no2.values); o = df.no2.values
groups = [('all', np.ones(len(o), bool)), ('traffic', df.type.values == 'traffic'), ('background', df.type.values == 'background'),
          ('2005-2009', df.year.values <= 2009), ('2020-2024', df.year.values >= 2020), ('traffic 2005-2009', (df.type.values == 'traffic') & (df.year.values <= 2009))]
rep = {}
for nm, fe in (('base', base), ('+GHSL', base + list(G)), ('+LU', base + list(U)), ('+GHSL+LU', base + list(G) + list(U))):
    X = df[fe].values; P = np.zeros_like(y)
    for tr, te in GroupKFold(5).split(X, y, df.city.values): P[te] = HistGradientBoostingRegressor(**L.HGB).fit(X[tr], y[tr]).predict(X[te])
    p = np.exp(P); rep[nm] = {g_: L.score(o[m], p[m]) for g_, m in groups if m.sum()}
    print(nm, {g_: (v['rmse'], v['bias'], v['r2']) for g_, v in rep[nm].items()}, flush=True)
json.dump(rep, open(f'{D}/extra_test.json', 'w'), indent=1)
