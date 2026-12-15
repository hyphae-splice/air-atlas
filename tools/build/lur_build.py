"""Street-level (100 m) NO2 for every year 2005-2025 in each region's 100 m windows (lur_windows.py): a land-use
regression (LUR) at 20 m, averaged to 100 m.
Predictors: road length by class in 25-1000 m buffers and distance to major roads (Overture/OpenStreetMap, 2026),
built-up and green fraction (ESA WorldCover 2021), the 1 km NO2 of the same year (Europe: the site's 1 km NO2 field,
dl/fine; North America and East Asia: ACAG SatNO2 annual means, <dir>/sat.npz), the year, and location.
Target: annual mean NO2 at every monitoring station inside a window (the site's station files, all station types),
2005-2024. Model: gradient boosting on log NO2. Cross-validation holds out whole windows (cities).
    python3 lur_build.py <region> fit       -> train_<region>.parquet + cv.json
    python3 lur_build.py <region> predict   -> <dir>/y/<year>/<i>.npy (uint8, the page's log scale) + <dir>/y/geo.json
Environment: LUR_SHARD=k/n to split the windows over processes."""
import json, math, sys, os, numpy as np, pandas as pd, shapely
from scipy.signal import fftconvolve
from scipy.ndimage import distance_transform_edt, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lur_windows import windows, DIRS, HALF, REPO
REG = sys.argv[1] if len(sys.argv) > 2 else 'europe'
D = DIRS[REG]; C = windows(REG)
TRAIN_YEARS = range(2005, 2025); PRED_YEARS = range(2005, 2026); Y0 = 2015
GROUPS = {'H': ('motorway', 'trunk'), 'M': ('primary', 'secondary'), 'T': ('tertiary',), 'L': ('residential', 'unclassified', 'living_street')}
RAD = {'H': (25, 50, 100, 300, 1000), 'M': (25, 50, 100, 300, 1000), 'T': (50, 100, 300), 'L': (100, 300, 1000)}
LURAD = (300, 1000); PX = 20.0
HGB = dict(max_iter=250, learning_rate=0.08, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0)
_SAT = {}

def satgrid(y, i):
    """(array, row0, col0) on a 0.01 deg grid; row r = lat0 + 0.01 r, col c = lon0 + 0.01 c (lat0, lon0 in SATORIGIN)."""
    if REG == 'europe':
        if y not in _SAT: _SAT[y] = np.load(f'/home/claude/dl/fine/no2_{y}.npy', mmap_mode='r')
        return _SAT[y], 0, 0
    if 'na' not in _SAT: _SAT['na'] = np.load(f'{D}/sat.npz')
    z = _SAT['na']; k = list(z['years']).index(y); g = z[f'g{i}']
    if ('na', i) not in _SAT: _SAT.clear(); _SAT['na'] = z; _SAT[('na', i)] = z[f's{i}']
    return _SAT[('na', i)][k], int(g[0]), int(g[1])
SATORIGIN = {'europe': (34.005, -24.995), 'north-america': (15.005, -129.995), 'east-asia': (18.005, 73.005)}[REG]   # East Asia: ea_lur_sat.py

def sat(y, lat, lon, i, smooth=0):
    a, R0, C0 = satgrid(y, i); r = (np.asarray(lat) - SATORIGIN[0]) / 0.01 - R0; c = (np.asarray(lon) - SATORIGIN[1]) / 0.01 - C0
    r0, r1, c0, c1 = max(int(r.min()) - 30, 0), int(r.max()) + 31, max(int(c.min()) - 30, 0), int(c.max()) + 31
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
    if EXTRA: F.update(extra_static(i, w, ny, nx))
    lat = y0 - (np.arange(ny) + 0.5) * dy; lon = x0 + (np.arange(nx) + 0.5) * dx
    return F, lat, lon

