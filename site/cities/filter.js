/* filter the all-cities table by city or country as you type (accents ignored) */
(function () {
  var q = document.getElementById('cityq'), n = document.getElementById('cityn'), t = document.getElementById('allc'); if (!q || !t) return;
  var f = function (s) { return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); };
  var rows = [].slice.call(t.tBodies[0].rows).map(function (r) { return [r, f(r.cells[0].textContent + ' ' + r.cells[1].textContent + ' ' + r.cells[2].textContent)]; });
  function go() { var v = f(q.value.trim()), k = 0; rows.forEach(function (x) { var on = !v || x[1].indexOf(v) >= 0; x[0].hidden = !on; if (on) k++; }); n.textContent = v ? k + (k === 1 ? ' city' : ' cities') : ''; }
  q.addEventListener('input', go); go();
})();
