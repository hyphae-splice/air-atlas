"""Street-level NO2 picture for each city page: <site>/<region>/sm/<slug>.webp

The page's own 100 m NO2 estimate for 2024 (d3/no2_<atlas>.png, decoded as the page does: q 1-255 on a log scale
between the layer's q range) laid over the city's satellite photo window (tlc/<i>.webp, 2022, the same 28 km square),
coloured with the page's NO2 stops. Only regions with street-level data (Europe's 88 cities) get one.
    python3 tools/street_maps.py site
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

sys.path.insert(0, os.path.dirname(__file__))
from make_cities import slug

RAMP = ['#1f7a55', '#5dbb6c', '#d4d64a', '#f6b93b', '#ec6b33', '#c92f3f', '#8c2b7c', '#4c1736']
STOPS = [(0, 0), (10, 1), (20, 3), (30, 4), (40, 5), (60, 6), (90, 7)]     # NO2, as on the page (IND.no2.stops)
N = 560                                                                      # output size (px)
ALPHA = 0.62


def colour(v):
    from skimage.color import rgb2lab, lab2rgb
    lab = np.array([rgb2lab(np.array([[[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]))[0, 0] for h in RAMP])
    xs = np.array([s[0] for s in STOPS], float); ix = np.array([s[1] for s in STOPS])
    v = np.clip(v, xs[0], xs[-1]); k = np.clip(np.searchsorted(xs, v, side='left'), 1, len(xs) - 1)
    t = ((v - xs[k - 1]) / (xs[k] - xs[k - 1]))[..., None]
    return np.clip(lab2rgb(lab[ix[k - 1]] * (1 - t) + lab[ix[k]] * t), 0, 1) * 255


def region(site, reg):
    base = os.path.join(site, reg); meta = json.load(open(os.path.join(base, 'meta.json')))
    if 'd3' not in meta: return
    lo, hi = next(l['q'] for l in meta['layers'] if l['id'] == 'no2')
    atl = {}; os.makedirs(os.path.join(base, 'sm'), exist_ok=True); n = 0
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
    except OSError: font = ImageFont.load_default()
    for i, c in meta['d3']['cities'].items():
        city = meta['cities'][int(i)]; photo = os.path.join(base, 'tlc', f'{i}.webp')
        if not os.path.exists(photo): continue
        if c['a'] not in atl: atl[c['a']] = np.asarray(Image.open(os.path.join(base, 'd3', f'no2_{c["a"]}.png')).convert('L'))
        q = atl[c['a']][c['oy']:c['oy'] + c['ny'], c['ox']:c['ox'] + c['nx']].astype(float)[::-1]   # first row = north
        v = np.where(q > 0, lo * (hi / lo) ** ((q - 1) / 254), np.nan)
        vi = np.asarray(Image.fromarray(np.nan_to_num(v, nan=-1).astype(np.float32), 'F').resize((N, N), Image.BILINEAR))
        ph = Image.open(photo).convert('RGB').resize((N, N), Image.LANCZOS)
        ph = ImageEnhance.Brightness(ImageEnhance.Color(ph).enhance(0.35)).enhance(0.9)
        p = np.asarray(ph, float); ok = (vi >= 0)[..., None]
        out = np.where(ok, p * (1 - ALPHA) + colour(np.maximum(vi, 0)) * ALPHA, p).astype(np.uint8)
        im = Image.fromarray(out); d = ImageDraw.Draw(im)
        km = N / (c['nx'] * 0.1)                                     # px per km (100 m cells)
        x0, y0 = 16, N - 22; d.rectangle([x0 - 6, y0 - 18, x0 + 5 * km + 8, y0 + 9], fill=(255, 255, 255))
        d.line([x0, y0, x0 + 5 * km, y0], fill=(20, 20, 20), width=3)
        d.text((x0, y0 - 16), '5 km', fill=(20, 20, 20), font=font)
        im.save(os.path.join(base, 'sm', f'{slug(city["n"])}.webp'), 'WEBP', quality=78, method=6); n += 1
    print(reg, n, 'street-level maps')


if __name__ == '__main__':
    site = sys.argv[1] if len(sys.argv) > 1 else 'site'
    for reg in ('europe', 'north-america'):
        if os.path.exists(os.path.join(site, reg, 'meta.json')): region(site, reg)
