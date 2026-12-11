"""The site menu in the top bar, shared by every page (region pages, city pages, city lists, the About pages).

Left-aligned, just after the logo (the language picker stays on the right). Desktop: three dropdowns (Regions, Cities, About), each link with a short
line under it. Phones (< 760 px): one menu button that opens the same links as a full-width sheet.
Built from <details> so it works without script; /nav.js closes the others, closes on outside click or Escape, moves
between links with the arrow keys and remembers the region chosen (as the old region buttons did).
    from nav import nav_html, NAV_CSS
    nav_html(cur)   cur: a region slug ('europe'), '<region>/cities', 'cities', or a page key from PAGES ('about', ...)
A preview region (make_cities.REGIONS[...]['index'] False) is listed only on its own pages, so it stays unlisted."""

import os, sys
NAV_ON = os.environ.get('NAV_DRAFT') == '1'   # the menu is a draft (Dec 2026): on only for builds made with NAV_DRAFT=1

REGIONS = [   # slug, name, line under it, listed (False: preview, shown only on its own pages)
    ('europe', 'Europe', 'Since 1990 · 41 countries', True),
    ('north-america', 'North America', 'Since 1990 · Canada, US, Mexico', True),
    ('east-asia', 'East Asia', 'Preview · since 2005', False),
]
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'site')


def _count(slug, _c={}):
    """cities on a region's map (its meta.json), for the line under each city list"""
    if slug not in _c:
        try:
            import json; _c[slug] = len(json.load(open(os.path.join(SITE, slug, 'meta.json')))['cities'])
        except Exception: _c[slug] = 0
    return _c[slug]
PAGES = [   # key, menu label, line under it; the second group is set smaller
    ('about', 'About Air Atlas', 'What it is and who it is for'),
    ('methods', 'How the maps are made', 'Satellites, models and monitors'),
    ('sources', 'Data sources', 'Every dataset, with its licence'),
    ('faq', 'Questions', 'Ozone, accuracy, reusing the maps'),
    ('contact', 'Contact', 'info@airatlas.cc'),
]
LEGAL = [('disclaimer', 'Disclaimer'), ('privacy', 'Privacy')]
CONTACT = 'info@airatlas.cc'
FOOT_LINKS = (' · <a href="/about/">About</a> · <a href="/methods/">Methods</a> · <a href="/sources/">Data sources</a>'
              ' · <a href="/contact/">Contact</a> · <a href="/disclaimer/">Disclaimer</a> · <a href="/privacy/">Privacy</a>')


def _a(href, title, sub, on):
    cur = ' aria-current="page"' if on else ''
    s = f'<small>{sub}</small>' if sub else ''
    return f'<a href="{href}"{cur}><span>{title}</span>{s}</a>'


def _groups(cur):
    reg = cur.split('/')[0]
    regs = [r for r in REGIONS if r[3] or r[0] == reg]
    def n(r): return f'{_count(r)} cities' if _count(r) else ''
    total = sum(_count(r[0]) for r in REGIONS if r[3])
    return [
        ('Regions', ''.join(_a(f'/{s}/', t, sub, cur == s) for s, t, sub, _ in regs)),
        ('Cities', _a('/cities/', 'All cities', f'{total} cities, A–Z, with downloads' if total else 'A–Z, with downloads', cur == 'cities')
         + '<hr>' + ''.join(_a(f'/{s}/cities/', t, n(s), cur == f'{s}/cities') for s, t, _, _ in regs)),
        ('About', ''.join(_a(f'/{k}/', t, sub, cur == k) for k, t, sub in PAGES)
         + '<p class="ddl">' + ''.join(f'<a href="/{k}/"{" aria-current=\"page\"" if cur == k else ""}>{t}</a>' for k, t in LEGAL) + '</p>'),
    ]


