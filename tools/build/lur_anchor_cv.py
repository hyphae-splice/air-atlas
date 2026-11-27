"""Cross-validate 'anchoring': LUR detail x (smoothed satellite / smoothed LUR), at several smoothing scales."""
import json, math, numpy as np, pandas as pd, lur_build as L
from scipy.ndimage import gaussian_filter, map_coordinates
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.model_selection import GroupKFold
df = pd.read_parquet(f'{L.D}/train.parquet'); fe = L.FEATS(df); y = np.log(df.no2.values)
folds = list(GroupKFold(5).split(df, y, df.city.values)); models = []; fold_of_city = {}
for k, (tr, te) in enumerate(folds):
    models.append(HGB(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=20, l2_regularization=1.0).fit(df[fe].values[tr], y[tr]))
    for c in df.city.values[te]: fold_of_city[c] = k
SIG = (20,)  # in 100 m cells: 0.5, 1, 2, 4 km
res = {s: np.full(len(df), np.nan) for s in SIG}; lur = np.full(len(df), np.nan); satp = np.full(len(df), np.nan)
for city, g in df.groupby('city'):
    c = L.C[city]; F, lat, lon = L.city_features(city); m = models[fold_of_city[city]]
    rs = np.arange(2, len(lat), 5); cs = np.arange(2, len(lon), 5); RR, CC = np.meshgrid(rs, cs, indexing='ij')
    for yr, gy in g.groupby('year'):
        X = L.stack(F, (RR.ravel(), CC.ravel())); X = L.add_sat(X, int(yr), lat[RR.ravel()], lon[CC.ravel()])
        X = np.column_stack([X, np.full(len(X), yr - 2022), lat[RR.ravel()], lon[CC.ravel()]])
        P = np.exp(m.predict(X)).reshape(RR.shape); S = L.sat(int(yr), lat[RR.ravel()], lon[CC.ravel()]).reshape(RR.shape)
        # station positions in the 100 m grid
        fr = (lat[0] - gy.lat.values) / (lat[0] - lat[1]); fc = (gy.lon.values - lon[0]) / (lon[1] - lon[0]); gr = (fr - 2) / 5; gc = (fc - 2) / 5
        Xs = gy[fe].values; ps = np.exp(m.predict(Xs)); lur[gy.index] = ps; satp[gy.index] = gy.ls1.map(np.exp).values
        for s in SIG:
            ratio = gaussian_filter(S, s, mode='nearest') / gaussian_filter(P, s, mode='nearest')
            res[s][gy.index] = ps * map_coordinates(ratio, [gr, gc], order=1, mode='nearest')
    print('city', city, c['n'], flush=True)
o = df.no2.values; t = df.type.values == 'traffic'; b = df.type.values == 'background'
def sc(p):
    e = p - o; f = lambda m: (round(float(np.sqrt((e[m]**2).mean())), 2), round(float(e[m].mean()), 2))
    return dict(all=f(np.ones(len(o), bool)), r2=round(float(1 - (e**2).sum() / ((o - o.mean())**2).sum()), 3), traffic=f(t), background=f(b))
print('satellite raw', sc(satp)); print('LUR', sc(lur))
for s in SIG: print(f'anchored sigma {s/10} km', sc(res[s]))
np.savez('/home/claude/dl/lur/anchor_cv.npz', lur=lur, anc=res[20], o=o, B=df.B1000.values, typ=df.type.values.astype(str), area=df.area.values.astype(str))
for th in (0.1, 0.2, 0.3, 0.5):
    w = np.clip(df.B1000.values / th, 0, 1); p = w * lur + (1 - w) * res[20]; print('blend B1000/', th, sc(p))
    for ar in ('rural', 'suburban', 'urban'):
        m = df.area.values == ar
        if m.sum(): e1 = lur[m] - o[m]; e2 = p[m] - o[m]; print('   ', ar, int(m.sum()), 'LUR', round(float(np.sqrt((e1**2).mean())), 2), round(float(e1.mean()), 2), 'blend', round(float(np.sqrt((e2**2).mean())), 2), round(float(e2.mean()), 2))
