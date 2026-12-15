"""Cut the 5-10 km detail maps (d1) into 10 degree tiles, so a zoomed-in map loads only the tiles it shows (15 Dec 2026).

Before, zooming in fetched one whole-Europe image per year (250-330 kB for PM2.5, NO2 and the index) or, for PM10, ozone
and SO2, one image holding every year at once (2.3-3.6 MB). Now each layer-year is ~25 land tiles of 3-25 kB, fetched
nearest the view centre first; tiles that are empty (sea) in every year are left out.

    tiles(src_dir, dst_dir, d1_meta, years) -> {layer: sorted tile ids}
src_dir holds d1/<k>_<year>.png (one image per year) and d1/<k>.png (all years stacked, rows in year order) as the
Europe build writes them; dst_dir gets <k>/<year>/<i>_<j>.png, where tile i, j covers PNG rows i*n.. and columns j*n..
(row 0 = the southern edge, as on the page), n = 10 degrees / cell size. The page reads meta d1[k].t = {s, tiles}.
    python3 tools/build/d1_tiles.py <src_d1_dir> <dst_d1_dir> <meta.json>   (writes d1[k].t into meta.json)"""
import json, os, sys
import cv2, numpy as np

S = 10   # tile size, degrees


def _write(a, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ok, b = cv2.imencode('.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    if os.path.exists(path) and open(path, 'rb').read() == b.tobytes(): return 0
    open(path, 'wb').write(b.tobytes()); return 1


def tiles(src, dst, d1, years):
    out, n_new = {}, 0
    for k, c in d1.items():
        n = int(round(S / c['d'])); nx, ny = c['nx'], c['ny']
        if c.get('stack'):
            st = cv2.imread(os.path.join(src, f'{k}.png'), cv2.IMREAD_UNCHANGED)
            if st is None: continue
            if st.ndim == 3: st = st[..., 0]
            grids = {y: st[j * ny:(j + 1) * ny] for j, y in enumerate(years) if (j + 1) * ny <= st.shape[0]}
        else:
            grids = {}
            for y in years:
                a = cv2.imread(os.path.join(src, f'{k}_{y}.png'), cv2.IMREAD_UNCHANGED)
                if a is not None: grids[y] = a[..., 0] if a.ndim == 3 else a
        if not grids: continue
        ids = [(i, j) for i in range(0, -(-ny // n)) for j in range(0, -(-nx // n))
               if any(g[i * n:(i + 1) * n, j * n:(j + 1) * n].any() for g in grids.values())]
        for y, g in grids.items():
            for i, j in ids:
                n_new += _write(np.ascontiguousarray(g[i * n:(i + 1) * n, j * n:(j + 1) * n]), os.path.join(dst, k, str(y), f'{i}_{j}.png'))
        out[k] = {'s': S, 'tiles': [f'{i}_{j}' for i, j in ids], 'years': sorted(grids)}
    return out, n_new


if __name__ == '__main__':
    src, dst, mp = sys.argv[1:4]
    m = json.load(open(mp))
    t, n = tiles(src, dst, m['d1'], m['years'])
    for k, v in t.items(): m['d1'][k]['t'] = v
    json.dump(m, open(mp, 'w'), separators=(',', ':'))
    print(f'{n} tiles written;', ', '.join(f'{k} {len(v["tiles"])}x{len(v["years"])}' for k, v in t.items()))
