"""Street-level NO2 for the 88 city windows: a land-use regression (LUR) at 20 m, aggregated to 100 m.
Predictors: road length by class in 25-1000 m buffers and distance to major roads (Overture/OpenStreetMap),
built-up and green fraction (ESA WorldCover 2021), and the 1 km satellite NO2 (ACAG SatNO2) of the same year.
Target: annual mean NO2 at EEA stations of every type (traffic, background, industrial), 2021-2023.
Model: gradient boosting on log NO2, checked with cross-validation that holds out whole cities.
Run: python3 lur_build.py fit   -> features + CV report;   python3 lur_build.py predict -> /home/claude/dl/lur/out_<i>.npy"""
import json, math, sys, os, numpy as np, pandas as pd, shapely
from scipy.signal import fftconvolve
from scipy.ndimage import distance_transform_edt, map_coordinates
D = '/home/claude/dl/lur'; C = json.load(open('/home/claude/site5/meta.json'))['cities']
GROUPS = {'H': ('motorway', 'trunk'), 'M': ('primary', 'secondary'), 'T': ('tertiary',), 'L': ('residential', 'unclassified', 'living_street')}
RAD = {'H': (25, 50, 100, 300, 1000), 'M': (25, 50, 100, 300, 1000), 'T': (50, 100, 300), 'L': (100, 300, 1000)}
LURAD = (300, 1000); PX = 20.0
FINE = {}

def fine(y):
    if y not in FINE: FINE[y] = np.load(f'/home/claude/dl/fine/no2_{y}.npy', mmap_mode='r')
    return FINE[y]

def sat(y, lat, lon, smooth=0):
    a = fine(y); r = (np.asarray(lat) - 34.005) / 0.01; c = (np.asarray(lon) + 24.995) / 0.01
    r0, r1, c0, c1 = int(r.min()) - 30, int(r.max()) + 31, int(c.min()) - 30, int(c.max()) + 31
    sub = np.asarray(a[r0:r1, c0:c1], np.float32); sub = np.where(np.isfinite(sub), sub, np.nanmean(sub))
    if smooth: k = np.ones((smooth, smooth), np.float32) / smooth**2; sub = fftconvolve(np.pad(sub, smooth, mode='edge'), k, mode='same')[smooth:-smooth, smooth:-smooth]
    return map_coordinates(sub, [r - r0, c - c0], order=1, mode='nearest')

def disk(r):
    n = int(math.ceil(r / PX)); y, x = np.mgrid[-n:n + 1, -n:n + 1]; return ((x * x + y * y) * PX * PX <= r * r).astype(np.float32)

KER = {r: disk(r) for r in sorted({r for v in RAD.values() for r in v} | set(LURAD))}

def city_features(i):
    w = np.load(f'{D}/wc_{i}.npz'); x0, y0, dx, dy = w['geo']; ny, nx = w['b'].shape
    rd = pd.read_parquet(f'{D}/roads_{i}.parquet'); F = {}
    geoms = shapely.from_wkb(rd.g.values)
    for g, cls in GROUPS.items():
        sel = geoms[rd['class'].isin(cls).values]; R = np.zeros(ny * nx, np.float64)
        if len(sel):
            xy, idx = shapely.get_coordinates(sel, return_index=True)
            px = (xy[:, 0] - x0) / dx; py = (y0 - xy[:, 1]) / dy; same = idx[1:] == idx[:-1]
            ax, ay, bx, by = px[:-1][same], py[:-1][same], px[1:][same], py[1:][same]
            L = np.hypot(bx - ax, by - ay); n = np.maximum(1, np.ceil(L / 0.25)).astype(int)
            rep = np.repeat(np.arange(len(L)), n); k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); t = (k + 0.5) / n[rep]
            qx = (ax[rep] + (bx - ax)[rep] * t).astype(int); qy = (ay[rep] + (by - ay)[rep] * t).astype(int)
            ok = (qx >= 0) & (qx < nx) & (qy >= 0) & (qy < ny)
            R = np.bincount(qy[ok] * nx + qx[ok], weights=(L[rep] / n[rep] * PX)[ok], minlength=ny * nx)
        R = R.reshape(ny, nx).astype(np.float32)
        for r in RAD[g]: F[f'{g}{r}'] = np.maximum(fftconvolve(R, KER[r], mode='same'), 0)
        if g in ('H', 'M'): F[f'd{g}'] = distance_transform_edt(R <= 0) * PX
    F['dHM'] = np.minimum(F.pop('dH'), F.pop('dM'))
    for nm, a in (('B', w['b']), ('G', w['g'])):
        a = a.astype(np.float32) / 100
        for r in LURAD: F[f'{nm}{r}'] = np.clip(fftconvolve(a, KER[r] / KER[r].sum(), mode='same'), 0, 1)
    lat = y0 - (np.arange(ny) + 0.5) * dy; lon = x0 + (np.arange(nx) + 0.5) * dx
    return F, lat, lon

NAMES = None
def stack(F, sel):
    global NAMES; NAMES = sorted(F); return np.stack([F[k][sel] for k in NAMES], 1)

def add_sat(X, y, lat, lon):
    s1 = sat(y, lat, lon); s5 = sat(y, lat, lon, smooth=5)
    return np.column_stack([X, np.log(np.maximum(s1, 1)), np.log(np.maximum(s5, 1)), np.log(np.maximum(s1, 1)) - np.log(np.maximum(s5, 1))])

