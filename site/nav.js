/* site menu: one dropdown open at a time; outside click or Escape closes; arrow keys move between links;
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
