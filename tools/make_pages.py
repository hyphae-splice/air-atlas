"""The About pages (About, How the maps are made, Data sources, Questions, Contact, Disclaimer, Privacy), in the city
pages' template (header with the site menu, footer links).
    NAV_DRAFT=1 python3 tools/make_pages.py site   ->  site/about/, site/methods/, site/sources/, ...
The Data sources page is read from the source lists at the foot of the listed region pages, so it stays in step.
Keep the privacy page in step with what the site actually does (storage, outside services, analytics, email)."""
import html as H, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cities as mc
from nav import CONTACT, REGIONS

SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'site')
REPO = 'https://github.com/hyphae-splice/air-atlas'
UPDATED = '11 December 2026'
MAIL = f'<a href="mailto:{CONTACT}">{CONTACT}</a>'


def sources_body():
    """the 'Data, sources and code' list and licences from each listed region page's footer"""
    out = []
    for slug, name, _, listed in REGIONS:
        p = os.path.join(SITE, slug, 'index.html')
        if not listed or not os.path.exists(p): continue
        s = open(p, encoding='utf8').read()
        f = s[s.find('<footer'):s.find('</footer>')]
        links = re.findall(r'<a [^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', f.split('Licences')[0])
        lic = re.search(r'(Licences\..*?)</p>', f, re.S)
        lis = ''.join(f'<li><a href="{H.escape(u)}">{re.sub(r"<[^>]+>", "", t)}</a></li>' for u, t in links if 'github.com/hyphae-splice' not in u)
        out.append(f'<h2>{name}</h2><ul class="cols">{lis}</ul>' + (f'<p class="lic">{lic.group(1)}</p>' if lic else ''))
    return ''.join(out)


