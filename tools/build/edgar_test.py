"""Does EDGAR v8.1 NOx tell us how NO2 changed where we have no NO2 map? (East Asia; result in docs/EAST_ASIA.md)

Test 1, monitors before the satellite record. Background NO2 monitors with a value in year y (1990-2004) and in at least
2 of 2005-07 (Japan from 1990, Taiwan from 1994, Korea from 2001). Observed o = log(v_y / mean v_2005-07). Predictions:
  flat      0 (carry the 2005-07 map back unchanged)
  edgar     b * log(E_y / E_2005-07), E = EDGAR NOx smoothed with a Gaussian of length L (cell only, 25, 50, 100, 200 km)
  national  b * log of the country's EDGAR total ratio
  monitors  the country's median observed o that year (needs monitors, so not available for China; shown as a ceiling)
b is fitted on one country and tested on the others (leave-one-country-out), and also shown at b = 1.
Test 2, China 2005-2022 against the satellite. Cells in China with satellite NO2 >= 5 µg/m3 in 2005: o = log(sat_y / sat_2005)
(3-year means centred on y and on 2006 to damp noise), same predictions, b fitted on 2006-2013, tested on 2014-2021.
    python3 tools/build/edgar_test.py  ->  prints the tables, writes work/edgar_test.json
"""
import json, numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely.geometry import shape, Point
from shapely.prepared import prep

D = '/home/claude/dl'; LA0, LO0, NY, NX = 18.05, 73.05, 360, 730
E = np.load(f'{D}/edgar/east_asia_NOx_TOTALS.npz'); EY = {int(k[1:]): E[k] for k in E.files}
st = json.load(open(f'{D}/ea/st/no2.json')); S = st['s']
V = {int(y): dict((i, v) for i, v in L) for y, L in st['v'].items()}
C = {'jp': 'Japan', 'tw': 'Taiwan', 'kr': 'South Korea'}
BG = [i for i, s in enumerate(S) if 'background' in s[3] and s[2][:2] in C]

def smooth(a, L):
    if L == 0: return a.astype(np.float64)
    sy = L / 11.1; sx = L / (11.1 * np.cos(np.radians(35)))   # cells are 0.1 deg; ~11 km north-south
    return gaussian_filter(a.astype(np.float64), (sy, sx), mode='constant')
def at(a, la, lo): return map_coordinates(a, [(np.asarray(la) - LA0) / 0.1, (np.asarray(lo) - LO0) / 0.1], order=1, mode='nearest')
def mae(o, p): return float(np.mean(np.abs(o - p)))
def fitb(o, x): return float((o * x).sum() / max((x * x).sum(), 1e-9))

# ---------- test 1 ----------
rows = []
for i in BG:
    ref = [V[y][i] for y in (2005, 2006, 2007) if i in V.get(y, {})]
    if len(ref) < 2 or min(ref) <= 0: continue
    for y in range(1990, 2005):
        v = V.get(y, {}).get(i)
        if v and v > 0: rows.append((i, y, np.log(v / np.mean(ref))))
I = np.array([r[0] for r in rows]); Yr = np.array([r[1] for r in rows]); O = np.array([r[2] for r in rows])
cc = np.array([S[i][2][:2] for i in I]); la = np.array([S[i][0] for i in I]); lo = np.array([S[i][1] for i in I])
print(f'test 1: {len(O)} station-years, {len(set(I))} stations:', {c: int((cc == c).sum()) for c in C})
E0 = np.mean([EY[y] for y in (2005, 2006, 2007)], 0)
pred = {}
for L in (0, 25, 50, 100, 200):
    s0 = smooth(E0, L); x = np.zeros(len(O))
    for y in range(1990, 2005):
        m = Yr == y
        if m.any(): x[m] = np.log(np.maximum(at(smooth(EY[y], L), la[m], lo[m]), 1e-6) / np.maximum(at(s0, la[m], lo[m]), 1e-6))
    pred[f'edgar {L} km'] = x
# national totals: country mask from the stations' own cells is not enough, so use Natural Earth admin0
LAg, LOg = np.meshgrid(LA0 + 0.1 * np.arange(NY), LO0 + 0.1 * np.arange(NX), indexing='ij')
import shapely
def cmask(name):
    f = [f for f in json.load(open(f'{D}/ne_50m_admin0.geojson'))['features'] if (f['properties'].get('ADMIN') or f['properties'].get('NAME')) == name][0]
    return shapely.contains_xy(shape(f["geometry"]), LOg, LAg)
MK = {c: cmask(n) for c, n in C.items()}
nat = np.zeros(len(O))
for c in C:
    t0 = E0[MK[c]].sum()
    for y in range(1990, 2005):
        m = (cc == c) & (Yr == y)
        if m.any(): nat[m] = np.log(EY[y][MK[c]].sum() / t0)
pred['national'] = nat
mon = np.zeros(len(O))
for c in C:
    for y in range(1990, 2005):
        m = (cc == c) & (Yr == y)
        if m.any(): mon[m] = np.median(O[m])
