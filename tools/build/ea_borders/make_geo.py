"""East Asia borders: Natural Earth 1:50m countries clipped to the page area (lon 70-150, lat 15-57) -> ea.geojson.
Then: node make_topo.js ../../../site/east-asia/borders.topo.json  (needs topojson-server and topojson-simplify)."""
import json
from shapely.geometry import shape, box, mapping
B = box(70, 15, 150, 57)
src = json.load(open('/home/claude/dl/ne_50m_admin0.geojson'))
out = []
for f in src['features']:
    g = shape(f['geometry'])
    if not g.intersects(B): continue
    c = g.intersection(B)
    if c.is_empty or c.area < 1e-4: continue
    p = f['properties']
    out.append(dict(type='Feature', properties=dict(ADM0_A3=p['ADM0_A3'], NAME=p['NAME']), geometry=mapping(c)))
json.dump(dict(type='FeatureCollection', features=out), open('ea.geojson', 'w'))
print(len(out), 'countries:', ', '.join(sorted(f['properties']['NAME'] for f in out)))