# Europe only (adopted 2 Dec 2026 after lur_extra_test.py: held-out R2 +0.015-0.027 over four fold splits, traffic sites
# +0.02-0.06; North America gained nothing): GHSL built-up, non-residential and volume for the year, building height,
# and emission-source outlines from Overture (airports, power plants, piers, industrial land).
EXTRA = REG == 'europe'
EP = np.array([2005, 2010, 2015, 2020, 2025]); GH = ('gS100', 'gS300', 'gS1000', 'gN300', 'gN1000', 'gV300', 'gV1000')
def _disk100(n):
    y, x = np.mgrid[-n:n + 1, -n:n + 1]; k = (x * x + y * y <= n * n).astype(np.float32); return k / k.sum()
_GC = {}
def ghsl_grids(i):
    """per window: the GHSL 100 m grids smoothed to each feature's scale, epochs x ny x nx"""
    if i not in _GC:
        from scipy.ndimage import convolve
        z = np.load(f'{D}/ghsl_{i}.npz'); k3 = np.ones((3, 3), np.float32) / 9; k10 = _disk100(10); out = {}
        for nm, arr in (('S', z['s']), ('N', z['n']), ('V', z['v'])):
            for sz, ker in ((100, None), (300, k3), (1000, k10)):
                if f'g{nm}{sz}' in GH: out[f'g{nm}{sz}'] = np.stack([a / 1e4 if ker is None else convolve(a / 1e4, ker, mode='nearest') for a in arr])
        out['h300'] = convolve(z['h'], k3, mode='nearest'); out['geo'] = z['geo']; _GC.clear(); _GC[i] = out
    return _GC[i]
def ghsl_year(i, y, lat, lon):
    """the year-dependent GHSL features at points (linear between the 5-yearly epochs)"""
    g = ghsl_grids(i); x0, y0, dx, dy = g['geo']; r = (y0 - np.asarray(lat)) / dy - 0.5; c = (np.asarray(lon) - x0) / dx - 0.5
    w = float(np.clip(np.interp(y, EP, np.arange(len(EP))), 0, len(EP) - 1)); lo_ = int(np.floor(w)); hi_ = min(lo_ + 1, len(EP) - 1); f = w - lo_
    return np.column_stack([map_coordinates(g[k][lo_], [r, c], order=1, mode='nearest') * (1 - f) + map_coordinates(g[k][hi_], [r, c], order=1, mode='nearest') * f for k in GH])