res1 = {'n': len(O), 'flat': {}, 'monitors (ceiling)': {}}
print(f"{'':26s}" + ''.join(f'{c:>16s}' for c in list(C) + ['all']))
def line(name, by):
    print(f'{name:26s}' + ''.join(f'{by[c]:16.3f}' for c in list(C) + ['all']))
by = {c: mae(O[cc == c], 0) for c in C}; by['all'] = mae(O, 0); res1['flat'] = by; line('flat (MAE of log ratio)', by)
by = {c: mae(O[cc == c], mon[cc == c]) for c in C}; by['all'] = mae(O, mon); res1['monitors (ceiling)'] = by; line('country monitor median', by)
for k, x in pred.items():
    by1 = {c: mae(O[cc == c], x[cc == c]) for c in C}; by1['all'] = mae(O, x)
    byc = {}; bs = {}
    for c in C:                                   # b fitted on the other countries
        b = fitb(O[cc != c], x[cc != c]); bs[c] = b; byc[c] = mae(O[cc == c], b * x[cc == c])
    byc['all'] = float(np.mean([byc[c] * (cc == c).sum() for c in C]) * len(C) / len(O))
    line(k + ' b=1', by1); line(k + ' b fitted', byc); print(' ' * 26 + '  b:', {c: round(b, 2) for c, b in bs.items()},
          ' corr with observed: %.2f' % np.corrcoef(O, x)[0, 1])
    res1[k] = {'b1': by1, 'cv': byc, 'b': bs, 'corr': float(np.corrcoef(O, x)[0, 1])}
# change in the sense people see: 1990-2004 trend per country, observed vs predicted
for c in C:
    for y0 in (1990, 1995, 2001):
        m = (cc == c) & (Yr == y0)
        if m.sum() > 5: print(f'  {C[c]} {y0}->2005-07: monitors {np.exp(-np.median(O[m]))-1:+.0%}, EDGAR 50 km {np.exp(-np.median(pred["edgar 50 km"][m]))-1:+.0%}, national EDGAR {np.exp(-np.median(nat[m]))-1:+.0%}')

# ---------- test 2: China, satellite ----------
sat = np.load(f'{D}/ea/no2_sat.npz'); SY = list(sat['years']); A = sat['no2']
def s3(y): return np.nanmean([A[SY.index(t)] for t in (y - 1, y, y + 1) if t in SY], 0)
cn = MK['cn'] = cmask('China'); base = s3(2006)
ok = cn & np.isfinite(base) & (base >= 5)
print(f'\ntest 2: China, {ok.sum()} cells with satellite NO2 >= 5 in 2005-07')
res2 = {}
for L in (0, 25, 50, 100, 200):
    e0 = smooth(np.mean([EY[y] for y in (2005, 2006, 2007)], 0), L); xs, os_, ys = [], [], []
    for y in range(2006, 2022):
        o = np.log(s3(y) / base); x = np.log(np.maximum(smooth(np.mean([EY[t] for t in (y - 1, y, y + 1)], 0), L), 1e-6) / np.maximum(e0, 1e-6))
        m = ok & np.isfinite(o); xs.append(x[m]); os_.append(o[m]); ys.append(np.full(m.sum(), y))
    x = np.concatenate(xs); o = np.concatenate(os_); yy = np.concatenate(ys); tr = yy <= 2013; te = ~tr
    b = fitb(o[tr], x[tr])
    # national: the country total change only (no pattern); flat: 0
    r = dict(flat=mae(o[te], 0), b1=mae(o[te], x[te]), b=b, fitted=mae(o[te], b * x[te]), corr=float(np.corrcoef(o[te], x[te])[0, 1]))
    if L == 0:
        nt = np.concatenate([np.full(len(a), np.log(np.mean([EY[t][cn].sum() for t in (y - 1, y, y + 1)]) / np.mean([EY[t][cn].sum() for t in (2005, 2006, 2007)]))) for a, y in zip(xs, range(2006, 2022))])
        bn = fitb(o[tr], nt[tr]); r0 = dict(national_b1=mae(o[te], nt[te]), national_fitted=mae(o[te], bn * nt[te]), b_national=bn)
        print('  national EDGAR total:', {k: round(v, 3) for k, v in r0.items()}); res2['national'] = r0
        # how much of the test-period change is spatial pattern rather than the national level
        dm = np.concatenate([o[yy == y] - np.median(o[yy == y]) for y in range(2014, 2022)])
        print('  spread of observed change around the national median (MAE): %.3f' % np.mean(np.abs(dm)))
    print(f'  EDGAR {L:3d} km: flat {r["flat"]:.3f}  b=1 {r["b1"]:.3f}  fitted b={b:.2f} {r["fitted"]:.3f}  corr {r["corr"]:.2f}')
    res2[f'{L} km'] = r
json.dump({'test1': res1, 'test2': res2}, open('/home/claude/work/edgar_test.json', 'w'), indent=1)
