"""Add the 250 m photo layer (tlm) to each region's meta.json, listing only the years whose tiles are all on R2.
R2_KEYS: a text file of R2 keys (full keys, e.g. tlm/2022/9_17.avif and north-america/tlm/2022/9_17.avif).
Europe's settings are written to both the repo copy and the working copy (/home/claude/site5), because the Europe
rebuild copies the working copy over the repo's (which is how the 1 km and city photo settings were lost in Nov 2026).
    R2_KEYS=keys.txt python3 tools/build/tlm_meta.py"""
import json, os

REPO = os.path.join(os.path.dirname(__file__), '..', '..')
keys = set(open(os.environ['R2_KEYS']).read().split())
for region, pre, metas in (('europe', '', [os.path.join(REPO, 'site', 'europe', 'meta.json'), '/home/claude/site5/meta.json']),
                           ('north-america', 'north-america/', [os.path.join(REPO, 'site', 'north-america', 'meta.json')])):
    tiles = json.load(open(os.path.join(REPO, 'data', f'tlm_tiles_{region}.json')))
    years = [y for y in range(1984, 2026) if all(f'{pre}tlm/{y}/{t}.avif' in keys for t in tiles)]
    for p in metas:
        if not os.path.exists(p): continue
        m = json.load(open(p))
        if years: m['tlm'] = {'years': years, 'tiles': tiles}
        else: m.pop('tlm', None)
        json.dump(m, open(p, 'w'), separators=(',', ':'))
    print(region, len(tiles), 'tiles, complete years:', years)
