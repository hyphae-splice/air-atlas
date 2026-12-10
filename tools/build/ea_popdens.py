"""Population density (people per km2) for East Asia at 0.01 deg from GHSL GHS-POP 2020 (R2023A, 30 arc-second, WGS84),
downloaded as 10 deg tiles from the JRC open-data server, for the health figures. Area 18-54 N, 73-146 E (the map grid),
rows south -> north. Same data as na_popdens.py (which reads the 100 m version through Earth Engine); the counts are
resampled with GDAL's area-weighted sum, so totals are kept.

python3 ea_popdens.py  ->  dl/ea/popdens.npz (p001: 3600 x 7300 float32)
"""
import glob, os, subprocess, zipfile
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling

D = '/home/claude/dl/ea'; T = f'{D}/ghsl'          # tiles: their own folder, read only as rasters
U = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_4326_30ss/V1-0/tiles'
LA0, LO0, NY, NX, DD = 18.0, 73.0, 3600, 7300, 0.01
os.makedirs(T, exist_ok=True)
# tile rows: R4 49-59 N ... R8 9-19 N; columns: C26 70-80 E ... C33 140-150 E (tile edges are about 0.008 deg off whole degrees)
for r in range(4, 9):
    for c in range(26, 34):
        name = f'GHS_POP_E2020_GLOBE_R2023A_4326_30ss_V1_0_R{r}_C{c}'
        if os.path.exists(f'{T}/{name}.tif') or os.path.exists(f'{T}/{name}.none'): continue
        z = f'{T}/{name}.zip'
        ok = subprocess.run(['curl', '-sf', '-m', '300', '-o', z, f'{U}/{name}.zip']).returncode == 0
        if not ok:                                  # no tile: all sea
            open(f'{T}/{name}.none', 'w').close(); continue
        with zipfile.ZipFile(z) as zf: zf.extract(f'{name}.tif', T)
        os.remove(z); print('tile', r, c, flush=True)

dst_tr = from_origin(LO0, LA0 + NY * DD, DD, DD)
cnt = np.zeros((NY, NX), np.float64)
for f in sorted(glob.glob(f'{T}/*.tif')):
    with rasterio.open(f) as s:
        a = s.read(1).astype(np.float64); a[~np.isfinite(a) | (a < 0)] = 0
        out = np.zeros((NY, NX), np.float64)
        reproject(a, out, src_transform=s.transform, src_crs=s.crs, dst_transform=dst_tr, dst_crs='EPSG:4326',
                  resampling=Resampling.sum, src_nodata=None, dst_nodata=None)
        cnt += out
cnt = cnt[::-1]                                       # north-up -> south-up
area = (111.32 * DD) ** 2 * np.cos(np.radians(LA0 + DD * (np.arange(NY) + .5)))[:, None]
np.savez_compressed(f'{D}/popdens.npz', p001=(cnt / area).astype(np.float32))
print('done; people in area (millions):', round(float(cnt.sum() / 1e6), 1))
