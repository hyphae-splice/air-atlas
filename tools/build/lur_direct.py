"""Street-level model inputs read straight from their publishers instead of Earth Engine (15 Dec 2026).

Same outputs, same grids as lur_wc.py, lur_ghsl.py and lur_water.py, so the model and its files don't change:
- ESA WorldCover 2021 v200 (10 m, EPSG:4326 Cloud-Optimised GeoTIFFs on AWS Open Data,
  esa-worldcover.s3.eu-central-1.amazonaws.com; only the window's part of each 3 degree tile is read):
  built-up (class 50) and green (10 tree, 30 grass, 40 crop) as area-weighted means on the 20 m window grid; open water
  (80) on the 100 m output grid. Earth Engine's reduceResolution(mean) is an area-weighted mean too.
- JRC GHSL P2023A (100 m, Mollweide, 1000 km tiles from jeodpp.jrc.ec.europa.eu): built-up surface, its
  non-residential part, total built volume (2005-2025, 5-yearly) and building height 2018, nearest cell at each
  window-grid point, as Earth Engine's computePixels does when no reducer is given.
Checked against the Earth Engine files on sample windows before use (tools/build/lur_direct_check.py).
    from lur_direct import wc, ghsl, water"""
import math, os, tempfile, time, urllib.error, urllib.request, zipfile
import numpy as np
import rasterio
from rasterio.merge import merge
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin

WC = 'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif'
GH = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL'
GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif', GDAL_HTTP_MULTIRANGE='YES',
                GDAL_HTTP_MERGE_CONSECUTIVE_RANGES='YES', VSI_CACHE='TRUE', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2')


