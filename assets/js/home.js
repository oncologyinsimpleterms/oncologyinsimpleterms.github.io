/* Homepage: language toggle, diagnosis orbits and panel, shorts strip.
   Data comes inline from build.py (works on file://), then refreshes from data/videos.json if it can. */
(function () {
  'use strict';
  var cfg = JSON.parse(document.getElementById('site-data').textContent);
  var S = cfg.strings, prefix = cfg.prefix;
  var state = { lang: cfg.lang, topic: null, oLang: 'en', videos: cfg.videos, opener: null };
  var META = {};
  cfg.series.forEach(function (s, i) { s.idx = i; META[s.key] = s; });
  var DX = cfg.series.filter(function (s) { return s.key !== 'channel'; });
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $(id) { return document.getElementById(id); }
  function esc(t) {
    return String(t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function vars(s) {
    var c = s.color;
    return '--c:' + c + ';--c22:' + c + '22;--c26:' + c + '26;--c33:' + c + '33;--c55:' + c + '55;--c66:' + c + '66;--c88:' + c + '88;--ink:' + s.ink;
  }
  function page(v) { return prefix + 'v/' + v.id + '.html'; }
  function pick(series, lang, type) {
    return state.videos.filter(function (v) {
      return v.series === series && (!lang || v.lang === lang) && (!type || v.type === type);
    }).sort(function (a, b) { return (a.order || 0) - (b.order || 0) || String(a.published || '').localeCompare(String(b.published || '')); });
  }
  function counts(n, r, lang) {
    var t = S[lang];
    return n + ' ' + (n === 1 ? t.video1 : t.videos) + ' · ' + r + ' ' + (r === 1 ? t.reel1 : t.reels);
  }

  /* text */
  function applyStrings() {
    var t = S[state.lang];
    document.documentElement.lang = state.lang;
    document.title = t.title;
    document.querySelectorAll('[data-t]').forEach(function (el) { el.textContent = t[el.getAttribute('data-t')]; });
    document.querySelectorAll('[data-t-aria]').forEach(function (el) { el.setAttribute('aria-label', t[el.getAttribute('data-t-aria')]); });
    document.querySelectorAll('.lang-toggle button').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-lang') === state.lang));
    });
  }

  /* intro cards (both languages always) */
  function renderIntro() {
    var list = pick('channel', null, 'video').sort(function (a, b) { return a.lang === b.lang ? 0 : (a.lang === 'en' ? -1 : 1); });
    $('intro').hidden = !list.length;
    $('intro-grid').innerHTML = list.map(function (v) {
      return '<a class="intro-card" href="' + page(v) + '" lang="' + v.lang + '">' +
        '<span class="play" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24"><path d="M8 5l11 7-11 7z" fill="#fff"/></svg></span>' +
        '<span><span class="kicker">' + S[v.lang].lang_name + '</span><span class="t">' + esc(v.title) + '</span></span></a>';
    }).join('');
  }

  /* diagnosis columns */
  function renderColumns() {
    ['en', 'es'].forEach(function (L) {
      var html = '';
      DX.forEach(function (s) {
        var n = pick(s.key, L, 'video').length, r = pick(s.key, L, 'short').length;
        if (!n && !r) return;
        var on = state.topic === s.key && state.oLang === L;
        html += '<button type="button" class="dx" lang="' + L + '" style="' + vars(s) + '" data-key="' + s.key + '" data-lang="' + L +
          '" aria-expanded="' + on + '" aria-controls="panel"><span>' + esc(s[L]) + '</span><span class="n">' + counts(n, r, L) + '</span></button>';
      });
      $('list-' + L).innerHTML = html;
    });
  }

  /* orbits: one ring per series, one tile per item */
  function renderOrbits() {
    var active = DX.filter(function (s) { return pick(s.key).length; });
    var maxR = 0, html = '';
    active.forEach(function (s, i) {
      var n = pick(s.key).length, R = 90 + i * 44 + n * 1.5, dim = state.topic && state.topic !== s.key;
      maxR = Math.max(maxR, R);
      var tiles = '';
      for (var j = 0; j < n; j++) {
        tiles += '<span class="tile" style="background:' + s.color + ';box-shadow:0 0 12px ' + s.color + ';transform:rotateZ(' + (j * 360 / n).toFixed(2) + 'deg) translateX(' + R + 'px)"></span>';
      }
      html += '<div class="ring' + (dim ? ' dim' : '') + '" style="left:' + (-R) + 'px;top:' + (-R) + 'px;width:' + (2 * R) + 'px;height:' + (2 * R) +
        'px;border:2px solid ' + s.color + '66;animation-duration:' + (28 + i * 10) + 's' + (i % 2 ? ';animation-direction:reverse' : '') + '">' + tiles + '</div>';
    });
    var o = $('orbits');
    o.innerHTML = html;
    o.setAttribute('data-maxr', maxR);
    fitOrbits();
  }
  function fitOrbits() {
    var o = $('orbits'), st = $('stage');
    var maxR = +o.getAttribute('data-maxr') || 200;
    var k = Math.min(1.15, (st.clientWidth - 40) / (2 * maxR + 30));
    o.style.setProperty('--k', Math.max(0.45, k).toFixed(3));
  }

  /* panel */
  function renderPanel() {
    var panel = $('panel'), st = $('stage');
    if (!state.topic) { panel.hidden = true; st.classList.remove('picked'); return; }
    var s = META[state.topic], L = state.oLang, t = S[L];
    var vids = pick(s.key, L, 'video'), reels = pick(s.key, L, 'short');
    panel.setAttribute('lang', L);
    panel.setAttribute('style', vars(s));
    var html = '<div class="panel-head"><h3 id="panel-title" tabindex="-1" style="color:' + s.color + '">' + esc(s[L]) + '</h3>' +
      '<button type="button" class="close" id="panel-close" aria-label="' + esc(t.close) + '">&#215;</button></div>' +
      '<p class="note">' + esc(t.sync) + '</p>';
    if (vids.length) {
      html += '<p class="label">' + esc(t.full_videos) + '</p><ol class="vlist">' + vids.map(function (v, i) {
        return '<li><a href="' + page(v) + '"><span class="num">' + (i + 1) + '</span><span>' + esc(v.title) + '</span></a></li>';
      }).join('') + '</ol>';
    }
    if (reels.length) {
      html += '<p class="label">' + esc(t.short_reels) + '</p><ul class="reels">' + reels.map(function (v) {
        return '<li><a class="reel" href="' + page(v) + '">' + esc(v.title) + '</a></li>';
      }).join('') + '</ul>';
    }
    panel.innerHTML = html;
    panel.hidden = false;
    st.classList.add('picked');
    $('panel-close').addEventListener('click', close);
  }
  function open(key, L, btn) {
    state.topic = key; state.oLang = L; state.opener = { key: key, lang: L };
    renderColumns(); renderOrbits(); renderPanel();
    var st = $('stage'), r = st.getBoundingClientRect();
    if (r.top < 0 || r.bottom > window.innerHeight) st.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
    var h = $('panel-title');
    if (h) h.focus({ preventScroll: true });
  }
  function close() {
    var o = state.opener;
    state.topic = null;
    renderColumns(); renderOrbits(); renderPanel();
    if (o) {
      var b = document.querySelector('.dx[data-key="' + o.key + '"][data-lang="' + o.lang + '"]');
      if (b) b.focus();
    }
  }

  /* shorts strip for the current language */
  function renderShorts() {
    var L = state.lang, items = [];
    cfg.series.forEach(function (s) { items = items.concat(pick(s.key, L, 'short')); });
    $('shorts').hidden = !items.length;
    $('strip').innerHTML = items.map(function (v) {
      var s = META[v.series] || META.other;
      return '<li><a class="short" href="' + page(v) + '" style="' + vars(s) + '"><span class="k">' + esc(s[L]) + '</span><span class="t">' + esc(v.title) + '</span></a></li>';
    }).join('');
  }

  function renderAll() {
    applyStrings(); renderIntro(); renderColumns(); renderOrbits(); renderPanel(); renderShorts();
  }

  /* events */
  document.querySelector('.lang-toggle').addEventListener('click', function (e) {
    var b = e.target.closest('button[data-lang]');
    if (!b || b.getAttribute('data-lang') === state.lang) return;
    state.lang = b.getAttribute('data-lang');
    applyStrings(); renderShorts();
  });
  $('diag-row').addEventListener('click', function (e) {
    var b = e.target.closest('.dx');
    if (!b) return;
    var key = b.getAttribute('data-key'), L = b.getAttribute('data-lang');
    if (state.topic === key && state.oLang === L) close(); else open(key, L, b);
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && state.topic) close(); });
  var rt;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(fitOrbits, 120); });

  renderAll();

  /* fresh data, if the server allows it (not on file://) */
  if (location.protocol !== 'file:' && window.fetch) {
    fetch(cfg.dataUrl, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !Array.isArray(d.videos)) return;
      var known = {};
      cfg.videos.forEach(function (v) { known[v.id] = 1; });
      /* only list videos that already have their own page from the last build */
      var fresh = d.videos.filter(function (v) { return known[v.id]; });
      if (JSON.stringify(fresh) !== JSON.stringify(state.videos)) { state.videos = fresh; renderAll(); }
    }).catch(function () { /* keep inline data */ });
  }
})();
