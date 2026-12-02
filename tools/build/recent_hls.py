"""2023-2025 photos for the 1 km tiles from NASA's Harmonized Landsat Sentinel-2 (HLS v2, 30 m, view-angle adjusted),
coloured to match Google Earth Timelapse (which ends in 2022):
  1. HLS summer composite for each year: Landsat 8/9 (L30) + Sentinel-2 (S30), 15 May - 15 Sep, median of clear views
     (Fmask cloud, adjacent cloud and shadow removed).
  2. Colour conversion learned once from 2022, where both exist: per band, a quantile map from HLS 2022 to Timelapse 2022
     over the whole region's land (sampled at ~5 km), then a smooth local correction
     C = blur(Timelapse 2022) / blur(converted HLS 2022), blur ~50 km.
  3. photo(y) = convert(HLS y) x C (HLS_MODE=mean), or by default also matching the local contrast (~25 km) of
     Timelapse 2022: (convert(HLS y) - mean_HLS22) x sd_TL22 / sd_HLS22 + mean_TL22. Because steps 2 never look at year y, real changes (burn scars, new suburbs) stay
     at full strength; places with no clear HLS view keep the 2022 photo; seas keep the 2022 photo.
    python3 recent_hls.py test                      (sample tiles -> /tmp/hls/)
    python3 recent_hls.py tlx <region> [years]      (site/<region>/tlx/<y>/)"""
import io, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, ee
from PIL import Image
from scipy.ndimage import gaussian_filter

KEY = os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json'); k = json.load(open(KEY))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], KEY), project=k['project_id'])
SITE = os.path.join(os.path.dirname(__file__), '..', '..', 'site')
TL = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
LAND = ee.ImageCollection('ESA/WorldCover/v200').first().neq(80).unmask(0)     # outside the land map = sea
TL0 = {'europe': (-25, 74), 'north-america': (-130, 60)}
BOX = {'europe': (-25, 34, 45, 72), 'north-america': (-130, 15, -60, 60)}       # lon0, lat0, lon1, lat1
EXT = {'europe': 'webp', 'north-america': 'avif'}
CACHE = os.environ.get('HLS_CACHE', '/home/claude/dl/hls'); os.makedirs(CACHE, exist_ok=True)


def tl_vis(y): return TL.filter(ee.Filter.eq('year', y)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)


def hls(y):
    def clear(i):
        f = i.select('Fmask'); bad = f.bitwiseAnd(2).Or(f.bitwiseAnd(4)).Or(f.bitwiseAnd(8))
        return i.select(['B4', 'B3', 'B2'], ['r', 'g', 'b']).updateMask(bad.Not())
    d0, d1 = f'{y}-05-15', f'{y}-09-15'
    c = ee.ImageCollection('NASA/HLS/HLSS30/v002').filterDate(d0, d1).map(clear).merge(
        ee.ImageCollection('NASA/HLS/HLSL30/v002').filterDate(d0, d1).map(clear))
    return c.median().addBands(LAND.rename('land'))


def grab(im, x0, y1, w, h, d, bands):
    """float array (h, w, bands) from Earth Engine, north row first"""
    req = {'expression': im.select(bands).toFloat().unmask(-1), 'fileFormat': 'NUMPY_NDARRAY',
           'grid': {'dimensions': {'width': w, 'height': h}, 'affineTransform': {'scaleX': d, 'shearX': 0, 'translateX': x0,
                    'shearY': 0, 'scaleY': -d, 'translateY': y1}, 'crsCode': 'EPSG:4326'}}
    for t in range(5):
        try:
            a = ee.data.computePixels(req); return np.stack([a[b] for b in bands], -1).astype(np.float32)
        except Exception as e:
            err = e; time.sleep(10 * (t + 1))
    raise err


def grab_big(im, x0, y1, w, h, d, bands, piece=300):
    out = np.zeros((h, w, len(bands)), np.float32)
    jobs = [(i, j) for i in range(0, h, piece) for j in range(0, w, piece)]
    def one(ij):
        i, j = ij; hh, ww = min(piece, h - i), min(piece, w - j)
        return ij, grab(im, x0 + j * d, y1 - i * d, ww, hh, d, bands)
    with ThreadPoolExecutor(4) as ex:
        for (i, j), a in ex.map(one, jobs): out[i:i + a.shape[0], j:j + a.shape[1]] = a
    return out


def quantile_map(region):
    """per band: HLS 2022 quantiles -> Timelapse 2022 quantiles, over the region's land at ~5 km (cached)"""
    for f in (os.path.join(os.path.dirname(__file__), '..', '..', 'data', f'hls_qmap_{region}.npz'), f'{CACHE}/qmap_{region}.npz'):
        if os.path.exists(f): return dict(np.load(f))      # the repo copy keeps every run on the same conversion
    f = f'{CACHE}/qmap_{region}.npz'
    x0, y0, x1, y1 = BOX[region]; d = 0.05; w, h = int((x1 - x0) / d), int((y1 - y0) / d)
    H = grab_big(hls(2022), x0, y1, w, h, d, ['r', 'g', 'b', 'land'], piece=200)
    T = grab_big(tl_vis(2022), x0, y1, w, h, d, ['vis-red', 'vis-green', 'vis-blue'], piece=200)
    ok = (H[..., 3] > 0.5) & (H[..., :3].min(-1) > -0.5) & (T.sum(-1) > 0)
    q = np.linspace(0.5, 99.5, 100); out = {}
    for k, b in enumerate('rgb'):
        out[f'h{b}'] = np.percentile(H[..., k][ok], q); out[f't{b}'] = np.percentile(T[..., k][ok], q)
    np.savez(f, **out); print('quantile map', region, int(ok.sum()), 'land samples', flush=True)
    return out


