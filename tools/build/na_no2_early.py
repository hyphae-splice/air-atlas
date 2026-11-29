"""North America NO2 1990-2004 (satellite maps start in 2005).
Each early year = the 2005 satellite map x a smooth ratio field: the ratio of each monitor's yearly mean to its 2005
mean (non-traffic monitors with both years), interpolated with a Gaussian kernel (L = 300 km) on the log scale and
shrunk towards the continent-wide median ratio where monitors are sparse (prior weight equal to ~3 nearby monitors).
Canada's NAPS file starts in 2005, so Canada mostly follows nearby US monitors and the continental median.
Check: leave-one-out at monitors (predict a monitor's early value from the others).
Inputs: dl/na/sat_no2_0p1.npz, dl/na/st/no2.json. Output: dl/na/no2_early.npz (keys no2_1990 ... no2_2004)."""
import json, numpy as np
D = '/home/claude/dl/na'; L = 300.0; PRIOR = 3.0
S = np.load(f'{D}/sat_no2_0p1.npz')['no2_2005'].astype(np.float32)
st = json.load(open(f'{D}/st/no2.json')); s = st['s']
lat = 15 + 0.1 * (np.arange(450) + 0.5); lon = -130 + 0.1 * (np.arange(700) + 0.5)
def xyz(la, lo):
    la, lo = np.radians(la), np.radians(lo); return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) * 6371.0
LA, LO = np.meshgrid(lat, lon, indexing='ij'); G = xyz(LA, LO).reshape(-1, 3)
v05 = {i: v for i, v in st['v']['2005']}
out, loo = {}, []
for y in range(1990, 2005):
    pts = [(i, v / v05[i]) for i, v in st['v'][str(y)] if i in v05 and v05[i] > 1 and v > 0 and 'traffic' not in s[i][3]]
    idx = np.array([p[0] for p in pts]); lr = np.log(np.clip([p[1] for p in pts], 0.2, 5)); m0 = float(np.median(lr))
    P = xyz(np.array([s[i][0] for i in idx]), np.array([s[i][1] for i in idx]))
    num = np.zeros(len(G)); den = np.zeros(len(G))
    for a in range(0, len(G), 20000):
        d2 = ((G[a:a + 20000, None, :] - P[None]) ** 2).sum(-1); w = np.exp(-d2 / (2 * L * L))
        num[a:a + 20000] = w @ lr; den[a:a + 20000] = w.sum(1)
    R = np.exp((num + PRIOR * m0) / (den + PRIOR)).reshape(450, 700)
    out[f'no2_{y}'] = (S * R).astype(np.float32)
    dd = ((P[:, None] - P[None]) ** 2).sum(-1); W = np.exp(-dd / (2 * L * L)); np.fill_diagonal(W, 0)   # leave-one-out
    pred = np.exp((W @ lr + PRIOR * m0) / (W.sum(1) + PRIOR))
    obs = np.exp(lr); loo.append((y, len(idx), float(np.exp(m0)), float(np.median(np.abs(pred / obs - 1)))))
np.savez_compressed(f'{D}/no2_early.npz', **out)
for y, n, m, e in loo: print(f'{y}: {n} monitors, median ratio to 2005 {m:.2f}, leave-one-out median error of the ratio {100 * e:.0f}%')
