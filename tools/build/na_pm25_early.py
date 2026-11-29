"""North America PM2.5 1990-1997: Meng et al. 2019 (CC BY 4.0) joined to ACAG V6 at 1998.
Each early year is multiplied by the 1998 ratio ACAG/Meng, smoothed over about 50 km (log ratio,
clipped to 0.25-4), so the series has no step at 1998 while keeping Meng's year-to-year changes.
Inputs: dl/na/meng_pm25_0p1.npz, dl/na/sat_pm25_0p1.npz. Output: dl/na/pm25_early_joined.npz."""
import numpy as np
from scipy.ndimage import gaussian_filter
M = np.load('meng_pm25_0p1.npz'); S = np.load('sat_pm25_0p1.npz')
m98, s98 = M['pm_1998'], S['pm_1998']
ok = np.isfinite(m98) & np.isfinite(s98) & (m98 > 0.5)
def sm(a, w):
    v = np.where(w, a, 0.0); n = gaussian_filter(w.astype(float), 5); return gaussian_filter(v, 5) / np.maximum(n, 1e-6)
ratio = np.where(ok, s98 / np.maximum(m98, 0.5), np.nan)
R = np.exp(sm(np.log(np.clip(np.nan_to_num(ratio, nan=1), 0.25, 4)), ok)); R[~np.isfinite(R)] = 1
np.savez_compressed('pm25_early_joined.npz', **{f'pm_{y}': (M[f'pm_{y}'] * R).astype(np.float32) for y in range(1990, 1998)})
