"""Town photo windows for North America: the same 28 km, 834 px (~30 m) windows as the 80 city windows, around every
town of 100,000+ people (GeoNames cities15000) in the US, Canada and Mexico inside the map area, largest first,
skipping any within 11 km of a window already chosen (as for Europe's 617 town windows).
Writes data/na_town_windows.json; tools/build/na_photos.py windows appends it after the 80 cities in na_windows.json
(window k = position in that list, so the city windows keep their numbers).
    python3 tools/build/na_towns.py"""
import csv, io, json, math, os, zipfile
import numpy as np

REPO = os.path.join(os.path.dirname(__file__), '..', '..')
SPAN = 0.249734; MIN_KM = 11.0; POP = 100_000
BOX = (15.0, 60.0, -130.0, -60.0)              # lat0, lat1, lon0, lon1 of the map


def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0


def main():
    cities = json.load(open(os.path.join(REPO, 'data', 'na_windows.json')))[:80]
    have = [((w['lat0'] + w['lat1']) / 2, (w['lon0'] + w['lon1']) / 2) for w in cities]
    z = zipfile.ZipFile('/home/claude/dl/places/cities15000.zip')
    rows = csv.reader(io.TextIOWrapper(z.open('cities15000.txt'), encoding='utf8'), delimiter='\t')
    cand = []
    for r in rows:
        la, lo, cc, pop = float(r[4]), float(r[5]), r[8], int(r[14] or 0)
        if cc in ('US', 'CA', 'MX') and pop >= POP and BOX[0] <= la <= BOX[1] and BOX[2] <= lo <= BOX[3]:
            cand.append((pop, r[1], cc, la, lo))
    cand.sort(reverse=True)
    out = []
    for pop, name, cc, la, lo in cand:
        P = xyz(np.array([p[0] for p in have]), np.array([p[1] for p in have]))
        if np.sqrt(((P - xyz(np.array([la]), np.array([lo]))) ** 2).sum(-1)).min() < MIN_KM: continue
        have.append((la, lo)); ls = SPAN / math.cos(math.radians(la))
        out.append(dict(n=name, cc=cc, pop=pop, lat0=round(la - SPAN / 2, 5), lat1=round(la + SPAN / 2, 5),
                        lon0=round(lo - ls / 2, 5), lon1=round(lo + ls / 2, 5), nx=834, ny=834))
    json.dump(out, open(os.path.join(REPO, 'data', 'na_town_windows.json'), 'w'), ensure_ascii=False, indent=0)
    from collections import Counter
    print(len(cand), 'towns of 100,000+;', len(out), 'new windows', dict(Counter(t['cc'] for t in out)))


if __name__ == '__main__':
    main()
