"""Satellite photos for the North America page, in the tiers the Europe page uses.

  base  one photo of the whole region per year, 1984-2022 (lon -150..-45, lat 5..72, 1/30 deg ~ 3 km per pixel):
        Google Earth Timelapse annual mosaics 1984-2022; 2023-2025 Sentinel-2 summer medians (Cloud Score+), colour-matched
        to Timelapse 2022 so the years blend. -> site/north-america/tl/tl_<y>.webp and tl/s/tl_<y>.webp (1/3 size)
  tlx   10 x 10 deg tiles at 0.01 deg (~1 km), Timelapse 1990-2022 (as Europe; 2023-25 show 2022), land tiles only,
        from RG.tl0 (-130, 60): -> site/north-america/tlx/<y>/<r>_<c>.avif (AVIF, ~130 kB each, 30 tiles a year, so
        about 4 MB a year and they stay in the repo). TLX_YEARS=2022 (or 1990-2021) limits the years.
  windows  the 80 city windows (28 km, 834 px, ~30 m) are made by photos_more.py in the photos-ee workflow
        (region north-america); this script writes their list to data/na_windows.json.
Also writes the photo keys of site/north-america/meta.json (tl, tlx, tlw, tlbox).

python3 na_photos.py [base] [tlx] [windows] [meta]      (meta: R2_KEYS=<file of keys under north-america/> to list town windows and 10 m years)"""
import io, json, math, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import ee
from PIL import Image

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SITE = os.path.join(REPO, 'site', 'north-america'); DL = '/home/claude/dl'
k = json.load(open('/home/claude/secrets/ee.json'))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], '/home/claude/secrets/ee.json'), project=k['project_id'])
TL = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
BOX = (-150, -45, 5, 72); D = 1 / 30; W, H = round((BOX[1] - BOX[0]) / D), round((BOX[3] - BOX[2]) / D)   # 3150 x 2010
TL0 = (-130, 60); ANCHORS = [1990, 1995, 2000, 2005, 2010, 2015, 2022, 2023, 2024, 2025]


def cp(im, w, h, dx, x0, y0):
    err = None
    for t in range(5):
        try:
            b = ee.data.computePixels({'expression': im, 'fileFormat': 'PNG', 'grid': {'dimensions': {'width': w, 'height': h},
                'affineTransform': {'scaleX': dx, 'shearX': 0, 'translateX': x0, 'shearY': 0, 'scaleY': -dx, 'translateY': y0}, 'crsCode': 'EPSG:4326'}})
            return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))
        except Exception as e: err = e; time.sleep(10 * (t + 1))
    raise err


def tiled(im, w, h, dx, x0, y0, nx=3, ny=3):
    """Fetch a large grid in nx x ny pieces (Earth Engine limits one request's size)."""
    A = np.zeros((h, w, 4), np.uint8); xs = np.linspace(0, w, nx + 1).astype(int); ys = np.linspace(0, h, ny + 1).astype(int)
    def one(ij):
        i, j = ij; A[ys[i]:ys[i + 1], xs[j]:xs[j + 1]] = cp(im, int(xs[j + 1] - xs[j]), int(ys[i + 1] - ys[i]), dx, float(x0 + xs[j] * dx), float(y0 - ys[i] * dx))
    with ThreadPoolExecutor(5) as ex: list(ex.map(one, [(i, j) for i in range(ny) for j in range(nx)]))
    return A


def tl_vis(y): return TL.filter(ee.Filter.eq('year', y)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)


def s2_vis(y):
    s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(f'{y}-05-01', f'{y}-09-15').filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
    cs = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
    s2 = s2.linkCollection(cs, ['cs_cdf']).map(lambda i: i.updateMask(i.select('cs_cdf').gte(0.6)))
    return s2.select(['B4', 'B3', 'B2']).median().visualize(min=0, max=2600, gamma=1.25)


