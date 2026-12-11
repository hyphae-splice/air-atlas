/* Sortable tables: turns each column heading into a button. Numbers sort by the cell's data-v; empty values go last.
   Names sort in the page's language, and again after the page has been translated (event 'i18n'). */
{ const sel = document.getElementById('colpick'), t = document.querySelector('table.ci');   /* phones: one value column at a time */
  if (sel && t) sel.addEventListener('change', () => { t.dataset.col = sel.value; }); }
document.querySelectorAll('table.sortable').forEach(t => {
  const hs = [...t.tHead.rows[0].cells], body = t.tBodies[0];
  const cmp = (a, b) => a.localeCompare(b, document.documentElement.lang || 'en', { sensitivity: 'base' });
  const sortBy = (i, dir) => {
      const th = hs[i], num = th.dataset.type === 'num';
      hs.forEach(h => h.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir);
      const key = r => { const c = r.cells[i]; if (!num) return c.textContent.trim(); return c.dataset.v === '' ? null : +c.dataset.v; };
      const name = r => r.cells[0].textContent.trim();
      [...body.rows].sort((a, z) => {
        const x = key(a), y = key(z);
        if (x === null || y === null) return x === y ? cmp(name(a), name(z)) : x === null ? 1 : -1;
        const d = num ? x - y : cmp(x, y);
        return (dir === 'ascending' ? d : -d) || cmp(name(a), name(z));
      }).forEach(r => body.appendChild(r));
  };
  hs.forEach((th, i) => {
    const b = document.createElement('button'); b.type = 'button';
    while (th.firstChild) b.appendChild(th.firstChild);
    th.appendChild(b);
    b.addEventListener('click', () => {
      const num = th.dataset.type === 'num', cur = th.getAttribute('aria-sort');
      sortBy(i, cur === 'descending' ? 'ascending' : cur === 'ascending' ? 'descending' : (num ? 'descending' : 'ascending'));
    });
  });
  document.addEventListener('i18n', () => { const i = hs.findIndex(h => h.hasAttribute('aria-sort')); if (i >= 0 && !hs[i].dataset.type) sortBy(i, hs[i].getAttribute('aria-sort')); });
});
