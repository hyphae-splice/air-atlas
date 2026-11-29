"""North America PM10 base maps 1990-2024: PM2.5 map x a smooth PM10/PM2.5 ratio field.
The ratio comes from sites measuring both (PM10 and PM2.5 monitors within 1 km, non-traffic), interpolated with a
Gaussian kernel (L = 300 km) on the log scale, shrunk towards the continental median (prior weight 3).
PM2.5 monitors start in 1999, so 1990-1998 use the 1999-2001 ratio field. PM2.5 maps: satellite (1998-2024) and the
joined Meng maps (1990-1997). Check: leave-one-out PM10 at co-located sites.
Output: dl/na/pm10_base.npz (pm10_<year>)."""
import json, numpy as np
D = '/home/claude/dl/na'; L = 300.0; PRIOR = 3.0
sat = np.load(f'{D}/sat_pm25_0p1.npz'); early = np.load(f'{D}/pm25_early_joined.npz')
def pm25(y): return (early[f'pm_{y}'] if y < 1998 else sat[f'pm_{y}']).astype(np.float32)
p25 = json.load(open(f'{D}/st/pm.json')); p10 = json.load(open(f'{D}/st/pm10.json'))
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 6371.0
X25 = xyz(np.array([s[0] for s in p25['s']]), np.array([s[1] for s in p25['s']])); X10 = xyz(np.array([s[0] for s in p10['s']]), np.array([s[1] for s in p10['s']]))
pair = {}
for j in range(len(p10['s'])):
    d = np.sqrt(((X25 - X10[j]) ** 2).sum(1)); i = int(d.argmin())
    if d[i] < 1.0 and 'traffic' not in p10['s'][j][3]: pair[j] = i
lat = 15 + 0.1 * (np.arange(450) + 0.5); lon = -130 + 0.1 * (np.arange(700) + 0.5)
LA, LO = np.meshgrid(lat, lon, indexing='ij'); G = xyz(LA, LO).reshape(-1, 3)
def ratios(y):
    v25 = {i: v for i, v in p25['v'].get(str(y), [])}; pts = []
    for j, v in p10['v'].get(str(y), []):
        i = pair.get(j)
        if i is not None and i in v25 and v25[i] > 1 and v > 1: pts.append((j, np.log(np.clip(v / v25[i], 1, 8))))
    return pts
def field(pts):
    J = np.array([p[0] for p in pts]); lr = np.array([p[1] for p in pts]); m0 = float(np.median(lr)); P = X10[J]
    num = np.zeros(len(G)); den = np.zeros(len(G))
    for a in range(0, len(G), 20000):
        w = np.exp(-((G[a:a + 20000, None] - P[None]) ** 2).sum(-1) / (2 * L * L)); num[a:a + 20000] = w @ lr; den[a:a + 20000] = w.sum(1)
    W = np.exp(-((P[:, None] - P[None]) ** 2).sum(-1) / (2 * L * L)); np.fill_diagonal(W, 0)
    loo = np.exp((W @ lr + PRIOR * m0) / (W.sum(1) + PRIOR))
    return np.exp((num + PRIOR * m0) / (den + PRIOR)).reshape(450, 700), m0, J, lr, loo
out = {}; early_pts = ratios(1999) + ratios(2000) + ratios(2001); Rearly = field(early_pts)[0]
for y in range(1990, 2025):
    if y < 1999: out[f'pm10_{y}'] = (pm25(y) * Rearly).astype(np.float32); continue
    pts = ratios(y); R, m0, J, lr, loo = field(pts); out[f'pm10_{y}'] = (pm25(y) * R).astype(np.float32)
    if y in (1999, 2005, 2010, 2015, 2020, 2024):
        # leave-one-out PM10 at co-located sites: PM2.5 measured there x ratio from the other sites
        v25 = {i: v for i, v in p25['v'][str(y)]}; v10 = {j: v for j, v in p10['v'][str(y)]}
        pred = np.array([v25[pair[j]] * r for j, r in zip(J, loo)]); obs = np.array([v10[j] for j in J])
        print(f'{y}: {len(J)} co-located sites, median PM10/PM2.5 {np.exp(m0):.2f}, leave-one-out PM10 median error {100 * np.median(np.abs(pred / obs - 1)):.0f}%')
np.savez_compressed(f'{D}/pm10_base.npz', **out)
# trend check against all PM10 monitors
for y in (1990, 2000, 2010, 2024):
    vv = [(p10['s'][j], v) for j, v in p10['v'][str(y)] if 'traffic' not in p10['s'][j][3]]
    m = np.array([out[f'pm10_{y}'][int((s[0] - 15) / 0.1), int((s[1] + 130) / 0.1)] for s, v in vv if 15 < s[0] < 60 and -130 < s[1] < -60]); o = np.array([v for s, v in vv if 15 < s[0] < 60 and -130 < s[1] < -60])
    ok = np.isfinite(m); print(f'{y}: {ok.sum()} PM10 monitors, mean observed {o[ok].mean():.1f}, map {m[ok].mean():.1f}, R2 {np.corrcoef(m[ok], o[ok])[0, 1] ** 2:.2f}')
