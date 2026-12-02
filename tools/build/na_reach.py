"""How far the monitor-only SO2 map may reach from its monitors, per cell and year.
Monitors are grouped into clusters (single linkage, 100 km). A cluster that spans less than 150 km is one
city's network: its readings describe that city, not the region around it. Cells whose nearest monitor
belongs to such an isolated city network (no other cluster within 250 km) are shown only within 60 km of it;
everywhere else the usual 250 km applies.
python3 na_reach.py -> dl/na/reach.npz (so2_{y}: km, uint16)"""
import json, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
D = '/home/claude/dl/na'
LA0, LO0, NY, NX = 15.05, -129.95, 450, 700
LINK, CITY, ISO, NEAR_CITY, NEAR = 100, 150, 250, 60, 250
lat = LA0 + 0.1 * np.arange(NY); lon = LO0 + 0.1 * np.arange(NX)
LA, LO = np.meshgrid(lat, lon, indexing='ij')
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 6371.0
G = xyz(LA, LO).reshape(-1, 3)
out, report = {}, {}
st = json.load(open(f'{D}/st/so2.json'))
for y in range(1990, 2026):
    o = [st['s'][i] for i, v in st['v'].get(str(y), []) if st['s'][i][3].endswith('background') and v and v > 0
         and 15.05 <= st['s'][i][0] <= 59.95 and -129.95 <= st['s'][i][1] <= -60.05]
    if len(o) < 5:
        continue
    X = xyz(np.array([s[0] for s in o]), np.array([s[1] for s in o])); T = cKDTree(X)
    pr = np.array(list(T.query_pairs(LINK)))
    A = coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(X), len(X))) if len(pr) else coo_matrix((len(X), len(X)))
    nc, lab = connected_components(A, directed=False)
    span = np.zeros(nc); cen = np.zeros((nc, 3))
    for c in range(nc):
        P = X[lab == c]; cen[c] = P.mean(0)
        span[c] = 0 if len(P) < 2 else max(np.linalg.norm(P - p, axis=1).max() for p in P)
    # a city network is isolated when no monitor of another cluster lies within ISO km of any of its monitors
    iso = np.zeros(nc, bool)
    for c in range(nc):
        if span[c] >= CITY: continue
        P = X[lab == c]; others = X[lab != c]
        iso[c] = len(others) == 0 or cKDTree(others).query(P)[0].min() > ISO
    d, idx = T.query(G)
    reach = np.where(iso[lab[idx]], NEAR_CITY, NEAR)
    out[f'so2_{y}'] = reach.reshape(NY, NX).astype(np.uint16)
    report[y] = [(round(float(np.degrees(np.arcsin(cen[c][2] / np.linalg.norm(cen[c])))), 1),
                  round(float(np.degrees(np.arctan2(cen[c][1], cen[c][0]))), 1), int((lab == c).sum())) for c in range(nc) if iso[c]]
np.savez_compressed(f'{D}/reach.npz', **out)
for y in (1991, 2000, 2005, 2015, 2024): print(y, 'isolated city networks (lat, lon, monitors):', report.get(y))
