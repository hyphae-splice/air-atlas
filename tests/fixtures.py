"""Test fixtures shared by the browser tests, so local runs check the page and not the age of local data.

  await prepare(ctx_or_page, site_dir)
    - clock: the page's clock is set to when its forecast was fetched (live.json 'fetched'), so "Today" and the
      forecast days line up however old the local forecast is (before: two "Today" checks failed on every local run
      a few days after the last data refresh);
    - street-level NO2 tiles (d3/<year>/no2_<n>.png) missing on the local test server are loaded from the image host,
      where the published pages read them (img.airatlas.cc/<meta d3.r2>) (the Europe ones are not kept locally, to save disk; before: three street-level
      checks and a "no failed requests" check failed locally).
Only for local test servers; a test pointed at the live site gets nothing changed.
"""
import json, os, urllib.request

LIVE = 'https://airatlas.cc'
IMG = 'https://img.airatlas.cc/'


def _clock_js(site_dir):
    try:
        f = json.load(open(os.path.join(site_dir, 'live.json')))['fetched']   # e.g. 2026-12-03T04:33Z
    except Exception:
        return None
    return ("(()=>{const T=Date.parse(%s),D=Date,off=T-D.now();class FD extends D{constructor(...a){super(...(a.length?a:[D.now()+off]))}"
            "static now(){return D.now()+off}};window.Date=FD})()" % json.dumps(f.replace('Z', ':00Z') if f.count(':') == 1 else f))


async def prepare(target, site_dir):
    """target: a Playwright BrowserContext or Page; site_dir: the folder the local test server serves
    (/home/claude/site5 for the Europe master on :8769, the repo's site/ on :8770)"""
    js = _clock_js(site_dir if os.path.exists(os.path.join(site_dir, 'live.json')) else os.path.join(site_dir, 'europe'))
    if js:
        await target.add_init_script(js)

    async def street(route):
        url = route.request.url
        if not url.startswith('http://localhost'):
            return await route.continue_()
        path = url.split('/', 3)[3].split('?')[0]               # d3/2024/no2_113.png, or north-america/d3/...
        if os.path.exists(os.path.join(site_dir, path)):
            return await route.continue_()
        reg, rest = (path.split('/', 1) if path.startswith(('europe/', 'north-america/', 'east-asia/')) else ('', path))
        try:   # the published copy: img.airatlas.cc/<meta d3.r2><year>/no2_<n>.png
            r2 = json.load(open(os.path.join(site_dir, reg, 'meta.json')))['d3']['r2']
            await route.fulfill(response=await route.fetch(url=IMG + r2 + rest.split('d3/', 1)[1]))
        except Exception:
            await route.continue_()
    await target.route('**/d3/**', street)
