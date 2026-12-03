"""Check of the hourly CAMS European forecast (tools/forecast_cams.py) against EEA stations, 1-2 Dec 2026 (METHODS 23).
Inputs as they were on the day: the extracted ADS NetCDF files of the 1 and 2 Dec runs (work dir old/ and new/), the
site's stations_now.json of 2 Dec 08:02 UTC, the previous Open-Meteo live.json, and the 2025 100 m windows (dl/lur/y).
Also tests the NO2 street factor: forecast x (100 m pattern / its mean over a forecast cell)^a, with and without one
scale factor. Run by hand; paths are the working copies used then."""
import json, math, glob, numpy as np, xarray as xr, datetime as dt
from scipy.ndimage import uniform_filter
S = json.load(open('st_now.json'))['stations']
def load(d):
    f = glob.glob(d + '/*.nc')[0]; x = xr.open_dataset(f); out = {}
    for v, k in (('no2_conc', 'no2'), ('pm2p5_conc', 'pm'), ('o3_conc','o3'), ('pm10_conc','pm10')):
        a = np.asarray(x[v].values, np.float32)[:, 0][:, ::-1]; lon = x.longitude.values; lon = np.where(lon > 180, lon - 360, lon); o = np.argsort(lon); out[k] = a[:, :, o]
    out['lat'] = x.latitude.values[::-1]; out['lon'] = np.sort(np.where(x.longitude.values > 180, x.longitude.values - 360, x.longitude.values)); return out
A = load('/home/claude/work/fcw_eu/old'); B = load('/home/claude/work/fcw_eu/new')
H = {k: np.concatenate([A[k], B[k]]) for k in ('no2', 'pm', 'o3', 'pm10')}; lat, lon = B['lat'], B['lon']; T0 = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)
# old Open-Meteo daily (0.75 deg) for comparison
import base64
old = json.load(open('/home/claude/work/old_live_eu.json')); g = old['grid']; N = g['nx'] * g['ny']
mb = np.unpackbits(np.frombuffer(base64.b64decode(old['mask']), np.uint8))[:N]; idx = np.where(mb)[0]
def oldf(v, d):
    u = np.frombuffer(base64.b64decode(old['v'][v][d]), np.uint8); f = np.full(N, np.nan); ok = u != 255; f[idx[ok]] = u[ok] / old['scale'][v]; return f.reshape(g['ny'], g['nx'])
def bil(f, la, lo, lat0, lon0, d):
    gy = (la - lat0) / d; gx = (lo - lon0) / d; r = int(gy); c = int(gx); a = gy - r; b = gx - c; s = w = 0
    for dr, dc, wt in ((0, 0, (1 - a) * (1 - b)), (0, 1, (1 - a) * b), (1, 0, a * (1 - b)), (1, 1, a * b)):
        if 0 <= r + dr < f.shape[0] and 0 <= c + dc < f.shape[1] and np.isfinite(f[r + dr, c + dc]): s += f[r + dr, c + dc] * wt; w += wt
    return s / w if w > 0.3 else np.nan
# 100 m street pattern, 2025
lo_, hi_ = [l['q'] for l in json.load(open('/home/claude/site5/meta.json'))['layers'] if l['id'] == 'no2'][0]
W = []
for gf in glob.glob('/home/claude/dl/lur/y/g*.json'):
    i = int(gf.split('/g')[-1][:-5]); gg = json.load(open(gf)); q = np.load(f'/home/claude/dl/lur/y/2025/{i}.npy').astype(np.float32)
    v = lo_ * np.exp((q - 1) / 254 * math.log(hi_ / lo_)); ny, nx = v.shape
    sm = uniform_filter(v, size=(max(3, int(round(0.1 / gg['dlat']))), max(3, int(round(0.1 / gg['dlon'])))), mode='nearest')
    W.append((gg, v / sm))
def ratio(la, lo):
    for gg, R in W:
        r = int((gg['lat0'] - la) / gg['dlat']); c = int((lo - gg['lon0']) / gg['dlon'])
        if 0 <= r < R.shape[0] and 0 <= c < R.shape[1]: return float(R[r, c])
    return None
