"""Rebuild the whole site from its sources in one command, and optionally run the tests.

  python3 tools/build_site.py            rebuild site/ (Europe master copied in, every region page, city pages,
                                         content-security hashes, translations)
  python3 tools/build_site.py --test     ... then run the standard tests (static ones first, browser ones after;
                                         starts the local test servers if they are not running)
  python3 tools/build_site.py --test-only
  python3 tools/build_site.py --europe-data   ... also copy the Europe map data from the master folder (after a Europe
                                         data rebuild such as /home/claude/rebuild_ie.sh): meta.json (keys only the repo
                                         has are kept), health.json, st/, b/, d1/, d2/. Not the files the daily workflow
                                         keeps (live*, stations_now, fires*) nor photos / street-level files (image host)

Steps, in order (each one reads what the previous wrote):
  1. Europe page: /home/claude/site5/index.html (the master, when present) -> site/europe/index.html
  2. Region pages built from it: tools/make_region.py <region> for every tools/regions/<region>.py whose site folder
     exists (site/north-america, site/east-asia ...)
  3. City pages: tools/make_cities.py
  4. Content-security hashes for inline scripts: tools/csp.py
  5. Translated pages: tools/i18n/build.py
Data exports (na_export.py, ea_export.py, health, policies ...) are not rerun: they need the downloaded data in
/home/claude/dl and change the numbers; run them on purpose (docs/BUILD.md).
"""
import glob, os, shutil, subprocess, sys, time, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SITE = os.path.join(ROOT, 'site')
MASTER = '/home/claude/site5/index.html'
PY = sys.executable
# static checks first (fast, no browser), then the browser tests; test5 and test_na need the local servers
TESTS = [('test_meta.py', []), ('test_csp.py', ['site']), ('test_i18n.py', []), ('test_cities.py', ['site']),
         ('test_na.py', []), ('test5.py', []), ('test_share.py', []), ('test_d3years.py', []), ('test_gpu.py', []), ('test_tiles.py', [])]


def run(args, **kw):
    t = time.time(); r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, **kw)
    tail = (r.stdout.strip().splitlines() or [''])[-1]
    print(f"  {'ok ' if r.returncode == 0 else 'ERR'} {os.path.basename(args[1])} {' '.join(args[2:])}  ({time.time() - t:.0f} s)  {tail[:110]}")
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(r.returncode)
    return r


EU_DATA_FILES = ['health.json']
EU_DATA_DIRS = ['st', 'b', 'd2']   # d1 is cut into tiles instead (europe_tiles)


def europe_data():
    import filecmp, json
    src, dst = os.path.dirname(MASTER), os.path.join(SITE, 'europe'); n = 0
    for f in EU_DATA_FILES:
        a, b = os.path.join(src, f), os.path.join(dst, f)
        if os.path.exists(a) and not (os.path.exists(b) and filecmp.cmp(a, b, shallow=False)):
            shutil.copyfile(a, b); n += 1
    for d in EU_DATA_DIRS:
        for root, _, files in os.walk(os.path.join(src, d)):
            for f in files:
                a = os.path.join(root, f); b = os.path.join(dst, os.path.relpath(a, src))
                if os.path.exists(b) and filecmp.cmp(a, b, shallow=False):
                    continue
                os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b); n += 1
    m, r = json.load(open(os.path.join(src, 'meta.json'))), json.load(open(os.path.join(dst, 'meta.json')))
    for k, v in r.items():
        m.setdefault(k, v)                      # settings only the repo has (none today) are kept
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'build')); import d1_tiles   # the 5-10 km detail, as 10 degree tiles
    t, nt = d1_tiles.tiles(os.path.join(src, 'd1'), os.path.join(dst, 'd1'), m['d1'], m['years']); n += nt
    for k, v in t.items(): m['d1'][k]['t'] = v
    for f in glob.glob(os.path.join(dst, 'd1', '*.png')): os.remove(f); n += 1   # the old whole-region images
    if m != r:
        json.dump(m, open(os.path.join(dst, 'meta.json'), 'w'), separators=(',', ':')); n += 1
    print(f'  ok  Europe data: {n} files updated from the master folder')


def build():
    print('build')
    if '--europe-data' in sys.argv and os.path.exists(MASTER):
        europe_data()
    if os.path.exists(MASTER):
        shutil.copyfile(MASTER, os.path.join(SITE, 'europe', 'index.html')); print('  ok  Europe master copied in')
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'build')); import st_split   # station files by year (st/<k>/<year>.json)
    for rd in sorted(glob.glob(os.path.join(SITE, '*', 'st'))):
        print(f'  ok  stations by year: {os.path.basename(os.path.dirname(rd))}, {st_split.split(os.path.dirname(rd))} files written')
    import meta_split   # Europe's light meta (the other regions get theirs from make_region.py)
    print(f"  ok  light meta: europe, {meta_split.split(os.path.join(SITE, 'europe'))} files written")
    for cfg in sorted(glob.glob(os.path.join(ROOT, 'tools', 'regions', '*.py'))):
        name = os.path.basename(cfg)[:-3]
        if os.path.isdir(os.path.join(SITE, name.replace('_', '-'))):
            run([PY, 'tools/make_region.py', name, 'site'])
    run([PY, 'tools/make_cities.py', 'site'])
    run([PY, 'tools/csp.py', 'site'])
    run([PY, 'tools/i18n/build.py', 'site'])


def servers():
    for port, d in ((8770, SITE), (8769, os.path.dirname(MASTER))):
        try:
            urllib.request.urlopen(f'http://localhost:{port}/', timeout=2)
        except Exception:
            if os.path.isdir(d):
                subprocess.Popen([PY, '-m', 'http.server', str(port)], cwd=d, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(1)


def test():
    print('tests'); servers(); failed = []
    for name, args in TESTS:
        t = time.time(); r = subprocess.run([PY, os.path.join('tests', name)] + args, cwd=ROOT, capture_output=True, text=True)
        out = r.stdout.strip().splitlines(); summary = next((l for l in reversed(out) if 'checks passed' in l), out[-1] if out else '')
        fails = [l for l in out if l.startswith('FAIL')]
        ok = r.returncode == 0 and not fails
        print(f"  {'ok ' if ok else 'FAIL'} {name:18s} {summary}  ({time.time() - t:.0f} s)")
        for l in fails[:8]:
            print('       ' + l[:150])
        if not ok:
            failed.append(name)
            if r.returncode and not fails:
                print((r.stderr or r.stdout)[-1500:])
    print('all tests passed' if not failed else f"failed: {', '.join(failed)}")
    return not failed


if __name__ == '__main__':
    if '--test-only' not in sys.argv:
        build()
    if '--test' in sys.argv or '--test-only' in sys.argv:
        sys.exit(0 if test() else 1)
