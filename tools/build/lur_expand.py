"""Choose more 100 m windows where the most people live outside the existing ones (3 Dec 2026).

Greedy: on a 0.01 deg population grid (JRC GHSL GHS-POP 2020), repeatedly place the 28 km window that covers the
most people not yet covered, until N windows or fewer than MINPOP new people. "Covered" means inside a window's
fully-weighted interior (the page fades each window into the coarser map over its outer 4 km), so a new window
next to a city overlaps it by at least that strip and the two join without a seam. The result picks the suburbs and
satellite towns around big cities first, then free-standing towns.

Europe: candidates must have the site's 1 km NO2 field (the model's input) at their centre. North America:
candidates must be in the US, Canada or Mexico.
Writes data/lur_more_<region>.json [{n, c, lat, lon, pop}] (n = name of the nearest place, for reading the list).
    python3 tools/build/lur_expand.py <region> [N] [MINPOP]      APPEND=1 adds the new picks after the existing list"""
import json, math, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lur_windows import windows, HALF, REPO
REG = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 200; MINPOP = float(sys.argv[3]) if len(sys.argv) > 3 else 60000
FADE = 0.036          # 4 km in degrees of latitude
if REG == 'europe':
    P = np.load('/home/claude/dl/popdens.npz')['p001'].astype(np.float64)   # already south-up: row r = lat 34.005 + 0.01 r
    LA0, LO0 = 34.005, -24.995
    fine = np.load('/home/claude/dl/fine/no2_2024.npy', mmap_mode='r')
    import shapely
    from shapely.geometry import shape
    EUR = {'AL', 'AT', 'BA', 'BE', 'BG', 'BY', 'CH', 'CY', 'CZ', 'DE', 'DK', 'EE', 'ES', 'FI', 'FR', 'GB', 'GR', 'HR', 'HU', 'IE', 'IS', 'IT', 'LT', 'LU', 'LV',
           'MD', 'ME', 'MK', 'MT', 'NL', 'NO', 'PL', 'PT', 'RO', 'RS', 'RU', 'SE', 'SI', 'SK', 'TR', 'UA', 'XK', 'LI', 'AD', 'MC', 'SM', 'VA'}   # the Europe page's countries
    G = json.load(open('/home/claude/dl/ne_50m_admin0.geojson'))
    code = lambda pr: 'XK' if pr.get('ADM0_A3') == 'KOS' else pr.get('ISO_A2_EH') or pr.get('ISO_A2')
    U = shapely.union_all([shape(f['geometry']) for f in G['features'] if code(f['properties']) in EUR]); shapely.prepare(U)
    ok_at = lambda la, lo: bool(shapely.contains_xy(U, lo, la)) and np.isfinite(float(fine[int((la - 34.005) / 0.01), int((lo + 24.995) / 0.01)]))
else:
    P = np.load('/home/claude/dl/na/popdens.npz')['p001'].astype(np.float64)       # south-up, row r = lat 15.005 + 0.01 r
    LA0, LO0 = 15.005, -129.995
    import shapely
    from shapely.geometry import shape
    G = json.load(open('/home/claude/dl/ne_50m_admin0.geojson'))
    U = shapely.union_all([shape(f['geometry']) for f in G['features'] if f['properties'].get('ISO_A3') in ('USA', 'CAN', 'MEX')
                           or f['properties'].get('ADM0_A3') in ('USA', 'CAN', 'MEX')]); shapely.prepare(U)
    ok_at = lambda la, lo: bool(shapely.contains_xy(U, lo, la))
NY, NX = P.shape
lat = LA0 + np.arange(NY) * 0.01
P *= (1.11 * 1.11 * np.cos(np.radians(lat)))[:, None]   # people per cell
P = np.nan_to_num(P)
cov = np.zeros(P.shape, bool)

def box(la, lo, shrink):
    hy = HALF - shrink; hx = hy / math.cos(math.radians(la))
    return (max(0, int(round((la - hy - LA0) / 0.01))), min(NY, int(round((la + hy - LA0) / 0.01)) + 1),
            max(0, int(round((lo - hx - LO0) / 0.01))), min(NX, int(round((lo + hx - LO0) / 0.01)) + 1))

old = windows(REG)
for w in old:
    r0, r1, c0, c1 = box(w['lat'], w['lon'], FADE); cov[r0:r1, c0:c1] = True
total = P.sum(); print(f'{len(old)} windows now cover {P[cov].sum() / 1e6:.1f} M of {total / 1e6:.0f} M people (interiors)')

# candidate centres every 0.02 deg; the window interior is (2*(HALF-FADE)) high and as wide in km
STEP = 2; hy = int(round((HALF - FADE) / 0.01)); rows = np.arange(hy, NY - hy, STEP)
picked = []
while len(picked) < N:
    Q = np.where(cov, 0.0, P); S = np.zeros((NY + 1, NX + 1)); S[1:, 1:] = Q.cumsum(0).cumsum(1)
    best = (0, None)
    for r in rows:
        hx = int(round(hy / math.cos(math.radians(lat[r]))))
        c = np.arange(hx, NX - hx, STEP)
        v = S[r + hy + 1, c + hx + 1] - S[r - hy, c + hx + 1] - S[r + hy + 1, c - hx] + S[r - hy, c - hx]
        k = int(np.argmax(v))
        if v[k] > best[0]: best = (v[k], (r, c[k]))
    v, (r, c) = best
    la, lo = round(LA0 + r * 0.01, 4), round(LO0 + c * 0.01, 4)
    if v < MINPOP: break
    if not ok_at(la, lo):
        r0, r1, c0, c1 = box(la, lo, FADE); cov[r0:r1, c0:c1] = True; continue   # outside the region: mark and move on
    r0, r1, c0, c1 = box(la, lo, FADE); cov[r0:r1, c0:c1] = True
    picked.append(dict(n=f'{la:.2f}, {lo:.2f}', c='', lat=la, lon=lo, pop=int(v)))
    if len(picked) % 10 == 0: print(len(picked), int(v), la, lo, flush=True)
print(f'picked {len(picked)}; interiors now cover {P[cov].sum() / 1e6:.1f} M people (some of it outside the region)')
OUTF = os.path.join(REPO, 'data', f'lur_more_{REG}.json')
if os.environ.get('APPEND') == '1' and os.path.exists(OUTF):   # keep the windows added before, so their numbers stay the same
    picked = json.load(open(OUTF)) + picked
json.dump(picked, open(OUTF, 'w'), indent=0)