def match(src, ref, valid):
    """per-channel histogram matching of src to ref over valid pixels"""
    out = src.copy()
    for c in range(3):
        s = src[..., c][valid]; r = ref[..., c][valid]
        if s.size < 100: continue
        out[..., c] = np.interp(src[..., c], np.percentile(s, np.linspace(0, 100, 101)), np.percentile(r, np.linspace(0, 100, 101)))
    return out


def save_base(y, rgb):
    os.makedirs(f'{SITE}/tl/s', exist_ok=True)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)); im.save(f'{SITE}/tl/tl_{y}.webp', 'WEBP', quality=72, method=6)
    im.resize((W // 3, H // 3), Image.LANCZOS).save(f'{SITE}/tl/s/tl_{y}.webp', 'WEBP', quality=70, method=6)


def base(y):
    if os.path.exists(f'{SITE}/tl/tl_{y}.webp'): return
    if y <= 2022:
        A = tiled(tl_vis(y), W, H, D, BOX[0], BOX[3]); save_base(y, A[..., :3].astype(float))
    else:
        ref = np.asarray(Image.open(f'{SITE}/tl/tl_2022.webp').convert('RGB')).astype(float)
        A = tiled(s2_vis(y), W, H, D, BOX[0], BOX[3], 5, 4).astype(float)
        rgb = A[..., :3]; val = (A[..., 3] > 0) & (rgb.sum(-1) > 30)
        res = ref.copy(); res[val] = match(rgb, ref, val)[val]; save_base(y, res)
    print('base', y, flush=True)


def land_tiles():
    """10 x 10 deg tiles (row r from the north, col c from the west of TL0) that hold map data."""
    q = np.asarray(Image.open(f'{SITE}/b/pm/2020.png').convert('L'))     # 0.1 deg, row 0 = south, lat 15..60, lon -130..-60
    out = []
    for r in range(5):
        for c in range(7):
            la1 = TL0[1] - 10 * r; lo0 = TL0[0] + 10 * c
            sub = q[max(0, int((la1 - 10 - 15) / 0.1)):max(0, int((la1 - 15) / 0.1)), max(0, int((lo0 + 130) / 0.1)):max(0, int((lo0 + 140) / 0.1))]
            if sub.size and (sub > 0).mean() > 0.005: out.append((r, c))
    return out


def tlx_years():
    a, _, b = os.environ.get('TLX_YEARS', '1990-2022').partition('-')
    return list(range(int(a), int(b or a) + 1))


def tlx():
    tiles = land_tiles(); jobs = []
    for y in tlx_years():
        os.makedirs(f'{SITE}/tlx/{y}', exist_ok=True); jobs += [(y, rc) for rc in tiles]
    ims = {}
    def one(job):
        y, (r, c) = job; f = f'{SITE}/tlx/{y}/{r}_{c}.avif'
        if os.path.exists(f): return
        for k in range(4):                                   # Earth Engine sometimes drops a request; retry
            try:
                A = cp(ims.setdefault(y, tl_vis(y)), 1000, 1000, 0.01, TL0[0] + 10 * c, TL0[1] - 10 * r); break
            except Exception as e:
                if k == 3: print('tlx failed', y, r, c, e, flush=True); return
                time.sleep(20 * (k + 1))
        Image.fromarray(A[..., :3]).save(f + '.tmp', 'AVIF', quality=60); os.replace(f + '.tmp', f)
        print('tlx', y, r, c, os.path.getsize(f) // 1024, 'KB', flush=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, jobs))


def windows():
    meta = json.load(open(f'{SITE}/meta.json')); span = 0.249734; W8 = []
    for ci in meta['cities']:
        lo = span / math.cos(math.radians(ci['lat']))
        W8.append(dict(n=ci['n'], cc=ci['c'], lat0=round(ci['lat'] - span / 2, 5), lat1=round(ci['lat'] + span / 2, 5),
                       lon0=round(ci['lon'] - lo / 2, 5), lon1=round(ci['lon'] + lo / 2, 5), nx=834, ny=834))
    tw = os.path.join(REPO, 'data', 'na_town_windows.json')        # towns of 100,000+ after the 80 cities (na_towns.py)
    n8 = len(W8); W8 += json.load(open(tw)) if os.path.exists(tw) else []
    json.dump(W8, open(os.path.join(REPO, 'data', 'na_windows.json'), 'w'), ensure_ascii=False, indent=0)
    print('windows', n8, 'cities +', len(W8) - n8, 'towns')


def meta():
    p = f'{SITE}/meta.json'; m = json.load(open(p))
    m['tl'] = sorted(int(f[3:7]) for f in os.listdir(f'{SITE}/tl') if f.startswith('tl_'))
    # years after the last whole-region photo reuse it (tlsrc), so the 1 km, town and 10 m layers show the year on screen
    last = m['tl'][-1]; m['tlsrc'] = {str(y): last for y in range(last + 1, max(m['years']) + 1)}; m['tl'] += [int(y) for y in m['tlsrc']]
    m['tlbox'] = list(BOX)
    tiles = sorted(f[:-5] for f in os.listdir(f'{SITE}/tlx/2022') if f.endswith('.avif')) if os.path.isdir(f'{SITE}/tlx/2022') else []
    # only years with every tile, so the page never asks for a missing one
    yrs = sorted(int(d) for d in os.listdir(f'{SITE}/tlx') if d.isdigit() and all(os.path.exists(f'{SITE}/tlx/{d}/{t}.avif') for t in tiles)) if tiles else []
    m['tlx'] = {'years': yrs, 'tiles': tiles, 'ext': 'avif', 'r2': yrs} if tiles else None   # r2: every year is served from the image host (9 Dec 2026)
    w = json.load(open(os.path.join(REPO, 'data', 'na_windows.json')))
    # R2_KEYS: a text file of the keys under north-america/ on R2. With it, the town windows are listed only once every
    # town has every anchor year, and 10 m years only once all 80 cities x 9 tiles exist, so the page never asks for a
    # missing file. Without it, the town windows are left out (the 80 city windows were exported in Nov 2026).
    keys = set(open(os.environ['R2_KEYS']).read().split()) if os.environ.get('R2_KEYS') else set()
    full = keys and all(f'tlw/{y}/{k}.avif' in keys for y in ANCHORS for k in range(len(w)))
    if not full: w = w[:80]
    m['tlw'] = {'w': [[q['lat0'], q['lat1'], q['lon0'], q['lon1']] for q in w], 'years': ANCHORS}
    cy = sorted(set(ANCHORS) | {y for y in range(1990, 2023) if keys and all(f'tlw/{y}/{k}.avif' in keys for k in range(80))})
    if len(cy) > len(ANCHORS): m['tlw'].update(nc=80, cy=cy)      # the 80 city windows also have the years in between
    hy = [y for y in range(2017, 2026) if keys and all(f'tlh/{y}/{k}_{r}{c}.avif' in keys for k in range(80) for r in range(3) for c in range(3))]
    m['tlh'] = {'c': [str(k) for k in range(80)], 'years': hy, 'src': 'tlw'} if hy else None
    m = {k: v for k, v in m.items() if v is not None}
    m['tlr2'] = True   # whole-region photos on the image host (9 Dec 2026)
    json.dump(m, open(p, 'w'), separators=(',', ':')); print('meta: tl', len(m['tl']), 'tlx', len(tiles), 'tiles x', len(m['tlx']['years']) if m.get('tlx') else 0, 'years, tlw', len(w), 'windows, tlh years', hy)


if __name__ == '__main__':
    steps = sys.argv[1:] or ['base', 'tlx', 'windows', 'meta']
    if 'base' in steps:
        base(2022)
        with ThreadPoolExecutor(3) as ex: list(ex.map(base, [y for y in range(1984, 2022)]))
        # 2023-2025: no region-wide photo. A continental Sentinel-2 median does not blend with Timelapse at 3 km (patchy
        # coastal ocean, shifted colours) and nothing changes visibly at that scale; the page shows 2022 and says so.
        # Recent years come from the city windows (photos_more.py), which are colour-matched window by window.
    if 'tlx' in steps: tlx()
    if 'windows' in steps: windows()
    if 'meta' in steps: meta()
