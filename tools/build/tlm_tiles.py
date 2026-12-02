"""Tile list for the 250 m photo layer (tlm): 2.5 x 2.5 deg squares on the same grid origin as each region's 1 km tiles,
inside the 1 km tiles, kept if they touch land (Natural Earth 1:10m countries). -> data/tlm_tiles_<region>.json
    python3 tools/build/tlm_tiles.py"""
import json, os
from shapely.geometry import box, shape
from shapely.ops import unary_union
from shapely.prepared import prep

REPO = os.path.join(os.path.dirname(__file__), '..', '..')
TL0 = {'europe': (-25, 74), 'north-america': (-130, 60)}
land = prep(unary_union([shape(f['geometry']).buffer(0) for f in json.load(open('/home/claude/dl/ne/ne_10m_admin_0_countries.geojson'))['features']]))
for region, (x0, top) in TL0.items():
    big = json.load(open(os.path.join(REPO, 'site', region, 'meta.json')))['tlx']['tiles']
    out = []
    for t in big:
        r, c = map(int, t.split('_'))
        for i in range(4):
            for j in range(4):
                R, C = 4 * r + i, 4 * c + j; lx = x0 + 2.5 * C; ty = top - 2.5 * R
                if land.intersects(box(lx, ty - 2.5, lx + 2.5, ty)): out.append(f'{R}_{C}')
    json.dump(sorted(out, key=lambda s: tuple(map(int, s.split('_')))), open(os.path.join(REPO, 'data', f'tlm_tiles_{region}.json'), 'w'))
    print(region, len(big), '1 km tiles ->', len(out), '250 m tiles')
