"""The site menu in the top bar, shared by every page (region pages, city pages, city lists, About, Disclaimer, Privacy, 404).

Desktop: three small dropdowns (Maps, Cities, About). Phones (< 700 px): one menu button with the same links.
Built from <details> so it works without script; /nav.js closes the others, closes on outside click or Escape, and
remembers the region chosen (as the old region buttons did).
    from nav import nav_html, NAV_CSS
    nav_html(cur)   cur: 'europe', 'north-america', 'europe/cities', 'north-america/cities', 'about', 'disclaimer', 'privacy' or ''"""

import os, re, sys
NAV_ON = os.environ.get('NAV_DRAFT') == '1'   # the menu is a draft (8 Dec 2026): on only for builds made with NAV_DRAFT=1
FOOT_LINKS = ' · <a href="/about/">About and methods</a> · <a href="/disclaimer/">Disclaimer</a> · <a href="/privacy/">Privacy</a>'
GROUPS = [
    ('Maps', [('/europe/', 'Europe', 'europe'), ('/north-america/', 'North America', 'north-america')]),
    ('Cities', [('/europe/cities/', 'Europe', 'europe/cities'), ('/north-america/cities/', 'North America', 'north-america/cities')]),
    ('About', [('/about/', 'About and methods', 'about'), ('/disclaimer/', 'Disclaimer', 'disclaimer'), ('/privacy/', 'Privacy', 'privacy')]),
]


def _links(items, cur):
    return ''.join(f'<a href="{h}"{" aria-current=\"page\"" if k == cur else ""}>{t}</a>' for h, t, k in items)


def nav_html(cur=''):
    desk = ''.join(f'<details class="dd"><summary>{g}</summary><div class="ddp">{_links(it, cur)}</div></details>' for g, it in GROUPS)
    phone = ''.join(f'<p class="mg">{g}</p>{_links(it, cur)}' for g, it in GROUPS)
    menu_icon = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
    return (f'<nav class="topnav" aria-label="Site">{desk}</nav>'
            f'<details class="dd mnav"><summary aria-label="Menu">{menu_icon}</summary><div class="ddp">{phone}</div></details>'
            '<script src="/nav.js" defer></script>')


NAV_CSS = """.topnav{display:flex;gap:2px;font-size:14px}
.dd{position:relative}
.dd>summary{list-style:none;cursor:pointer;padding:5px 10px;border-radius:999px;color:var(--ink);white-space:nowrap;user-select:none}
.dd>summary::-webkit-details-marker{display:none}
.topnav .dd>summary::after{content:"";display:inline-block;width:6px;height:6px;margin-left:7px;border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;transform:translateY(-3px) rotate(45deg);opacity:.6}
.dd>summary:hover,.dd[open]>summary{background:color-mix(in srgb,var(--ink) 8%,transparent)}
.dd>summary:focus-visible{outline:2px solid #ff4f00;outline-offset:1px}
.ddp{position:absolute;right:0;top:calc(100% + 6px);min-width:190px;background:var(--panel,#fff);border:1px solid var(--rule);border-radius:8px;box-shadow:0 6px 22px rgba(0,0,0,.14);padding:5px;z-index:60;display:flex;flex-direction:column}
.topnav .ddp{left:0;right:auto}
.ddp a{padding:9px 12px;border-radius:5px;color:var(--ink);text-decoration:none;font-size:14px;white-space:nowrap}
.ddp a:hover{background:color-mix(in srgb,var(--ink) 7%,transparent)}
.ddp a[aria-current=page]{font-weight:600}
.ddp a[aria-current=page]::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#ff4f00;margin:0 8px 2px -2px}
.mnav{display:none}
.mnav>summary{display:grid;place-items:center;width:38px;height:36px;padding:0;border-radius:8px}
.mnav .ddp{min-width:230px;max-height:calc(100vh - 70px);overflow:auto}
.mg{margin:8px 12px 2px;font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
@media(max-width:700px){.topnav{display:none}.mnav{display:block}}
html.embed .topnav,html.embed .mnav{display:none!important}
"""

NAV_JS = """/* site menu: one dropdown open at a time; outside click or Escape closes; remember the region chosen */
(function () {
  var dd = [].slice.call(document.querySelectorAll('details.dd'));
  dd.forEach(function (d) { d.addEventListener('toggle', function () { if (d.open) dd.forEach(function (o) { if (o !== d) o.open = false; }); }); });
  document.addEventListener('click', function (e) { dd.forEach(function (d) { if (d.open && !d.contains(e.target)) d.open = false; }); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') dd.forEach(function (d) { if (d.open) { d.open = false; d.querySelector('summary').focus(); } }); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('details.dd a[href]'); if (!a) return;
    var r = a.getAttribute('href').split('/').filter(Boolean)[0];
    if (r === 'europe' || r === 'north-america') { try { localStorage.setItem('region', r); } catch (_) {} }
  });
})();
"""

REGIONS_NAV = '<nav class="regions" aria-label="Regions"><a href="/europe/"{e}>Europe</a><a href="/north-america/"{n}>North America</a></nav>'


def apply(site):
    """draft build: put the menu on the region pages (in place of the region buttons), add footer links, write /nav.js
    and list the new pages in the sitemap. City pages, lists and the About/Disclaimer/Privacy pages get the menu from
    make_cities.py / make_pages.py when NAV_DRAFT=1."""
    cur = ' aria-current="page"'
    for reg, e, nn in (('europe', cur, ''), ('north-america', '', cur)):
        for root, _, files in os.walk(os.path.join(site, reg)):
            if 'cities' in root.split(os.sep) or 'index.html' not in files: continue
            p = os.path.join(root, 'index.html'); s = open(p, encoding='utf8').read()
            old = REGIONS_NAV.format(e=e, n=nn)
            if old not in s: continue
            s = s.replace(old, nav_html(reg)).replace('</head>', '<style>' + NAV_CSS + '</style></head>', 1)
            s = s.replace('<p class="own">© 2026 airatlas.cc</p>', '<p class="own">© 2026 airatlas.cc' + FOOT_LINKS + '</p>', 1)
            open(p, 'w', encoding='utf8').write(s)
    open(os.path.join(site, 'nav.js'), 'w').write(NAV_JS)
    sm = os.path.join(site, 'sitemap.xml'); t = open(sm, encoding='utf8').read()
    if '/about/' not in t:
        t = t.replace('<!-- cities -->', ''.join(f'<url><loc>https://airatlas.cc/{k}/</loc></url>\n' for k in ('about', 'disclaimer', 'privacy')) + '<!-- cities -->', 1)
        open(sm, 'w', encoding='utf8').write(t)


if __name__ == '__main__':
    if NAV_ON: apply(sys.argv[1]); print('menu applied (draft build)')
    else: print('NAV_DRAFT not set: live build, menu left out')
