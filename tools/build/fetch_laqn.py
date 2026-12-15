"""London Air Quality Network (LAQN) yearly reports, raw, for every London site and year it was open (15 Dec 2026).

Source: Environmental Research Group, Imperial College London, API (api.erg.ic.ac.uk), data from the London Air
Quality Network (londonair.org.uk), under the Open Government Licence v2; the site owner accepted the API's terms.
Saves the replies as they come (parse_laqn.py turns them into yearly means), politely: one request at a time.
    python tools/build/fetch_laqn.py <out_dir> [first_year last_year]
writes <out_dir>/laqn_sites.json and <out_dir>/laqn_reports.jsonl.gz ({site, year, report} per line)."""
import gzip, json, os, sys, time, urllib.request

OUT = sys.argv[1]; Y0, Y1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1993, 2025)
HOSTS = ['https://api.erg.ic.ac.uk/AirQuality', 'http://api.erg.ic.ac.uk/AirQuality', 'https://api.erg.kcl.ac.uk/AirQuality']   # the API has moved before; the first that answers is kept
API = HOSTS[0]
os.makedirs(OUT, exist_ok=True)


def get(path, tries=4):
    global API
    for i in range(tries):
        try:
            req = urllib.request.Request(API + path, headers={'User-Agent': 'air-atlas/1.0 (https://airatlas.cc; info@airatlas.cc)', 'Accept': 'application/json'})
            return json.loads(urllib.request.urlopen(req, timeout=150).read().decode('utf-8-sig'))
        except Exception as e:
            err = e; time.sleep(5 * (i + 1))
    print('failed', path, str(err)[:100], flush=True); return None


sites = None
for h in HOSTS:   # find a host that answers (15 Dec 2026: the TLS handshake timed out from GitHub's runners)
    API = h; sites = get('/Information/MonitoringSites/GroupName=London/Json', tries=3)
    if sites: print('using', h, flush=True); break
if not sites: sys.exit('the London Air API did not answer on any address')
json.dump(sites, open(os.path.join(OUT, 'laqn_sites.json'), 'w'))
S = sites['Sites']['Site']; S = S if isinstance(S, list) else [S]
print(len(S), 'sites', flush=True)
n = 0
with gzip.open(os.path.join(OUT, 'laqn_reports.jsonl.gz'), 'wt', encoding='utf-8') as f:
    for s in S:
        code = s.get('@SiteCode'); a = (s.get('@DateOpened') or '')[:4]; b = (s.get('@DateClosed') or '')[:4]
        y0 = max(Y0, int(a)) if a.isdigit() else Y0; y1 = min(Y1, int(b)) if b.isdigit() else Y1
        for y in range(y0, y1 + 1):
            r = get(f'/Annual/MonitoringReport/SiteCode={code}/Year={y}/Json')
            if r is not None: f.write(json.dumps({'site': code, 'year': y, 'report': r}) + '\n'); n += 1
            time.sleep(0.25)
        print(code, y0, y1, n, flush=True)
print('done', n, 'reports')