PAGES = {
'about': ('About Air Atlas', 'What Air Atlas is, what it shows and how to use it.', 'About', f'''
<h1>About Air Atlas</h1>
<p class="lead">Air Atlas maps the air people have breathed since 1990: fine particles (PM2.5), nitrogen dioxide (NO₂), PM10, ozone and sulphur dioxide, year by year, with the health toll and a five-day forecast.</p>
<h2>What you can do here</h2>
<ul>
<li><b>Watch the air change.</b> Play every year from 1990 on the <a href="/europe/">Europe</a> and <a href="/north-america/">North America</a> maps, or compare two years side by side.</li>
<li><b>Look up a city.</b> Every city has its own page with each pollutant since 1990, the WHO guidelines, the policies that changed it and a CSV download. Start from <a href="/cities/">all cities</a>.</li>
<li><b>Check the next few days.</b> The forecast shows the air quality index for the next five days, checked each morning against the latest monitor readings.</li>
<li><b>See the health toll.</b> Estimates of early deaths and life expectancy lost, by country and region.</li>
</ul>
<h2>Independent and open</h2>
<p>Air Atlas is an independent project. It is not an official source and is not affiliated with the agencies whose data it uses. Everything is free to use: the maps and data under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> (please credit “Air Atlas (airatlas.cc)”) and the code, on <a href="{REPO}">GitHub</a>, under the MIT licence.</p>
<p>How the maps are built is set out in <a href="/methods/">How the maps are made</a>, every dataset is listed in <a href="/sources/">Data sources</a>, and common questions are answered in <a href="/faq/">Questions</a>.</p>
<h2>Get in touch</h2>
<p>Corrections, questions and ideas are welcome: {MAIL}.</p>
'''),
'methods': ('How the maps are made', 'How Air Atlas builds its yearly air pollution maps from satellites, models and monitoring stations, and how accurate they are.', 'How the maps are made', f'''
<h1>How the maps are made</h1>
<p class="lead">Each yearly map starts from a satellite-based or model estimate covering the whole region, and is then corrected towards the official monitoring stations.</p>
<h2>Three ingredients</h2>
<ul>
<li><b>Satellite-based maps</b> of PM2.5 and NO₂ from the Atmospheric Composition Analysis Group give the pattern everywhere, including where there are no monitors.</li>
<li><b>Chemistry models</b> (EMEP for Europe, CAMS) fill the years and pollutants the satellites do not cover, such as the 1990s, ozone and SO₂.</li>
<li><b>Monitoring stations</b> from national agencies, the European Environment Agency, the US EPA and OpenAQ show what was actually measured.</li>
</ul>
<h2>Blending them</h2>
<p>Near a monitor, the map follows what was measured; far from monitors, it keeps the satellite or model pattern. How quickly it hands over from one to the other was chosen by leaving whole groups of monitors out, rebuilding the map without them, and checking how well it predicts what they measured.</p>
<h2>How accurate it is</h2>
<p>Those held-out checks are the accuracy figures. In Europe, for 2013–2023, the typical error at monitors left out of the fit is about ±1.6 µg/m³ for PM2.5 and ±4.2 µg/m³ for NO₂. Errors are larger far from monitors, in the 1990s, for SO₂ (dominated by a few large sources) and for the latest year, which is built before the satellite maps for it are published. Each map page says what every year is based on.</p>
<h2>Health estimates</h2>
<p>Early deaths are estimated from the WHO 2021 guidelines, published risk estimates for long-term exposure, population grids (GHSL) and national and regional death rates. Life expectancy lost uses the Air Quality Life Index estimate of about 0.1 years per µg/m³ of PM2.5 above the WHO guideline. These describe whole populations, not any one person.</p>
<h2>Forecast</h2>
<p>The five-day forecast comes from the Copernicus Atmosphere Monitoring Service (CAMS). Each morning it is compared with the latest monitor readings and nudged towards them where it is running high or low.</p>
<h2>The full method</h2>
<p>Every step, test and table is in <a href="{REPO}/blob/main/docs/METHODS.md">METHODS.md</a>, and all of the code is on <a href="{REPO}">GitHub</a>.</p>
'''),
'sources': ('Data sources', 'Every dataset behind the Air Atlas maps, with its licence.', 'Data sources', None),
'faq': ('Questions', 'Answers to common questions about the Air Atlas maps: ozone, accuracy, city values, early years and reuse.', 'Questions', f'''
<h1>Questions</h1>
<details open><summary>Why is ozone shown for the summer peak season, and the others as an annual mean?</summary>
<p>That is how the WHO measures long-term exposure to each. Ozone is not emitted directly: it forms from other pollutants in sunshine, so it builds up in summer and falls away in winter. A yearly average would mix the summer highs with winter lows and hide the exposure that matters for health. The WHO 2021 guideline for ozone is therefore the average of the daily highest 8-hour levels over the six warmest months in a row: 60 µg/m³. PM2.5, PM10 and NO₂ have annual-mean guidelines (5, 15 and 10 µg/m³). SO₂ has only a 24-hour guideline, so the maps show its annual mean to compare like with like.</p></details>
<details><summary>Why does my city’s value differ from the official monitor?</summary>
<p>A city value is an average over the area around the city, while a monitor measures one spot. Monitors beside busy roads read higher than the city as a whole, especially for NO₂; a monitor in a park reads lower. The maps are also estimates, so they can be off where monitors are few.</p></details>
<details><summary>How accurate are the maps?</summary>
<p>They were tested by leaving groups of monitors out and predicting them. In Europe, for 2013–2023, the typical error is about ±1.6 µg/m³ for PM2.5 and ±4.2 µg/m³ for NO₂. See <a href="/methods/">How the maps are made</a> for where the maps are weaker.</p></details>
<details><summary>Why do the early years look smoother?</summary>
<p>Before satellite data, the maps are built from chemistry models and the monitors of the time (for North America, PM2.5 before satellites comes from a published reconstruction, Meng et al. 2019). Models are coarser than satellite maps, so the 1990s show less local detail. The year label on each map says what it is based on.</p></details>
<details><summary>What does “life expectancy lost” mean?</summary>
<p>It is how much longer people would live, on average, if PM2.5 met the WHO guideline of 5 µg/m³, using the Air Quality Life Index estimate of about 0.1 years per µg/m³ above it. It is an average over a whole population, not a prediction for any person.</p></details>
<details><summary>How often is the forecast updated?</summary>
<p>Every morning. It covers the next five days and is checked against the latest monitor readings.</p></details>
<details><summary>Can I use the maps and data?</summary>
<p>Yes. Maps and data made by this project are free to reuse under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>; please credit “Air Atlas (airatlas.cc)”. Each city page and city list has a CSV download, and the code is MIT licensed. Source data keep their own licences, listed in <a href="/sources/">Data sources</a>.</p></details>
<details><summary>Something looks wrong. How do I tell you?</summary>
<p>Write to {MAIL} with the place, pollutant and year, or open an issue on <a href="{REPO}/issues">GitHub</a>.</p></details>
'''),
'contact': ('Contact', 'How to contact Air Atlas.', 'Contact', f'''
<h1>Contact</h1>
<p class="lead">Write to {MAIL}.</p>
<p>We welcome:</p>
<ul>
<li><b>Corrections:</b> a value that looks wrong, a missing city or a broken link. The place, pollutant and year help.</li>
<li><b>Data:</b> monitoring records we could add, especially for places and years the maps cover thinly.</li>
<li><b>Press and reuse:</b> questions about using the maps or figures. They are free to reuse with credit (see <a href="/faq/">Questions</a>).</li>
<li><b>Ideas</b> for the site.</li>
</ul>
<p>Technical issues and suggestions can also go on <a href="{REPO}/issues">GitHub</a>.</p>
<p class="upd">Air Atlas is an information resource, not an emergency or health service. For advice on a high-pollution day, follow your national or local authority.</p>
'''),
'disclaimer': ('Disclaimer', 'The limits of the maps, health estimates and forecasts on Air Atlas.', 'Disclaimer', f'''
<h1>Disclaimer</h1>
<p class="lead">Air Atlas is an information resource. It is not an official source of air quality information, and it is not medical, legal or professional advice.</p>
<h2>Estimates, not measurements</h2>
<p>The maps are estimates built from satellites, models and monitors. They can be wrong, particularly far from monitors, at street level, in early years, and in places with few measurements. City values are averages over an area and may differ from what an official monitor in that city reports. Each map page says what each year is based on and how large the typical error is.</p>
<h2>Health figures</h2>
<p>Life expectancy and early-death figures are statistical estimates for whole populations, using published risk estimates. They do not describe the risk to any individual. If you have concerns about your health, talk to a doctor.</p>
<h2>Forecasts and alerts</h2>
<p>The forecast comes from a computer model and can be wrong. For official alerts and advice on what to do on high-pollution days, follow your national or local authority.</p>
<h2>Sources and links</h2>
<p>Air Atlas uses data from the organisations listed in <a href="/sources/">Data sources</a>; they are not responsible for how the data are combined or presented here, and Air Atlas is not affiliated with them. Links to other websites are provided for convenience; we do not control their content.</p>
<h2>No warranty</h2>
<p>The site and its data are provided “as is”, without warranty of any kind. To the extent the law allows, Air Atlas accepts no liability for any loss arising from their use. Decisions with legal, financial or health consequences should rest on official data and professional advice.</p>
<p class="upd">Last updated {UPDATED}. Questions: {MAIL}.</p>
'''),
'privacy': ('Privacy', 'What Air Atlas stores and which outside services your browser contacts.', 'Privacy', f'''
<h1>Privacy</h1>
<p class="lead">Air Atlas has no accounts, no adverts and no cookies, and doesn’t track you across websites. This page lists everything that does involve your data.</p>
<h2>Saved in your browser</h2>
<p>Three settings are kept in your browser’s local storage so the site remembers them next time: the region you last chose, your language, and the map background (satellite photos or plain map). They never leave your device, and you can clear them at any time in your browser settings.</p>
<h2>Services your browser contacts</h2>
<ul>
<li><b>Cloudflare</b> hosts the site and the map images (airatlas.cc and img.airatlas.cc). Like any web host, it processes your IP address and browser details to deliver pages and protect the site from abuse, and keeps short-lived technical logs.</li>
<li><b>CARTO</b> supplies the background map and place-name tiles; your browser requests them directly, so CARTO sees your IP address.</li>
<li><b>Cloudflare Web Analytics</b> counts visits to see which pages are used and how fast they load. A small script reports the page address, the page you came from, your browser and device type, your country and loading times. It sets no cookies, stores nothing on your device and doesn’t follow you to other sites; your IP address is used to find the country and isn’t kept.</li>
<li><b>Photon (komoot)</b>: when you search for a place on a map page, the text you type is sent to Photon to find it. Nothing is sent unless you search.</li>
</ul>
<h2>Email</h2>
<p>Mail to {CONTACT} is passed on by Cloudflare Email Routing to a mailbox hosted by Google. We use your email only to reply, keep it no longer than needed for that, and do not share it.</p>
<h2>Who is responsible</h2>
<p>Air Atlas is an independent project run from the United Kingdom. Its operator is responsible for how this site handles personal data under UK data protection law. To ask about or exercise your rights, write to {MAIL}. You can also complain to the Information Commissioner’s Office (ico.org.uk).</p>
<p class="upd">Last updated {UPDATED}. If anything changes, this page will say so first.</p>
'''),
}
CSS = ('<style>.doc{max-width:72ch;margin:0 auto;padding:10px max(3vw,14px) 48px}.doc h1{font-size:clamp(30px,4vw,44px);letter-spacing:-.02em;margin:14px 0 14px}'
       '.doc h2{font-size:19px;margin:30px 0 8px}.doc p,.doc li{line-height:1.6}.doc .lead{font-size:18px;color:var(--ink)}.doc .upd{color:var(--mute);font-size:14px;margin-top:30px}'
       '.doc ul{padding-left:20px}.doc li{margin:6px 0}.doc ul.cols{columns:2 230px;column-gap:28px;padding-left:18px}.doc ul.cols li{break-inside:avoid;margin:0 0 6px}'
       '.doc .lic{font-size:14px;color:var(--mute);line-height:1.55}'
       '.doc details{border-top:1px solid var(--rule);padding:4px 0}.doc details:last-of-type{border-bottom:1px solid var(--rule)}'
       '.doc summary{cursor:pointer;font-weight:600;font-size:16.5px;padding:12px 28px 12px 0;list-style:none;position:relative;line-height:1.4}.doc summary::-webkit-details-marker{display:none}'
       '.doc summary::after{content:"+";position:absolute;right:4px;top:10px;font-weight:400;font-size:20px;color:var(--mute)}.doc details[open] summary::after{content:"−"}'
       '.doc details p{margin:0 0 14px}.doc summary:focus-visible{outline:2px solid #ff4f00;outline-offset:2px;border-radius:4px}</style>')