def nav_html(cur=''):
    G = _groups(cur)
    on = {'Regions': cur.split('/')[0] in [r[0] for r in REGIONS] and '/' not in cur,
          'Cities': cur == 'cities' or cur.endswith('/cities'),
          'About': cur in [p[0] for p in PAGES] + [l[0] for l in LEGAL]}
    desk = ''.join(f'<details class="dd"><summary{" class=\"on\"" if on[g] else ""}>{g}</summary><div class="ddp">{body}</div></details>' for g, body in G)
    phone = ''.join(f'<section><p class="mg">{g}</p>{body}</section>' for g, body in G)
    icon = ('<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round">'
            '<path class="i1" d="M4 7h16"/><path class="i2" d="M4 12h16"/><path class="i3" d="M4 17h16"/></svg>')
    return (f'<nav class="topnav" aria-label="Site">{desk}</nav>'
            f'<details class="dd mnav"><summary aria-label="Menu">{icon}<span>Menu</span></summary><div class="ddp">{phone}</div></details>'
            '<script src="/nav.js" defer></script>')


NAV_CSS = """.sbw{justify-content:flex-start}.sbr{flex:1}.sbr>.lang{margin-left:auto}
.topnav{display:flex;align-items:center;gap:2px;font-size:14px;margin:0 auto 0 2px;padding-left:12px;border-left:1px solid var(--rule)}
.topnav .ddp{left:0;right:auto}
.dd{position:relative}
.dd>summary{list-style:none;cursor:pointer;padding:6px 10px 6px 12px;border-radius:999px;color:var(--mute);white-space:nowrap;user-select:none;display:flex;align-items:center;line-height:1.3}
.dd>summary::-webkit-details-marker{display:none}
.dd>summary.on{color:var(--ink);font-weight:500}
.topnav .dd>summary::after{content:"";width:5px;height:5px;margin:0 0 0 7px;border-right:1.5px solid currentColor;border-bottom:1.5px solid currentColor;transform:translateY(-2px) rotate(45deg);opacity:.55;transition:transform .15s}
.topnav .dd[open]>summary::after{transform:translateY(1px) rotate(225deg)}
.dd>summary:hover,.dd[open]>summary{color:var(--ink);background:color-mix(in srgb,var(--ink) 7%,transparent)}
.dd>summary:focus-visible{outline:2px solid #ff4f00;outline-offset:1px}
.ddp{position:absolute;right:0;top:calc(100% + 8px);min-width:244px;background:var(--panel,#fff);border:1px solid var(--rule);border-radius:10px;box-shadow:0 10px 30px rgba(0,0,0,.13),0 1px 3px rgba(0,0,0,.06);padding:6px;z-index:60;display:flex;flex-direction:column}
.dd[open]>.ddp{animation:ddin .14s ease-out}
@keyframes ddin{from{opacity:0;transform:translateY(-4px)}}
@media(prefers-reduced-motion:reduce){.dd[open]>.ddp{animation:none}.topnav .dd>summary::after{transition:none}}
.ddp a{display:flex;flex-direction:column;gap:1px;padding:8px 12px;border-radius:6px;color:var(--ink);text-decoration:none;font-size:14.5px;line-height:1.3;white-space:nowrap}
.ddp a small{font-size:12.5px;color:var(--mute)}
.ddp a:hover,.ddp a:focus-visible{background:color-mix(in srgb,var(--ink) 6%,transparent);outline:none}
.ddp a:focus-visible{box-shadow:inset 0 0 0 2px #ff4f00}
.ddp a[aria-current=page]>span{font-weight:600}
.ddp a[aria-current=page]>span::after{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#ff4f00;margin:0 0 2px 8px}
.ddp hr{border:0;border-top:1px solid var(--rule);margin:5px 6px}
.ddp .ddl{display:flex;gap:2px;margin:5px 0 0;padding:5px 0 0;border-top:1px solid var(--rule)}
.ddp .ddl a{font-size:13px;color:var(--mute);padding:6px 12px}
.ddp .ddl a[aria-current=page]{color:var(--ink);font-weight:600}
.mnav{display:none}
.mnav>summary{gap:7px;padding:6px 12px 6px 10px;border:1px solid var(--rule);color:var(--ink);font-size:14px}
.mnav[open] .i1{transform:translate(4.5px,-1.5px) rotate(45deg);transform-origin:4px 7px}.mnav[open] .i2{opacity:0}.mnav[open] .i3{transform:translate(4.5px,1.5px) rotate(-45deg);transform-origin:4px 17px}
.mnav svg path{transition:transform .15s,opacity .15s}
.mnav[open]::before{content:"";position:fixed;inset:50px 0 0;background:rgba(0,0,0,.28);z-index:59;animation:ddin .14s ease-out}
.mnav>.ddp{position:fixed;left:8px;right:8px;top:54px;min-width:0;max-height:calc(100dvh - 66px);overflow:auto;padding:4px 6px 8px}
.mnav section+section{border-top:1px solid var(--rule)}
.mnav .ddp a{white-space:normal;padding:8px 10px}
.mnav .ddp hr{display:none}
.mg{margin:12px 10px 4px;font-size:11.5px;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--mute)}
@media(max-width:760px){.topnav{display:none}.mnav{display:block;margin-left:auto}.sbr>.lang{margin-left:0}}
@media(max-width:380px){.mnav>summary span{display:none}.mnav>summary{padding:6px 8px}}
html.embed .topnav,html.embed .mnav{display:none!important}
"""

