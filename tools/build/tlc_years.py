"""Sharp (~30 m) Timelapse city windows for every year, same windows as tlc/2022.
Writes /home/claude/dl/tlc_y/<year>/<i>.avif (AVIF q50). Usage: python tlc_years.py 1990 2021"""
import ee, json, io, os, sys, time
from PIL import Image
from concurrent.futures import ThreadPoolExecutor

k = json.load(open('/home/claude/secrets/ee.json'))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], '/home/claude/secrets/ee.json'), project=k['project_id'])
ic = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
WIN = json.load(open('/home/claude/europe-air-map/site/meta.json'))['tlc']['cities']
OUT = '/home/claude/dl/tlc_y'

def vis(y):
    return ic.filter(ee.Filter.eq('year', y)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)

def one(y, im, i):
    f = f'{OUT}/{y}/{i}.avif'
    if os.path.exists(f):
        return 0
    q = WIN[i]
    dx = (q['lon1'] - q['lon0']) / q['nx']; dy = (q['lat1'] - q['lat0']) / q['ny']
    err = None
    for t in range(5):
        try:
            b = ee.data.computePixels({'expression': im, 'fileFormat': 'PNG', 'grid': {
                'dimensions': {'width': q['nx'], 'height': q['ny']},
                'affineTransform': {'scaleX': dx, 'shearX': 0, 'translateX': q['lon0'], 'shearY': 0, 'scaleY': -dy, 'translateY': q['lat1']},
                'crsCode': 'EPSG:4326'}})
            Image.open(io.BytesIO(b)).convert('RGB').save(f + '.tmp', 'AVIF', quality=50, speed=6)
            os.replace(f + '.tmp', f)
            return 1
        except Exception as e:
            err = e; time.sleep(3 * (t + 1))
    print('FAILED', y, i, err, flush=True)
    return 0

y0, y1 = int(sys.argv[1]), int(sys.argv[2])
for y in range(y1, y0 - 1, -1):          # newest first: closest to the 2022 photo people already see
    os.makedirs(f'{OUT}/{y}', exist_ok=True)
    im = vis(y); t = time.time()
    with ThreadPoolExecutor(8) as ex:
        n = sum(ex.map(lambda i: one(y, im, i), sorted(WIN, key=int)))
    size = sum(os.path.getsize(f'{OUT}/{y}/{f}') for f in os.listdir(f'{OUT}/{y}') if f.endswith('.avif'))
    print(f'{y}: {n} new, {len(os.listdir(f"{OUT}/{y}"))} files, {size/1e6:.1f} MB, {time.time()-t:.0f}s', flush=True)
print('done', flush=True)