def _wc_tiles(w, s, e, n):
    out = []
    for la in range(int(math.floor(s / 3) * 3), int(math.ceil(n / 3) * 3), 3):
        for lo in range(int(math.floor(w / 3) * 3), int(math.ceil(e / 3) * 3), 3):
            out.append(WC.format(f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}"))
    return out


def _wc_read(w, s, e, n):
    """WorldCover classes over the box (plus a 2-pixel margin) and its transform"""
    m = 2 / 12000
    with rasterio.Env(**GDAL_ENV):
        srcs = []
        for u in _wc_tiles(w - m, s - m, e + m, n + m):
            try: srcs.append(rasterio.open('/vsicurl/' + u))
            except rasterio.errors.RasterioIOError: pass        # all-sea tiles don't exist
        if not srcs: return None, None
        a, t = merge(srcs, bounds=(w - m, s - m, e + m, n + m), nodata=0)
        for x in srcs: x.close()
    return a[0], t


SHIFT = 0.5 / 12000   # Earth Engine's copy of WorldCover sits half a 10 m pixel south of the AWS files (best match, 15 Dec 2026)


def _avg(mask, t, x0, y0, dx, dy, nx, ny):
    out = np.zeros((ny, nx), np.float32)
    reproject(mask.astype(np.float32) * 100, out, src_transform=t, src_crs='EPSG:4326', dst_transform=from_origin(x0, y0 + SHIFT, dx, dy),
              dst_crs='EPSG:4326', resampling=Resampling.average)
    return out


def _u8(a, mode):   # Earth Engine's toUint8 truncates ('floor')
    return np.clip(np.floor(a + (0.5 if mode == 'round' else 1e-4)), 0, 255).astype(np.uint8)


def wc(c, mode='floor'):
    """the 20 m built-up and green fractions of window c (as lur_wc.grid)"""
    hy = 0.125 + 0.016; dy = 20 / 111320; dx = dy / math.cos(math.radians(c['lat'])); hx = hy / math.cos(math.radians(c['lat']))
    nx = int(round(2 * hx / dx)); ny = int(round(2 * hy / dy)); x0, y0 = c['lon'] - hx, c['lat'] + hy
    a, t = _wc_read(x0, y0 - ny * dy, x0 + nx * dx, y0)
    if a is None: z = np.zeros((ny, nx), np.uint8); return z, z.copy(), np.array([x0, y0, dx, dy])
    b = _u8(_avg(a == 50, t, x0, y0, dx, dy, nx, ny), mode)
    g = _u8(_avg((a == 10) | (a == 30) | (a == 40), t, x0, y0, dx, dy, nx, ny), mode)
    return b, g, np.array([x0, y0, dx, dy])


def water(g, mode='floor'):
    """open-water percentage on a window's 100 m output grid (lur_build's y/g<i>.json)"""
    ny, nx = g['shape']; x0, y0, dx, dy = g['lon0'], g['lat0'], g['dlon'], g['dlat']
    a, t = _wc_read(x0, y0 - ny * dy, x0 + nx * dx, y0)
    if a is None: return np.zeros((ny, nx), np.uint8)
    return _u8(_avg(a == 80, t, x0, y0, dx, dy, nx, ny), mode)


# ---------- GHSL ----------
EP = [2005, 2010, 2015, 2020, 2025]
PROD = {   # key -> (product folder, file stem), epoch filled in
    's': ('GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_E{e}_GLOBE_R2023A_54009_100/V1-0/tiles', 'GHS_BUILT_S_E{e}_GLOBE_R2023A_54009_100_V1_0'),
    'n': ('GHS_BUILT_S_GLOBE_R2023A/GHS_BUILT_S_NRES_E{e}_GLOBE_R2023A_54009_100/V1-0/tiles', 'GHS_BUILT_S_NRES_E{e}_GLOBE_R2023A_54009_100_V1_0'),
    'v': ('GHS_BUILT_V_GLOBE_R2023A/GHS_BUILT_V_E{e}_GLOBE_R2023A_54009_100/V1-0/tiles', 'GHS_BUILT_V_E{e}_GLOBE_R2023A_54009_100_V1_0'),
    'h': ('GHS_BUILT_H_GLOBE_R2023A/GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100/V1-0/tiles', 'GHS_BUILT_H_ANBH_E2018_GLOBE_R2023A_54009_100_V1_0'),
}
CACHE = os.environ.get('GHSL_CACHE', '/home/claude/dl/ghsl_tiles')


def _moll_tile(lon, lat):
    """GHSL 1000 km tile (row, column) holding a point: the grid starts at x -18041000, y 9000000 (Mollweide)"""
    from pyproj import Transformer
    x, y = Transformer.from_crs('EPSG:4326', 'ESRI:54009', always_xy=True).transform(lon, lat)
    return int((9000000 - y) // 1000000) + 1, int((x + 18041000) // 1000000) + 1


def _zip(key, e, r, c):
    """download one GHSL tile zip into the cache; returns the GDAL path of the GeoTIFF inside it (read in place)"""
    folder, stem = PROD[key]; name = f"{stem.format(e=e)}_R{r}_C{c}"; zp = os.path.join(CACHE, name + '.zip')
    if not os.path.exists(zp):
        os.makedirs(CACHE, exist_ok=True); tmp = zp + '.part'
        url = f"{GH}/{folder.format(e=e)}/{name}.zip"
        for attempt in range(5):   # the JRC server is slow and sometimes stalls: time out and retry
            try:
                with urllib.request.urlopen(url, timeout=120) as r, open(tmp, 'wb') as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                os.replace(tmp, zp); break
            except urllib.error.HTTPError as x:
                if os.path.exists(tmp): os.remove(tmp)
                if x.code == 404: return None                    # no tile there (open sea)
                time.sleep(10 * (attempt + 1))
            except Exception:
                if os.path.exists(tmp): os.remove(tmp)
                time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError('GHSL download failed: ' + url)
    with zipfile.ZipFile(zp) as z: inner = [n for n in z.namelist() if n.endswith('.tif')][0]
    return zp, f'/vsizip/{zp}/{inner}'


def _tiles_for(geo, shape):
    x0, y0, dx, dy = map(float, geo); ny, nx = shape
    return sorted({_moll_tile(x, y) for x in (x0, x0 + nx * dx / 2, x0 + nx * dx) for y in (y0, y0 - ny * dy / 2, y0 - ny * dy)})


def ghsl_many(jobs, keep=False):
    """GHSL layers for several windows: jobs = {i: (geo, shape)} with geo = (x0, y0, dx, dy) of the 100 m grid as in
    ghsl_<i>.npz. Each tile zip is fetched once, read in place for every window on it, then deleted (keep=False), so
    only one ~40 MB zip is on disk at a time. Returns {i: dict(s, n, v, h, epochs, geo)}, nearest-cell values."""
    out = {i: {k: np.zeros((len(EP),) + tuple(sh), np.float32) for k in ('s', 'n', 'v')} | {'h': np.zeros(tuple(sh), np.float32)}
           for i, (g, sh) in jobs.items()}
    on = {}
    for i, (g, sh) in jobs.items():
        for t in _tiles_for(g, sh): on.setdefault(t, []).append(i)
    layers = [(k, j, e) for k in ('s', 'n', 'v') for j, e in enumerate(EP)] + [('h', None, 2018)]
    for (r, c), ids in sorted(on.items()):
        for k, j, e in layers:
            z = _zip(k, e, r, c)
            if not z: continue
            zp, path = z
            with rasterio.open(path) as src:
                for i in ids:
                    (x0, y0, dx, dy), (ny, nx) = jobs[i]; tmp = np.full((ny, nx), np.nan, np.float32)
                    reproject(rasterio.band(src, 1), tmp, dst_transform=from_origin(x0, y0, dx, dy), dst_crs='EPSG:4326',
                              resampling=Resampling.nearest, src_nodata=src.nodata, dst_nodata=np.nan)
                    ok = np.isfinite(tmp); a = out[i][k] if j is None else out[i][k][j]; a[ok] = tmp[ok]
            if not keep: os.remove(zp)
    for i, (g, sh) in jobs.items(): out[i]['epochs'] = np.array(EP); out[i]['geo'] = np.array(g, np.float64)
    return out


def ghsl(geo, shape):
    """GHSL layers on one window's 100 m grid (see ghsl_many)"""
    return ghsl_many({0: (tuple(map(float, geo)), tuple(shape))})[0]
