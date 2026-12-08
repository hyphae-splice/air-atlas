"""About, Disclaimer and Privacy pages, in the city pages' template (header with the site menu, footer links).
    python3 tools/make_pages.py site   ->  site/about/, site/disclaimer/, site/privacy/
Keep the privacy page in step with what the site actually does (storage, outside services, analytics)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cities as mc

SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site')
CONTACT = 'alex@airatlas.cc'
REPO = 'https://github.com/hyphae-splice/air-atlas'
UPDATED = '8 December 2026'

PAGES = {
'about': ('About and methods - Air Atlas', 'What Air Atlas shows, how the maps are made, and where the data come from.', 'About and methods', f'''
<h1>About and methods</h1>
<p class="lead">Air Atlas maps the air people have breathed since 1990: fine particles (PM2.5), nitrogen dioxide (NO₂), PM10, ozone and sulphur dioxide, year by year, for Europe and North America, with the health toll and a five-day forecast.</p>
<h2>How the maps are made</h2>
<p>Each yearly map starts from a satellite-based or model estimate covering the whole region. It is then corrected towards the official monitoring stations: near a monitor the map follows what was measured, far from monitors it keeps the satellite or model pattern. How much to trust each was chosen by leaving groups of monitors out and checking how well the map predicts them; those held-out errors are published with the method.</p>
<ul>
<li><b>Monitors:</b> the European Environment Agency, national agencies (for example UK-AIR, EPA Ireland, US EPA, Environment and Climate Change Canada, Mexico's SINAICA), and OpenAQ.</li>
<li><b>Satellite and model maps:</b> the Atmospheric Composition Analysis Group (PM2.5, NO₂), EMEP and the Copernicus Atmosphere Monitoring Service (CAMS).</li>
<li><b>Health toll:</b> the World Health Organization's 2021 guidelines, published risk estimates for long-term exposure, population grids (GHSL) and national death rates. These are population averages, not predictions for any one person.</li>
<li><b>Forecast:</b> CAMS, through Open-Meteo.</li>
</ul>
<p>Every source, with its licence, is listed at the foot of each map page. The full method, including the checks against monitors and what each year is based on, is in <a href="{REPO}/blob/main/docs/METHODS.md">METHODS.md</a>, and all the code is on <a href="{REPO}">GitHub</a>.</p>
<h2>Using the maps and data</h2>
<p>Maps and data made by this project are free to reuse under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>: please credit “Air Atlas (airatlas.cc)”. The code is MIT licensed. Source data keep their own licences. Each city page has a CSV download.</p>
<h2>Contact</h2>
<p>Corrections, questions and ideas: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
'''),
'disclaimer': ('Disclaimer - Air Atlas', 'The limits of the maps, health estimates and forecasts on Air Atlas.', 'Disclaimer', f'''
<h1>Disclaimer</h1>
<p class="lead">Air Atlas is an information resource. It is not an official source of air quality information, and it is not medical, legal or professional advice.</p>
<h2>Estimates, not measurements</h2>
<p>The maps are estimates built from satellites, models and monitors. They can be wrong, particularly far from monitors, at street level, in early years, and in places with few measurements. City values are averages over an area and may differ from what an official monitor in that city reports. Each map page says what each year is based on and how large the typical error is.</p>
<h2>Health figures</h2>
<p>Life expectancy and early-death figures are statistical estimates for whole populations, using published risk estimates. They do not describe the risk to any individual. If you have concerns about your health, talk to a doctor.</p>
<h2>Forecasts and alerts</h2>
<p>The forecast comes from a computer model and can be wrong. For official alerts and advice on what to do on high-pollution days, follow your national or local authority.</p>
<h2>Sources and links</h2>
<p>Air Atlas uses data from the organisations listed on each map page; they are not responsible for how the data are combined or presented here, and Air Atlas is not affiliated with them. Links to other websites are provided for convenience; we do not control their content.</p>
<h2>No warranty</h2>
<p>The site and its data are provided “as is”, without warranty of any kind. To the extent the law allows, Air Atlas accepts no liability for any loss arising from their use. Decisions with legal, financial or health consequences should rest on official data and professional advice.</p>
<p class="upd">Last updated {UPDATED}. Questions: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
'''),
'privacy': ('Privacy - Air Atlas', 'What Air Atlas stores and which outside services your browser contacts.', 'Privacy', f'''
<h1>Privacy</h1>
<p class="lead">Air Atlas has no accounts, no adverts, no cookies and no analytics or tracking scripts. This page lists everything that does involve your data.</p>
<h2>Saved in your browser</h2>
<p>Three settings are kept in your browser's local storage so the site remembers them next time: the region you last chose, your language, and the map background (satellite photos or plain map). They never leave your device, and you can clear them at any time in your browser settings.</p>
<h2>Services your browser contacts</h2>
<ul>
<li><b>Cloudflare</b> hosts the site and the map images (airatlas.cc and img.airatlas.cc). Like any web host, it processes your IP address and browser details to deliver pages and protect the site from abuse, and keeps short-lived technical logs.</li>
<li><b>CARTO</b> supplies the background map and place-name tiles; your browser requests them directly, so CARTO sees your IP address.</li>
<li><b>Photon (komoot)</b>: when you search for a place on a map page, the text you type is sent to Photon to find it. Nothing is sent unless you search.</li>
</ul>
<h2>Email</h2>
<p>If you write to us, we use your email only to reply, and do not share it.</p>
<h2>Who runs the site</h2>
<p>Air Atlas is run by Alex Gibson in the United Kingdom, who is responsible for this site's handling of personal data under UK data protection law. To ask about or exercise your rights, write to <a href="mailto:{CONTACT}">{CONTACT}</a>. You can also complain to the Information Commissioner's Office (ico.org.uk).</p>
<p class="upd">Last updated {UPDATED}. If anything changes, for example if we add analytics, this page will say so first.</p>
'''),
}
CSS = '<style>.doc{max-width:72ch;margin:0 auto;padding:28px max(3vw,14px) 40px}.doc h1{font-size:clamp(30px,4vw,44px);letter-spacing:-.02em;margin:8px 0 14px}.doc h2{font-size:19px;margin:28px 0 8px}.doc p,.doc li{line-height:1.6}.doc .lead{font-size:18px;color:var(--ink)}.doc .upd{color:var(--mute);font-size:14px;margin-top:30px}.doc ul{padding-left:20px}.doc li{margin:6px 0}</style>'

if not mc.NAV_ON: sys.exit("make_pages.py is part of the draft menu: run with NAV_DRAFT=1")
for key, (title, desc, crumb, body) in PAGES.items():
    d = os.path.join(SITE, key); os.makedirs(d, exist_ok=True)
    ld = {'@context': 'https://schema.org', '@type': 'WebPage', 'name': title, 'url': f'https://airatlas.cc/{key}/'}
    html = mc.page(title, desc, f'https://airatlas.cc/{key}/', CSS + f'<div class="doc">{body}</div>', True, crumb, 1, ld, cur=key)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf8').write(html)
    print('wrote', key)
