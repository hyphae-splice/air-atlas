"""Files for search engines and AI agents: redirect, 404 page, robots.txt, sitemap, llms.txt, structured data,
canonical and sharing tags. Checks the files in site/; pass --live to check https://airatlas.cc as well."""
import json, os, re, sys, urllib.request, xml.dom.minidom
S = os.path.join(os.path.dirname(__file__), '..', 'site'); R = []
def check(name, ok): R.append((name, ok)); print(("PASS " if ok else "FAIL ") + name)
rd = open(f'{S}/_redirects').read()
check("no fixed redirect for /: the root page picks the region by time zone (1 Dec 2026)", re.search(r'^/\s+\S+\s+30[12]\s*$', rd, re.M) is None and 'Intl.DateTimeFormat' in open(f'{S}/index.html').read())
nf = open(f'{S}/404.html', encoding='utf8').read()
check("404 page explains the error and links to the map, llms.txt and the sitemap", 'Page not found' in nf and all(x in nf for x in ('/europe/', '/llms.txt', '/sitemap.xml')))
rb = open(f'{S}/robots.txt').read()
check("robots.txt allows crawling and names the sitemap", 'Allow: /' in rb and 'Sitemap: https://airatlas.cc/sitemap.xml' in rb)
sm = xml.dom.minidom.parse(f'{S}/sitemap.xml'); locs = [e.firstChild.data for e in sm.getElementsByTagName('loc')]
check("sitemap is valid XML in the sitemaps.org namespace with lastmod", sm.documentElement.getAttribute('xmlns') == 'http://www.sitemaps.org/schemas/sitemap/0.9' and len(sm.getElementsByTagName('lastmod')) == len(locs))
check("sitemap lists both region pages", 'https://airatlas.cc/europe/' in locs and 'https://airatlas.cc/north-america/' in locs)
lt = open(f'{S}/llms.txt', encoding='utf8').read().split('\n')
check("llms.txt: H1 title, then a blockquote summary (llmstxt.org)", lt[0].startswith('# ') and next(l for l in lt[1:] if l.strip()).startswith('> '))
check("llms.txt has 'When to use' guidance", any(l.startswith('## When to use') for l in lt))
for page in ('europe', 'north-america'):
    h = open(f'{S}/{page}/index.html', encoding='utf8').read()
    check(f"{page}: canonical link to itself", f'<link rel="canonical" href="https://airatlas.cc/{page}/">' in h)
    check(f"{page}: og:type", '<meta property="og:type" content="website">' in h)
h = open(f'{S}/europe/index.html', encoding='utf8').read()
check("europe: og:image exists", re.search(r'og:image" content="https://airatlas.cc/europe/og.jpg"', h) is not None and os.path.exists(f'{S}/europe/og.jpg'))
ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S).group(1))
ds = next(x for x in ld['@graph'] if x['@type'] == 'Dataset')
check("europe: JSON-LD Dataset with name, description, licence, coverage and variables",
      all(ds.get(k) for k in ('name', 'description', 'license', 'temporalCoverage', 'spatialCoverage', 'variableMeasured', 'distribution')) and 50 <= len(ds['description']) <= 5000)
na = open(f'{S}/north-america/index.html', encoding='utf8').read()
check("north-america: indexable, with a Dataset in structured data and a share image", 'content="noindex"' not in na and '"@type":"Dataset"' in na and 'north-america/og.jpg' in na)
if '--live' in sys.argv:
    UA = {'User-Agent': 'airatlas-site-check/1.0 (+https://github.com/hyphae-splice/air-atlas)'}   # Cloudflare blocks the default Python-urllib agent
    _open = urllib.request.urlopen
    urllib.request.urlopen = lambda u, *a, **k: _open(urllib.request.Request(u, headers=UA) if isinstance(u, str) else u, *a, **k)
    class NoRedir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    op = urllib.request.build_opener(NoRedir)
    try: op.open(urllib.request.Request('https://airatlas.cc/', headers=UA)); st, loc = 200, ''
    except urllib.error.HTTPError as e: st, loc = e.code, e.headers.get('Location', '')
    check("live: / answers with a 30x redirect to /europe/", st in (301, 302, 307, 308) and loc.rstrip('/').endswith('/europe'))
    for u, ct in (('llms.txt', 'text/plain'), ('sitemap.xml', 'xml'), ('robots.txt', 'text/plain')):
        r = urllib.request.urlopen(f'https://airatlas.cc/{u}'); check(f"live: /{u} is served ({ct})", r.status == 200 and ct in r.headers.get('Content-Type', ''))
    try: urllib.request.urlopen('https://airatlas.cc/no-such-page-xyz'); st = 200
    except urllib.error.HTTPError as e: st, body = e.code, e.read().decode('utf8', 'replace')
    check("live: missing pages answer 404 with the explanatory page", st == 404 and 'Page not found' in body)
print(f"{sum(ok for _, ok in R)}/{len(R)} checks passed")