def fit():
    a = pd.read_parquet('/home/claude/dl/eea/annual_2015_2023.parquet')
    a = a[(a.year >= 2021) & a.NO2.notna() & (a['cov.year.NO2'] >= 0.75)]
    rows = []
    for i, c in enumerate(C):
        if not (os.path.exists(f'{D}/wc_{i}.npz') and os.path.exists(f'{D}/roads_{i}.parquet')): continue
        hy = 0.125; hx = hy / math.cos(math.radians(c['lat']))
        s = a[(abs(a.Latitude - c['lat']) < hy) & (abs(a.Longitude - c['lon']) < hx)]
        if s.empty: continue
        F, lat, lon = city_features(i); dy = lat[0] - lat[1]; dx = lon[1] - lon[0]
        r = np.clip(((lat[0] - s.Latitude.values) / dy).round().astype(int), 0, len(lat) - 1); q = np.clip(((s.Longitude.values - lon[0]) / dx).round().astype(int), 0, len(lon) - 1)
        X = stack(F, (r, q))
        for j, (_, st) in enumerate(s.iterrows()):
            rows.append([i, st['Air.Quality.Station.EoI.Code'], int(st.year), st['Station.Type'], st['Station.Area'], st.Latitude, st.Longitude, st.NO2, *X[j]])
        print('features', i, c['n'], len(s), flush=True)
    df = pd.DataFrame(rows, columns=['city', 'code', 'year', 'type', 'area', 'lat', 'lon', 'no2', *NAMES])
    S = [add_sat(np.zeros((len(g), 0)), y, g.lat.values, g.lon.values) for y, g in df.groupby('year')]
    df = df.sort_values('year', kind='stable').reset_index(drop=True); S = np.vstack(S)
    df['ls1'], df['ls5'], df['lsd'] = S[:, 0], S[:, 1], S[:, 2]
    df.to_parquet(f'{D}/train.parquet'); print('rows', len(df), 'stations', df.code.nunique(), 'cities', df.city.nunique())
    cv(df)

def FEATS(df):
    df['yr'] = df.year - 2022; df['lat_'] = df.lat; df['lon_'] = df.lon
    return [c for c in df.columns if c not in ('city', 'code', 'year', 'type', 'area', 'lat', 'lon', 'no2', 'yr', 'lat_', 'lon_')] + ['yr', 'lat_', 'lon_']

def cv(df):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import GroupKFold
    y = np.log(df.no2.values); X = df[FEATS(df)].values; P = np.zeros_like(y); B = np.zeros_like(y)
    for tr, te in GroupKFold(5).split(X, y, df.city.values):
        m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0).fit(X[tr], y[tr]); P[te] = m.predict(X[te])
        b = LinearRegression().fit(df[['ls1']].values[tr], y[tr]); B[te] = b.predict(df[['ls1']].values[te])
    o = np.exp(y); rep = {}
    for nm, p in (('1 km satellite only (calibrated)', np.exp(B)), ('street-level model', np.exp(P))):
        for grp, m in (('all', np.ones(len(o), bool)), ('traffic', df.type.values == 'traffic'), ('background', df.type.values == 'background')):
            e = p[m] - o[m]; rep[f'{nm} | {grp}'] = dict(n=int(m.sum()), rmse=round(float(np.sqrt((e**2).mean())), 2), bias=round(float(e.mean()), 2), r2=round(float(1 - (e**2).sum() / ((o[m] - o[m].mean())**2).sum()), 3))
    for k, v in rep.items(): print(k, v)
    json.dump(rep, open(f'{D}/cv.json', 'w'), indent=1)

def predict():
    from sklearn.ensemble import HistGradientBoostingRegressor
    df = pd.read_parquet(f'{D}/train.parquet'); fe = FEATS(df)
    m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0).fit(df[fe].values, np.log(df.no2.values))
    YEAR = int(os.environ.get('LUR_YEAR', 2024)); out = {}
    k, n = map(int, os.environ.get('LUR_SHARD', '0/1').split('/'))
    for i, c in enumerate(C):
        o = f'{D}/out_{i}.npy'
        if os.path.exists(o) or i % n != k: continue
        F, lat, lon = city_features(i); hy = 0.125; hx = hy / math.cos(math.radians(c['lat']))
        ri = np.where(abs(lat - c['lat']) < hy)[0]; ci = np.where(abs(lon - c['lon']) < hx)[0]
        ri = ri[:len(ri) // 5 * 5]; ci = ci[:len(ci) // 5 * 5]; rs = np.sort(np.r_[ri[1::5], ri[3::5]]); cs = np.sort(np.r_[ci[1::5], ci[3::5]]); RR, CC = np.meshgrid(rs, cs, indexing='ij')
        X = stack(F, (RR.ravel(), CC.ravel())); X = add_sat(X, YEAR, lat[RR.ravel()], lon[CC.ravel()]); X = np.column_stack([X, np.full(len(X), min(YEAR, 2023) - 2022), lat[RR.ravel()], lon[CC.ravel()]])
        p = np.exp(m.predict(X)).reshape(RR.shape).astype(np.float32)
        p = p.reshape(len(ri) // 5, 2, len(ci) // 5, 2).mean((1, 3))  # 100 m cells (mean of 4 points at 20 m)
        np.save(o, p); out[i] = dict(lat0=float(lat[ri[0]] + (lat[0] - lat[1]) / 2), lon0=float(lon[ci[0]] - (lon[1] - lon[0]) / 2), dlat=float((lat[0] - lat[1]) * 5), dlon=float((lon[1] - lon[0]) * 5), shape=p.shape)
        json.dump(out[i], open(f'{D}/out_{i}.json', 'w'))
        print('pred', i, c['n'], p.shape, round(float(p.mean()), 1), round(float(p.max()), 1), flush=True)

if __name__ == '__main__': {'fit': fit, 'cv': lambda: cv(pd.read_parquet(f'{D}/train.parquet')), 'predict': predict}[sys.argv[1]]()
