"""Year-specific station correction of every layer (the method tested in resid_cv.py), then rebuild the map files.
For pollutant k and year y:  corrected = F * exp(R),  R(x) = b + sum_i w_i (r_i - b) / (sum_i w_i + lam),
w_i = exp(-d_i^2 / 2L^2), r_i = log(obs_i / F_i) at that year's background stations, b = shrunk median (where chosen).
L, lam and b were chosen per pollutant by spatial block cross-validation (2x2 deg blocks, 5 folds), pooled over all years.
Writes: corrected fields (/home/claude/dl/fin_corr.npz), b/, d1/, d2/ PNGs, meta (cities, eu, val = held-out scores, unc = error vs distance)."""
import json, os, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, zoom
S = os.environ.get('BUILD_S', '/home/claude/site5'); DL = '/home/claude/dl'; F = np.load(os.environ.get('FIN_EXT', f'{DL}/fin_ext.npz')); Y = list(range(1990, 2026)); NY, NX = 360, 700
FINE_DIR = os.environ.get('FINE_DIR', f'{DL}/fine')   # CAMS option D: FIN_EXT=dl/fin_ext_cams.npz FINE_DIR=dl/fine_cams CAMS_A=dl/cams_A.npz (cams_blend.py)
CA = np.load(os.environ['CAMS_A']) if os.environ.get('CAMS_A') else None
M = json.load(open(f'{S}/meta.json')); Q = {l['id']: l['q'] for l in M['layers']}
# always start from the original (uncorrected) city values, plus 2025 from ext2025.py, so re-running never corrects twice
P0 = {c['n']: c for c in json.load(open('/home/claude/site5_bak_v7/meta.json'))['cities']}; C25 = json.load(open(f'{DL}/city2025.json'))
for c in M['cities']:
    for k in ('pm', 'no2', 'pm10', 'o3', 'so2'): c['v'][k] = P0[c['n']]['v'][k][:35] + [C25[c['n']][k]]
    if CA is not None:   # the city values start from the same blended starting map (A at the city), before the correction
        ri, ci = int(round((c['lat'] - 34.05) / 0.1)), int(round((c['lon'] + 24.95) / 0.1))
        for k in ('no2', 'pm10', 'o3', 'so2'):
            if f'{k}_1990' not in CA.files: continue   # pollutants left out of the blend
            c['v'][k] = [None if v is None else v * float(CA[f'{k}_{y}'][ri, ci]) for v, y in zip(c['v'][k], Y)]
M['years'] = Y
for L_ in M['layers']:
    L_['years'] = Y; src = L_.get('src', [])[:35]; L_['src'] = src + [('aqi' if L_['id'] == 'aqi' else 'emep')] * (len(Y) - len(src))
CHOSEN = {}
for k in ('pm', 'no2', 'pm10', 'o3', 'so2'):  # variant with the lower pooled held-out RMSE (resid_cv2.py)
    b = json.load(open(f'/home/claude/work/resid_cv2_{k}.json'))['best']; c = sorted(b.values(), key=lambda r: r['all']['rmse'])
    worst = lambda r: max((r[a]['mae'] / r['before'][a]['mae'] - 1) for a in ('rural', 'suburban', 'urban') if r.get(a) and r['before'].get(a))
    # rule: lowest pooled held-out RMSE; if the two variants are within 1%, prefer the one whose worst area type (rural/suburban/urban) changes least
    v = c[0] if c[1]['all']['rmse'] > c[0]['all']['rmse'] * 1.01 else min(c[:2], key=lambda r: (worst(r) > 0, r['all']['rmse']))
    CHOSEN[k] = dict(L_km=v['L'], lam=v['lam'], continent_bias=v['g'], split=v['split'])
PD = np.load(f'{DL}/popdens.npz'); U01 = np.clip((PD['p01'] - 100) / 400, 0, 1).astype(np.float32); U001 = np.clip((PD['p001'] - 100) / 400, 0, 1).astype(np.float32)
def urb_pt(la, lo):
    d = PD['p001'][np.clip(((la - 34.005) / 0.01).round().astype(int), 0, 3599), np.clip(((lo + 24.995) / 0.01).round().astype(int), 0, 6999)]; return np.clip((d - 100) / 400, 0, 1)
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)] * 6371.0
def obs(k, y, st):
    out = []
    for i, v in st['v'].get(str(y), []):
        la, lo, kind, typ = st['s'][i]
        if typ.endswith('background') and v and v > 0 and 34.05 <= la <= 69.95 and -24.95 <= lo <= 44.95: out.append((la, lo, v, typ.split()[0]))
    return out
