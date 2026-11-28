"""North America window from ACAG SatNO2 V4.GL.01 monthly 0.01 deg files, via HTTP range reads.
Saves per-month 0.1 deg block means on the NA grid (lat 15..60, lon -130..-60 -> 450 x 700)
and the 0.01 deg window as float16 for later 1 km work. Usage: python na_no2_extract.py 2005 2024"""
import sys, os, time, numpy as np, fsspec, h5py
from concurrent.futures import ThreadPoolExecutor

OUT = "/home/claude/dl/na/no2m"; os.makedirs(OUT, exist_ok=True)
LAT0, LAT1, LON0, LON1 = 15.0, 60.0, -130.0, -60.0
NY, NX = 4500, 7000

def process(ym):
    y, m = ym; out = f"{OUT}/{y}{m:02d}.npz"
    if os.path.exists(out): return f"{y}{m:02d} skip"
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
            np.savez_compressed(out, blk=blk.astype(np.float32), fine=full.astype(np.float16))
            return f"{y}{m:02d} ok {time.time() - t:.0f}s"
        except Exception as e:
            err = e; time.sleep(5 * (attempt + 1))
    return f"{y}{m:02d} fail {err}"

if __name__ == "__main__":
    yms = [(y, m) for y in range(int(sys.argv[2]), int(sys.argv[1]) - 1, -1) for m in range(1, 13)]
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(process, yms): print(r, flush=True)
