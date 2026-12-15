"""The 28 km windows that get a 100 m NO2 map, per region.
Europe: the 88 city-page cities (ids 0-87, same order as meta.json) and 36 more large cities without a city page
(ids 88+, data/lur_extra_europe.json). North America: the 80 city-page cities (ids 0-79). East Asia (15 Dec 2026,
built in GitHub Actions, .github/workflows/ea-lur.yml): the 79 city-page cities.
After those, both regions: the windows added on 3 Dec 2026 where the most people live outside the others
(data/lur_more_<region>.json, chosen by lur_expand.py; 'more': True, predicted with one sample per 100 m cell).
Inputs and outputs live in /home/claude/dl/lur (Europe) and /home/claude/dl/lur_na (North America)."""
import json, os
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
DIRS = {'europe': os.environ.get('LUR_DIR_EUROPE', '/home/claude/dl/lur'), 'north-america': os.environ.get('LUR_DIR_NA', '/home/claude/dl/lur_na'),
        'east-asia': os.environ.get('LUR_DIR_EA', '/home/claude/dl/lur_ea')}   # env: a test copy (lur_direct_check)
HALF = 0.125   # window half-height in degrees of latitude (about 14 km)


def windows(region):
    meta = '/home/claude/site5/meta.json' if region == 'europe' else os.path.join(REPO, 'site', region, 'meta.json')
    W = [dict(n=c['n'], c=c['c'], lat=c['lat'], lon=c['lon'], page=True) for c in json.load(open(meta))['cities']]
    extra = os.path.join(REPO, 'data', f'lur_extra_{region}.json')
    if os.path.exists(extra): W += [dict(p, page=False) for p in json.load(open(extra))]
    more = os.path.join(REPO, 'data', f'lur_more_{region}.json')
    if os.path.exists(more): W += [dict(p, page=False, more=True) for p in json.load(open(more))]
    return W


def todo(n):
    """Window indices to process: all, or LUR_RANGE=a-b (inclusive) to work in batches when disk is short."""
    r = os.environ.get('LUR_RANGE')
    if not r: return range(n)
    a, b = map(int, r.split('-')); return range(max(0, a), min(n, b + 1))
