"""More sharp satellite photos, resumable.
  tlw: ~30 m windows (28 km square, 834 px) around towns of 100,000+ (GeoNames), every year 1990-2025.
       1990-2022 Google Earth Timelapse; 2023-2025 Sentinel-2 summer median, colour-matched to the town's 2022 window.
  tlh: 10 m tiles for the 88 city windows, 2017-2025: each window split 3 x 3 into 834 px tiles (Sentinel-2),
       colour-matched to the same year's 30 m window, so zooming in keeps the colours. North America: PHOTO_TLH_N=80
       uses the first 80 windows of PHOTO_WINDOWS (its city windows) instead of the Europe city-window layer.
Output: /home/claude/dl/tlw/<year>/<k>.avif and /home/claude/dl/tlh/<year>/<k>_<row><col>.avif
  tlhx: 10 m tiles on the extra 100 m NO₂ windows (PHOTO_TLHX=data/tlhx_<region>.json), 2017-2025, colour-matched to
        that year's Timelapse photo (2022 for 2023-25). Output <DL>/tlhx/<year>/<id>_<row><col>.avif
Usage: python photos_more.py [max_minutes] [--only tlw:1990,1995 tlh:2018 tlwc:1991,1992 tlhx:2025]
  tlwc: (North America, PHOTO_TLH_N set) the city windows only, for the years between the anchor years; same files as tlw.
Environment (for GitHub Actions; defaults are this workspace): EE_KEY_FILE, PHOTO_OUT (output folder),
PHOTO_WINDOWS (town window list, skips GeoNames), PHOTO_META (meta.json with tlc.cities), PHOTO_TLC (folder with the
city windows: <c>.webp for 2022, <year>/<c>.avif otherwise), PHOTO_EXISTING (text file of keys already on R2 to skip),
PHOTO_URL (public URL of this region's folder on R2, for fetching 2022 colour references already uploaded)."""
import ee, json, io, os, sys, time, math, threading
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor

KEYF = os.environ.get('EE_KEY_FILE', '/home/claude/secrets/ee.json'); k = json.load(open(KEYF))
ee.Initialize(ee.ServiceAccountCredentials(k['client_email'], KEYF), project=k['project_id'])
TL = ee.ImageCollection('projects/ee-earth-timelapse/assets/annual')
DL = os.environ.get('PHOTO_OUT', '/home/claude/dl'); TLC = os.environ.get('PHOTO_TLC')
EXIST = set(open(os.environ['PHOTO_EXISTING']).read().split()) if os.environ.get('PHOTO_EXISTING') else set()
def have(f): return os.path.exists(f) or os.path.relpath(f, DL) in EXIST
SKIP_CC = {'DZ', 'MA', 'TN', 'LY', 'EG', 'SY', 'IQ', 'IR', 'LB', 'IL', 'PS', 'JO', 'SA', 'KW'}
SPAN = 0.249734
if os.environ.get('PHOTO_WINDOWS'):
    WIN = json.load(open(os.environ['PHOTO_WINDOWS']))
else:
    towns = [t for t in json.load(open(f'{DL}/places/new_windows.json')) if t['cc'] not in SKIP_CC]
    WIN = []
    for t in towns:
        lo_span = SPAN / math.cos(math.radians(t['lat']))
        WIN.append(dict(n=t['n'], cc=t['cc'], lat0=round(t['lat'] - SPAN / 2, 5), lat1=round(t['lat'] + SPAN / 2, 5),
                        lon0=round(t['lon'] - lo_span / 2, 5), lon1=round(t['lon'] + lo_span / 2, 5), nx=834, ny=834))
    json.dump(WIN, open(f'{DL}/tlw_windows.json', 'w'), ensure_ascii=False)
C88 = json.load(open(os.environ.get('PHOTO_META', '/home/claude/europe-air-map/site/europe/meta.json'))).get('tlc', {}).get('cities', {})
# North America has no separate city-window layer: its 80 city windows are the first 80 town windows (PHOTO_TLH_N=80),
# and the 30 m colour reference for each year is that window (from R2) or, for years without one, made from Timelapse.
TLH_N = int(os.environ.get('PHOTO_TLH_N', '0'))
if TLH_N: C88 = {str(i): WIN[i] for i in range(TLH_N)}
# tlhx: 10 m tiles on the extra 100 m NO₂ windows (tools/build/tlhx_windows.py), colour-matched to that year's Timelapse
TLHX = json.load(open(os.environ['PHOTO_TLHX'])) if os.environ.get('PHOTO_TLHX') else {}

