"""East Asia: satellite PM2.5 (ACAG V6.GL.03, 0.1 deg, annual 1998-2024) cropped from the global files to the East Asia
grid: lat 18..54, lon 73..146 (360 x 730, cell centres at .05), rows south -> north. Writes dl/ea/pm25_sat.npz
{years, pm (years, 360, 730) float32}. Usage: python ea_pm25.py"""
import glob, numpy as np, xarray as xr, re
LAT0, LAT1, LON0, LON1 = 18.0, 54.0, 73.0, 146.0
ys, out = [], []
for f in sorted(glob.glob('/home/claude/dl/pm25/V6GL03.CNNPM25.0p10.GL.*.nc')):
    y = int(re.search(r'GL\.(\d{4})01-', f).group(1)); d = xr.open_dataset(f); v = [k for k in d.data_vars if 'PM' in k.upper()][0]
    a = d[v].sel(lat=slice(LAT0, LAT1), lon=slice(LON0, LON1)) if d.lat[0] < d.lat[-1] else d[v].sel(lat=slice(LAT1, LAT0), lon=slice(LON0, LON1))
    a = a.sortby('lat'); x = np.asarray(a.values, np.float32); x[x < 0] = np.nan   # ocean fill
    assert x.shape == (360, 730), (f, x.shape, float(a.lat[0]), float(a.lon[0]))
    ys.append(y); out.append(x); d.close()
np.savez_compressed('/home/claude/dl/ea/pm25_sat.npz', years=np.array(ys), pm=np.stack(out))
P = np.stack(out); r, c = int((39.9 - 18) / 0.1), int((116.4 - 73) / 0.1); print(len(ys), 'years', ys[0], '-', ys[-1], 'land mean', {y: round(float(np.nanmean(p)), 1) for y, p in zip(ys[::5], P[::5])}, 'Beijing', {y: round(float(p[r, c]), 1) for y, p in zip(ys[::3], P[::3])})