def convert(H, Q):
    out = np.zeros(H.shape[:2] + (3,), np.float32)
    for k, b in enumerate('rgb'): out[..., k] = np.interp(H[..., k], Q[f'h{b}'], Q[f't{b}'])
    return out


def tile(region, y, rc, n=1000, margin=150):
    """one 10 x 10 deg tile at 0.01 deg, fetched with a margin so the ~50 km blur has room at the edges"""
    Q = quantile_map(region); r, c = map(int, rc.split('_')); x0, top = TL0[region]; d = 10 / n
    X0, Y1, W = x0 + 10 * c - margin * d, top - 10 * r + margin * d, n + 2 * margin
    T = grab_big(tl_vis(2022), X0, Y1, W, W, d, ['vis-red', 'vis-green', 'vis-blue'])
    if y == 2022: return Image.fromarray(T[margin:-margin, margin:-margin].clip(0, 255).astype(np.uint8))
    H22 = grab_big(hls(2022), X0, Y1, W, W, d, ['r', 'g', 'b', 'land'])
    Hy = grab_big(hls(y), X0, Y1, W, W, d, ['r', 'g', 'b'])
    land = H22[..., 3] > 0.5
    ok22 = land & (H22[..., :3].min(-1) > -0.5); oky = land & (Hy.min(-1) > -0.5)
    C22 = convert(H22, Q); s = 50 / (d * 111)                       # blur sigma in pixels (~50 km)
    def blur(a, m): return gaussian_filter(a * m[..., None], (s, s, 0)) / np.maximum(gaussian_filter(m.astype(np.float32), s), 1e-3)[..., None]
    if os.environ.get('HLS_MODE', 'contrast') == 'contrast':
        # match the local mean and the local contrast of Timelapse 2022 (both learned from 2022 only, over ~25 km):
        # HLS medians are flatter than Timelapse's mosaics, so a mean-only correction leaves them dull
        s2 = s / 2
        def blur2(a, m): return gaussian_filter(a * m[..., None], (s2, s2, 0)) / np.maximum(gaussian_filter(m.astype(np.float32), s2), 1e-3)[..., None]
        muT, muC = blur2(T, ok22), blur2(C22, ok22)
        sdT = np.sqrt(np.maximum(blur2(T * T, ok22) - muT ** 2, 1)); sdC = np.sqrt(np.maximum(blur2(C22 * C22, ok22) - muC ** 2, 1))
        out = np.where(oky[..., None], (convert(Hy, Q) - muC) * np.clip(sdT / sdC, 0.5, 2.5) + muT, T)
    else:
        Cfix = np.clip(blur(T, ok22) / np.maximum(blur(C22, ok22), 1), 0.6, 1.6)
        out = np.where(oky[..., None], convert(Hy, Q) * Cfix, T)
    return Image.fromarray(out[margin:-margin, margin:-margin].clip(0, 255).astype(np.uint8))


def save(im, f):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    if f.endswith('.avif'): im.save(f + '.tmp', 'AVIF', quality=60)
    else: im.save(f + '.tmp', 'WEBP', quality=80, method=6)
    os.replace(f + '.tmp', f)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'test'
    if what == 'test':
        os.makedirs('/tmp/hls', exist_ok=True)
        for region, rcs in (('north-america', ('0_5', '0_6')), ('europe', ('3_5',))):
            for rc in rcs:
                for y in ((2022, 2023, 2025) if rc != '0_6' else (2023,)):
                    tile(region, y, rc).save(f'/tmp/hls/{region}_{rc}_{y}.png'); print(region, rc, y, flush=True)
    elif what == 'tlx':
        region = sys.argv[2]; years = [int(v) for v in sys.argv[3:]] or [2023, 2024, 2025]
        tiles = json.load(open(f'{SITE}/{region}/meta.json'))['tlx']['tiles']
        def one(job):
            y, rc = job; f = f'{SITE}/{region}/tlx/{y}/{rc}.{EXT[region]}'
            if os.path.exists(f): return
            for k in range(3):
                try: save(tile(region, y, rc), f); print('tlx', region, y, rc, flush=True); return
                except Exception as e: print('retry', region, y, rc, e, flush=True); time.sleep(30)
            print('FAILED', region, y, rc, flush=True)
        with ThreadPoolExecutor(2) as ex: list(ex.map(one, [(y, rc) for y in years for rc in tiles]))