if not mc.NAV_ON: sys.exit("make_pages.py is part of the draft menu: run with NAV_DRAFT=1")
for key, (title, desc, crumb, body) in PAGES.items():
    if body is None: body = f'<h1>{title}</h1><p class="lead">Every dataset behind the maps, with its licence. Each map page lists its own at the foot.</p>' + sources_body()
    d = os.path.join(SITE, key); os.makedirs(d, exist_ok=True)
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage' if key == 'faq' else 'WebPage', 'name': f'{title} - Air Atlas', 'url': f'https://airatlas.cc/{key}/'}
    if key == 'faq':
        ld['mainEntity'] = [{'@type': 'Question', 'name': H.unescape(q), 'acceptedAnswer': {'@type': 'Answer', 'text': H.unescape(re.sub(r'<[^>]+>', '', a))}}
                            for q, a in re.findall(r'<summary>(.*?)</summary>\s*<p>(.*?)</p>', body, re.S)]
    html = mc.page(f'{title} - Air Atlas', desc, f'https://airatlas.cc/{key}/', CSS + f'<div class="doc">{body}</div>', True, '', 1, ld, cur=key)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf8').write(html)
    print('wrote', key)
sm = os.path.join(SITE, 'sitemap.xml'); t = open(sm, encoding='utf8').read()
add = ''.join(f'<url><loc>https://airatlas.cc/{k}/</loc></url>\n' for k in PAGES if f'/{k}/<' not in t)
if add: open(sm, 'w', encoding='utf8').write(t.replace('<!-- cities -->', add + '<!-- cities -->', 1))
