"""Do the direct downloads (lur_direct.py) reproduce the Earth Engine inputs? Compares sample windows' files.
    python3 tools/build/lur_direct_check.py wc|water|ghsl <region> <n windows> [round|floor]
Prints per window: share of cells equal, within 1 and within 5 (percentage points or units), mean difference,
and the whole-sample summary; writes work/lur_direct_<what>_<region>.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lur_direct as L
from lur_windows import windows, DIRS, REPO

what, reg, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); mode = sys.argv[4] if len(sys.argv) > 4 else 'floor'
D = DIRS[reg]; W = windows(reg)
have = {'wc': lambda i: os.path.exists(f'{D}/wc_{i}.npz'), 'water': lambda i: os.path.exists(f'{D}/water_{i}.npy') and os.path.exists(f'{D}/y/g{i}.json'),
        'ghsl': lambda i: os.path.exists(f'{D}/ghsl_{i}.npz')}[what]
cand = [i for i in range(len(W)) if have(i)]
pick = [cand[int(k)] for k in np.linspace(0, len(cand) - 1, n)]   # spread over the list (big cities, then smaller places)
rows = []

def cmp(a, b, tag):
    a = a.astype(np.float64); b = b.astype(np.float64); d = np.abs(a - b)
    return dict(tag=tag, flip50=float(((a > 50) != (b > 50)).mean()), eq=float((d == 0).mean()), le1=float((d <= 1).mean()), le5=float((d <= 5).mean()), bias=float((a - b).mean()),
                mean_ee=float(b.mean()), r=float(np.corrcoef(a.ravel(), b.ravel())[0, 1]) if a.std() > 0 and b.std() > 0 else 1.0)

for i in pick:
    t = time.time()
    if what == 'wc':
        z = np.load(f'{D}/wc_{i}.npz'); b, g, geo = L.wc(W[i], mode)
        assert np.allclose(geo, z['geo']) and b.shape == z['b'].shape, (geo, z['geo'], b.shape, z['b'].shape)
        res = [cmp(b, z['b'], 'built'), cmp(g, z['g'], 'green')]
    elif what == 'water':
        g = json.load(open(f'{D}/y/g{i}.json')); res = [cmp(L.water(g, mode), np.load(f'{D}/water_{i}.npy'), 'water')]
    else:
        z = np.load(f'{D}/ghsl_{i}.npz'); r = L.ghsl(z['geo'], z['h'].shape)
        res = [cmp(r[k][j], z[k][j], f'{k}{e}') for k in ('s', 'n', 'v') for j, e in enumerate(L.EP) if e in (2005, 2020)] + [cmp(r['h'], z['h'], 'h')]
    for x in res:
        x['i'] = i; x['name'] = W[i]['n']; rows.append(x)
        print(f"{i:4d} {W[i]['n'][:18]:18s} {x['tag']:6s} equal {x['eq']*100:5.1f}%  ±1 {x['le1']*100:5.1f}%  ±5 {x['le5']*100:5.1f}%  r {x['r']:.4f}  >50 flips {x['flip50']*100:.3f}%  bias {x['bias']:+.3f} (mean {x['mean_ee']:.1f})  {time.time()-t:.0f}s", flush=True)

summ = {}
for tag in sorted({x['tag'] for x in rows}):
    xs = [x for x in rows if x['tag'] == tag]
    summ[tag] = {k: round(float(np.mean([x[k] for x in xs])), 5) for k in ('eq', 'le1', 'le5', 'r', 'bias', 'flip50')} | {'min_r': round(min(x['r'] for x in xs), 4)}
print(json.dumps(summ, indent=1))
os.makedirs(os.path.join(REPO, 'work'), exist_ok=True)
json.dump({'mode': mode, 'windows': pick, 'summary': summ, 'rows': rows}, open(os.path.join(REPO, 'work', f'lur_direct_{what}_{reg}.json'), 'w'), indent=1)