def extra_static(i, w, ny, nx):
    """static extras on the 20 m grid: building height (300 m), distance to airports and power plants, pier length
    within 1 km, industrial share within 300 m and 1 km"""
    x0, y0, dx, dy = w['geo']; out = {}
    g = ghsl_grids(i); gx0, gy0, gdx, gdy = g['geo']; rr = ((np.arange(ny) + 0.5) * dy) / gdy - 0.5; cc = ((np.arange(nx) + 0.5) * dx) / gdx - 0.5
    R_, C_ = np.meshgrid(rr, cc, indexing='ij'); out['gH300'] = map_coordinates(g['h300'], [R_, C_], order=1, mode='nearest').astype(np.float32)
    lu = pd.read_parquet(f'{D}/lu_{i}.parquet'); geo = {k: shapely.from_wkb(lu.g[lu.kind == k].values) for k in ('airport', 'power_plant', 'pier', 'industrial')}
    def burn(geoms):
        """lines and polygon outlines -> 20 m pixels holding length (m); polygon interiors -> mask"""
        Lm = np.zeros(ny * nx); M = np.zeros((ny, nx), bool)
        if not len(geoms): return Lm.reshape(ny, nx), M
        lines = shapely.boundary(geoms[np.isin(shapely.get_type_id(geoms), (3, 6))]); lines = np.concatenate([lines, geoms[np.isin(shapely.get_type_id(geoms), (1, 5))]])
        if len(lines):
            xy, idx = shapely.get_coordinates(lines, return_index=True); px = (xy[:, 0] - x0) / dx; py = (y0 - xy[:, 1]) / dy; same = idx[1:] == idx[:-1]
            ax, ay, bx, by = px[:-1][same], py[:-1][same], px[1:][same], py[1:][same]; Ln = np.hypot(bx - ax, by - ay); n = np.maximum(1, np.ceil(Ln / 0.25)).astype(int)
            rep_ = np.repeat(np.arange(len(Ln)), n); k = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n); t = (k + 0.5) / n[rep_]
            qx = (ax[rep_] + (bx - ax)[rep_] * t).astype(int); qy = (ay[rep_] + (by - ay)[rep_] * t).astype(int); ok = (qx >= 0) & (qx < nx) & (qy >= 0) & (qy < ny)
            Lm = np.bincount(qy[ok] * nx + qx[ok], weights=(Ln[rep_] / n[rep_] * PX)[ok], minlength=ny * nx)
        polys = geoms[np.isin(shapely.get_type_id(geoms), (3, 6))]
        if len(polys):
            u = shapely.union_all(shapely.make_valid(polys)); shapely.prepare(u)
            X_, Y_ = np.meshgrid(x0 + (np.arange(nx) + 0.5) * dx, y0 - (np.arange(ny) + 0.5) * dy)
            M = shapely.contains_xy(u, X_, Y_)
        return Lm.reshape(ny, nx), M
    for key, kind, cap in (('dAir', 'airport', 15000), ('dPow', 'power_plant', 20000)):
        Lm, M = burn(geo[kind]); src = (Lm > 0) | M
        out[key] = (np.minimum(distance_transform_edt(~src) * PX, cap) if src.any() else np.full((ny, nx), cap)).astype(np.float32)
    Lm, M = burn(geo['pier']); out['pier1k'] = np.maximum(fftconvolve(Lm.astype(np.float32), KER[1000], mode='same'), 0)
    _, M = burn(geo['industrial'])
    for r in (300, 1000): out[f'ind{r}'] = np.clip(fftconvolve(M.astype(np.float32), KER[r] / KER[r].sum(), mode='same'), 0, 1)
    return out

NAMES = None
def stack(F, sel):
    global NAMES; NAMES = sorted(F); return np.stack([F[k][sel] for k in NAMES], 1)

def add_sat(X, y, lat, lon, i):
    l1 = np.log(np.maximum(sat(y, lat, lon, i), 1)); l5 = np.log(np.maximum(sat(y, lat, lon, i, smooth=5), 1))
    return np.column_stack([X, l1, l5, l1 - l5])

def kind(t):
    return 'traffic' if 'traffic' in t else 'industrial' if 'industrial' in t else 'background'

def stations():
    """Station-years from the site's station file, each station assigned to the first window whose 20 m grid holds it."""
    st = json.load(open(os.path.join(REPO, 'site', REG, 'st', 'no2.json'))); S = st['s']; home = {}
    for k, s_ in enumerate(S):
        for i, c in enumerate(C):
            hy = HALF + 0.012; hx = hy / math.cos(math.radians(c['lat']))
            if abs(s_[0] - c['lat']) < hy and abs(s_[1] - c['lon']) < hx: home[k] = i; break
    rows = [(home[k], k, int(y), S[k][0], S[k][1], kind(S[k][3]), S[k][3], v) for y, L in st['v'].items() if int(y) in TRAIN_YEARS
            for k, v in L if k in home and v is not None and v > 0]
    return pd.DataFrame(rows, columns=['city', 'code', 'year', 'lat', 'lon', 'type', 'area', 'no2'])

