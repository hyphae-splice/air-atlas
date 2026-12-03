"""East Asia: yearly satellite NO2 at 0.1 deg from the monthly block means (ea_no2_extract.py, run in GitHub Actions;
artifacts downloaded to dl/ea/no2/ea-no2-*/). Annual mean of the months with data, ppb x 1.88 -> ug/m3 as for Europe
and North America. Writes dl/ea/no2_sat.npz {years, no2 (years, 360, 730)} and moves the 2024 1 km mean to
dl/ea/no2_1km_2024.npz. Usage: python ea_no2_annual.py"""
import glob, os, shutil, numpy as np
D = '/home/claude/dl/ea/no2'
F = {os.path.basename(f)[5:11]: f for f in glob.glob(f'{D}/ea-no2-*/no2m_*.npz')}
years = sorted({int(k[:4]) for k in F}); out = []
for y in years:
    ms = [np.load(F[f'{y}{m:02d}'])['blk'] for m in range(1, 13) if f'{y}{m:02d}' in F]
    with np.errstate(all='ignore'): a = np.nanmean(np.stack(ms), 0) * 1.88
    out.append(a.astype(np.float32)); print(y, len(ms), 'months', end='; ')
np.savez_compressed('/home/claude/dl/ea/no2_sat.npz', years=np.array(years), no2=np.stack(out))
for f in glob.glob(f'{D}/ea-no2-*/no2_1km_*.npz'): shutil.move(f, '/home/claude/dl/ea/' + os.path.basename(f))
N = np.stack(out); pts = {'Beijing': (39.9, 116.4), 'Shanghai': (31.23, 121.47), 'Tokyo': (35.68, 139.69), 'Seoul': (37.57, 126.98), 'Taipei': (25.03, 121.56), 'Ulaanbaatar': (47.92, 106.92)}
print()
for n, (la, lo) in pts.items():
    r, c = int((la - 18) / 0.1), int((lo - 73) / 0.1); print(n, {y: round(float(N[i, r, c]), 1) for i, y in enumerate(years) if y in (2005, 2010, 2015, 2019, 2024)})
