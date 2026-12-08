/* site menu: one dropdown open at a time; outside click or Escape closes; remember the region chosen */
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
