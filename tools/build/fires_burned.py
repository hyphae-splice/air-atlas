"""Yearly burned area 2001-2025 on a region page's grid (0.1 deg), from NASA MODIS MCD64A1
(Collection 6.1, 500 m monthly burned area) in Earth Engine: a 500 m pixel counts as burned in a year if any month
has a burn date; the share of burned pixels is averaged to 0.1 deg. Output: <site>/fires/index.json (grid, years, km2
burned per year) and <site>/fires/<year>.json, the cells with >= 0.2 % burned as a flat list row, col, permille, ...
Usage: python3 tools/build/fires_burned.py europe site/europe   |   north_america site/north-america   |   east_asia site/east-asia
Resumes: years already in <site>/fires/index.json are skipped. EE_THREADS (default 8; 2 when Earth Engine is in restricted mode).
Source: Giglio et al. (2018), MCD64A1 v061, NASA LP DAAC; public domain (NASA data policy)."""
import ee, json, io, os, sys, time, numpy as np
from PIL import Image
k = json.load(open(os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json')))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json')), project=k['project_id'])
MC = ee.ImageCollection('MODIS/061/MCD64A1'); proj = MC.first().projection()
GRIDS = {'europe': (34, -25, 360, 700), 'north_america': (15, -130, 450, 700), 'east_asia': (18, 73, 360, 730)}   # lat0, lon0, rows, cols
LAT0, LON0, NY, NX = GRIDS[sys.argv[1]]; D = 0.1; OUT = sys.argv[2] + '/fires'
os.makedirs(OUT, exist_ok=True)
def year(y):
    b = MC.filterDate(f'{y}-01-01', f'{y + 1}-01-01').select('BurnDate').max().gt(0).unmask(0).setDefaultProjection(proj)
    f = b.reduceResolution(ee.Reducer.mean(), maxPixels=1024).multiply(1000).round().toUint16()
    a = np.zeros((NY, NX), np.int32); TY, TX = 90, 100          # tiles of 9 x 10 degrees, small enough for one request each
    def tile(rc):
        r0, c0 = rc
        for t in range(8):
            try:
                raw = ee.data.computePixels({'expression': f, 'fileFormat': 'NPY', 'grid': {'dimensions': {'width': TX, 'height': TY},
                      'affineTransform': {'scaleX': D, 'shearX': 0, 'translateX': LON0 + c0 * D, 'shearY': 0, 'scaleY': -D, 'translateY': LAT0 + NY * D - r0 * D}, 'crsCode': 'EPSG:4326'}})
                o = np.load(io.BytesIO(raw)); return rc, (o[o.dtype.names[0]] if o.dtype.names else o)
            except Exception as e:
                if t == 7: raise
                time.sleep(10 * (t + 1))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(int(os.environ.get('EE_THREADS', 8))) as ex:
        for (r0, c0), o in ex.map(tile, [(r, c) for r in range(0, NY, TY) for c in range(0, NX, TX)]):
            h, w = a[r0:r0 + TY, c0:c0 + TX].shape; a[r0:r0 + h, c0:c0 + w] = o[:h, :w]   # the last column of tiles can be narrower
    return a[::-1].astype(np.int32)          # rows south -> north, like the page's base grid
res = {'grid': {'lat0': LAT0, 'lon0': LON0, 'd': D, 'ny': NY, 'nx': NX}, 'unit': 'permille of the 0.1 degree cell burned', 'years': [], 'km2': {}}
if os.path.exists(f'{OUT}/index.json'): res = json.load(open(f'{OUT}/index.json'))
for y in range(2001, 2026):
    if y in res['years']: continue
    try: a = year(y)
    except Exception as e: print(y, 'not available:', str(e)[:120]); continue
    r, c = np.nonzero(a >= 2); json.dump(np.stack([r, c, a[r, c]], 1).ravel().tolist(), open(f'{OUT}/{y}.json', 'w'), separators=(',', ':'))   # flat [r, c, v, r, c, v, ...] as the page reads it
    res['years'].append(y)
    km2 = float((a / 1000.0 * (11.1 * 11.1 * np.cos(np.radians(LAT0 + D * (np.arange(NY)[:, None] + 0.5))))).sum())
    res['km2'][str(y)] = round(km2)
    print(y, len(r), 'cells, about', round(km2), 'km2 burned', flush=True)
    json.dump(res, open(f'{OUT}/index.json', 'w'), separators=(',', ':'))   # saved after every year
