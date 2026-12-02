/* Air Atlas city pages in other languages. ?lang=xx, then the language picked in the menu (#lang, kept in
   localStorage), then the browser's language picks /i18n/<lang>.json:
   sentences marked data-t are rebuilt from its templates (c), other text is swapped by exact match (s) or by
   pattern (p), and country names (data-cc) come from the browser (Intl.DisplayNames). English needs nothing. */
(() => {
  const LANGS = ['de', 'fr', 'es', 'it', 'pl'], q = new URLSearchParams(location.search).get('lang');
  const ok = l => l === 'en' || LANGS.includes(l);
  let lang = ok(q) ? q : '';
  if (!lang) try { const v = localStorage.getItem('lang'); if (ok(v)) lang = v; } catch (e) { }
  if (!lang) lang = (navigator.languages || [navigator.language || 'en']).map(l => String(l).slice(0, 2).toLowerCase()).find(l => LANGS.includes(l) || l === 'en') || 'en';
  const sel = document.getElementById('lang');
  if (sel) {
    sel.value = lang;
    sel.addEventListener('change', () => {
      try { localStorage.setItem('lang', sel.value); } catch (e) { }
      const u = new URL(location.href); if (u.searchParams.has('lang')) { u.searchParams.delete('lang'); location.replace(u.href); } else location.reload();
    });
  }
  if (lang === 'en') return;
  fetch('/i18n/' + lang + '.json').then(r => r.json()).then(j => {
    const S = j.s, C = j.c || {}, P = j.p.map(([a, b]) => [new RegExp(a), b]);
    /* numbers written the English way (1,954 · 8.5) in the local style; plain integers such as years stay */
    const locNum = g => {
      const m = /^([−+-]?)(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?$/.exec(g); if (!m || (!m[3] && !m[2].includes(','))) return g;
      const d = m[3] ? m[3].length : 0; return m[1] + Number(m[2].replace(/,/g, '') + (m[3] ? '.' + m[3] : '')).toLocaleString(lang, { minimumFractionDigits: d, maximumFractionDigits: d });
    };
    const tr = k => S[k] || k;
    const fill = (key, a) => {
      const t = C[key]; if (t == null) return null;
      return t.replace(/\{(\w+)\}/g, (_, n) => {
        const v = a[n]; if (v == null) return '';
        if (typeof v === 'object' && !Array.isArray(v)) return fill(v.k, v.a) ?? '';
        if (n.startsWith('l_')) return v.map(tr).join(', ');
        if (n.startsWith('t_')) return tr(String(v));
        return locNum(String(v));
      });
    };
    const trS = s => {
      const k = s.trim(); if (!k) return null; if (S[k]) return s.replace(k, S[k]);
      if (/^[−+-]?\d[\d,]*\.\d+$|^[−+-]?\d{1,3}(,\d{3})+$/.test(k)) return s.replace(k, locNum(k));
      for (const [re, rep] of P) {
        const m = k.match(re);
        if (m) return s.replace(k, rep.replace(/\{(t|c)?(\d)\}/g, (_, f, n) => { const g = m[+n] || ''; return f === 't' ? tr(g) : locNum(g); }));
      }
      return null;
    };
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-t]').forEach(e => { const h = fill(e.dataset.t, JSON.parse(e.dataset.a || '{}')); if (h != null) e.innerHTML = h; });
    let dn = null; try { dn = new Intl.DisplayNames([lang], { type: 'region' }); } catch (e) { }
    if (dn) document.querySelectorAll('[data-cc]').forEach(e => { try { e.textContent = dn.of(e.dataset.cc); } catch (x) { } });
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) {
      if (n.parentNode.closest('script,style,[data-t],[data-cc],#lang')) continue;
      const r = trS(n.nodeValue); if (r != null) n.nodeValue = r;
    }
    for (const e of document.querySelectorAll('[aria-label],[title]')) for (const a of ['aria-label', 'title']) { const v = e.getAttribute(a); if (v) { const r = trS(v); if (r != null) e.setAttribute(a, r); } }
    { const r = trS(document.title); if (r != null) document.title = r; }
    document.dispatchEvent(new Event('i18n'));
    /* a language picked with ?lang= also goes to the embedded map (otherwise it follows the browser by itself) */
    if (q) document.querySelectorAll('iframe').forEach(f => { const u = new URL(f.getAttribute('src'), location.href); u.searchParams.set('lang', lang); f.src = u.href; });
  }).catch(() => { });
})();