def at(a, la, lo):
    r = (np.asarray(la) - 34.05) / 0.1; c = (np.asarray(lo) + 24.95) / 0.1; z = np.nan_to_num(a, nan=-1)
    v = map_coordinates(z, [r, c], order=1, mode='nearest'); n = map_coordinates(z, [r, c], order=0, mode='nearest')
    v = np.where(v > 0, v, n); return np.where(v > 0, v, np.nan)
# R on a 0.2 deg grid (exact great-circle kernel), then bilinear to 0.1 / 0.01 deg
GLA = 34.1 + 0.2 * np.arange(180); GLO = -24.9 + 0.2 * np.arange(350); GG = xyz(*[a.ravel() for a in np.meshgrid(GLA, GLO, indexing='ij')])
def rgrid(sx, r, L, lam, glob):
    b = np.median(r) * len(r) / (len(r) + 20) if glob else 0.0; out = np.empty(len(GG)); sup = np.empty(len(GG))
    for a in range(0, len(GG), 8000):
        d2 = ((GG[a:a + 8000, None, :] - sx[None]) ** 2).sum(-1); w = np.exp(-d2 / (2 * L * L))
        sw = w.sum(1); out[a:a + 8000] = b + (w @ (r - b)) / (sw + lam); sup[a:a + 8000] = sw
    return out.reshape(180, 350), sup.reshape(180, 350)
def up(a, n):  # 0.2 deg (centres 34.1 + 0.2i) -> grid with spacing 0.2/n, centres starting 34 + 0.1/n
    f = zoom(np.pad(a, 1, mode='edge'), n, order=1)
    off = n // 2; return f[off:off + 180 * n, off:off + 350 * n]
FIN, RF, info = {}, {}, {}
def merged(Rs, n, U):
    if len(Rs) == 1: return up(Rs[0], n)
    return (1 - U) * up(Rs[0], n) + U * up(Rs[1], n)
for k, ch in CHOSEN.items():
    st = json.load(open(f'{S}/st/{k}.json')); L, lam, g = ch['L_km'], ch['lam'], ch['continent_bias']; info[k] = {}
    for y in Y:
        f = F[f'{k}_{y}'].astype(np.float32); o = obs(k, y, st)
        if len(o) >= 5:
            la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); ar = np.array([x[3] for x in o]); fo = at(f, la, lo); ok = np.isfinite(fo)
            la, lo, v, ar, fo = la[ok], lo[ok], v[ok], ar[ok], fo[ok]; r = np.log(np.clip(v / fo, 1 / 3, 3)); X = xyz(la, lo); Rall, _ = rgrid(X, r, L, lam, g)
            if ch['split']:
                m = ar == 'rural'; Rr = rgrid(X[m], r[m], L, lam, g)[0] if m.sum() else Rall; Ru = rgrid(X[~m], r[~m], L, lam, g)[0] if (~m).sum() else Rall; Rs = [Rr, Ru]
            else: Rs = [Rall]
            info[k][y] = dict(n=int(len(v)), median_ratio=round(float(np.exp(np.median(r))), 3))
        else:
            Rs = [np.zeros((180, 350))]; info[k][y] = dict(n=len(o), median_ratio=None)
        RF[(k, y)] = Rs; FIN[(k, y)] = f * np.exp(merged(Rs, 2, U01)).astype(np.float32)
    print(k, 'stations per year', {y: info[k][y]['n'] for y in (1990, 2000, 2010, 2020)}, flush=True)
BP = {'pm': [5, 10, 15, 25, 35, 50], 'pm10': [15, 20, 30, 50, 70, 100], 'no2': [10, 15, 20, 30, 40, 60]}; IX = [0, 50, 100, 150, 200, 250, 300]
def aqi(pm, no2, pm10):
    st = np.stack([np.interp(np.nan_to_num(x, nan=-1), [0] + BP[k], IX) for k, x in (('pm', pm), ('no2', no2), ('pm10', pm10))])
    bad = ~(np.isfinite(pm) & np.isfinite(no2) & np.isfinite(pm10)); out = st.max(0).astype(np.float32); out[bad] = np.nan; return out
for y in Y: FIN[('aqi', y)] = aqi(FIN[('pm', y)], FIN[('no2', y)], FIN[('pm10', y)])
np.savez_compressed(os.environ.get('FIN_CORR_OUT', f'{DL}/fin_corr.npz'), **{f'{k}_{y}': a.astype(np.float16) for (k, y), a in FIN.items()}, **{f'R{j}_{k}_{y}': a.astype(np.float16) for (k, y), Rs in RF.items() for j, a in enumerate(Rs)})

