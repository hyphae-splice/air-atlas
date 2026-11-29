"""Population density (people per km2) for North America at 0.01 deg from GHSL GHS-POP 2020
(JRC/GHSL/P2023A, 100 m), via Earth Engine. Used to blend the rural and urban station
corrections, as GPW is for Europe. Area 15-60 N, 130-60 W, rows south -> north.

python3 na_popdens.py  ->  dl/na/popdens.npz (p001: 4500 x 7000 float32)
"""
import concurrent.futures as cf
import io
import json
import numpy as np
import ee

k = json.load(open('/home/claude/secrets/ee.json'))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], key_data=json.dumps(k)), project=k.get('project_id'))
pop = ee.ImageCollection('JRC/GHSL/P2023A/GHS_POP').filter(ee.Filter.eq('system:index', '2020')).first()
# mean people per 100 m cell x 100 = people per km2 (GHSL cells are equal-area, 0.01 km2)
dens = pop.max(0).unmask(0).reduceResolution(ee.Reducer.mean(), maxPixels=1024).multiply(100).toFloat()
D, T = 0.01, 500          # 0.01 deg cells, 5 x 5 deg tiles
LA0, LO0, NY, NX = 15.0, -130.0, 4500, 7000
out = np.zeros((NY, NX), np.float32)


def tile(r, c):
    north = LA0 + (r + 1) * T * D
    west = LO0 + c * T * D
    req = {'expression': dens, 'fileFormat': 'NPY',
           'grid': {'dimensions': {'width': T, 'height': T},
                    'affineTransform': {'scaleX': D, 'shearX': 0, 'translateX': west, 'shearY': 0, 'scaleY': -D, 'translateY': north},
                    'crsCode': 'EPSG:4326'}}
    for a in range(4):
        try:
            arr = np.load(io.BytesIO(ee.data.computePixels(req)))
            a2 = arr[arr.dtype.names[0]] if arr.dtype.names else arr
            return r, c, np.asarray(a2, np.float32)[::-1]   # north-up -> south-up
        except Exception as e:
            err = e
    raise err


with cf.ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(tile, r, c) for r in range(NY // T) for c in range(NX // T)]
    for i, f in enumerate(cf.as_completed(futs)):
        r, c, a = f.result()
        out[r * T:(r + 1) * T, c * T:(c + 1) * T] = a
        if i % 20 == 0:
            print(i, 'tiles', flush=True)
np.savez_compressed('/home/claude/dl/na/popdens.npz', p001=out)
area = (111.32 * D) ** 2 * np.cos(np.radians(LA0 + D * (np.arange(NY) + .5)))[:, None]
print('done; people in area (millions):', round(float((out * area).sum() / 1e6), 1))
