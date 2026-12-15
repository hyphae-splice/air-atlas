"""1 km satellite NO2 around East Asia's street-level windows (15 Dec 2026), for the 100 m model (lur_build.py).
Reads the ACAG SatNO2 V4.GL.01 monthly 0.01 deg files by HTTP range reads (as ea_no2_extract.py; run in GitHub Actions,
.github/workflows/ea-lur.yml, one job per group of years) and keeps, per window, the monthly sums and counts on a crop
of the 0.01 deg grid whose row r is latitude 18.005 + 0.01 r and column c longitude 73.005 + 0.01 c.
    python ea_lur_sat.py <first year> <last year> <out dir>      -> <out>/sat_<Y0>_<Y1>.npz (sum<i>, n<i>, g<i>, years)
    python ea_lur_sat.py merge <dir with sat_*.npz> <lur dir>     -> <lur dir>/sat.npz as lur_build.py reads it:
        s<i> = float16 annual means (years 2005-2025; at least 9 valid months), g<i> = (row0, col0).
2025 has no satellite file yet: like North America (lur_sat_na.py), it is 2024 times the change of the window's mean
in the site's 0.1 deg NO2 map from 2024 to 2025."""
import json, math, os, sys, time, threading
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
LAT0, LON0 = 18.005, 73.005; HALF = 0.47   # window half-height (0.137) + the model's 30-cell margin, with room


def crops():
    from lur_windows import windows
    out = []
    for c in windows('east-asia'):
        hx = HALF / math.cos(math.radians(c['lat']))
        r0 = int(math.floor((c['lat'] - HALF - LAT0) / 0.01)); r1 = int(math.ceil((c['lat'] + HALF - LAT0) / 0.01))
        c0 = int(math.floor((c['lon'] - hx - LON0) / 0.01)); c1 = int(math.ceil((c['lon'] + hx - LON0) / 0.01))
        out.append((r0, r1, c0, c1))
    return out


def extract(Y0, Y1, OUT):
    import fsspec, h5py
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(OUT, exist_ok=True); CR = crops(); years = list(range(Y0, Y1 + 1)); lock = threading.Lock()
    R0 = min(r[0] for r in CR); R1 = max(r[1] for r in CR); C0 = min(r[2] for r in CR); C1 = max(r[3] for r in CR)
    S = [np.zeros((len(years), r1 - r0, c1 - c0), np.float32) for r0, r1, c0, c1 in CR]
    N = [np.zeros((len(years), r1 - r0, c1 - c0), np.uint8) for r0, r1, c0, c1 in CR]

    def month(ym):
        y, m = ym; url = f"https://satpmdata.s3.amazonaws.com/SATNO2V4GL01/NO2/{y}/NO2_surface_monthly_0p01deg_{y}{m:02d}.nc"; err = None
        for attempt in range(4):
            try:
                t = time.time()
                with fsspec.open(url, block_size=8 * 2**20).open() as f, h5py.File(f, 'r') as h:
                    lat = h['lat'][:]; lon = h['lon'][:]
                    la_lo, la_hi = LAT0 + R0 * 0.01 - 0.006, LAT0 + R1 * 0.01 + 0.006; lo_lo, lo_hi = LON0 + C0 * 0.01 - 0.006, LON0 + C1 * 0.01 + 0.006
                    li = np.where((lat > la_lo) & (lat < la_hi))[0]; lj = np.where((lon > lo_lo) & (lon < lo_hi))[0]
                    a = h['NO2'][li.min():li.max() + 1, lj.min():lj.max() + 1].astype(np.float32)
                    la = lat[li.min():li.max() + 1]; lo = lon[lj.min():lj.max() + 1]; fill = h['NO2'].attrs.get('_FillValue', None)
                if fill is not None: a[a == np.float32(fill)] = np.nan
                a[(a < -1) | (a > 1e4)] = np.nan
                if la[0] > la[-1]: a = a[::-1]; la = la[::-1]
                ar0 = int(round((la[0] - LAT0) / 0.01)); ac0 = int(round((lo[0] - LON0) / 0.01)); k = years.index(y)
                with lock:
                    for w, (r0, r1, c0, c1) in enumerate(CR):
                        sub = a[r0 - ar0:r1 - ar0, c0 - ac0:c1 - ac0]
                        if sub.shape != S[w].shape[1:]: continue
                        ok = np.isfinite(sub); S[w][k][ok] += sub[ok]; N[w][k][ok] += 1
                return f'{y}{m:02d} ok {time.time() - t:.0f}s'
            except Exception as e:
                err = e; time.sleep(5 * (attempt + 1))
        return f'{y}{m:02d} fail {err}'

    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(month, [(y, m) for y in years for m in range(1, 13)]): print(r, flush=True)
    z = {'years': np.array(years)}
    for w, (r0, r1, c0, c1) in enumerate(CR): z[f'sum{w}'] = S[w]; z[f'n{w}'] = N[w]; z[f'g{w}'] = np.array([r0, c0])
    np.savez_compressed(f'{OUT}/sat_{Y0}_{Y1}.npz', **z); print('saved', len(CR), 'windows', years)


def merge(src, D):
    import glob
    from lur_windows import windows, REPO
    W = windows('east-asia'); parts = [np.load(f) for f in sorted(glob.glob(f'{src}/**/sat_*.npz', recursive=True))]
    years = list(range(2005, 2026)); out = {'years': np.array(years)}
    meta = json.load(open(os.path.join(REPO, 'site', 'east-asia', 'meta.json')))
    import cv2
    lo, hi = dict((l['id'], l['q']) for l in meta['layers'])['no2']; g = meta['grid'] if 'grid' in meta else None
    def base(y):   # the site's 0.1 deg NO2 map, ug/m3 (0 = no data)
        q = cv2.imread(os.path.join(REPO, 'site', 'east-asia', 'b', 'no2', f'{y}.png'), cv2.IMREAD_UNCHANGED)
        if q is None: return None
        q = q[..., 0] if q.ndim == 3 else q
        return np.where(q > 0, lo * np.exp((q.astype(np.float64) - 1) * math.log(hi / lo) / 254), np.nan)
    b24, b25 = base(2024), base(2025)
    for w in range(len(W)):
        A = np.full((len(years),) + parts[0][f'sum{w}'].shape[1:], np.nan, np.float32)
        for z in parts:
            for k, y in enumerate(z['years']):
                n = z[f'n{w}'][k]; A[years.index(int(y))] = np.where(n >= 9, z[f'sum{w}'][k] / np.maximum(n, 1), np.nan)
        ratio = 1.0
        if b24 is not None and b25 is not None and g:
            r = int(round((W[w]['lat'] - g['lat0']) / g['d'])); c = int(round((W[w]['lon'] - g['lon0']) / g['d']))
            a24 = np.nanmean(b24[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2]); a25 = np.nanmean(b25[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2])
            if np.isfinite(a24) and np.isfinite(a25) and a24 > 0: ratio = float(np.clip(a25 / a24, 0.7, 1.3))
        A[years.index(2025)] = A[years.index(2024)] * ratio
        out[f's{w}'] = A.astype(np.float16); out[f'g{w}'] = parts[0][f'g{w}']
    os.makedirs(D, exist_ok=True); np.savez_compressed(f'{D}/sat.npz', **out); print('sat.npz', len(W), 'windows')


if __name__ == '__main__':
    if sys.argv[1] == 'merge': merge(sys.argv[2], sys.argv[3])
    else: extract(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
