"""The deciding check for lur_direct.py: predict sample windows' 100 m NO2 (every year) with the direct-download inputs
and compare with the maps made from Earth Engine's inputs. Same fitted model, same roads and land use; only the
WorldCover (and, with 'ghsl', the GHSL) files differ. A test folder of links is used, so nothing real is touched.
    python3 tools/build/lur_direct_predcheck.py <region> <n windows> [wc|ghsl]
Passes when, over all cells and years: median |difference| <= 0.5 ug/m3, 95th percentile <= 2 ug/m3, every window's
mean within 0.5 ug/m3 (1 %, whichever is larger). Writes work/lur_direct_pred_<region>_<what>.json."""
import json, math, os, shutil, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lur_windows import windows, DIRS, REPO
import lur_direct as L

reg, n = sys.argv[1], int(sys.argv[2]); what = sys.argv[3] if len(sys.argv) > 3 else 'wc'
D = DIRS[reg]; W = windows(reg); T = f'/home/claude/lurtest_{reg}'
need = ['wc'] + (['ghsl'] if reg == 'europe' else [])
cand = [i for i in range(len(W)) if all(os.path.exists(f'{D}/{k}_{i}.npz') for k in need) and os.path.exists(f'{D}/y/g{i}.json')]
pick = [int(x) for x in os.environ['PICK'].split(',')] if os.environ.get('PICK') else [cand[int(k)] for k in np.linspace(0, len(cand) - 1, n)]   # PICK=i,j,...: windows on few GHSL tiles
shutil.rmtree(T, ignore_errors=True); os.makedirs(f'{T}/y')
GH = {}
if what == 'ghsl':   # all windows' GHSL in one pass over the tiles; also compared cell by cell with Earth Engine's
    jobs = {i: (tuple(np.load(f'{D}/ghsl_{i}.npz')['geo']), np.load(f'{D}/ghsl_{i}.npz')['h'].shape) for i in pick}
    GH = L.ghsl_many(jobs); rep = {}
    for i in pick:
        z = np.load(f'{D}/ghsl_{i}.npz')
        for k in ('s', 'n', 'v', 'h'):
            a, b = GH[i][k], z[k]; d = np.abs(a - b); rep.setdefault(k, []).append(((d <= 1e-3 * np.maximum(1, np.abs(b))).mean(), np.corrcoef(a.ravel(), b.ravel())[0, 1] if b.std() > 0 else 1.0))
    print('GHSL cells equal / correlation:', {k: (round(float(np.mean([x[0] for x in v])), 4), round(float(min(x[1] for x in v)), 4)) for k, v in rep.items()}, flush=True)
for f in os.listdir(D):    # everything but the windows' own inputs and the outputs
    if f == 'y' or f.split('_')[0] in ('wc', 'ghsl', 'roads', 'lu', 'water') or f == 'out': continue
    os.symlink(f'{D}/{f}', f'{T}/{f}')
for i in pick:
    for k in ('roads', 'lu'):
        p = f'{D}/{k}_{i}.parquet'
        if os.path.exists(p): os.symlink(p, f'{T}/{k}_{i}.parquet')
    b, g, geo = L.wc(W[i]); np.savez_compressed(f'{T}/wc_{i}.npz', b=b, g=g, geo=geo)
    if reg == 'europe':
        if what == 'ghsl':
            np.savez_compressed(f'{T}/ghsl_{i}.npz', **GH[i])
        else: os.symlink(f'{D}/ghsl_{i}.npz', f'{T}/ghsl_{i}.npz')
    print('inputs', i, W[i]['n'], flush=True)
env = dict(os.environ, **{('LUR_DIR_EUROPE' if reg == 'europe' else 'LUR_DIR_NA'): T})
subprocess.run([sys.executable, os.path.join(HERE, 'lur_build.py'), reg, 'predict'], env=env, check=True)

meta = '/home/claude/site5/meta.json' if reg == 'europe' else os.path.join(REPO, 'site', reg, 'meta.json')
lo, hi = dict((l['id'], l['q']) for l in json.load(open(meta))['layers'])['no2']
v = lambda q: lo * np.exp((q.astype(np.float64) - 1) * math.log(hi / lo) / 254)
rows, alld = [], []
for i in pick:
    ds, m_old, m_new = [], [], []
    for yd in sorted(os.listdir(f'{T}/y')):
        if not yd.isdigit(): continue
        a, b = v(np.load(f'{D}/y/{yd}/{i}.npy')), v(np.load(f'{T}/y/{yd}/{i}.npy')); d = b - a
        ds.append(d.ravel()); m_old.append(a.mean()); m_new.append(b.mean())
    d = np.concatenate(ds); alld.append(np.abs(d))
    mo, mn = float(np.mean(m_old)), float(np.mean(m_new))
    rows.append(dict(i=i, name=W[i]['n'], med=float(np.median(np.abs(d))), p95=float(np.percentile(np.abs(d), 95)), max=float(np.abs(d).max()),
                     mean_old=round(mo, 2), mean_new=round(mn, 2), ok_mean=abs(mn - mo) <= max(0.5, 0.01 * mo)))
    r = rows[-1]; print(f"{i:4d} {r['name'][:20]:20s} |d| median {r['med']:.2f}  p95 {r['p95']:.2f}  max {r['max']:.1f}  mean {mo:.2f} -> {mn:.2f}", flush=True)
A = np.concatenate(alld); summ = dict(median=float(np.median(A)), p95=float(np.percentile(A, 95)), p99=float(np.percentile(A, 99)), all_means_ok=all(r['ok_mean'] for r in rows))
summ['pass'] = summ['median'] <= 0.5 and summ['p95'] <= 2 and summ['all_means_ok']
print(json.dumps(summ))
json.dump(dict(what=what, windows=pick, summary=summ, rows=rows), open(os.path.join(REPO, 'work', f'lur_direct_pred_{reg}_{what}.json'), 'w'), indent=1)
shutil.rmtree(T, ignore_errors=True)
