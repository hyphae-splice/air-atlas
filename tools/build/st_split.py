"""Monitoring-station files split by year, so the map fetches the station list and the year on screen first (15 Dec 2026).

st/<k>.json ({s: stations, v: {year: [[station, value], ...]}}) stays as it is for the build scripts; this writes
st/<k>/s.json (the stations) and st/<k>/<year>.json (that year's [[station, value], ...]) next to it and sets
meta.json "stsplit": 1. Europe's NO2 file was 233 kB (gzipped) on every first visit; the list and one year are ~60 kB.
The page fetches the other years when the year changes, all of them once someone reaches for the timeline or opens a
station's history.
    python3 tools/build/st_split.py <site/region>"""
import glob, json, os, sys


def _put(path, obj):
    s = json.dumps(obj, separators=(',', ':'))
    if os.path.exists(path) and open(path).read() == s: return 0
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w').write(s); return 1


def split(rdir):
    n = 0
    for f in sorted(glob.glob(os.path.join(rdir, 'st', '*.json'))):
        k = os.path.basename(f)[:-5]; st = json.load(open(f)); d = os.path.join(rdir, 'st', k)
        n += _put(os.path.join(d, 's.json'), st['s'])
        for y, v in st['v'].items(): n += _put(os.path.join(d, f'{y}.json'), v)
        for old in glob.glob(os.path.join(d, '*.json')):      # years no longer in the file
            b = os.path.basename(old)[:-5]
            if b != 's' and b not in st['v']: os.remove(old); n += 1
    mp = os.path.join(rdir, 'meta.json'); m = json.load(open(mp))
    if n or not m.get('stsplit'):
        if not m.get('stsplit'): m['stsplit'] = 1; json.dump(m, open(mp, 'w'), separators=(',', ':')); n += 1
    return n


if __name__ == '__main__':
    print(split(sys.argv[1]), 'files written')
