"""Small PM2.5 map snapshot around every city, for the city pages: <site>/<region>/cm/<slug>.webp

Latest year of the station-corrected PM2.5 map (the page's own layer file b/pm/<year>.png and colour scale), about
330 x 220 km around the city centre, coast, large lakes and country borders (Natural Earth 1:10m, public domain), the city
marked. Run after the maps change:
    python3 tools/city_maps.py site [path to ne_10m_admin_0_countries.geojson]
"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import zoom, distance_transform_edt

RAMP = ['#1f7a55', '#5dbb6c', '#d4d64a', '#f6b93b', '#ec6b33', '#c92f3f', '#8c2b7c', '#4c1736']
STOPS = [(0, 0), (5, 1), (10, 2), (15, 3), (25, 4), (35, 5), (55, 6), (90, 7)]      # PM2.5, as on the page
W, H, S = 480, 320, 2                       # output pixels; drawn at S x and downsampled for clean lines
SEA = (214, 222, 230)


def hex2lab(h):
    from skimage.color import rgb2lab
    return rgb2lab(np.array([[[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]))[0, 0]


LAB = np.array([hex2lab(h) for h in RAMP])


def colour(v):
    """PM2.5 -> RGB, interpolating in Lab between the page's stops (as d3.interpolateLab)."""
    from skimage.color import lab2rgb
    xs = np.array([s[0] for s in STOPS], float); ix = np.array([s[1] for s in STOPS])
    v = np.clip(v, xs[0], xs[-1]); k = np.clip(np.searchsorted(xs, v, side='left'), 1, len(xs) - 1)
    t = ((v - xs[k - 1]) / (xs[k] - xs[k - 1]))[..., None]
    lab = LAB[ix[k - 1]] * (1 - t) + LAB[ix[k]] * t
    return (np.clip(lab2rgb(lab), 0, 1) * 255).astype(np.uint8)