# ---------- map files ----------
def q_log(v, k):
    lo, hi = Q[k]
    with np.errstate(all='ignore'): r = np.round(np.log(np.clip(v, lo, hi) / lo) / np.log(hi / lo) * 254) + 1
    return np.where(np.isfinite(v), r, 0).astype(np.uint8)
def png(a, p): Image.fromarray(a, 'L').save(p, 'PNG', optimize=True)
def c2(a):
    with np.errstate(all='ignore'): return np.nanmean(a.reshape(180, 2, 350, 2), axis=(1, 3))
mask2 = c2(np.isfinite(F['pm_2020'].astype(np.float32)).astype(float)) > 0
for k in ('pm', 'no2', 'pm10', 'o3', 'so2', 'aqi'):
    stack = np.zeros((180 * len(Y), 350), np.uint8)
    for j, y in enumerate(Y): a = c2(FIN[(k, y)]); a[~mask2] = np.nan; stack[j * 180:(j + 1) * 180] = q_log(a, k)
    png(stack, f'{S}/b/{k}.png')
def fine(k, y):
    p = f'{FINE_DIR}/{k}_{y}.npy'; return np.load(p).astype(np.float32) if os.path.exists(p) else None
def block(a, f):
    with np.errstate(all='ignore'): return np.nanmean(a.reshape(a.shape[0] // f, f, a.shape[1] // f, f), axis=(1, 3))
rep = lambda a, f: np.repeat(np.repeat(a, f, 0), f, 1)
for k in ('pm10', 'o3', 'so2'):
    png(np.concatenate([q_log(FIN[(k, y)], k) for y in Y]), f'{S}/d1/{k}.png')
FINE24 = {}
for y in Y:
    out = {}
    for k in ('pm', 'no2'):
        f1 = fine(k, y)
        if f1 is not None:
            f1 = f1 * np.exp(merged(RF[(k, y)], 20, U001)).astype(np.float32)  # same correction at 1 km, rural/urban merged by 1 km density
            if y == 2024: FINE24[k] = f1
            out[k] = block(f1, 5)
        else: out[k] = rep(FIN[(k, y)], 2)
    land = np.isfinite(rep(FIN[('pm', y)], 2)) | np.isfinite(out['pm']); out['pm'][~land] = np.nan; out['no2'][~land] = np.nan
    out['aqi'] = aqi(out['pm'], out['no2'], rep(FIN[('pm10', y)], 2))
    for k, a in out.items(): png(q_log(a, k), f'{S}/d1/{k}_{y}.png')
p10 = rep(FIN[('pm10', 2024)], 10); A24 = {'pm': FINE24['pm'], 'no2': FINE24['no2'], 'aqi': aqi(FINE24['pm'], FINE24['no2'], p10)}
for k, tl in M['d2']['tiles'].items():
    for tid in tl:
        i, j = map(int, tid.split('_')); t = A24[k][i * 500:(i + 1) * 500, j * 500:(j + 1) * 500]
        full = np.full((500, 500), np.nan, np.float32); full[:t.shape[0], :t.shape[1]] = t; png(q_log(full, k), f'{S}/d2/{k}_{tid}.png')
print('map files written', flush=True)

# ---------- cities: same correction factor at the city ----------
for c in M['cities']:
    r = (c['lat'] - 34.1) / 0.2; cc = (c['lon'] + 24.9) / 0.2
    for k in ('pm', 'no2', 'pm10', 'o3', 'so2'):
        uc = float(U01[int(round((c['lat'] - 34.05) / 0.1)), int(round((c['lon'] + 24.95) / 0.1))])
        def fac(y):
            Rs = [map_coordinates(R, [[r], [cc]], order=1, mode='nearest')[0] for R in RF[(k, y)]]
            return np.exp(Rs[0] if len(Rs) == 1 else (1 - uc) * Rs[0] + uc * Rs[1])
        c['v'][k] = [None if v is None else round(float(v * fac(y)), 1) for v, y in zip(c['v'][k], Y)]
    aq, dom = [], []
    for j in range(len(Y)):
        si = {k: float(np.interp(c['v'][k][j], [0] + BP[k], IX)) for k in BP if c['v'][k][j] is not None}
        if si: kk = max(si, key=si.get); aq.append(round(si[kk])); dom.append(kk)
        else: aq.append(None); dom.append(None)
    c['v']['aqi'] = aq; c['dom'] = dom
M['eu'] = {k: [round(float(np.mean([c['v'][k][j] for c in M['cities'] if c['v'][k][j] is not None])), 2) for j in range(len(Y))] for k in ('pm', 'no2', 'pm10', 'o3', 'so2', 'aqi')}

# ---------- honest scores: held-out (block CV) before vs after, by period, area type and distance to the nearest station ----------
VAL = {}; UNC = {}
for k, ch in CHOSEN.items():
    st = json.load(open(f'{S}/st/{k}.json')); L, lam, g = ch['L_km'], ch['lam'], ch['continent_bias']; rows = []
    for y in Y:
        o = obs(k, y, st)
        if len(o) < 5: continue
        la = np.array([x[0] for x in o]); lo = np.array([x[1] for x in o]); v = np.array([x[2] for x in o]); area = np.array([x[3] for x in o])
        fo = at(F[f'{k}_{y}'].astype(np.float32), la, lo); ok = np.isfinite(fo); la, lo, v, area, fo = la[ok], lo[ok], v[ok], area[ok], fo[ok]
        X = xyz(la, lo); D2 = ((X[:, None] - X[None]) ** 2).sum(-1); W = np.exp(-D2 / (2 * L * L)); r = np.log(np.clip(v / fo, 1 / 3, 3))
        blk = (np.floor(la / 2) * 1000 + np.floor(lo / 2)).astype(int); fold = (blk * 2654435761 % 2**32) % 5
        for f_ in range(5):
            tr = fold != f_; te = ~tr
            if tr.sum() < 3 or te.sum() == 0: continue
            def cr(m):
                if m.sum() == 0: return None
                b0 = np.median(r[m]) * m.sum() / (m.sum() + 20) if g else 0.0; w = W[np.ix_(te, m)]; return b0 + (w @ (r[m] - b0)) / (w.sum(1) + lam)
            Rall = cr(tr)
            if ch['split']:
                Rr = cr(tr & (area == 'rural')); Ru = cr(tr & (area != 'rural')); Rr = Rall if Rr is None else Rr; Ru = Rall if Ru is None else Ru; u = urb_pt(la[te], lo[te]); R = (1 - u) * Rr + u * Ru
            else: R = Rall
            p = fo[te] * np.exp(R); dmin = np.sqrt(D2[np.ix_(te, tr)].min(1))
            for a_ in zip(np.full(te.sum(), y), v[te], fo[te], p, area[te], dmin): rows.append(a_)
    R_ = np.array(rows, dtype=object); yy = R_[:, 0].astype(int); o = R_[:, 1].astype(float); bef = R_[:, 2].astype(float); aft = R_[:, 3].astype(float); ar = R_[:, 4].astype(str); dm = R_[:, 5].astype(float)
    def sc(m, p):
        if m.sum() < 20: return None
        e = p[m] - o[m]; return dict(n=int(m.sum()), mae=round(float(np.abs(e).mean()), 2), rmse=round(float(np.sqrt((e**2).mean())), 2),
                                     bias_pct=round(float((p[m].mean() / o[m].mean() - 1) * 100), 1), r=round(float(np.corrcoef(o[m], p[m])[0, 1]), 2), obs=round(float(o[m].mean()), 1))
    V = {'method': ch}
    for nm, (a, b) in {'1990-1999': (1990, 1999), '2000-2012': (2000, 2012), '2013-2023': (2013, 2023), '2024-2025': (2024, 2025), '2025': (2025, 2025), 'all': (1990, 2025)}.items():
        m = (yy >= a) & (yy <= b); V[nm] = {'before': sc(m, bef), 'after': sc(m, aft)}
    for a in ('rural', 'suburban', 'urban'): m = ar == a; V['area_' + a] = {'before': sc(m, bef), 'after': sc(m, aft)}
    VAL[k] = V
    # typical relative error (median absolute % error) by distance to the nearest station, for the tooltip
    UNC[k] = []
    for d0, d1 in ((0, 25), (25, 75), (75, 200), (200, 1e9)):
        m = (dm >= d0) & (dm < d1)
        UNC[k].append([d0, None if m.sum() < 30 else round(float(np.median(np.abs(aft[m] - o[m]) / o[m]) * 100))])
    print(k, json.dumps({x: VAL[k][x] for x in ('all',)}), 'unc', UNC[k], flush=True)
M['val'] = VAL; M['unc'] = UNC; M['corr'] = {k: {str(y): info[k][y] for y in Y} for k in info}
json.dump(M, open(f'{S}/meta.json', 'w'), separators=(',', ':'))
json.dump({'val': VAL, 'unc': UNC, 'chosen': CHOSEN}, open(os.environ.get('VAL_OUT', '/home/claude/work/validation_v8.json'), 'w'), indent=1)
print('done')
