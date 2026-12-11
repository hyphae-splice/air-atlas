"""Rebuild the whole site from its sources in one command, and optionally run the tests.

  python3 tools/build_site.py            rebuild site/ (Europe master copied in, every region page, city pages,
                                         content-security hashes, translations)
  python3 tools/build_site.py --test     ... then run the standard tests (static ones first, browser ones after;
                                         starts the local test servers if they are not running)
  python3 tools/build_site.py --test-only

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
         ('test_na.py', []), ('test5.py', []), ('test_share.py', []), ('test_d3years.py', [])]


def run(args, **kw):
    t = time.time(); r = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, **kw)
    tail = (r.stdout.strip().splitlines() or [''])[-1]
    print(f"  {'ok ' if r.returncode == 0 else 'ERR'} {os.path.basename(args[1])} {' '.join(args[2:])}  ({time.time() - t:.0f} s)  {tail[:110]}")
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(r.returncode)
    return r


def build():
    print('build')
    if os.path.exists(MASTER):
        shutil.copyfile(MASTER, os.path.join(SITE, 'europe', 'index.html')); print('  ok  Europe master copied in')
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
