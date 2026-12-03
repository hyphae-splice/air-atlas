"""Test of the North American PM2.5 correction (tools/forecast_cams.py, METHODS 23): the ratio of AirNow 24-hour means to
the CAMS global forecast over one window, smoothed into a field (Gaussian, L km; shrunk by K), applied to the next 1-3 days
of forecast from the following run, and compared with what the monitors then measured. Run by hand in a folder with the
CAMS runs (run_<date>.zip, PM2.5, leads 0-80) and AirNow hourly PM2.5 (an/<YYYYMMDDHH>.json), 27 Nov - 3 Dec 2026."""
import json, glob, zipfile, os, numpy as np, xarray as xr, datetime as dt
R = {}
for f in sorted(glob.glob('run_*.zip')):
    d = f[4:14]; z = zipfile.ZipFile(f); n = [x for x in z.namelist() if x.endswith('.nc')][0]; z.extract(n, 'x_' + d)
    x = xr.open_dataset(f'x_{d}/{n}'); a = np.asarray(x['pm2p5'].values, np.float32); a = a.reshape(-1, a.shape[-2], a.shape[-1])[:, ::-1] * 1e9
    R[d] = a; lat = x.latitude.values[::-1]; lon = x.longitude.values
def obs(D):  # 24 h mean to D 08Z
    te = dt.datetime.strptime(D, '%Y-%m-%d') + dt.timedelta(hours=8); S = {}
    for k in range(24):
        t = te - dt.timedelta(hours=k + 1); f = f'an/{t:%Y%m%d%H}.json'
        if not os.path.exists(f): continue
        for sid, (la, lo, v) in json.load(open(f)).items():
            if -5 < v < 500: S.setdefault(sid, [la, lo, []])[2].append(max(v, 0))
    return {s: (la, lo, np.mean(v)) for s, (la, lo, v) in S.items() if len(v) >= 18 and 15.5 < la < 59.5 and -129.5 < lo < -60.5}
def at(a, la, lo):  # a: (hours, ny, nx) -> per-station mean, bilinear
    gy = (la - lat[0]) / 0.4; gx = (lo - lon[0]) / 0.4; r = np.floor(gy).astype(int); c = np.floor(gx).astype(int); fy = gy - r; fx = gx - c
    m = a.mean(0); return m[r, c] * (1 - fy) * (1 - fx) + m[r + 1, c] * fy * (1 - fx) + m[r, c + 1] * (1 - fy) * fx + m[r + 1, c + 1] * fy * fx
def fc(run, l0): return R[run][l0:l0 + 24]
def corr_field(la, lo, r, L, K):
    Y, X = np.meshgrid(lat, lon, indexing='ij'); num = np.zeros_like(Y); den = np.zeros_like(Y)
    for a, b, v in zip(la, lo, r):
        d2 = ((Y - a) * 111) ** 2 + ((X - b) * 111 * np.cos(np.radians(a))) ** 2; w = np.exp(-d2 / (2 * L * L)); num += w * v; den += w
    return num / (den + K)
days = ['2026-11-28', '2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03']
O = {D: obs(D) for D in days}
prev = lambda D, k=1: (dt.date.fromisoformat(D) - dt.timedelta(days=k)).isoformat()
nxt = lambda D, k=1: (dt.date.fromisoformat(D) + dt.timedelta(days=k)).isoformat()
res = {}
for L in (75, 150, 300):
    for K in (0.5, 2):
        for D in days[:-1]:
            if prev(D) not in R or D not in R: continue
            o = O[D]; ids = list(o); la = np.array([o[s][0] for s in ids]); lo = np.array([o[s][1] for s in ids]); ov = np.array([o[s][2] for s in ids])
            f0 = at(fc(prev(D), 8), la, lo); r = np.clip(np.log((ov + 1) / (f0 + 1)), -1.5, 1.5)
            C = corr_field(la, lo, r, L, K)
            for lead in (1, 2, 3):
                T = nxt(D, lead)
                if T not in O: continue
                l0 = 8 + 24 * (lead - 1)
                if l0 + 24 > R[D].shape[0]: continue
                o2 = O[T]; ids2 = list(o2); la2 = np.array([o2[s][0] for s in ids2]); lo2 = np.array([o2[s][1] for s in ids2]); ov2 = np.array([o2[s][2] for s in ids2])
                f = at(fc(D, l0), la2, lo2); ce = at(C[None], la2, lo2)
                for name, p in (('raw', f), ('corrected', (f + 1) * np.exp(ce) - 1), ('half', (f + 1) * np.exp(ce / 2) - 1)):
                    res.setdefault((L, K, lead, name), []).append((p - ov2))
for (L, K, lead, name), es in sorted(res.items()):
    e = np.concatenate(es)
    print(f'L={L:3d} K={K} lead {lead} {name:9s} days={len(es)} n={len(e)} bias={e.mean():+.2f} rmse={np.sqrt((e**2).mean()):.2f} mae={np.abs(e).mean():.2f}')
