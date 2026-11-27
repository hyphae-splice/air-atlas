"""Post-process the Sentinel-2 base photos: sea from Timelapse 2022 (seas barely change), land re-matched to Timelapse land."""
import json, numpy as np, sys
from PIL import Image
import rasterio.features as rf
from rasterio.transform import from_origin
g = json.load(open('/home/claude/dl/countries.geojson')); d = 94 / 2820
land = rf.rasterize([(f['geometry'], 1) for f in g['features']], out_shape=(1320, 2820), transform=from_origin(-32, 74, d, d), fill=0, dtype='uint8').astype(bool)
ref = np.asarray(Image.open('/home/claude/dl/ee/tl2/tl_2022.webp').convert('RGB')).astype(float)
def match(src, refv, m):
    out = src.copy()
    for c in range(3):
        s = src[..., c][m]; r = refv[..., c][m]; q = np.linspace(0, 100, 201)
        out[..., c][m] = np.interp(s, np.percentile(s, q), np.percentile(r, q))
    return out
for y in sys.argv[1:]:
    p = f'/home/claude/dl/ee/tl2/tl_{y}.webp'; a = np.asarray(Image.open(p).convert('RGB')).astype(float)
    changed = np.abs(a - ref).sum(-1) > 6  # pixels that came from Sentinel-2
    water = (ref[..., 2] > ref[..., 0] + 8) & (ref.sum(-1) < 330)  # lakes inside country borders keep the Timelapse colour
    m = land & changed & ~water; res = ref.copy(); res[m] = match(a, ref, m)[m]
    Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).save(p, 'WEBP', quality=72, method=6); print(y, 'land pixels from Sentinel-2', round(m.mean(), 3))
