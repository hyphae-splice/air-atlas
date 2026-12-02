"""Photos for 2023-2025 where Google Earth Timelapse (ends 2022) has none, by change transfer:
    photo(y) = Timelapse 2022 x (Sentinel-2 y / Sentinel-2 2022), band by band
Both Sentinel-2 layers are made the same way (May - mid-September median, Cloud Score+ >= 0.6, scenes < 20 % cloud), so
their processing differences cancel and only real change (burn scars, new suburbs, reservoirs) is carried onto the 2022
photo, which keeps its colours and its styled seas. The ratio is clipped to 1/2..2, set to 1 over water (ESA WorldCover)
and wherever either year has no clear view.
    python3 recent_photos.py test                      (sample tiles -> /tmp/recent/)
    python3 recent_photos.py tlx <region> [years]      (1 km tiles -> site/<region>/tlx/<y>/)
    python3 recent_photos.py base [years]              (North America whole-region photo -> site/north-america/tl/)"""
import io, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, ee
from PIL import Image

KEY = os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json'); k = json.load(open(KEY))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], KEY), project=k['project_id'])
TL = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
SITE = os.path.join(os.path.dirname(__file__), '..', '..', 'site')
WATER = ee.ImageCollection('ESA/WorldCover/v200').first().eq(80).unmask(1)   # outside the land map counts as water
TL0 = {'europe': (-25, 74), 'north-america': (-130, 60)}
EXT = {'europe': 'webp', 'north-america': 'avif'}


def s2(y):
    c = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(f'{y}-05-01', f'{y}-09-15').filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
    cs = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
    c = c.linkCollection(cs, ['cs_cdf']).map(lambda i: i.updateMask(i.select('cs_cdf').gte(0.6)))
    return c.select(['B4', 'B3', 'B2']).median()


def image(y):
    base = TL.filter(ee.Filter.eq('year', 2022)).first().select(['red', 'green', 'blue'])
    r = s2(y).add(50).divide(s2(2022).add(50)).clamp(0.5, 2.0).unmask(1).where(WATER, 1)
    if os.environ.get('LOCAL', '1') == '1':
        # keep only local change: divide by the median ratio within 20 km (removes broad casts and strip-to-strip
        # differences), then fade out changes under ~10 % so unchanged land keeps the 2022 colours exactly
        lr = r.log().subtract(r.log().reduceNeighborhood(ee.Reducer.median(), ee.Kernel.circle(20000, 'meters')))
        w = lr.abs().subtract(0.1).divide(0.1).clamp(0, 1)
        r = lr.multiply(w).exp().where(WATER, 1)
    return base.multiply(r.rename(['red', 'green', 'blue'])).visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)


def pixels(im, w, h, dx, dy, x0, y1):
    for t in range(5):
        try:
            b = ee.data.computePixels({'expression': im, 'fileFormat': 'PNG', 'grid': {'dimensions': {'width': w, 'height': h},
                'affineTransform': {'scaleX': dx, 'shearX': 0, 'translateX': x0, 'shearY': 0, 'scaleY': -dy, 'translateY': y1}, 'crsCode': 'EPSG:4326'}})
            return Image.open(io.BytesIO(b)).convert('RGB')
        except Exception as e:
            err = e; time.sleep(10 * (t + 1))
    raise err


def tile(region, y, rc, n=1000, parts=4):
    """one 10 x 10 deg tile, fetched as parts x parts pieces (a whole tile of summer Sentinel-2 scenes exceeds Earth Engine's memory)"""
    r, c = map(int, rc.split('_')); x0, top = TL0[region]
    im = image(y) if y > 2022 else TL.filter(ee.Filter.eq('year', 2022)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)
    out = Image.new('RGB', (n, n)); m = n // parts; d = 10 / n
    def piece(ij):
        i, j = ij; return ij, pixels(im, m, m, d, d, x0 + 10 * c + j * m * d, top - 10 * r - i * m * d)
    with ThreadPoolExecutor(4) as ex:
        for (i, j), p in ex.map(piece, [(i, j) for i in range(parts) for j in range(parts)]): out.paste(p, (j * m, i * m))
    return out


def save(im, f):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    if f.endswith('.avif'): im.save(f + '.tmp', 'AVIF', quality=60)
    else: im.save(f + '.tmp', 'WEBP', quality=80, method=6)
    os.replace(f + '.tmp', f)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'test'
    if what == 'test':
        os.makedirs('/tmp/recent', exist_ok=True)
        for region, rc in (('north-america', '0_5'), ('europe', '3_5')):
            for y in (2022, 2023, 2025):
                tile(region, y, rc).save(f'/tmp/recent/{region}_{rc}_{y}.png'); print(region, rc, y, flush=True)
    elif what == 'tlx':
        region = sys.argv[2]; years = [int(v) for v in sys.argv[3:]] or [2023, 2024, 2025]
        tiles = json.load(open(f'{SITE}/{region}/meta.json'))['tlx']['tiles']
        def one(job):
            y, rc = job; f = f'{SITE}/{region}/tlx/{y}/{rc}.{EXT[region]}'
            if os.path.exists(f): return
            save(tile(region, y, rc), f); print('tlx', region, y, rc, flush=True)
        with ThreadPoolExecutor(2) as ex: list(ex.map(one, [(y, rc) for y in years for rc in tiles]))
