"""Split the stacked base images (site/<region>/b/<k>.png, all years stacked vertically) into one small PNG per year
(b/<k>/<year>.png, ~20 kB), so the page can show the year on screen first and fetch the rest when idle.
Run after build8.py. Usage: python split_base.py site/europe"""
import sys, os, json, numpy as np
from PIL import Image
S = sys.argv[1]; m = json.load(open(f'{S}/meta.json')); b = m['base']; Y = m['years']; n = b['nx'] * b['ny']
for k in [L['id'] for L in m['layers'] if os.path.exists(f"{S}/b/{L['id']}.png")]:
    flat = np.array(Image.open(f'{S}/b/{k}.png').convert('RGBA'))[..., 0].reshape(-1); os.makedirs(f'{S}/b/{k}', exist_ok=True)
    for j, y in enumerate(Y): Image.fromarray(flat[j * n:(j + 1) * n].reshape(b['ny'], b['nx']), 'L').save(f'{S}/b/{k}/{y}.png', optimize=True)
    print(k, len(Y), 'years')
m['bsplit'] = True; json.dump(m, open(f'{S}/meta.json', 'w'), separators=(',', ':'))