import pickle
rows = []
for la, lo, typ, pm, pm10, no2, o3, t in S:
    te = dt.datetime.strptime(t, '%Y-%m-%dT%H:%MZ').replace(tzinfo=dt.timezone.utc); h1 = int((te - T0).total_seconds() // 3600); h0 = h1 - 24
    if h0 < 0 or h1 > len(H['no2']): continue
    gy = (la - lat[0]) / 0.1; gx = (lo - lon[0]) / 0.1
    if not (0 <= gy < len(lat) - 1 and 0 <= gx < len(lon) - 1): continue
    nn = lambda k: np.nanmean([bil(H[k][h], la, lo, lat[0], lon[0], 0.1) for h in range(h0, h1)])
    wd = (24 - (te.hour)) / 24  # share of the window on day 1 (12-01)
    od = lambda v: (1 - te.hour / 24) * bil(oldf(v, 0), la, lo, g['lat0'], g['lon0'], g['d']) + te.hour / 24 * bil(oldf(v, 1), la, lo, g['lat0'], g['lon0'], g['d'])
    r = ratio(la, lo)
    rows.append(dict(typ=typ, no2=no2, pm=pm, n_no2=nn('no2') if no2 is not None else None, n_pm=nn('pm') if pm is not None else None,
                     o_no2=od('no2') if no2 is not None else None, o_pm=od('pm') if pm is not None else None, ratio=r))
import pandas as pd
df = pd.DataFrame(rows)
def sc(o, p):
    m = np.isfinite(o) & np.isfinite(p); o, p = o[m], p[m]; e = p - o
    return f'n={len(o)} bias={e.mean():+.1f} rmse={np.sqrt((e**2).mean()):.1f} r={np.corrcoef(o, p)[0, 1]:.2f}'
for k in ('no2', 'pm'):
    d = df[df[k].notna()]
    for grp, m in (('all', np.ones(len(d), bool)), ('traffic', d.typ.str.contains('traffic').values), ('background', d.typ.str.contains('background').values)):
        o = d[k].values[m].astype(float)
        print(k, grp, '| old 0.75 deg', sc(o, d['o_' + k].values[m].astype(float)), '| new 0.1 deg', sc(o, d['n_' + k].values[m].astype(float)))
d = df[df.no2.notna() & df.ratio.notna()].copy(); d['s'] = d.n_no2 * d.ratio
for grp, m in (('all', np.ones(len(d), bool)), ('traffic', d.typ.str.contains('traffic').values), ('background', d.typ.str.contains('background').values)):
    o = d.no2.values[m].astype(float)
    print('NO2 in 100 m windows', grp, '| 0.1 deg', sc(o, d.n_no2.values[m].astype(float)), '| x street pattern', sc(o, d.s.values[m].astype(float)))
print('--- damped: x ratio^a')
for a in (0.3, 0.5, 0.7, 1.0):
    s = d.n_no2 * d.ratio ** a
    out = []
    for grp, m in (('all', np.ones(len(d), bool)), ('traffic', d.typ.str.contains('traffic').values), ('background', d.typ.str.contains('background').values)):
        out.append(grp + ' ' + sc(d.no2.values[m].astype(float), s.values[m].astype(float)))
    print(a, ' | '.join(out))
print('--- with one scale factor k fitted to remove the overall bias (in-sample, 1 parameter)')
for a in (0.5, 0.7, 1.0):
    s = d.n_no2 * d.ratio ** a; k = d.no2.mean() / s.mean(); s2 = s * k
    out = [f'k={k:.2f}']
    for grp, m in (('all', np.ones(len(d), bool)), ('traffic', d.typ.str.contains('traffic').values), ('background', d.typ.str.contains('background').values)):
        out.append(grp + ' ' + sc(d.no2.values[m].astype(float), s2.values[m].astype(float)))
    print(a, ' | '.join(out))
k0 = d.no2.mean() / d.n_no2.mean(); print('coarse with k', f'{k0:.2f}', sc(d.no2.values.astype(float), (d.n_no2 * k0).values.astype(float)))