NAV_JS = """/* site menu: one dropdown open at a time; outside click or Escape closes; arrow keys move between links;
   remember the region chosen */
(function () {
  var dd = [].slice.call(document.querySelectorAll('details.dd'));
  function shut(except) { dd.forEach(function (o) { if (o !== except) o.open = false; }); }
  dd.forEach(function (d) {
    d.addEventListener('toggle', function () { if (d.open) shut(d); });
    d.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
      var links = [].slice.call(d.querySelectorAll('.ddp a')); if (!links.length) return;
      e.preventDefault(); if (!d.open) d.open = true;
      var i = links.indexOf(document.activeElement);
      i = i < 0 ? (e.key === 'ArrowDown' ? 0 : links.length - 1) : (i + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links[i].focus();
    });
  });
  document.addEventListener('click', function (e) { dd.forEach(function (d) { if (d.open && (!d.contains(e.target) || e.target === d)) d.open = false; }); });   // e.target === d: the dimmed backdrop behind the phone menu
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') dd.forEach(function (d) { if (d.open) { d.open = false; d.querySelector('summary').focus(); } });
  });
  document.addEventListener('focusin', function (e) { dd.forEach(function (d) { if (d.open && !d.contains(e.target)) d.open = false; }); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('details.dd a[href]'); if (!a) return;
    var r = a.getAttribute('href').split('/').filter(Boolean);
    if (r.length === 1 && (r[0] === 'europe' || r[0] === 'north-america')) { try { localStorage.setItem('region', r[0]); } catch (_) {} }
  });
})();
"""


def apply(site):
    """draft build: put the menu on the region pages (in place of the region buttons), add footer links, write /nav.js.
    City pages, city lists and the About pages get the menu from make_cities.py / make_pages.py when NAV_DRAFT=1."""
    import re
    for reg, _, _, _ in REGIONS:
        for root, _, files in os.walk(os.path.join(site, reg)):
            if 'cities' in root.split(os.sep) or 'index.html' not in files: continue
            p = os.path.join(root, 'index.html'); s = open(p, encoding='utf8').read()
            if '<nav class="topnav"' in s:   # built before: swap in the current menu and styles
                s2 = re.sub(r'<nav class="topnav".*?<script src="/nav.js" defer></script>', lambda m: nav_html(reg), s, count=1, flags=re.S)
                s2 = re.sub(r'<style id="navcss">.*?</style>', lambda m: '<style id="navcss">' + NAV_CSS + '.regions{display:none!important}</style>', s2, count=1, flags=re.S)
                if s2 != s: open(p, 'w', encoding='utf8').write(s2)
                continue
            s2 = s.replace('<nav class="regions" aria-label="Regions">', nav_html(reg) + '<nav class="regions" aria-label="Regions">', 1)   # kept, hidden: make_region.py swaps it
            if s2 == s: continue
            s = s2.replace('</head>', '<style id="navcss">' + NAV_CSS + '.regions{display:none!important}</style></head>', 1)
            s = s.replace('<p class="own">© 2026 airatlas.cc</p>', '<p class="own">© 2026 airatlas.cc' + FOOT_LINKS + '</p>', 1)
            open(p, 'w', encoding='utf8').write(s)
    open(os.path.join(site, 'nav.js'), 'w').write(NAV_JS)


if __name__ == '__main__':
    if NAV_ON: apply(sys.argv[1]); print('menu applied (draft build)')
    else: print('NAV_DRAFT not set: live build, menu left out')