def fit():
    a = stations(); rows = []
    for i, g in a.groupby('city'):
        if not (os.path.exists(f'{D}/wc_{i}.npz') and os.path.exists(f'{D}/roads_{i}.parquet')): print('no inputs for', i); continue
        F, lat, lon = city_features(i); dy = lat[0] - lat[1]; dx = lon[1] - lon[0]
        r = np.clip(((lat[0] - g.lat.values) / dy).round().astype(int), 0, len(lat) - 1); q = np.clip(((g.lon.values - lon[0]) / dx).round().astype(int), 0, len(lon) - 1)
        X = stack(F, (r, q)); g = g.copy()
        for k, nm in enumerate(NAMES): g[nm] = X[:, k]
        S = np.zeros((len(g), 3))
        for y, gy in g.groupby('year'): S[(g.year == y).values] = add_sat(np.zeros((len(gy), 0)), int(y), gy.lat.values, gy.lon.values, i)
        g['ls1'], g['ls5'], g['lsd'] = S[:, 0], S[:, 1], S[:, 2]
        if EXTRA:
            Gx = np.zeros((len(g), len(GH)))
            for y, gy in g.groupby('year'): Gx[(g.year == y).values] = ghsl_year(i, int(y), gy.lat.values, gy.lon.values)
            for k, nm in enumerate(GH): g[nm] = Gx[:, k]
        rows.append(g)
        print('features', i, C[i]['n'], len(g), 'station-years', flush=True)
    df = pd.concat(rows, ignore_index=True); df.to_parquet(f'{D}/train.parquet')
    print('rows', len(df), 'stations', df.code.nunique(), 'windows', df.city.nunique())
    cv(df)

def FEATS(df):
    df['yr'] = df.year - Y0; df['lat_'] = df.lat; df['lon_'] = df.lon
    return [c for c in df.columns if c not in ('city', 'code', 'year', 'type', 'area', 'lat', 'lon', 'no2', 'yr', 'lat_', 'lon_')] + ['yr', 'lat_', 'lon_']

def score(o, p):
    e = p - o; return dict(n=int(len(o)), rmse=round(float(np.sqrt((e**2).mean())), 2), bias=round(float(e.mean()), 2),
                           r2=round(float(1 - (e**2).sum() / ((o - o.mean())**2).sum()), 3) if len(o) > 1 else None)