_vis = {}; _lock = threading.Lock()
def vis(kind, y):
    with _lock:
        if (kind, y) not in _vis:
            if kind == 'tl':
                _vis[(kind, y)] = TL.filter(ee.Filter.eq('year', y)).first().visualize(bands=['red', 'green', 'blue'], min=0, max=200, gamma=1.1)
            else:
                s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(f'{y}-05-01', f'{y}-09-15').filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
                cs = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED')
                s2 = s2.linkCollection(cs, ['cs_cdf']).map(lambda i: i.updateMask(i.select('cs_cdf').gte(0.6)))
                _vis[(kind, y)] = s2.select(['B4', 'B3', 'B2']).median().visualize(min=0, max=2600, gamma=1.25)
        return _vis[(kind, y)]

def pixels(im, lon0, lat1, dx, dy, nx, ny):
    for t in range(5):
        try:
            b = ee.data.computePixels({'expression': im, 'fileFormat': 'PNG', 'grid': {'dimensions': {'width': nx, 'height': ny},
                'affineTransform': {'scaleX': dx, 'shearX': 0, 'translateX': lon0, 'shearY': 0, 'scaleY': -dy, 'translateY': lat1}, 'crsCode': 'EPSG:4326'}})
            return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA')).astype(float)
        except Exception as e:
            err = e; time.sleep(4 * (t + 1))
    raise err

def match(src, ref, m):
    out = src.copy(); q = np.linspace(0, 100, 201)
    if m.sum() < 500: return src
    for c in range(3):
        out[..., c] = np.interp(src[..., c], np.percentile(src[..., c][m], q), np.percentile(ref[..., c][m], q))
    return out

def save(a, f):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f + '.tmp', 'AVIF', quality=50, speed=6); os.replace(f + '.tmp', f)

def do_tlw(y, i):
    f = f'{DL}/tlw/{y}/{i}.avif'
    if have(f): return 0
    w = WIN[i]; dx = (w['lon1'] - w['lon0']) / 834; dy = (w['lat1'] - w['lat0']) / 834
    if y <= 2022:
        a = pixels(vis('tl', y), w['lon0'], w['lat1'], dx, dy, 834, 834)[..., :3]
    else:
        rf = f'{DL}/tlw/2022/{i}.avif'
        if not os.path.exists(rf) and have(rf) and os.environ.get('PHOTO_URL'):   # 2022 already on R2: fetch it as the colour reference
            import urllib.request; os.makedirs(os.path.dirname(rf), exist_ok=True)
            urllib.request.urlretrieve(f"{os.environ['PHOTO_URL']}tlw/2022/{i}.avif", rf)
        if not os.path.exists(rf): EXIST.discard(os.path.relpath(rf, DL)); do_tlw(2022, i)
        ref = np.asarray(Image.open(rf).convert('RGB')).astype(float)
        a4 = pixels(vis('s2', y), w['lon0'], w['lat1'], dx, dy, 834, 834)
        val = (a4[..., 3] > 0) & (a4[..., :3].sum(-1) > 30)
        a = ref.copy(); a[val] = match(a4[..., :3], ref, val)[val]
    save(a, f); return 1

def ref30(y, c):
    if TLH_N:
        f = f'{DL}/tlw/{y}/{c}.avif'
        if not os.path.exists(f) and have(f) and os.environ.get('PHOTO_URL'):
            import urllib.request; os.makedirs(os.path.dirname(f), exist_ok=True)
            # the photo host refuses Python's default User-Agent (HTTP 403), so name the build
            q = urllib.request.Request(f"{os.environ['PHOTO_URL']}tlw/{y}/{c}.avif", headers={'User-Agent': 'airatlas-build/1.0 (+https://airatlas.cc)'})
            open(f + '.tmp', 'wb').write(urllib.request.urlopen(q, timeout=120).read()); os.replace(f + '.tmp', f)
        if os.path.exists(f): return np.asarray(Image.open(f).convert('RGB')).astype(float)
        w = WIN[int(c)]; dx = (w['lon1'] - w['lon0']) / 834; dy = (w['lat1'] - w['lat0']) / 834
        return pixels(vis('tl', min(y, 2022)), w['lon0'], w['lat1'], dx, dy, 834, 834)[..., :3]   # not saved: tlw keeps its anchor years
    if y == 2022: return np.asarray(Image.open(f'{TLC or DL + "/tlc"}/{c}.webp').convert('RGB')).astype(float)
    return np.asarray(Image.open(f'{TLC or DL + "/tlc_y"}/{y}/{c}.avif').convert('RGB')).astype(float)

