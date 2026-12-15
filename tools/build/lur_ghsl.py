"""GHSL (JRC, P2023A) around each 100 m window on a 100 m local grid (the WorldCover window grid, 5 x coarser):
built-up surface and its non-residential part, and built volume, for the epochs 2005-2025 (5-yearly), and building
height 2018. Model inputs in Europe.
Since 15 Dec 2026 read straight from the JRC's tiles (lur_direct.ghsl_many: each tile zip fetched once, read in place,
deleted). Checked: the files equal Earth Engine's in every cell, and the 100 m NO2 of 20 windows is unchanged
(work/lur_direct_pred_europe_ghsl.json). LUR_EE=1 uses Earth Engine as before.
Writes <dir>/ghsl_<i>.npz: s, n, v (epochs x ny x nx; m2 or m3 per 100 m cell), h (m), epochs, geo.
    python3 lur_ghsl.py <region>"""
import json, os, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor
from lur_windows import windows, DIRS
REG = sys.argv[1]; D = DIRS[REG]; W = windows(REG); EP = [2005, 2010, 2015, 2020, 2025]
EE = os.environ.get('LUR_EE') == '1'
if not EE:
    import lur_direct
    jobs = {}
    for i in __import__('lur_windows').todo(len(W)):
        out = f'{D}/ghsl_{i}.npz'
        if os.path.exists(out) or not os.path.exists(f'{D}/wc_{i}.npz'): continue
        z = np.load(f'{D}/wc_{i}.npz'); x0, y0, dx, dy = z['geo']; ny0, nx0 = z['b'].shape
        jobs[i] = ((float(x0), float(y0), float(dx * 5), float(dy * 5)), (ny0 // 5, nx0 // 5))
    for i, r in lur_direct.ghsl_many(jobs).items():
        np.savez_compressed(f'{D}/ghsl_{i}.npz', **r); print(i, round(float(r['s'][-1].mean()), 0), flush=True)
    sys.exit(0)
import ee
k = json.load(open('/home/claude/secrets/ee.json')); ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], '/home/claude/secrets/ee.json'), project=k['project_id'])
S = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_S'); V = ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_V')
bands = []
for e in EP:
    s = S.filter(ee.Filter.eq('system:index', str(e))).first(); v = V.filter(ee.Filter.eq('system:index', str(e))).first()
    bands += [s.select('built_surface').rename(f's{e}'), s.select('built_surface_nres').rename(f'n{e}'), v.select('built_volume_total').rename(f'v{e}')]
img = ee.Image.cat(bands + [ee.ImageCollection('JRC/GHSL/P2023A/GHS_BUILT_H').first().select('built_height').rename('h')]).toFloat()
def job(i):
    out = f'{D}/ghsl_{i}.npz'
    if os.path.exists(out): return i, 'cached'
    x0, y0, dx, dy = np.load(f'{D}/wc_{i}.npz')['geo']; ny0, nx0 = np.load(f'{D}/wc_{i}.npz')['b'].shape
    dx5, dy5 = dx * 5, dy * 5; nx, ny = nx0 // 5, ny0 // 5
    a = ee.data.computePixels({'expression': img, 'fileFormat': 'NUMPY_NDARRAY', 'grid': {'dimensions': {'width': int(nx), 'height': int(ny)},
         'affineTransform': {'scaleX': float(dx5), 'shearX': 0, 'translateX': float(x0), 'shearY': 0, 'scaleY': -float(dy5), 'translateY': float(y0)}, 'crsCode': 'EPSG:4326'}})
    g = lambda p: np.stack([np.asarray(a[f'{p}{e}'], np.float32) for e in EP])
    np.savez_compressed(out, s=g('s'), n=g('n'), v=g('v'), h=np.asarray(a['h'], np.float32), epochs=np.array(EP), geo=np.array([x0, y0, dx5, dy5]))
    return i, round(float(g('s')[-1].mean()), 0)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(job, __import__("lur_windows").todo(len(W))): print(*r, flush=True)
