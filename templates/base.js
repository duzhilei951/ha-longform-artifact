/* HA-longform-artifact · base.js
   渐进增强：JS 失效时所有内容仍可从上到下完整阅读。 */
(function () {
  'use strict';

  var d = document;
  var root = d.documentElement;
  var $ = function (s, c) { return (c || d).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || d).querySelectorAll(s)); };
  var debounce = function (fn, ms) {
    var t;
    return function () {
      var a = arguments, s = this;
      clearTimeout(t);
      t = setTimeout(function () { fn.apply(s, a); }, ms);
    };
  };

  /* ---------- 1. 主题切换 ---------- */
  function initTheme() {
    var btn = $('.theme-btn');
    if (!btn) return;
    var KEY = 'longform.theme.v1';
    function isDark() {
      var attr = root.getAttribute('data-theme');
      if (attr === 'dark') return true;
      if (attr === 'light') return false;
      return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    }
    function render() {
      var dark = isDark();
      btn.innerHTML = dark
        ? '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="8" cy="8" r="2.9" stroke="currentColor" stroke-width="1.3"/><path d="M8 1.5v1.3M8 13.2v1.3M14.5 8h-1.3M2.8 8H1.5M12.6 3.4l-.9.9M4.3 11.7l-.9.9M12.6 12.6l-.9-.9M4.3 4.3l-.9-.9" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg><span>浅色</span>'
        : '<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M13.5 9.6A5.75 5.75 0 0 1 6.4 2.5a5.75 5.75 0 1 0 7.1 7.1Z" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg><span>深色</span>';
      btn.setAttribute('aria-label', dark ? '切换到浅色模式' : '切换到深色模式');
      btn.setAttribute('aria-pressed', dark ? 'true' : 'false');
    }
    btn.addEventListener('click', function () {
      var next = isDark() ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem(KEY, next); } catch (e) {}
      render();
    });
    render();
  }

  /* ---------- 2. 动态吸顶安全距（防锚点跳转遮挡） ---------- */
  function syncStickyOffset() {
    var header = $('.reader-header');
    var chips = $('.chips-toc');
    var offset = 20;
    if (header && getComputedStyle(header).position === 'sticky') {
      offset += header.getBoundingClientRect().height;
    }
    if (chips && getComputedStyle(chips).position === 'sticky') {
      offset += chips.getBoundingClientRect().height;
    }
    root.style.setProperty('--sticky-offset', Math.round(offset) + 'px');
  }

  /* ---------- 3. 阅读进度 ---------- */
  function initProgress() {
    var label = $('.progress');
    var pct = $('.fab .pct');
    var ticking = false;
    function update() {
      ticking = false;
      var h = root.scrollHeight - window.innerHeight;
      var y = window.pageYOffset || root.scrollTop || 0;
      var p = h > 0 ? Math.min(100, Math.max(0, Math.round((y / h) * 100))) : 0;
      if (label) label.textContent = '已读 ' + p + '%';
      if (pct) pct.textContent = p + '%';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener('resize', debounce(update, 120));
    window.addEventListener('load', update);
    update();
  }

  /* ---------- 4. 目录滚动高亮 ---------- */
  function initSpy() {
    var links = $$('.sidebar a[href^="#"], .sheet-list a[href^="#"], .chips-toc a[href^="#"]');
    var sections = $$('.section[id]');
    if (!links.length || !sections.length) return;
    function update() {
      var stickyVal = parseFloat(getComputedStyle(root).getPropertyValue('--sticky-offset')) || 84;
      var threshold = stickyVal + Math.min(120, window.innerHeight * 0.18);
      var active = sections[0];
      var best = -Infinity;
      sections.forEach(function (s) {
        var top = s.getBoundingClientRect().top;
        if (top <= threshold && top > best) { active = s; best = top; }
      });
      links.forEach(function (a) {
        var on = a.getAttribute('href') === '#' + active.id;
        a.classList.toggle('on', on);
        if (on) a.setAttribute('aria-current', 'location');
        else a.removeAttribute('aria-current');
      });
    }
    update();
    window.addEventListener('scroll', debounce(update, 40), { passive: true });
    window.addEventListener('resize', debounce(update, 80));
  }

  /* ---------- 5. 手机目录抽屉 ---------- */
  function initTocSheet() {
    var fab = $('.fab');
    var sheet = $('.sheet');
    var scrim = $('.scrim');
    if (!fab || !sheet || !scrim) return;
    var lastFocus = null;

    function open() {
      lastFocus = d.activeElement;
      sheet.classList.add('on');
      scrim.classList.add('on');
      sheet.setAttribute('aria-hidden', 'false');
      fab.setAttribute('aria-expanded', 'true');
      var close = $('.sheet-close', sheet);
      if (close) close.focus();
    }
    function close() {
      var wasOpen = sheet.classList.contains('on');
      sheet.classList.remove('on');
      scrim.classList.remove('on');
      sheet.setAttribute('aria-hidden', 'true');
      fab.setAttribute('aria-expanded', 'false');
      if (wasOpen && lastFocus && lastFocus.isConnected) lastFocus.focus();
    }
    fab.addEventListener('click', function () {
      sheet.classList.contains('on') ? close() : open();
    });
    scrim.addEventListener('click', close);
    var closeBtn = $('.sheet-close', sheet);
    if (closeBtn) closeBtn.addEventListener('click', close);
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
    sheet.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a[href^="#"]')) close();
    });

    function visible() {
      var scrollable = root.scrollHeight > window.innerHeight + 4;
      fab.classList.toggle('show', scrollable && window.innerWidth < 1100);
    }
    visible();
    window.addEventListener('resize', debounce(visible, 120));
    window.addEventListener('load', visible);
    if (window.ResizeObserver) new ResizeObserver(debounce(visible, 80)).observe(d.body);
  }

  /* ---------- 6. 表格横滑提示 ---------- */
  function initTables() {
    $$('.table-box').forEach(function (box) {
      var scroller = $('.table-scroll', box);
      if (!scroller) return;
      function measure() {
        box.classList.toggle('can-scroll', scroller.scrollWidth > scroller.clientWidth + 1);
      }
      measure();
      window.addEventListener('resize', debounce(measure, 120));
      window.addEventListener('load', measure);
      if (window.ResizeObserver) new ResizeObserver(debounce(measure, 80)).observe(scroller);
    });
  }

  /* ---------- 7. 卡片分类筛选 ---------- */
  function initCardFilters() {
    $$('[data-card-group]').forEach(function (group) {
      var btns = $$('.filter-btn', group);
      var cards = $$('.card', group);
      var countEl = $('.filter-count', group);
      if (!btns.length || !cards.length) return;
      function apply(cat) {
        var shown = 0;
        cards.forEach(function (c) {
          var match = cat === '__all__' || c.getAttribute('data-cat') === cat;
          c.classList.toggle('is-hidden', !match);
          if (match) shown++;
        });
        btns.forEach(function (b) {
          var on = b.getAttribute('data-filter') === cat;
          b.classList.toggle('on', on);
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        if (countEl) countEl.textContent = '显示 ' + shown + ' / ' + cards.length + ' 项';
      }
      btns.forEach(function (b) {
        b.addEventListener('click', function () { apply(b.getAttribute('data-filter')); });
      });
      apply('__all__');
    });
  }

  /* ---------- 8. 交互式检查清单 ---------- */
  function initChecklists() {
    var docId = root.getAttribute('data-doc-id') || 'doc';
    $$('[data-checklist]').forEach(function (box, idx) {
      var boxes = $$('input[type="checkbox"]', box);
      var summary = $('.check-summary', box);
      var key = box.getAttribute('data-persist') || (docId + '.check.' + idx);
      try {
        var saved = JSON.parse(localStorage.getItem(key) || 'null');
        if (Array.isArray(saved)) {
          boxes.forEach(function (b, i) { if (saved[i]) b.checked = true; });
        }
      } catch (e) {}
      function update() {
        var done = boxes.filter(function (b) { return b.checked; }).length;
        if (summary) summary.textContent = '已完成 ' + done + ' / ' + boxes.length;
        try {
          localStorage.setItem(key, JSON.stringify(boxes.map(function (b) { return b.checked; })));
        } catch (e) {}
      }
      boxes.forEach(function (b) { b.addEventListener('change', update); });
      update();
    });
  }

  function init() {
    try { initTheme(); } catch (e) {}
    try { syncStickyOffset(); } catch (e) {}
    window.addEventListener('resize', debounce(syncStickyOffset, 120));
    try { initProgress(); } catch (e) {}
    try { initSpy(); } catch (e) {}
    try { initTocSheet(); } catch (e) {}
    try { initTables(); } catch (e) {}
    try { initCardFilters(); } catch (e) {}
    try { initChecklists(); } catch (e) {}
  }

  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', init);
  else init();
})();
