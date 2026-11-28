"""Sharp city windows for 2023-2025 from Sentinel-2 (May to mid-September median, scenes under 20% cloud, Cloud Score+ >= 0.6),
on the same grid as the Timelapse city windows, colour-matched per city to its 2022 Timelapse window.
Writes /home/claude/dl/tlc_y/<year>/<i>.avif. Usage: python tlc_s2.py 2023 2025 [city ...]"""
import ee, json, io, os, sys, time
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor

k = json.load(open('/home/claude/secrets/ee.json'))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], '/home/claude/secrets/ee.json'), project=k['project_id'])
WIN = json.load(open('/home/claude/europe-air-map/site/meta.json'))['tlc']['cities']
OUT = '/home/claude/dl/tlc_y'; REF = '/home/claude/dl/tlc'

def comp(y):
    s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(f'{y}-05-01', f'{y}-09-15').filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
    cs = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
    s2 = s2.linkCollection(cs, ['cs_cdf']).map(lambda i: i.updateMask(i.select('cs_cdf').gte(0.6)))
    return s2.select(['B4', 'B3', 'B2']).median().visualize(min=0, max=2600, gamma=1.25)

def match(src, ref, m):
    out = src.copy(); q = np.linspace(0, 100, 201)
    for c in range(3):
        s = src[..., c][m]; r = ref[..., c][m]
        if s.size < 500: return src
        out[..., c] = np.interp(src[..., c], np.percentile(s, q), np.percentile(r, q))
    return out

def one(y, im, i):
    f = f'{OUT}/{y}/{i}.avif'
    if os.path.exists(f): return 0
    q = WIN[i]; dx = (q['lon1'] - q['lon0']) / q['nx']; dy = (q['lat1'] - q['lat0']) / q['ny']
    ref = np.asarray(Image.open(f'{REF}/{i}.webp').convert('RGB')).astype(float)
    err = None
    for t in range(5):
        try:
            b = ee.data.computePixels({'expression': im, 'fileFormat': 'PNG', 'grid': {
                'dimensions': {'width': q['nx'], 'height': q['ny']},
                'affineTransform': {'scaleX': dx, 'shearX': 0, 'translateX': q['lon0'], 'shearY': 0, 'scaleY': -dy, 'translateY': q['lat1']},
                'crsCode': 'EPSG:4326'}})
            a = np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')).astype(float)
            if a.shape[:2] != ref.shape[:2]:
                ref = np.asarray(Image.open(f'{REF}/{i}.webp').convert('RGB').resize((a.shape[1], a.shape[0]))).astype(float)
            val = (a[..., 3] > 0) & (a[..., :3].sum(-1) > 30)
            m = match(a[..., :3], ref, val)
            res = ref.copy(); res[val] = m[val]
            Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).save(f + '.tmp', 'AVIF', quality=50, speed=6)
            os.replace(f + '.tmp', f)
            return 1
        except Exception as e:
            err = e; time.sleep(4 * (t + 1))
    print('FAILED', y, i, str(err)[:200], flush=True)
    return 0

y0, y1 = int(sys.argv[1]), int(sys.argv[2]); only = sys.argv[3:]
for y in range(y0, y1 + 1):
    os.makedirs(f'{OUT}/{y}', exist_ok=True); im = comp(y); t = time.time()
    ids = only or sorted(WIN, key=int)
    with ThreadPoolExecutor(8) as ex:
        n = sum(ex.map(lambda i: one(y, im, i), ids))
    fs = [x for x in os.listdir(f'{OUT}/{y}') if x.endswith('.avif')]
    print(f'{y}: {n} new, {len(fs)} files, {sum(os.path.getsize(f"{OUT}/{y}/{x}") for x in fs)/1e6:.1f} MB, {time.time()-t:.0f}s', flush=True)
print('done', flush=True)
