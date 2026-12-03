/* City pages: the embedded region map (.xpf placeholder with data-src) loads only after the page itself has loaded and
   the browser is idle, and only once it is near the screen, so it does not hold up the page. A loading card shows
   until the map reports its first draw ('airatlas:ready'). On slow connections, data saver or low-memory devices the
   card offers a button instead of loading the map by itself. */
(function () {
  var box = document.querySelector('.xpf[data-src]'); if (!box) return;
  var c = navigator.connection || {}, slow = c.saveData || /(^|-)2g|3g/.test(c.effectiveType || '') || (navigator.deviceMemory && navigator.deviceMemory <= 2);
  var msg = box.querySelector('.xpm'), btn = box.querySelector('.xpb'), started = false;
  function start() {
    if (started) return; started = true;
    box.classList.add('busy'); if (btn) btn.hidden = true; if (msg) msg.hidden = false;
    var f = document.createElement('iframe');
    var lg = new URLSearchParams(location.search).get('lang');
    f.src = lg ? box.dataset.src.replace('?embed', '?embed&lang=' + encodeURIComponent(lg)) : box.dataset.src; f.title = box.dataset.title || ''; f.allow = 'fullscreen';
    var done = function () { box.classList.add('on') };
    window.addEventListener('message', function (e) { if (e.origin === location.origin && e.data === 'airatlas:ready') done() });
    f.addEventListener('load', function () { setTimeout(done, 6000) });   /* in case the map never reports */
    box.appendChild(f);
  }
  if (slow && btn) { btn.hidden = false; if (msg) msg.hidden = true; btn.addEventListener('click', start); return }
  function whenNear() {
    if (!('IntersectionObserver' in window)) return start();
    var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting })) { io.disconnect(); start() } }, { rootMargin: '400px 0px' });
    io.observe(box);
  }
  function idle() { (window.requestIdleCallback || function (f) { setTimeout(f, 200) })(whenNear, { timeout: 2500 }) }
  if (document.readyState === 'complete') idle(); else window.addEventListener('load', idle);
})();
