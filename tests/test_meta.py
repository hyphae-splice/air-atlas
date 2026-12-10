"""Region settings files (site/<region>/meta.json) keep the street-level NO2 and photo settings after a rebuild.

On 10 Dec 2026 a North America re-export (na_export.py) rewrote meta.json without 'd3' and the photo keys, and the live
page lost its 100 m NO2 layer and sharp photos for four hours while the browser tests still passed. These checks are
static (no browser):
  - every top-level key of the last committed meta.json is still there (git HEAD), and the street-level and photo
    window counts have not shrunk;
  - street-level NO2: d3 covers 2005 onwards, with one entry per window (d3.n == len(d3.cities));
  - photos: tlhx lists the windows in data/tlhx_<region>.json and the years 2017 onwards.
Run alone (python3 tests/test_meta.py) or through test5.py / test_na.py, which call checks().
"""
import json, os, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
REGIONS = ['europe', 'north-america']


def checks(regions=REGIONS, check=None):
    R = []
    check = check or (lambda name, ok: (R.append((name, ok)), print(("PASS " if ok else "FAIL ") + name)))
    for r in regions:
        p = os.path.join(ROOT, 'site', r, 'meta.json')
        m = json.load(open(p))
        h = subprocess.run(['git', 'show', f'HEAD:site/{r}/meta.json'], cwd=ROOT, capture_output=True, text=True)
        old = json.loads(h.stdout) if h.returncode == 0 else {}
        lost = sorted(set(old) - set(m))
        check(f"{r}: meta.json keeps every setting of the last commit{' (lost: ' + ', '.join(lost) + ')' if lost else ''}", not lost)
        d3 = m.get('d3') or {}
        check(f"{r}: street-level NO2 settings present, 2005 onwards, one entry per window",
              bool(d3) and d3.get('years', [None])[0] == 2005 and d3.get('n') == len(d3.get('cities', {})) and d3['n'] > 0)
        if old.get('d3'):
            check(f"{r}: street-level windows not fewer than committed ({d3.get('n')} vs {old['d3'].get('n')})", (d3.get('n') or 0) >= old['d3'].get('n', 0))
        t = m.get('tlhx') or {}
        want = json.load(open(os.path.join(ROOT, 'data', f'tlhx_{r}.json')))
        check(f"{r}: photo windows match data/tlhx_{r}.json ({len(t.get('w', []))} vs {len(want)}), years from 2017",
              len(t.get('w', [])) == len(want) and t.get('years', [None])[0] == 2017)
        missing = [k for k in ('tl', 'tlx', 'tlw', 'tlh', 'tlm', 'tlr2') if k not in m]
        check(f"{r}: photo settings present{' (missing: ' + ', '.join(missing) + ')' if missing else ''}", not missing)
    return R


if __name__ == '__main__':
    R = checks()
    print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
    sys.exit(0 if all(ok for _, ok in R) else 1)
