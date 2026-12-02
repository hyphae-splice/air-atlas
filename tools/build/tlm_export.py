"""250 m photo layer (tlm): Google Earth Timelapse annual mosaics as 2.5 x 2.5 deg tiles of 1000 x 1000 px (0.0025 deg,
~280 m north-south), for the land tiles in data/tlm_tiles_<region>.json. It sits between the 1 km tiles and the 30 m
city and town windows, so the photo stays sharp around and between the windows.
Writes <out>/[north-america/]tlm/<year>/<R>_<C>.avif; files listed in PHOTO_EXISTING (R2 keys) are skipped.
    EE_KEY_FILE=... python3 tlm_export.py <out> <minutes> <years e.g. 2022,2015-2021> [europe] [north-america]"""
import io, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import ee
from PIL import Image

KEY = os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json'); k = json.load(open(KEY))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], KEY), project=k['project_id'])
REPO = os.path.join(os.path.dirname(__file__), '..', '..')
TL = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
TL0 = {'europe': (-25, 74), 'north-america': (-130, 60)}
PRE = {'europe': '', 'north-america': 'north-america/'}
N, D = 1000, 0.0025


def years(spec):
    out = []
    for part in spec.split(','):
        a, _, b = part.partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out


def vis(y): return TL.filter(ee.Filter.eq('year', y)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)


def main():
    out, minutes, ys = sys.argv[1], float(sys.argv[2]), years(sys.argv[3])
    regions = sys.argv[4:] or ['europe', 'north-america']
    have = set(open(os.environ['PHOTO_EXISTING']).read().split()) if os.environ.get('PHOTO_EXISTING') else set()
    jobs = []
    for region in regions:
        for y in ys:
            for t in json.load(open(os.path.join(REPO, 'data', f'tlm_tiles_{region}.json'))):
                key = f'{PRE[region]}tlm/{y}/{t}.avif'
                if key not in have and not os.path.exists(os.path.join(out, key)): jobs.append((region, y, t, key))
    print(len(jobs), 'tiles to export', flush=True)
    t0 = time.time(); ims = {}; done = [0]

    def one(job):
        region, y, t, key = job
        if time.time() - t0 > minutes * 60: return
        R, C = map(int, t.split('_')); x0, top = TL0[region]
        req = {'expression': ims.setdefault(y, vis(y)), 'fileFormat': 'PNG', 'grid': {'dimensions': {'width': N, 'height': N},
               'affineTransform': {'scaleX': D, 'shearX': 0, 'translateX': x0 + 2.5 * C, 'shearY': 0, 'scaleY': -D,
                                   'translateY': top - 2.5 * R}, 'crsCode': 'EPSG:4326'}}
        for k in range(5):
            try: png = ee.data.computePixels(req); break
            except Exception as e:
                if k == 4: print('FAILED', key, e, flush=True); return
                time.sleep(15 * (k + 1))
        f = os.path.join(out, key); os.makedirs(os.path.dirname(f), exist_ok=True)
        Image.open(io.BytesIO(png)).convert('RGB').save(f + '.tmp', 'AVIF', quality=60); os.replace(f + '.tmp', f)
        done[0] += 1
        if done[0] % 100 == 0: print(done[0], 'done', round((time.time() - t0) / 60), 'min', flush=True)

    with ThreadPoolExecutor(8) as ex: list(ex.map(one, jobs))
    print('all done', done[0], flush=True)


if __name__ == '__main__':
    main()
