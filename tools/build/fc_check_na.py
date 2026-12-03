"""Check of the CAMS global forecast for North America (tools/forecast_cams.py) against AirNow monitors, 2-3 Dec 2026
(METHODS 23). Inputs: the extracted ADS NetCDF files, the previous Open-Meteo live.json, and stations_now.json from
tools/live_stations_na.py. Run by hand; paths are the working copies used then."""
import json, glob, numpy as np, xarray as xr, base64, datetime as dt
def load(tag):
    out = {}
    for f in glob.glob(f'/home/claude/work/fcw_na/{tag}_*/*.nc'):
        d = xr.open_dataset(f)
        for v in d.data_vars:
            a = np.asarray(d[v].values, np.float32); a = a.reshape(-1, a.shape[-2], a.shape[-1])[:, ::-1]; out[v] = a
        out['lat'] = d.latitude.values[::-1]; out['lon'] = d.longitude.values
    rho = out['sp'] / (287.05 * out['t2m']); return {'pm': out['pm2p5'] * 1e9, 'no2': out['no2'] * rho * 1e9, 'o3': out['go3'] * rho * 1e9, 'lat': out['lat'], 'lon': out['lon']}
A = load('old'); B = load('new'); H = {k: np.concatenate([A[k], B[k]]) for k in ('pm', 'no2', 'o3')}; lat, lon = B['lat'], B['lon']
T0 = dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc)
old = json.load(open('/home/claude/work/old_live_na.json')); g = old['grid']; N = g['nx'] * g['ny']
mb = np.unpackbits(np.frombuffer(base64.b64decode(old['mask']), np.uint8))[:N]; idx = np.where(mb)[0]
def oldf(v, d):
    u = np.frombuffer(base64.b64decode(old['v'][v][d]), np.uint8); f = np.full(N, np.nan); ok = u != 255; f[idx[ok]] = u[ok] / old['scale'][v]; return f.reshape(g['ny'], g['nx'])
print('old days', old['days'])
def bil(f, la, lo, lat0, lon0, d):
    gy = (la - lat0) / d; gx = (lo - lon0) / d; r = int(gy); c = int(gx); a = gy - r; b = gx - c; s = w = 0
    for dr, dc, wt in ((0, 0, (1 - a) * (1 - b)), (0, 1, (1 - a) * b), (1, 0, a * (1 - b)), (1, 1, a * b)):
        if 0 <= r + dr < f.shape[-2] and 0 <= c + dc < f.shape[-1] and np.isfinite(f[r + dr, c + dc]): s += f[r + dr, c + dc] * wt; w += wt
    return s / w if w > 0.3 else np.nan
S = json.load(open('/home/claude/work/fcout/north-america/stations_now.json'))['stations']
di = old['days'].index('2026-12-02')
O = {v: oldf(v, di) for v in ('pm', 'no2')}
res = {k: ([], [], []) for k in ('pm', 'no2')}
for la, lo, typ, pm, pm10, no2, o3, t, aqi in S:
    if not (15.5 < la < 59.5 and -129.5 < lo < -60.5): continue
    te = dt.datetime.strptime(t, '%Y-%m-%dT%H:%MZ').replace(tzinfo=dt.timezone.utc); h1 = int((te - T0).total_seconds() // 3600) + 1; h0 = h1 - 24
    for k, ob in (('pm', pm), ('no2', no2)):
        if ob is None: continue
        n = np.nanmean([bil(H[k][h], la, lo, lat[0], lon[0], 0.4) for h in range(max(h0, 0), h1)])
        o = bil(O[k], la, lo, g['lat0'], g['lon0'], g['d'])
        res[k][0].append(ob); res[k][1].append(n); res[k][2].append(o)
for k, (ob, n, o) in res.items():
    ob, n, o = map(np.array, (ob, n, o)); m = np.isfinite(n) & np.isfinite(o)
    f = lambda p: f'bias={np.mean(p[m]-ob[m]):+.1f} rmse={np.sqrt(np.mean((p[m]-ob[m])**2)):.1f} r={np.corrcoef(ob[m], p[m])[0,1]:.2f}'
    print(k, 'n', m.sum(), '| old 1 deg (Open-Meteo, Dec 2 mean)', f(o), '| new 0.4 deg', f(n))