def cv(df):
    """Five folds of whole windows. Also: the 1 km input alone (calibrated), and a model trained on 2021-23 only (the
    first version of this layer), to show what training on every year changes for the early years."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import GroupKFold
    y = np.log(df.no2.values); fe = FEATS(df); X = df[fe].values; P = np.zeros_like(y); B = np.zeros_like(y); R = np.zeros_like(y)
    for tr, te in GroupKFold(5).split(X, y, df.city.values):
        P[te] = HistGradientBoostingRegressor(**HGB).fit(X[tr], y[tr]).predict(X[te])
        rec = tr[(df.year.values[tr] >= 2021) & (df.year.values[tr] <= 2023)]; R[te] = HistGradientBoostingRegressor(**HGB).fit(X[rec], y[rec]).predict(np.column_stack([X[te][:, :-3], np.clip(X[te][:, -3], 2021 - Y0, 2023 - Y0), X[te][:, -2:]]))
        sat_te = df[['ls1', 'yr']].values; B[te] = LinearRegression().fit(sat_te[tr], y[tr]).predict(sat_te[te])
    o = df.no2.values; rep = {}
    groups = [('all', np.ones(len(o), bool)), ('traffic', df.type.values == 'traffic'), ('background', df.type.values == 'background')]
    groups += [(f'{a}-{b}', (df.year.values >= a) & (df.year.values <= b)) for a, b in ((2005, 2009), (2010, 2014), (2015, 2019), (2020, 2024))]
    groups += [(f'traffic {a}-{b}', (df.type.values == 'traffic') & (df.year.values >= a) & (df.year.values <= b)) for a, b in ((2005, 2009), (2020, 2024))]
    for nm, p in (('1 km input only (calibrated)', np.exp(B)), ('street-level, trained on 2021-23 only', np.exp(R)), ('street-level model', np.exp(P))):
        for grp, m in groups:
            if m.sum(): rep[f'{nm} | {grp}'] = score(o[m], p[m])
    for k, v in rep.items(): print(k, v)
    rep['_'] = dict(rows=int(len(df)), stations=int(df.code.nunique()), windows=int(df.city.nunique()), years=[int(df.year.min()), int(df.year.max())])
    json.dump(rep, open(f'{D}/cv.json', 'w'), indent=1)

def predict():
    """Every year in PRED_YEARS for every window; 2025 uses the 2024 year term (no 2025 stations in training)."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    df = pd.read_parquet(f'{D}/train.parquet'); fe = FEATS(df)
    m = HistGradientBoostingRegressor(**HGB).fit(df[fe].values, np.log(df.no2.values))
    meta = '/home/claude/site5/meta.json' if REG == 'europe' else os.path.join(REPO, 'site', REG, 'meta.json')
    lo, hi = dict((l['id'], l['q']) for l in json.load(open(meta))['layers'])['no2']
    q = lambda v: np.clip(np.round(1 + 254 * np.log(np.maximum(v, lo) / lo) / math.log(hi / lo)), 1, 255).astype(np.uint8)
    k, n = map(int, os.environ.get('LUR_SHARD', '0/1').split('/')); os.makedirs(f'{D}/y', exist_ok=True)
    from lur_windows import todo; RANGE = set(todo(len(C)))   # LUR_RANGE=a-b: one batch
    for i, c in enumerate(C):
        if i % n != k or i not in RANGE or os.path.exists(f'{D}/y/g{i}.json') or not os.path.exists(f'{D}/wc_{i}.npz'): continue
        F, lat, lon = city_features(i); hx = HALF / math.cos(math.radians(c['lat']))
        ri = np.where(abs(lat - c['lat']) < HALF)[0]; ci = np.where(abs(lon - c['lon']) < hx)[0]
        ri = ri[:len(ri) // 5 * 5]; ci = ci[:len(ci) // 5 * 5]
        one = bool(c.get('more'))   # windows added 3 Dec 2026: the centre 20 m sample of each 100 m cell (4x faster), not the mean of 4
        rs, cs = (ri[2::5], ci[2::5]) if one else (np.sort(np.r_[ri[1::5], ri[3::5]]), np.sort(np.r_[ci[1::5], ci[3::5]])); RR, CC = np.meshgrid(rs, cs, indexing='ij')
        X0 = stack(F, (RR.ravel(), CC.ravel())); del F; la, lo_ = lat[RR.ravel()], lon[CC.ravel()]; means = {}
        for y in PRED_YEARS:
            X = add_sat(X0, y, la, lo_, i)
            if EXTRA: X = np.column_stack([X, ghsl_year(i, y, la, lo_)])
            X = np.column_stack([X, np.full(len(X), min(y, max(TRAIN_YEARS)) - Y0), la, lo_])
            p = np.exp(m.predict(X)).reshape(RR.shape).astype(np.float32)
            if not one: p = p.reshape(len(ri) // 5, 2, len(ci) // 5, 2).mean((1, 3))   # 100 m cells
            os.makedirs(f'{D}/y/{y}', exist_ok=True); np.save(f'{D}/y/{y}/{i}.npy', q(p)); means[y] = round(float(p.mean()), 1)
        g = dict(lat0=float(lat[ri[0]] + (lat[0] - lat[1]) / 2), lon0=float(lon[ci[0]] - (lon[1] - lon[0]) / 2), dlat=float((lat[0] - lat[1]) * 5), dlon=float((lon[1] - lon[0]) * 5), shape=p.shape, mean=means)
        json.dump(g, open(f'{D}/y/g{i}.json', 'w'))
        print('pred', i, c['n'], p.shape, means[2005], '->', means[2024], flush=True)

if __name__ == '__main__': {'fit': fit, 'cv': lambda: cv(pd.read_parquet(f'{D}/train.parquet')), 'predict': predict}[sys.argv[-1]]()
