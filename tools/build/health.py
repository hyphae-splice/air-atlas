"""Deaths attributable to long-term PM2.5 and NO2 exposure above the WHO 2021 guideline levels (EEA approach).
AF = 1 - exp(-ln(RR)/10 * max(0, C - C0)); deaths = AF x baseline natural deaths, summed over 0.1 deg cells.
  PM2.5: RR 1.08 (95% CI 1.06-1.09) per 10 ug/m3, C0 = 5   (Chen & Hoek 2020, as recommended by WHO / COMEAP)
  NO2:   RR 1.02 (95% CI 1.01-1.04) per 10 ug/m3, C0 = 10  (Huangfu & Atkinson 2020)
Concentrations: the station-corrected maps. Population: JRC GHSL GHS-POP 2020 on the map grid, scaled over time by each country's
World Bank population relative to 2020. Baseline: World Bank crude death rate x 0.95 (natural causes; external causes are excluded as in the EEA method).
PM2.5 and NO2 results overlap and must not be added. Writes site5/health.json."""
import json, numpy as np
DL = '/home/claude/dl'; S = '/home/claude/site5'
C = np.load(f'{DL}/fin_corr.npz'); CR = np.load(f'{DL}/country01.npz'); R, codes = CR['r'], list(CR['codes']); WB = json.load(open(f'{DL}/worldbank.json'))
POP = np.load(f'{DL}/popdens.npz')['p01'] * (11.12 * 11.12 * np.cos(np.radians(34.05 + 0.1 * np.arange(360))))[:, None]
EUR = {'ALB': 'AL', 'AND': 'AD', 'AUT': 'AT', 'BEL': 'BE', 'BGR': 'BG', 'BIH': 'BA', 'BLR': 'BY', 'CHE': 'CH', 'CYP': 'CY', 'CZE': 'CZ', 'DEU': 'DE', 'DNK': 'DK',
       'ESP': 'ES', 'EST': 'EE', 'FIN': 'FI', 'FRA': 'FR', 'GBR': 'GB', 'GRC': 'GR', 'HRV': 'HR', 'HUN': 'HU', 'IRL': 'IE', 'ISL': 'IS', 'ITA': 'IT', 'KOS': 'XK',
       'LIE': 'LI', 'LTU': 'LT', 'LUX': 'LU', 'LVA': 'LV', 'MDA': 'MD', 'MKD': 'MK', 'MLT': 'MT', 'MNE': 'ME', 'NLD': 'NL', 'NOR': 'NO', 'POL': 'PL', 'PRT': 'PT',
       'ROU': 'RO', 'SRB': 'RS', 'SVK': 'SK', 'SVN': 'SI', 'SWE': 'SE', 'TUR': 'TR', 'UKR': 'UA', 'MCO': 'MC', 'SMR': 'SM'}
EU27 = {'AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA', 'LVA', 'LTU', 'LUX', 'MLT', 'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE'}
Y = list(range(1990, 2026)); RR = {'pm': (1.08, 1.06, 1.09, 5.0), 'no2': (1.02, 1.01, 1.04, 10.0)}
def wb(c, ind, y):
    d = WB.get('XKX' if c == 'KOS' else c, {}).get(ind, {}); ks = sorted(int(k) for k in d)
    if not ks: return None
    yy = min(max(y, ks[0]), ks[-1]); return d.get(str(yy), d.get(yy))
def af(Cf, rr, c0): return 1 - np.exp(-np.log(rr) / 10 * np.clip(Cf - c0, 0, None))
out = {'years': Y, 'method': __doc__, 'countries': {}, 'europe': {}, 'eu27': {}, 'cities': {}}
masks = {c: (R == codes.index(c) + 1) for c in EUR if c in codes}
cover = {c: float(POP[m].sum()) / (wb(c, 'SP.POP.TOTL', 2020) or 1) for c, m in masks.items()}
FIELD = {k: {y: np.nan_to_num(C[f'{k}_{y}'].astype(np.float32), nan=0.0) for y in Y} for k in RR}
tot = {g: {k: np.zeros((len(Y), 3)) for k in RR} for g in ('europe', 'eu27')}
for c, m in masks.items():
    if not (0.6 < cover[c] < 1.6): continue  # partly outside the map, or no data
    rec = {'name': c, 'pop': [], 'pwe_pm': [], 'pwe_no2': [], 'pm': [], 'no2': []}
    for j, y in enumerate(Y):
        p = POP[m] * (wb(c, 'SP.POP.TOTL', y) or 0) / (wb(c, 'SP.POP.TOTL', 2020) or 1); base = p * (wb(c, 'SP.DYN.CDRT.IN', y) or 0) / 1000 * 0.95
        rec['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items():
            Cf = FIELD[k][y][m]; rec['pwe_' + k].append(round(float((Cf * p).sum() / max(p.sum(), 1)), 2))
            d = [float((af(Cf, r, c0) * base).sum()) for r in (r0, r1, r2)]; rec[k].append([round(x) for x in d])
            tot['europe'][k][j] += d
            if c in EU27: tot['eu27'][k][j] += d
    out['countries'][EUR[c]] = rec
for g in tot: out[g] = {k: [[round(x) for x in row] for row in v] for k, v in tot[g].items()}
# around each city: cells whose centres are within 15 km, with the city's country rates
M = json.load(open(f'{S}/meta.json')); LA = 34.05 + 0.1 * np.arange(360); LO = -24.95 + 0.1 * np.arange(700)
inv = {v: k for k, v in EUR.items()}
for ci in M['cities']:
    c3 = inv.get(ci['c']);
    if not c3: continue
    dy = (LA[:, None] - ci['lat']) * 111.2; dx = (LO[None, :] - ci['lon']) * 111.2 * np.cos(np.radians(ci['lat'])); m = dx * dx + dy * dy <= 15 ** 2
    sc = 1.0
    rec = {'pop': [], 'pm': [], 'no2': []}
    for y in Y:
        p = POP[m] * sc * (wb(c3, 'SP.POP.TOTL', y) or 0) / (wb(c3, 'SP.POP.TOTL', 2020) or 1); base = p * (wb(c3, 'SP.DYN.CDRT.IN', y) or 0) / 1000 * 0.95
        rec['pop'].append(round(float(p.sum())))
        for k, (r0, r1, r2, c0) in RR.items(): rec[k].append([round(float((af(FIELD[k][y][m], r, c0) * base).sum())) for r in (r0, r1, r2)])
    out['cities'][ci['n']] = rec
json.dump(out, open(f'{S}/health.json', 'w'), separators=(',', ':'))
j = Y.index(2023)
print('EU-27 2023 PM2.5 deaths (central, low, high):', out['eu27']['pm'][j], '| NO2:', out['eu27']['no2'][j])
print('Europe 1990 vs 2023 PM2.5:', out['europe']['pm'][0][0], '->', out['europe']['pm'][j][0], '| countries', len(out['countries']), 'skipped (partial):', [c for c in masks if not (0.6 < cover[c] < 1.6)])
