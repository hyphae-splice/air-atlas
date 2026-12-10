"""CAMS global reanalysis EAC4, monthly means, for the North America and East Asia pages (0.75 deg, 2003-2024).
Ozone and SO2 on the lowest model level (60, about 10 m above ground), PM10 and PM2.5 at the surface, plus surface
pressure and 2 m temperature to turn mixing ratios into ug/m3 (rho = p / (R T)).
Output: OUT/cams_global_na_<year>.npz with monthly arrays (12, ny, nx), float32, rows south->north,
keys o3, so2, pm10, pm25 (ug/m3), lat, lon. Needs ADS_KEY. Usage: python cams_global.py <first_year> <last_year> <out> [na|ea]
(ea: 17-55 N, 72-147 E, files cams_global_ea_<year>.npz)"""
import cdsapi, os, sys, zipfile, glob, shutil, numpy as np, xarray as xr
Y0, Y1, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.makedirs(OUT, exist_ok=True)
c = cdsapi.Client(url="https://ads.atmosphere.copernicus.eu/api", key=os.environ["ADS_KEY"], quiet=True, progress=False)
TAG = sys.argv[4] if len(sys.argv) > 4 else "na"
AREA = {"na": [61, -131, 14, -59], "ea": [55, 72, 17, 147]}[TAG]; MON = [f"{m:02d}" for m in range(1, 13)]
def get(req, name):
    f = f"/tmp/{name}"; c.retrieve("cams-global-reanalysis-eac4-monthly", req, f)
    d = f"/tmp/{name}_x"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    if zipfile.is_zipfile(f):
        with zipfile.ZipFile(f) as z: z.extractall(d)
    else: shutil.move(f, f"{d}/data.nc")
    return xr.open_mfdataset(sorted(glob.glob(f"{d}/*.nc")), combine="by_coords")
for y in range(Y0, Y1 + 1):
    base = {"product_type": ["monthly_mean"], "year": [str(y)], "month": MON, "area": AREA, "data_format": "netcdf"}
    s = get({**base, "variable": ["particulate_matter_10um", "particulate_matter_2.5um", "surface_pressure", "2m_temperature"]}, f"sfc_{TAG}_{y}")
    m = get({**base, "variable": ["ozone", "sulphur_dioxide"], "model_level": ["60"]}, f"ml_{TAG}_{y}")
    def arr(ds, *names):
        for n in names:
            if n in ds: a = ds[n]; break
        else: raise KeyError(f"none of {names} in {list(ds.data_vars)}")
        a = a.squeeze(drop=True); tdim = [d for d in a.dims if 'time' in d][0]; a = a.transpose(tdim, 'latitude', 'longitude')
        if a.latitude.values[0] > a.latitude.values[-1]: a = a.isel(latitude=slice(None, None, -1))
        return a
    sp, t2 = arr(s, "sp"), arr(s, "t2m"); rho = (sp / (287.05 * t2)).values.astype(np.float32)
    out = {"pm10": arr(s, "pm10").values * 1e9, "pm25": arr(s, "pm2p5").values * 1e9,
           "o3": arr(m, "go3", "o3").values * rho * 1e9, "so2": arr(m, "so2").values * rho * 1e9}
    out = {k: v.astype(np.float32) for k, v in out.items()}
    a = arr(s, "pm10"); out["lat"] = a.latitude.values.astype(np.float32); out["lon"] = a.longitude.values.astype(np.float32)
    np.savez_compressed(f"{OUT}/cams_global_{TAG}_{y}.npz", **out)
    print("saved", y, {k: float(np.nanmean(v)) for k, v in out.items() if k not in ("lat", "lon")}, flush=True)