def do_tlh(y, c, kind='tlh'):
    fs = [f'{DL}/{kind}/{y}/{c}_{r}{s}.avif' for r in range(3) for s in range(3)]
    if all(have(f) for f in fs): return 0
    if kind == 'tlhx':
        q = TLHX[c]; n = 0
        ref = pixels(vis('tl', min(y, 2022)), q['lon0'], q['lat1'], (q['lon1'] - q['lon0']) / 834, (q['lat1'] - q['lat0']) / 834, 834, 834)[..., :3]
    else:
        q = C88[c]; ref = ref30(y, c); n = 0
    DX = (q['lon1'] - q['lon0']) / q['nx']; DY = (q['lat1'] - q['lat0']) / q['ny']
    tw, th = q['nx'] / 3, q['ny'] / 3            # tile size in 30 m pixels
    for r in range(3):
        for s in range(3):
            f = f'{DL}/{kind}/{y}/{c}_{r}{s}.avif'
            if have(f): continue
            lon0 = q['lon0'] + s * tw * DX; lat1 = q['lat1'] - r * th * DY
            a4 = pixels(vis('s2', y), lon0, lat1, DX * tw / 834, DY * th / 834, 834, 834)
            rc = ref[int(r * th):int((r + 1) * th), int(s * tw):int((s + 1) * tw)]
            rcu = np.asarray(Image.fromarray(rc.astype(np.uint8)).resize((834, 834), Image.BICUBIC)).astype(float)
            val = (a4[..., 3] > 0) & (a4[..., :3].sum(-1) > 30)
            a = rcu.copy(); a[val] = match(a4[..., :3], rcu, val)[val]
            save(a, f); n += 1
    return n

def tasks():
    T = []
    for y in (2025, 2024):                       # most-viewed years first
        T += [('tlh', y, c) for c in sorted(C88, key=int)]
    T += [('tlw', 2022, i) for i in range(len(WIN))]
    for y in (2025, 2024, 2023): T += [('tlw', y, i) for i in range(len(WIN))]
    for y in (2023, 2022, 2021, 2020, 2019, 2018, 2017): T += [('tlh', y, c) for c in sorted(C88, key=int)]
    for y in (2015, 2010, 2005, 2000, 1995, 1990): T += [('tlw', y, i) for i in range(len(WIN))]   # anchor years only; the page shows the nearest one
    for y in (2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017): T += [('tlhx', y, c) for c in sorted(TLHX, key=lambda c: (c[:1] == 'x', int(c.lstrip('x'))))]
    if TLH_N:                                    # North America: city windows (the first TLH_N) for every Timelapse year
        T += [('tlwc', y, i) for y in range(2021, 1989, -1) if y not in (2015, 2010, 2005, 2000, 1995, 1990) for i in range(TLH_N)]
    return T

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]; only = None
    if '--only' in sys.argv:
        only = set()
        for spec in sys.argv[sys.argv.index('--only') + 1:]:
            kind, ys = spec.split(':'); only |= {(kind, int(y)) for y in ys.split(',')}
        args = [a for a in sys.argv[1:sys.argv.index('--only')] if not a.startswith('--')]
    stop = time.time() + 60 * float(args[0]) if args else 1e18
    TT = [t for t in tasks() if only is None or (t[0], t[1]) in only]
    print('town windows', len(WIN), flush=True)
    done = 0; t0 = time.time()
    def run(t):
        if time.time() > stop: return 0
        kind, y, i = t
        try: return do_tlw(y, i) if kind in ('tlw', 'tlwc') else do_tlh(y, i, kind)
        except Exception as e: print('FAILED', t, str(e)[:160], flush=True); return 0
    last = None
    with ThreadPoolExecutor(int(os.environ.get('PHOTO_THREADS', '8'))) as ex:
        for t, n in zip(TT, ex.map(run, TT)):
            done += n
            if (t[0], t[1]) != last:
                if last: print(f'{last[0]} {last[1]} finished, {done} files so far, {(time.time()-t0)/60:.0f} min', flush=True)
                last = (t[0], t[1])
    print('stopped' if time.time() > stop else 'all done', done, flush=True)
