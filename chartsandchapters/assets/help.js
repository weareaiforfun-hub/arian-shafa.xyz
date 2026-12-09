// Help kit: ? drawer, welcome slides, spotlight tour, Show me, Add to home screen and offline. Plain JS, no tracking.
(function () {
  var C = window.CC_HELP || {}, HOME = C.home || '', NAME = C.name || 'Charts & Chapters';
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var store = { get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };
  var $ = function (s, r) { return (r || document).querySelector(s); }, $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ---------- Add to home screen + offline ---------- */
  var deferred = null, onInstallChange = [];
  addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; onInstallChange.forEach(function (f) { f(); }); });
  addEventListener('appinstalled', function () { deferred = null; saveAll(); onInstallChange.forEach(function (f) { f(); }); });
  var installed = function () { return matchMedia('(display-mode: standalone)').matches || navigator.standalone === true; };
  var ua = navigator.userAgent;
  var platform = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'ios' : /Android/.test(ua) ? 'android' : 'desktop';
  var swOK = 'serviceWorker' in navigator && 'caches' in window && location.protocol !== 'file:';
  var reg = null;
  if (swOK) navigator.serviceWorker.register(HOME + 'sw.js').then(function (r) { reg = r; if (installed()) saveAll(); }).catch(function () { swOK = false; });
  function ask(msg) {
    return navigator.serviceWorker.ready.then(function (r) {
      var sw = r.active; if (!sw) throw new Error('not ready');
      return new Promise(function (res, rej) { var ch = new MessageChannel(); ch.port1.onmessage = function (e) { res(e.data); }; setTimeout(function () { rej(new Error('slow')); }, 120000); sw.postMessage(msg, [ch.port2]); });
    });
  }
  var offline = { state: swOK ? 'checking' : 'unsupported', got: 0, of: 0 };
  function setOffline(o) { for (var k in o) offline[k] = o[k]; renderOffline(); }
  function checkOffline() { if (!swOK) return; ask({ type: 'status' }).then(function (d) { setOffline({ state: d.got >= d.of ? 'saved' : 'partial', got: d.got, of: d.of }); }).catch(function () { setOffline({ state: 'partial' }); }); }
  function saveAll() {
    if (!swOK || offline.state === 'saving') return;
    setOffline({ state: 'saving' });
    ask({ type: 'save-all' }).then(function (d) { setOffline({ state: d.got >= d.of ? 'saved' : 'failed', got: d.got, of: d.of }); }).catch(function () { setOffline({ state: 'failed' }); });
  }
  function installHTML() {
    if (installed()) return '<p class="hp-status ok">' + esc(NAME) + ' is on your home screen. You are using it from there now.</p>';
    if (deferred) return '<div class="hp-buttons"><button type="button" class="primary" data-hp="install">Add to home screen</button></div>';
    var steps = platform === 'ios'
      ? ['Tap <b>Share</b> <span aria-label="the share icon">⇧</span> in Safari’s bar (at the bottom, or next to the address).', 'Scroll down and tap <b>Add to Home Screen</b>.', 'Tap <b>Add</b>. The Charts & Chapters icon is now on your home screen.']
      : platform === 'android'
      ? ['Open the browser menu <b>⋮</b> (top right).', 'Tap <b>Add to Home screen</b> or <b>Install app</b>.', 'Tap <b>Add</b> or <b>Install</b>.']
      : ['<b>Chrome or Edge:</b> click the install icon at the right of the address bar, or menu <b>⋮</b> → <b>Install Charts & Chapters</b>.', '<b>Safari on a Mac:</b> File → <b>Add to Dock</b>.', '<b>On a phone:</b> iPhone: Share → <b>Add to Home Screen</b>. Android: menu <b>⋮</b> → <b>Add to Home screen</b>.'];
    return '<ol class="hp-steps">' + steps.map(function (s) { return '<li>' + s + '</li>'; }).join('') + '</ol>';
  }
  function offlineHTML() {
    var s = offline.state;
    if (s === 'unsupported') return '<p class="small">This browser can’t keep the stories for offline reading.</p>';
    var line = s === 'saved' ? '<p class="hp-status ok">✓ All three stories are saved on this device and open without internet.</p>'
      : s === 'saving' ? '<p class="hp-status">Saving the stories… (about 3 MB)</p>'
      : s === 'failed' ? '<p class="hp-status">Saving stopped' + (offline.of ? ' at ' + offline.got + ' of ' + offline.of + ' files' : '') + '. Check your connection and try again.</p>'
      : s === 'checking' ? '<p class="small">Checking what’s saved…</p>'
      : '<p class="small">Stories you open are kept for offline reading. Save all three now to read any of them without internet.</p>';
    var btn = s === 'saved' || s === 'saving' || s === 'checking' ? '' : '<div class="hp-buttons"><button type="button" class="secondary" data-hp="save">Save all stories for offline (about 3 MB)</button></div>';
    return line + btn;
  }
  function renderOffline() { $$('[data-hp-slot="offline"]').forEach(function (n) { n.innerHTML = offlineHTML(); }); }
  function renderInstall() { $$('[data-hp-slot="install"]').forEach(function (n) { n.innerHTML = installHTML(); }); }
  onInstallChange.push(renderInstall);

  /* ---------- dotted-word demo (works without the page's own panel) ---------- */
  function demoHTML(dark) {
    return '<div class="hp-demo">Try it: tap the <button type="button" class="w" data-hp="demo" aria-expanded="false">dotted word</button>.' +
      '<div class="x" hidden><b>Dotted word</b><span>A word with a dotted underline has a short explanation behind it. In a story, it opens a panel with what it means, one key fact and the source. Close it with ×, Esc or a tap outside.</span></div></div>';
  }

  /* ---------- spotlight (tour and Show me) ---------- */
  var spot = null;
  function findTarget(sel) {
    var parts = sel.split(',');
    for (var i = 0; i < parts.length; i++) {
      var all = $$(parts[i].trim()).filter(function (x) { return x.getClientRects().length > 0; });
      if (all.length) return all[0];
    }
    return null;
  }
  function showSpot(s, opts) {
    closeSpot(true); opts = opts || {};
    var root = document.createElement('div'); root.className = 'hp hp-spot'; root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', s.title);
    var total = opts.total;
    root.innerHTML = '<div class="hp-catch"></div><div class="hp-dim"></div><div class="hp-hole" hidden></div>' +
      '<section class="hp-card"><span class="eyebrow">' + (total ? 'Tour · ' + (opts.step + 1) + ' of ' + total : 'Show me') + '</span><h3>' + esc(s.title) + '</h3><p>' + esc(s.body) + '</p>' +
      (total ? '<nav class="hp-tdots" aria-label="Tour steps">' + opts.titles.map(function (t, i) { return '<button type="button" data-step="' + i + '" aria-label="Step ' + (i + 1) + ': ' + esc(t) + '"' + (i === opts.step ? ' aria-current="step"' : '') + '></button>'; }).join('') + '</nav>' : '') +
      '<div class="hp-card-actions">' + (total ? '<button type="button" class="text-button" data-act="end">End tour</button>' : '<span></span>') +
      '<span>' + (total ? '<button type="button" class="secondary" data-act="back" aria-label="Previous step"' + (opts.step ? '' : ' disabled') + '>←</button>' : '') +
      '<button type="button" class="primary" data-act="next">' + (!total ? 'Got it' : opts.step + 1 === total ? 'Done' : 'Next →') + '</button></span></div></section>';
    document.body.appendChild(root);
    var card = $('.hp-card', root), hole = $('.hp-hole', root), dim = $('.hp-dim', root);
    var target = findTarget(s.target), scrolled = false, last = '';
    function place() {
      if (!document.body.contains(root)) return;
      if (!target || !document.body.contains(target)) target = findTarget(s.target);
      if (target && !scrolled) { scrolled = true; target.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
      var W = innerWidth, H = innerHeight, w = Math.min(360, W - 32), ch = card.offsetHeight || 200, r = target && target.getBoundingClientRect();
      var key = r ? [r.top, r.left, r.width, r.height].map(Math.round).join() : 'none';
      if (key === last) return; last = key;
      var box = r && { top: Math.max(4, r.top - 6), left: r.left - 6, width: r.width + 12, height: Math.min(r.height + 12, H * 0.6) };
      hole.hidden = !box; dim.hidden = !!box;
      if (box) { hole.style.top = box.top + 'px'; hole.style.left = box.left + 'px'; hole.style.width = box.width + 'px'; hole.style.height = box.height + 'px'; }
      var below = !box || box.top + box.height + ch + 24 < H, tall = box && box.height > H * 0.45;
      var top = !box ? H / 2 - ch / 2 : tall ? H - ch - 16 : below ? Math.min(box.top + box.height + 12, H - ch - 12) : Math.max(12, box.top - 12 - ch);
      var left = !box || tall ? (W - w) / 2 : Math.max(16, Math.min(box.left, W - w - 16));
      card.style.top = top + 'px'; card.style.left = left + 'px'; card.style.width = w + 'px';
    }
    place();
    var timer = setInterval(place, 80);
    var key = function (e) { if (e.key === 'Escape') { e.stopPropagation(); (opts.onEnd || closeSpot)(); } if (total && e.key === 'ArrowRight') opts.onNext(); if (total && e.key === 'ArrowLeft' && opts.step) opts.onBack(); };
    addEventListener('keydown', key, true);
    root.addEventListener('click', function (e) {
      var a = e.target.closest('[data-act]'), d = e.target.closest('[data-step]');
      if (d) return opts.onJump(+d.dataset.step);
      if (!a && e.target.classList.contains('hp-catch')) return (opts.onEnd || closeSpot)();
      if (!a) return;
      if (a.dataset.act === 'next') (opts.onNext || closeSpot)();
      if (a.dataset.act === 'back') opts.onBack();
      if (a.dataset.act === 'end') (opts.onEnd || closeSpot)();
    });
    spot = { root: root, timer: timer, key: key };
    $('[data-act="next"]', root).focus({ preventScroll: true });
  }
  function closeSpot(quiet) {
    if (!spot) return; clearInterval(spot.timer); removeEventListener('keydown', spot.key, true); spot.root.remove(); spot = null;
    if (!quiet) { var b = $('.help-button'); if (b) b.focus({ preventScroll: true }); }
  }
  var TOUR = C.tour || [];
  function goStep(i) {
    showSpot(TOUR[i], { step: i, total: TOUR.length, titles: TOUR.map(function (t) { return t.title; }),
      onNext: function () { if (i + 1 < TOUR.length) goStep(i + 1); else closeSpot(); },
      onBack: function () { if (i > 0) goStep(i - 1); }, onJump: goStep, onEnd: function () { closeSpot(); } });
  }
  function beginTour() { closeHelp(true); store.set('cc-intro', '1'); if (TOUR.length) goStep(0); else location.href = HOME + '?tour=1'; }

  /* ---------- welcome slides ---------- */
  var SLIDES = C.slides || [], intro = null;
  var MARK = '<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="10" y="34" width="10" height="20" rx="2" fill="#E9B44C"/><rect x="27" y="22" width="10" height="32" rx="2" fill="#E4572E"/><rect x="44" y="10" width="10" height="44" rx="2" fill="#17607D"/></svg>';
  function showSlide(i) {
    if (!intro) {
      intro = document.createElement('div'); intro.className = 'hp hp-intro'; intro.setAttribute('role', 'dialog'); intro.setAttribute('aria-modal', 'true'); intro.setAttribute('aria-label', 'Welcome to ' + NAME);
      document.body.appendChild(intro);
      intro.addEventListener('click', function (e) {
        var a = e.target.closest('[data-act]'), d = e.target.closest('[data-slide]');
        if (d) return showSlide(+d.dataset.slide);
        if (!a) return;
        var n = +intro.dataset.i;
        if (a.dataset.act === 'next') showSlide(n + 1);
        if (a.dataset.act === 'back') showSlide(n - 1);
        if (a.dataset.act === 'skip') closeIntro(false);
        if (a.dataset.act === 'tour') closeIntro(true);
      });
      intro.addEventListener('keydown', function (e) {
        var n = +intro.dataset.i;
        if (e.key === 'ArrowRight' && n < SLIDES.length - 1) showSlide(n + 1);
        if (e.key === 'ArrowLeft' && n > 0) showSlide(n - 1);
        if (e.key === 'Escape') closeIntro(false);
      });
      var sx = 0; intro.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; }, { passive: true });
      intro.addEventListener('touchend', function (e) { var dx = e.changedTouches[0].clientX - sx, n = +intro.dataset.i; if (Math.abs(dx) > 50) { if (dx < 0 && n < SLIDES.length - 1) showSlide(n + 1); if (dx > 0 && n > 0) showSlide(n - 1); } });
    }
    var S = SLIDES[i], lastOne = i === SLIDES.length - 1;
    intro.dataset.i = i;
    intro.innerHTML = '<div class="hp-slide"><span class="hp-mark">' + MARK + '</span><span class="eyebrow">' + esc(S.kicker) + ' · ' + (i + 1) + ' of ' + SLIDES.length + '</span>' +
      '<h2>' + esc(S.title) + '</h2><p>' + esc(S.body) + '</p>' + (S.demo ? demoHTML(true) : '') +
      '<nav class="hp-dots" aria-label="Welcome slides">' + SLIDES.map(function (x, j) { return '<button type="button" data-slide="' + j + '" aria-label="Slide ' + (j + 1) + ': ' + esc(x.title) + '"' + (j === i ? ' aria-current="step"' : '') + '></button>'; }).join('') + '</nav>' +
      '<div class="hp-intro-actions"><button type="button" class="text-button" data-act="skip">' + (lastOne ? 'Just look around' : 'Skip') + '</button><span>' +
      (i ? '<button type="button" class="secondary" data-act="back" aria-label="Previous slide">←</button>' : '') +
      (lastOne ? '<button type="button" class="primary" data-act="tour">Show me around →</button>' : '<button type="button" class="primary" data-act="next">Next →</button>') + '</span></div></div>';
    $('.primary', intro).focus({ preventScroll: true });
  }
  function closeIntro(toTour) {
    store.set('cc-intro', '1'); if (intro) { intro.remove(); intro = null; }
    if (toTour) beginTour(); else showSpot({ target: '.help-button', title: 'The tour lives here', body: 'Open the ? any time for the tour, every feature with a Show me, and Add to home screen.' });
  }

  /* ---------- the ? drawer ---------- */
  var bd = null, lastFocus = null;
  function buildHelp() {
    bd = document.createElement('div'); bd.className = 'hp hp-backdrop'; bd.hidden = true;
    var groups = []; (C.features || []).forEach(function (f) { if (groups.indexOf(f.group) < 0) groups.push(f.group); });
    var feats = groups.map(function (g) {
      return '<section class="hp-group"><h3>' + esc(g) + '</h3><ul class="hp-features">' + C.features.filter(function (f) { return f.group === g; }).map(function (f) {
        var i = C.features.indexOf(f);
        return '<li><div><b>' + esc(f.title) + '</b><span class="b">' + esc(f.body) + '</span>' + (f.demo ? demoHTML(false) : '') + '</div>' +
          (f.target ? '<button type="button" class="secondary" data-show="' + i + '">Show me</button>' : f.action === 'home' ? '<button type="button" class="secondary" data-tab-go="what">Steps</button>' : '') + '</li>';
      }).join('') + '</ul></section>';
    }).join('');
    var tourBtns = C.page === 'home'
      ? '<button type="button" class="primary" data-hp="tour">Take the tour →</button><button type="button" class="secondary" data-hp="welcome">Replay the welcome</button>'
      : '<a class="secondary" style="display:inline-flex;align-items:center;text-decoration:none" href="' + HOME + '?tour=1">Take the site tour →</a><a class="secondary" style="display:inline-flex;align-items:center;text-decoration:none" href="' + HOME + '?welcome=1">Replay the welcome</a>';
    bd.innerHTML = '<aside class="hp-drawer" role="dialog" aria-modal="true" aria-label="Help">' +
      '<button type="button" class="hp-close" data-hp="close" aria-label="Close help">×</button>' +
      '<div class="hp-tabs" role="tablist">' + [['what', 'What is this?'], ['do', 'What can I do?'], ['data', 'Your data']].map(function (t, i) {
        return '<button type="button" role="tab" id="hp-t-' + t[0] + '" aria-controls="hp-p-' + t[0] + '" aria-selected="' + (i === 0) + '" data-tab="' + t[0] + '">' + t[1] + '</button>'; }).join('') + '</div>' +
      '<div class="hp-panel" role="tabpanel" id="hp-p-what" aria-labelledby="hp-t-what"><span class="eyebrow">Start here</span><h2>' + esc(C.whatTitle) + '</h2><p>' + esc(C.whatBody) + '</p>' +
        '<div class="hp-box"><h3>Three things to try</h3>' + (C.tryThree || []).map(function (t) { return '<p><b>' + esc(t[0]) + '</b> ' + esc(t[1]) + '</p>'; }).join('') + '</div>' +
        '<div class="hp-box home" id="hp-home"><h3>Add to your home screen</h3><p>One tap to open, full screen like an app, and every story works without internet.</p><div data-hp-slot="install"></div><div data-hp-slot="offline"></div></div>' +
        '<div class="hp-buttons">' + tourBtns + '</div>' +
        '<p class="small">Free, independent and non-commercial. <a href="' + HOME + '#corrections">Corrections</a></p></div>' +
      '<div class="hp-panel" role="tabpanel" id="hp-p-do" aria-labelledby="hp-t-do" hidden><span class="eyebrow">Everything</span><h2>What can I do here?</h2><p>All of it, including the parts that are easy to miss. Show me points at each one.</p>' + feats +
        (C.page === 'home' ? '<div class="hp-buttons"><button type="button" class="primary" data-hp="tour">Take the short tour →</button></div>' : '') +
        '<p class="small hp-keys"><kbd>?</kbd> opens this help · <kbd>Esc</kbd> closes it · <kbd>←</kbd> <kbd>→</kbd> move through the tour</p></div>' +
      '<div class="hp-panel" role="tabpanel" id="hp-p-data" aria-labelledby="hp-t-data" hidden><span class="eyebrow">Your data</span><h2>No account, no cookies, no tracking.</h2>' +
        '<ul class="hp-list"><li><b>Nothing about you is sent anywhere.</b> There are no analytics, ads or third-party scripts, and every file comes from this site.</li>' +
        '<li><b>In this browser only:</b> that you have seen the welcome, and the copy of the site kept for offline reading (stories you open, or all of them if you save them).</li>' +
        '<li><b>To remove it:</b> clear this site’s data in your browser settings, or remove the app from your home screen.</li></ul></div>' +
      '</aside>';
    document.body.appendChild(bd);
    bd.addEventListener('click', function (e) {
      if (e.target === bd) return closeHelp();
      var t = e.target.closest('[data-tab],[data-tab-go]'), s = e.target.closest('[data-show]'), h = e.target.closest('[data-hp]');
      if (t) return selectTab(t.dataset.tab || t.dataset.tabGo);
      if (s) { var f = C.features[+s.dataset.show]; closeHelp(true); return setTimeout(function () { showSpot(f); }, 30); }
      if (!h) return;
      var a = h.dataset.hp;
      if (a === 'close') closeHelp();
      if (a === 'tour') beginTour();
      if (a === 'welcome') { closeHelp(true); showSlide(0); }
      if (a === 'save') saveAll();
      if (a === 'install' && deferred) { deferred.prompt(); deferred.userChoice.then(function (r) { if (r.outcome === 'accepted') { deferred = null; saveAll(); } renderInstall(); }); }
      if (a === 'demo') toggleDemo(h);
    });
    bd.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closeHelp(); }
      if (e.key === 'Tab') { var f = $$('button,a[href]', bd).filter(function (n) { return n.offsetParent; }); var i = f.indexOf(document.activeElement);
        if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); } else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); } }
      if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && e.target.getAttribute('role') === 'tab') { var tabs = $$('[role=tab]', bd), k = tabs.indexOf(e.target), n = tabs[(k + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]; selectTab(n.dataset.tab); n.focus(); }
    });
  }
  function selectTab(id) {
    $$('[role=tab]', bd).forEach(function (b) { b.setAttribute('aria-selected', String(b.dataset.tab === id)); });
    $$('[role=tabpanel]', bd).forEach(function (p) { p.hidden = p.id !== 'hp-p-' + id; });
    $('.hp-drawer', bd).scrollTop = 0;
  }
  function openHelp(tab) {
    if (!bd) buildHelp();
    lastFocus = document.activeElement; renderInstall(); renderOffline(); checkOffline();
    selectTab(tab || 'what'); bd.hidden = false; document.documentElement.style.overflow = 'hidden';
    $('.hp-close', bd).focus({ preventScroll: true });
  }
  function closeHelp(quiet) {
    if (!bd || bd.hidden) return; bd.hidden = true; document.documentElement.style.overflow = '';
    if (!quiet && lastFocus) lastFocus.focus({ preventScroll: true });
  }
  function toggleDemo(btn) { var x = btn.parentNode.querySelector('.x'), on = x.hidden; x.hidden = !on; btn.setAttribute('aria-expanded', String(on)); }
  document.addEventListener('click', function (e) {
    if (e.target.closest('.help-button')) { e.preventDefault(); openHelp(); }
    var d = e.target.closest('.hp-intro [data-hp="demo"]'); if (d) toggleDemo(d);
  });
  addEventListener('keydown', function (e) {
    if (e.key === '?' && !e.target.closest('input,textarea,select,[contenteditable]') && !intro && !spot) { e.preventDefault(); openHelp(); }
  });

  /* ---------- start ---------- */
  function start() {
    var q = new URLSearchParams(location.search);
    if (C.page === 'home') {
      if (q.get('welcome')) showSlide(0);
      else if (q.get('tour')) beginTour();
      else if (!store.get('cc-intro') && SLIDES.length && !installed()) showSlide(0);
      if (q.get('welcome') || q.get('tour')) history.replaceState(null, '', location.pathname + location.hash);
    }
    if (q.get('help')) openHelp(q.get('help'));
  }
  window.ccHelpOpen = openHelp;
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();

  // Story menu: close the "all stories" list on Esc or a tap outside it.
  document.addEventListener('click', function (e) { document.querySelectorAll('details.cc-menu[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); }); });
  document.addEventListener('keydown', function (e) { if (e.key !== 'Escape') return; document.querySelectorAll('details.cc-menu[open]').forEach(function (d) { d.removeAttribute('open'); var s = d.querySelector('summary'); if (s) s.focus(); }); });
})();
