// Charts & Chapters runtime: loads a story's markup and data, then runs it with the same small API
// the dashboards were written against (dash.calc / data / draw / colors / onData).
(function () {
  var TOK = {'--color-fg':'#1a1a1a','--color-fg-muted':'#666','--color-bg':'#fff','--color-panel':'#fafaf8','--color-border-line':'#e3e3e0',
    '--cds-chart-grid':'#ececec','--cds-chart-muted':'#c8c8c4','--cds-chart-reference':'#999','--cds-text-secondary':'#666','--cds-chart-status-critical':'#c0392b',
    '--cds-surface-popover':'#fff','--cds-border':'#ddd','--cds-radius':'8px','--cds-pad-lg':'20px','--cds-gap-lg':'24px','--cds-gap-md':'16px','--cds-gap-sm':'8px',
    '--font-anthropic-serif':'Georgia,serif','--font-anthropic-sans':'system-ui,sans-serif','--cds-font-size-caption':'12px','--cds-font-size-heading':'18px',
    '--cds-font-weight-medium':'600','--c0':'#d9480f','--c1':'#1c7ed6','--c2':'#2b8a3e','--c3':'#7048e8','--c4':'#868e96','--c5':'#e8590c','--c6':'#0c8599','--c7':'#5c940d'};
  Object.keys(TOK).forEach(function (k) { document.documentElement.style.setProperty(k, TOK[k]); });
  var RAW = {}, calcs = {}, draws = [], ons = [];
  var report = function (m) { if (window.console) console.warn('[charts]', m); };
  window.dash = {
    colors: ['var(--c0)','var(--c1)','var(--c2)','var(--c3)','var(--c4)','var(--c5)','var(--c6)','var(--c7)'],
    data: function (id) {
      if (RAW[id]) return { status: 'ok', data: RAW[id] };
      if (calcs[id]) { try { return { status: 'ok', data: calcs[id].fn.apply(null, calcs[id].inputs.map(function (i) { return dash.data(i).data; })) }; }
                       catch (e) { report('calc ' + id + ': ' + e.message); return { status: 'error', data: null }; } }
      return { status: 'missing', data: [] };
    },
    calc: function (id, o) { calcs[id] = o; }, loader: function () {},
    draw: function (name, fn) {
      if (fn) { draws.push({ name: name, fn: fn }); return; }
      var d = draws.filter(function (x) { return x.name === name; });
      document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) { d.forEach(function (x) { try { x.fn(el); } catch (e) { report(name + ': ' + e.message); } }); });
    },
    onData: function (fn) { ons.push(fn); }, params: function () { return {}; }, setParams: function () {}, setLink: function () {}
  };
  var runAll = function () {
    ons.forEach(function (f) { try { f(); } catch (e) { report('onData: ' + e.message); } });
    draws.forEach(function (d) { document.querySelectorAll('[data-draw="' + d.name + '"]').forEach(function (el) { try { d.fn(el); } catch (e) { report(d.name + ': ' + e.message); } }); });
  };
  var parse = function (f, t) {
    if (/\.json$/.test(f)) return JSON.parse(t);
    return d3.csvParse(t, function (r) { for (var k in r) if (r[k] === '') r[k] = null; return r; }).slice();
  };
  var get = function (f) { return fetch(f).then(function (r) { if (!r.ok) throw new Error(f + ' ' + r.status); return r.text(); }); };
  window.ccMount = function (cfg) {
    var root = document.getElementById('dash-root');
    var ids = Object.keys(cfg.data);
    Promise.all([get(cfg.page)].concat(ids.map(function (id) { return get(cfg.data[id]); }))).then(function (res) {
      ids.forEach(function (id, i) { RAW[id] = parse(cfg.data[id], res[i + 1]); });
      var page = res[0], re = /<script>([\s\S]*?)<\/script>/g, m, scripts = [];
      while ((m = re.exec(page))) scripts.push(m[1]);
      root.innerHTML = page.replace(re, '');
      scripts.forEach(function (s) { var el = document.createElement('script'); el.textContent = s; document.body.appendChild(el); });
      runAll(); setTimeout(runAll, 300);
      document.documentElement.classList.add('cc-ready');
      // Chapter jumps land below the story's sticky control bar: keep its live height in --cc-sticky-h (used by help.css).
      var bar = [].slice.call(root.querySelectorAll('*')).filter(function (e) { var s = getComputedStyle(e); return s.position === 'sticky' && parseFloat(s.top) <= 1; })[0];
      if (bar) {
        // If the bar changes height just after a chapter jump (some bars add a control for the chapter in view), re-align the target.
        var jump = null;
        root.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[href^="#"]'); var t = a && a.getAttribute('href').length > 1 && document.getElementById(a.getAttribute('href').slice(1)); if (t) jump = {el: t, at: Date.now()}; });
        var lastH = 0;
        var setH = function () {
          var h = Math.ceil(bar.getBoundingClientRect().height);
          document.documentElement.style.setProperty('--cc-sticky-h', h + 'px');
          if (lastH && h !== lastH && jump && Date.now() - jump.at < 2000) { var el = jump.el; requestAnimationFrame(function () { el.scrollIntoView({block: 'start'}); }); }
          lastH = h;
        };
        setH(); if (window.ResizeObserver) new ResizeObserver(setH).observe(bar);
      }
      if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t) setTimeout(function () { t.scrollIntoView(); }, 350); }
    }).catch(function (e) {
      root.innerHTML = '<p class="cc-fail">This story could not load. Please refresh the page.</p>'; report(e.message);
    });
  };
})();
