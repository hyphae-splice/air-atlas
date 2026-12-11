"""Shared pieces of the region build scripts (North America, East Asia), so the copies cannot drift apart.

  write_meta(out, meta)   write <out>/meta.json, keeping every setting a later step wrote (photos, street-level NO2 ...)
  Policy helpers          km, inside, sel, change(ST, ...), yrs: before/after numbers for the timeline markers
  Health                  RR (EEA relative risks), af(), interp_years()

History: on 10 Dec 2026 the North America export kept only four named photo keys and the live page lost its street-level
NO2 and photo settings for four hours; the East Asia export had its own, different list. Both now use write_meta.
"""
import json, math, os

import numpy as np


# ---- settings file
def write_meta(out, meta):
    """Write out/meta.json. Keys from the existing file that this build does not write, or writes empty (tl, popshare),
    are kept: later steps (na_photos.py, tlhx_windows.py, lur_pack.py) add their settings to the same file."""
    p = os.path.join(out, 'meta.json')
    if os.path.exists(p):
        old = json.load(open(p))
        for k, v in old.items():
            if k not in meta or (v and not meta[k]):
                meta[k] = v
    json.dump(meta, open(p, 'w'), separators=(',', ':'))
    return p


# ---- policy markers
def km(a, b, c, d):
    p = math.pi / 180
    h = math.sin((c - a) * p / 2) ** 2 + math.cos(a * p) * math.cos(c * p) * math.sin((d - b) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def inside(area, la, lo):
    """area: list of circles (lat, lon, r_km) and boxes (lat0, lat1, lon0, lon1)"""
    for a in area:
        if len(a) == 3 and km(la, lo, a[0], a[1]) <= a[2]:
            return True
        if len(a) == 4 and a[0] <= la <= a[1] and a[2] <= lo <= a[3]:
            return True
    return False


def sel(area=None, srcs=None, outside=None):
    """station filter on (lat, lon, source)"""
    def f(st):
        la, lo, src = st[0], st[1], st[2]
        if srcs and src not in srcs:
            return False
        if area and not inside(area, la, lo):
            return False
        if outside and inside(outside, la, lo):
            return False
        return True
    return f


def change(ST, pol, f, before, after):
    """mean at the same stations (>= 2 valid years in each period) before and after; None if fewer than 2 stations"""
    s = ST[pol]
    def means(yrs):
        acc = {}
        for y in yrs:
            for i, v in s['v'].get(str(y), []):
                acc.setdefault(i, []).append(v)
        return {i: sum(v) / len(v) for i, v in acc.items() if len(v) >= 2}
    b, a = means(before), means(after)
    ids = [i for i in b if i in a and f(s['s'][i])]
    if len(ids) < 2:
        return None
    mb = sum(b[i] for i in ids) / len(ids)
    ma = sum(a[i] for i in ids) / len(ids)
    return {'n': len(ids), 'b': round(mb, 1), 'a': round(ma, 1), 'pct': round((ma / mb - 1) * 100)}


def yrs(a, b):
    """years a..b without 2020 (lockdowns)"""
    return [y for y in range(a, b + 1) if y != 2020]


# ---- health (EEA method, as the Europe page)
RR = {'pm': (1.08, 1.06, 1.09, 5.0),    # per 10 ug/m3, 95% CI, threshold: Chen & Hoek 2020
      'no2': (1.02, 1.01, 1.04, 10.0)}  # Huangfu & Atkinson 2020


def af(Cf, rr, c0):
    """attributable fraction for concentration Cf with relative risk rr per 10 ug/m3 above c0"""
    return 1 - np.exp(-np.log(rr) / 10 * np.clip(Cf - c0, 0, None))


def interp_years(d, y):
    """value for year y from {year: value}, linear between given years, held flat outside them"""
    ks = sorted(d)
    return float(np.interp(y, ks, [d[k] for k in ks]))
