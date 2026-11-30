/* Sortable tables: turns each column heading into a button. Numbers sort by the cell's data-v; empty values go last. */
document.querySelectorAll('table.sortable').forEach(t => {
  const hs = [...t.tHead.rows[0].cells], body = t.tBodies[0];
  hs.forEach((th, i) => {
    const b = document.createElement('button'); b.type = 'button';
    while (th.firstChild) b.appendChild(th.firstChild);
    th.appendChild(b);
    b.addEventListener('click', () => {
      const num = th.dataset.type === 'num', cur = th.getAttribute('aria-sort');
      const dir = cur === 'descending' ? 'ascending' : cur === 'ascending' ? 'descending' : (num ? 'descending' : 'ascending');
      hs.forEach(h => h.removeAttribute('aria-sort')); th.setAttribute('aria-sort', dir);
      const key = r => { const c = r.cells[i]; if (!num) return c.textContent.trim(); return c.dataset.v === '' ? null : +c.dataset.v; };
      const name = r => r.cells[0].textContent.trim();
      [...body.rows].sort((a, z) => {
        const x = key(a), y = key(z);
        if (x === null || y === null) return x === y ? name(a).localeCompare(name(z)) : x === null ? 1 : -1;
        const d = num ? x - y : x.localeCompare(y);
        return (dir === 'ascending' ? d : -d) || name(a).localeCompare(name(z));
      }).forEach(r => body.appendChild(r));
    });
  });
});
