"""East Asia window from ACAG SatNO2 V4.GL.01 monthly 0.01 deg files, by HTTP range reads (run in GitHub Actions:
.github/workflows/ea-no2.yml, one job per group of years; the files are about 780 MB each).
Per month: 0.1 deg block means on the East Asia grid (lat 18..54, lon 73..146 -> 360 x 730, rows south -> north) and
the count of valid 0.01 deg cells. For the last year asked, also the annual mean at 0.01 deg (1 km) as float16.
Writes <out>/no2m_<YYYYMM>.npz (blk) and <out>/no2_1km_<year>.npz (fine, n). No2 in ppb, as in the files.
Usage: python ea_no2_extract.py <first year> <last year> <out dir> [--fine YEAR]"""
import sys, os, time, threading, numpy as np, fsspec, h5py
from concurrent.futures import ThreadPoolExecutor
Y0, Y1, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; FINE = int(sys.argv[sys.argv.index('--fine') + 1]) if '--fine' in sys.argv else None
os.makedirs(OUT, exist_ok=True)
LAT0, LAT1, LON0, LON1 = 18.0, 54.0, 73.0, 146.0
NY, NX = 3600, 7300
ACC = {}; LOCK = threading.Lock()

def process(ym):
    y, m = ym; out = f"{OUT}/no2m_{y}{m:02d}.npz"
    url = f"https://satpmdata.s3.amazonaws.com/SATNO2V4GL01/NO2/{y}/NO2_surface_monthly_0p01deg_{y}{m:02d}.nc"
    err = None
    for attempt in range(4):
        try:
            t = time.time()
            with fsspec.open(url, block_size=8 * 2**20).open() as f, h5py.File(f, "r") as h:
                lat = h["lat"][:]; lon = h["lon"][:]
                li = np.where((lat > LAT0) & (lat < LAT1))[0]; lj = np.where((lon > LON0) & (lon < LON1))[0]
                a = h["NO2"][li.min():li.max() + 1, lj.min():lj.max() + 1].astype(np.float32)
                la = lat[li.min():li.max() + 1]; lo = lon[lj.min():lj.max() + 1]
                fill = h["NO2"].attrs.get("_FillValue", None)
            if fill is not None: a[a == np.float32(fill)] = np.nan
            a[(a < -1) | (a > 1e4)] = np.nan
            if la[0] > la[-1]: a = a[::-1]; la = la[::-1]
            full = np.full((NY, NX), np.nan, np.float32)
            r0 = int(round((la[0] - (LAT0 + .005)) / 0.01)); c0 = int(round((lo[0] - (LON0 + .005)) / 0.01))
            full[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = a[:NY - r0, :NX - c0]
            with np.errstate(all="ignore"):
                blk = np.nanmean(full.reshape(NY // 10, 10, NX // 10, 10), axis=(1, 3))
            np.savez_compressed(out, blk=blk.astype(np.float32))
            if y == FINE:
              with LOCK:
                s, n = ACC.setdefault('s', np.zeros((NY, NX), np.float32)), ACC.setdefault('n', np.zeros((NY, NX), np.uint8))
                ok = np.isfinite(full); s[ok] += full[ok]; n[ok] += 1
            return f"{y}{m:02d} ok {time.time() - t:.0f}s"
        except Exception as e:
            err = e; time.sleep(5 * (attempt + 1))
    return f"{y}{m:02d} fail {err}"

if __name__ == "__main__":
    yms = [(y, m) for y in range(Y0, Y1 + 1) for m in range(1, 13)]
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(process, yms): print(r, flush=True)
    if FINE and 'n' in ACC:
        with np.errstate(all="ignore"): fine = np.where(ACC['n'] > 0, ACC['s'] / np.maximum(ACC['n'], 1), np.nan).astype(np.float16)
        np.savez_compressed(f"{OUT}/no2_1km_{FINE}.npz", fine=fine, n=ACC['n']); print('1 km annual', FINE)
