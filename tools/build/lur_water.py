"""Open-water fraction (ESA WorldCover 2021 class 80, permanent water bodies) on each window's 100 m output grid,
so lakes and sea can be left to the coarser map (the land-use model has no road or land cover there and only repeats
the noise of the 1 km input). Needs the grids from lur_build.py predict (<dir>/y/g<i>.json).
Writes <dir>/water_<i>.npy (uint8 0-100, first row = north).   python3 lur_water.py <region>"""
import json, os, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from lur_windows import windows, DIRS
EE = os.environ.get('LUR_EE') == '1'   # since 15 Dec 2026: ESA's files on AWS (lur_direct.water, checked); LUR_EE=1 for Earth Engine
if EE:
    import ee; k = json.load(open('/home/claude/secrets/ee.json')); ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], '/home/claude/secrets/ee.json'), project=k['project_id'])
REG = sys.argv[1]; D = DIRS[REG]; W = windows(REG)
img = ee.ImageCollection('ESA/WorldCover/v200').first().eq(80).multiply(100).rename('w') if EE else None
def job(i):
    out = f'{D}/water_{i}.npy'; gf = f'{D}/y/g{i}.json'
    if os.path.exists(out) or not os.path.exists(gf): return i, 'skip'
    g = json.load(open(gf)); ny, nx = g['shape']
    if not EE:
        import lur_direct; a = lur_direct.water(g); np.save(out, a); return i, round(float(a.mean()), 1)
    im = img.reduceResolution(ee.Reducer.mean(), False, 1024).reproject(crs='EPSG:4326', crsTransform=[g['dlon'], 0, g['lon0'], 0, -g['dlat'], g['lat0']]).toUint8()
    a = ee.data.computePixels({'expression': im, 'fileFormat': 'NUMPY_NDARRAY', 'grid': {'dimensions': {'width': nx, 'height': ny},
         'affineTransform': {'scaleX': g['dlon'], 'shearX': 0, 'translateX': g['lon0'], 'shearY': 0, 'scaleY': -g['dlat'], 'translateY': g['lat0']}, 'crsCode': 'EPSG:4326'}})
    np.save(out, np.asarray(a['w'], np.uint8)); return i, round(float(a['w'].mean()), 1)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(job, __import__("lur_windows").todo(len(W))): print(*r, flush=True)
