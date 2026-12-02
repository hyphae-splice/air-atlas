"""Check every translation against tools/i18n/master.py and write site/i18n/<lang>.json.

python3 tools/i18n/build.py [site]
Fails (and lists what is missing or broken) unless every string, pattern, city template, paragraph and policy marker
has a translation with the same placeholders. Policy markers come from the pages' own poldata."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import master as M

HERE = os.path.dirname(__file__)
SITE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'site')
pols = {}
for reg in ('europe', 'north-america'):
    h = open(os.path.join(SITE, reg, 'index.html'), encoding='utf8').read()
    for p in json.loads(re.search(r'id="poldata">(.*?)</script>', h, re.S).group(1)):
        pols[p['id']] = p
        x = p.get('x') or {}
        if x.get('where'): p['where_m'] = x['where']
        if x.get('refl'): p['refl'] = x['refl']

bad = []
def same(a, b, what):
    """placeholders ({1} {t2} {name} {svg0}) must match exactly, as must the count of <b> and <a> tags"""
    ph = lambda s: sorted(re.findall(r'\{[a-z_]*\d*\}', s))
    tags = lambda s: (s.count('<b>'), s.count('<a '), s.count('<svg'), s.count('<p'), s.count('<h3>'))
    if ph(a) != ph(b) or tags(a) != tags(b): bad.append(f'{what}: placeholders or tags differ\n   en: {a[:160]}\n   tr: {b[:160]}')

for lang in M.LANGS:
    src = os.path.join(HERE, f'{lang}.json')
    if not os.path.exists(src): bad.append(f'{lang}: no translation file'); continue
    T = json.load(open(src, encoding='utf8'))
    base = json.load(open(os.path.join(SITE, 'i18n', f'{lang}.json'), encoding='utf8'))
    s = dict(base['s']); s.update(T.get('s', {}))
    for k in M.S:
        if k not in s: bad.append(f'{lang} s: missing {k!r}')
    # policy markers -> exact strings
    for pid, p in pols.items():
        tp = T.get('pol', {}).get(pid)
        if tp is None: bad.append(f'{lang} pol: missing {pid}'); continue
        for f in M.POL_FIELDS:
            if p.get(f):
                if not tp.get(f): bad.append(f'{lang} pol {pid}.{f}: missing'); continue
                s[p[f]] = tp[f]
    # patterns, in master order, then any older ones the master no longer lists
    tp = T.get('p', {}); pl = []
    for rx, en in M.P:      # translations are keyed by the English template, which has no regex escapes
        if en not in tp: bad.append(f'{lang} p: missing {en!r}'); continue
        n = re.compile(rx).groups; used = [int(x) for x in re.findall(r'\{[tc]?(\d)\}', tp[en])]
        if any(u < 1 or u > n for u in used): bad.append(f'{lang} p {en!r}: group out of range')
        pl.append([rx, tp[en]])
    have = {r for r, _ in pl}
    pl += [[r, t] for r, t in base['p'] if r not in have and r not in dict(M.P)]
    c = T.get('c', {})
    for k, en in M.C.items():
        if k not in c: bad.append(f'{lang} c: missing {k}')
        elif k != 'rank': same(en, c[k], f'{lang} c.{k}')
    h = T.get('h', {})
    en_blocks = json.load(open(os.path.join(HERE, 'en_blocks.json'), encoding='utf8'))
    for k in M.H:
        if k not in h: bad.append(f'{lang} h: missing {k}')
        elif k in en_blocks: same(en_blocks[k], h[k], f'{lang} h.{k}')
    out = {'lang': lang, 's': s, 'p': pl, 'c': c, 'h': h}
    json.dump(out, open(os.path.join(SITE, 'i18n', f'{lang}.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(lang, len(s), 'strings,', len(pl), 'patterns,', len(c), 'city templates,', len(h), 'paragraphs')

if bad:
    print('\n'.join(bad[:80])); print(len(bad), 'problems'); sys.exit(1)