def countries(path, lakes=None):
    """Natural Earth 1:10m countries (and lakes, cut out as water) -> (outline rings as lines, land polygons, lake polygons)."""
    g = json.load(open(path)); polys = []; lk = []
    if lakes and os.path.exists(lakes):
        for f in json.load(open(lakes))['features']:
            if (f['properties'].get('scalerank') or 0) > 6: continue          # the larger lakes only
            geo = f['geometry']
            for pg in ([geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']):
                lk.append([[tuple(q) for q in r] for r in pg])
    for f in g['features']:
        geo = f['geometry']
        for pg in ([geo['coordinates']] if geo['type'] == 'Polygon' else geo['coordinates']):
            polys.append([[tuple(q) for q in r] for r in pg])
    return [r for pg in polys + lk for r in pg[:1]], polys, lk


def topo(path):
    """TopoJSON -> (all arcs as lists of (lon, lat), land polygons as lists of rings)."""
    t = json.load(open(path)); tr = t.get('transform'); out = []
    for arc in t['arcs']:
        if tr:
            x = y = 0; pts = []
            for dx, dy in arc:
                x += dx; y += dy; pts.append((x * tr['scale'][0] + tr['translate'][0], y * tr['scale'][1] + tr['translate'][1]))
        else:
            pts = [tuple(p) for p in arc]
        out.append(pts)
    def ring(ids):
        r = []
        for i in ids:
            a = out[i] if i >= 0 else out[~i][::-1]
            r.extend(a if not r else a[1:])
        return r
    polys = []
    for o in t['objects'].values():
        for g in o.get('geometries', []):
            if g['type'] == 'Polygon': polys.append([ring(x) for x in g['arcs']])
            elif g['type'] == 'MultiPolygon': polys.extend([[ring(x) for x in p] for p in g['arcs']])
    return out, polys


def slug(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '', s)


def region(site, reg):
    base = os.path.join(site, reg); meta = json.load(open(os.path.join(base, 'meta.json')))
    b = meta['base']; lo, hi = next(l['q'] for l in meta['layers'] if l['id'] == 'pm'); y = meta['years'][-1]
    q = np.asarray(Image.open(os.path.join(base, 'b', 'pm', f'{y}.png')).convert('L'), float)   # first row = south
    v = np.where(q > 0, lo * (hi / lo) ** ((q - 1) / 254), np.nan)
    land = np.isfinite(v)
    if (~land).any():                                    # fill the sea with the nearest land value, then mask it again
        _, (ii, jj) = distance_transform_edt(~land, return_indices=True); vf = v[ii, jj]
    else:
        vf = v
    lines, polys, lakes = NE
    os.makedirs(os.path.join(base, 'cm'), exist_ok=True); n = 0
    for c in meta['cities']:
        la, lo_ = c['lat'], c['lon']; hlat = 1.5; hlon = hlat * 1.5 / np.cos(np.radians(la))
        lat_px = np.linspace(la + hlat, la - hlat, H * S); lon_px = np.linspace(lo_ - hlon, lo_ + hlon, W * S)
        rr = (lat_px - b['lat0']) / b['d']; cc = (lon_px - b['lon0']) / b['d']
        R, C = np.meshgrid(rr, cc, indexing='ij')
        from scipy.ndimage import map_coordinates
        val = map_coordinates(vf, [R, C], order=1, mode='nearest')
        px = lambda p: ((p[0] - (lo_ - hlon)) / (2 * hlon) * W * S, ((la + hlat) - p[1]) / (2 * hlat) * H * S)
        mk = Image.new('L', (W * S, H * S), 0); dm = ImageDraw.Draw(mk)          # land from the country shapes
        for pg in polys:
            xs = [q[0] for q in pg[0]]; ys = [q[1] for q in pg[0]]
            if max(ys) < la - hlat - .1 or min(ys) > la + hlat + .1 or max(xs) < lo_ - hlon - .1 or min(xs) > lo_ + hlon + .1: continue
            dm.polygon([px(q) for q in pg[0]], fill=255)
            for hole in pg[1:]: dm.polygon([px(q) for q in hole], fill=0)
        for pg in lakes:
            xs = [q[0] for q in pg[0]]; ys = [q[1] for q in pg[0]]
            if max(ys) < la - hlat - .1 or min(ys) > la + hlat + .1 or max(xs) < lo_ - hlon - .1 or min(xs) > lo_ + hlon + .1: continue
            dm.polygon([px(q) for q in pg[0]], fill=0)
        lnd = np.asarray(mk) > 127
        img = np.where(lnd[..., None], colour(val), np.array(SEA, np.uint8)).astype(np.uint8)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        for arc in lines:
            xs = [p[0] for p in arc]; ys = [p[1] for p in arc]
            if max(ys) < la - hlat - .1 or min(ys) > la + hlat + .1 or max(xs) < lo_ - hlon - .1 or min(xs) > lo_ + hlon + .1: continue
            d.line([px(p) for p in arc], fill=(255, 255, 255), width=int(1.5 * S), joint='curve')
        cx, cy = W * S / 2, H * S / 2
        d.ellipse([cx - 9 * S, cy - 9 * S, cx + 9 * S, cy + 9 * S], outline=(255, 255, 255), width=3 * S)
        d.ellipse([cx - 6 * S, cy - 6 * S, cx + 6 * S, cy + 6 * S], fill=(13, 14, 16))
        im.resize((W, H), Image.LANCZOS).save(os.path.join(base, 'cm', f'{slug(c["n"])}.webp'), 'WEBP', quality=80, method=6); n += 1
    print(reg, n, 'city maps', y)


NE = None
if __name__ == '__main__':
    site = sys.argv[1] if len(sys.argv) > 1 else 'site'
    ne = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/dl/ne/ne_10m_admin_0_countries.geojson'
    NE = countries(ne, os.path.join(os.path.dirname(ne), 'ne_10m_lakes.geojson'))
    for reg in ('europe', 'north-america'):
        if os.path.exists(os.path.join(site, reg, 'meta.json')): region(site, reg)
