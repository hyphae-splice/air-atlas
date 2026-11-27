"""Annual metrics from the CAMS European air quality reanalysis (ensemble, 0.1 deg), one pollutant-year per run.
Downloads one month at a time (~0.9 GB each), reduces it, deletes it. Output: OUT/cams_<var>_<year>.npz (float16, 420 x 700, rows south->north,
lat 30.05..71.95, lon -24.95..44.95)
  mean : annual mean of hourly values (all pollutants)
  mda8 : 12 monthly means of the daily maximum 8-hour running mean (ozone; WHO peak season = max 6-month running mean of these)
Needs ADS_KEY (Atmosphere Data Store API key) in the environment."""
import cdsapi, os, sys, zipfile, glob, numpy as np, xarray as xr
VAR, YEAR, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]; os.makedirs(OUT, exist_ok=True)
c = cdsapi.Client(url="https://ads.atmosphere.copernicus.eu/api", key=os.environ["ADS_KEY"], quiet=True, progress=False)
S = None; N = 0; mda8 = []; kind = None
for m in range(1, 13):
    z = f"/tmp/cams_{m:02d}.zip"
    for typ in ("validated_reanalysis", "interim_reanalysis"):
        try:
            c.retrieve("cams-europe-air-quality-reanalyses", {"variable": [VAR], "model": ["ensemble"], "level": ["0"], "type": [typ],
                       "year": [str(YEAR)], "month": [f"{m:02d}"]}, z); kind = typ; break
        except Exception as e: print("not available as", typ, str(e)[:120], flush=True)
    else: sys.exit(f"{VAR} {YEAR}-{m:02d} not available")
    with zipfile.ZipFile(z) as f: f.extractall("/tmp/cams_nc")
    os.remove(z); nc = glob.glob("/tmp/cams_nc/*.nc")[0]; d = xr.open_dataset(nc); a = d[list(d.data_vars)[0]]
    v = a.values.astype(np.float32)  # time, lat, lon (hourly)
    S = v.sum(0) if S is None else S + v.sum(0); N += v.shape[0]
    if VAR == "ozone":
        r = np.cumsum(np.concatenate([np.zeros((1,) + v.shape[1:], np.float32), v]), 0); m8 = (r[8:] - r[:-8]) / 8  # 8-hour running means
        days = v.shape[0] // 24; mda8.append(np.stack([m8[i * 24:min(len(m8), i * 24 + 24)].max(0) for i in range(days)]).mean(0))
    d.close(); os.remove(nc); print(VAR, YEAR, m, kind, flush=True)
out = {"mean": (S / N).astype(np.float16), "kind": kind}
if mda8: out["mda8"] = np.stack(mda8).astype(np.float16)
np.savez_compressed(f"{OUT}/cams_{VAR}_{YEAR}.npz", **out); print("saved", VAR, YEAR, kind)
