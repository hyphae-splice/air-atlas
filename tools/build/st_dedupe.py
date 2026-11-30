"""Merge repeated station-years in site/st/*.json into one value per station per year (their mean).

The 1990-2014 station history maps several series onto one map station: EEA stations with more than one sampling
point for a pollutant (AirBase sampling points and the E1a station table both keyed to the same station code), and
EMEP rural sites with more than one series in the TFMM file. The map showed those as stacked dots and the station
history chart as several points per year. The mean of a station's sampling points is the usual station-level value.
Run after add_openaq2.py (last step that writes the station files). Safe to re-run.

usage: python3 st_dedupe.py <site dir with st/>"""
import json, sys, glob, os
root = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/site5'
for f in sorted(glob.glob(os.path.join(root, 'st', '*.json'))):
    st = json.load(open(f)); n0 = n1 = 0
    for y, vals in st['v'].items():
        acc = {}
        for i, v in vals: acc.setdefault(i, []).append(v)
        n0 += len(vals); n1 += len(acc)
        st['v'][y] = [[i, round(sum(a) / len(a), 1)] for i, a in acc.items()]
    if n1 < n0: json.dump(st, open(f, 'w'), separators=(',', ':'))   # untouched files keep their bytes
    print(f'{os.path.basename(f)}: {n0} station-years -> {n1} ({n0 - n1} repeats merged)')
