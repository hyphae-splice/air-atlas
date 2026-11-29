"""Share of people in the 44 European countries living where the yearly mean meets the WHO guideline (AQG),
per pollutant and year, for the page's headline figures (meta.json "popshare").
PM2.5 and NO2 use the same station-corrected 1 km maps as the health toll (health1km_r.py); PM10, ozone and
the air quality index use the corrected 0.1 degree maps. Population: GHSL 2020 at 1 km for every year (only the
pattern matters for a share). Run after health1km_r.py."""
import json, numpy as np
src = open('/home/claude/europe-air-map/tools/build/health1km_r.py').read()
exec(src.split("cover = {c:")[0])          # grids, population, country masks, fine_corr()
AQG = {'pm': 5, 'no2': 10, 'pm10': 15, 'o3': 60, 'aqi': 50}
inEU = np.zeros((3600, 7000), bool)
for m in masks.values(): inEU |= m
P1 = np.where(inEU, POP, 0).astype(np.float64)
P01 = P1.reshape(360, 10, 700, 10).sum((1, 3))
out = {}
for k, lim in AQG.items():
    out[k] = {}
    for y in Y:
        if k in ('pm', 'no2'):
            a = fine_corr(k, y); ok = (a > 0) & (P1 > 0); w = P1
        else:
            key = f'{k}_{y}'
            if key not in C: continue
            a = C[key].astype(np.float32); ok = np.isfinite(a) & (a > 0) & (P01 > 0); w = P01
        out[k][str(y)] = round(float(w[ok & (a <= lim)].sum() / w[ok].sum()), 4)
    print(k, {y: out[k].get(str(y)) for y in ('1990', '2005', '2025')}, flush=True)
json.dump(out, open('/home/claude/dl/popshare.json', 'w'))
