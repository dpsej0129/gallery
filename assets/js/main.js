(function () {
  'use strict';
  var root = document.documentElement;

  /* ── 테마 전환 ── */
  var tbtn = document.querySelector('.theme-toggle');
  if (tbtn) {
    tbtn.addEventListener('click', function () {
      var cur = root.dataset.theme ||
        (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
      var next = cur === 'dark' ? 'light' : 'dark';
      root.dataset.theme = next;
      try { localStorage.setItem('theme', next); } catch (e) {}
    });
  }

  /* ── 외부 이미지 로드 실패 시 숨김 (북마크 썸네일 등) ── */
  document.querySelectorAll('img[referrerpolicy]').forEach(function (img) {
    img.addEventListener('error', function () { img.style.display = 'none'; });
  });

  /* ── 아카이브 필터 / 검색 ── */
  var filters = document.querySelectorAll('.filter');
  var search = document.querySelector('.search input');
  var items = document.querySelectorAll('.arch-item');
  var empty = document.querySelector('.arch-empty');
  var active = 'all';
  function applyFilter() {
    var q = search ? search.value.trim().toLowerCase() : '';
    var shown = 0;
    items.forEach(function (li) {
      var ok = (active === 'all' || li.dataset.cat === active) && (!q || li.dataset.search.indexOf(q) !== -1);
      li.hidden = !ok;
      if (ok) shown++;
    });
    document.querySelectorAll('.arch-sem').forEach(function (sec) {
      sec.hidden = !sec.querySelector('.arch-item:not([hidden])');
    });
    if (empty) empty.hidden = shown !== 0;
  }
  filters.forEach(function (b) {
    b.addEventListener('click', function () {
      active = b.dataset.filter;
      filters.forEach(function (x) {
        var on = x === b;
        x.classList.toggle('is-active', on);
        x.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      applyFilter();
    });
  });
  if (search) search.addEventListener('input', applyFilter);

  /* ── 코드 블록: 복사 / 펼치기 ── */
  document.querySelectorAll('.code-block').forEach(function (block) {
    var copy = block.querySelector('.code-copy');
    var code = block.querySelector('code');
    if (copy && code) {
      copy.addEventListener('click', function () {
        var text = code.textContent;
        var done = function () { copy.textContent = '복사됨 ✓'; setTimeout(function () { copy.textContent = '복사'; }, 1500); };
        if (navigator.clipboard && window.isSecureContext) {
          navigator.clipboard.writeText(text).then(done, function () {});
        } else {
          var ta = document.createElement('textarea');
          ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
          document.body.appendChild(ta); ta.select();
          try { document.execCommand('copy'); done(); } catch (e) {}
          document.body.removeChild(ta);
        }
      });
    }
    var tg = block.querySelector('.code-toggle');
    if (tg) {
      var label = tg.textContent;
      tg.addEventListener('click', function () {
        var collapsed = block.classList.toggle('is-collapsed');
        tg.textContent = collapsed ? label : '코드 접기';
        tg.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
        if (collapsed) block.scrollIntoView({ block: 'nearest' });
      });
    }
  });

  /* ── 유튜브: 클릭 시에만 플레이어 로드 ── */
  document.querySelectorAll('.embed-yt').forEach(function (box) {
    var btn = box.querySelector('.yt-play');
    btn.addEventListener('click', function () {
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + box.dataset.yt + '?autoplay=1';
      f.title = 'YouTube 영상';
      f.allow = 'accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      btn.replaceWith(f);
    });
  });

  /* ── 라이트박스 ── */
  var lb = document.querySelector('.lightbox');
  var links = Array.prototype.slice.call(document.querySelectorAll('[data-lightbox]'));
  if (!lb || !links.length) return;
  var img = lb.querySelector('.lb-img');
  var cap = lb.querySelector('.lb-caption');
  var cnt = lb.querySelector('.lb-count');
  var open = lb.querySelector('.lb-open');
  var stage = lb.querySelector('.lb-stage');
  var idx = 0, lastFocus = null;

  function show(i) {
    idx = (i + links.length) % links.length;
    var a = links[idx];
    lb.classList.remove('is-zoomed');
    img.src = a.getAttribute('href');
    var c = a.dataset.caption || (a.querySelector('img') && a.querySelector('img').alt) || '';
    img.alt = c;
    cap.textContent = c;
    cnt.textContent = (idx + 1) + ' / ' + links.length;
    open.href = a.getAttribute('href');
    // 이웃 이미지 미리 불러오기
    [idx + 1, idx - 1].forEach(function (j) {
      var n = links[(j + links.length) % links.length];
      if (n) { var p = new Image(); p.src = n.getAttribute('href'); }
    });
  }
  function openLb(i) {
    lastFocus = document.activeElement;
    lb.hidden = false;
    lb.classList.toggle('is-single', links.length < 2);
    document.body.classList.add('lb-open');
    show(i);
    lb.querySelector('.lb-close').focus();
  }
  function closeLb() {
    lb.hidden = true;
    document.body.classList.remove('lb-open');
    img.removeAttribute('src');
    if (lastFocus) lastFocus.focus();
  }
  links.forEach(function (a, i) {
    a.addEventListener('click', function (e) {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      openLb(i);
    });
  });
  lb.querySelector('.lb-close').addEventListener('click', closeLb);
  lb.querySelector('.lb-prev').addEventListener('click', function () { show(idx - 1); });
  lb.querySelector('.lb-next').addEventListener('click', function () { show(idx + 1); });
  stage.addEventListener('click', function (e) { if (e.target === stage) closeLb(); });
  img.addEventListener('click', function (e) {
    // 원본 크기로 확대/축소 (이미지가 화면보다 클 때만)
    if (img.naturalWidth <= stage.clientWidth && img.naturalHeight <= stage.clientHeight && !lb.classList.contains('is-zoomed')) return;
    var zoomed = lb.classList.toggle('is-zoomed');
    if (zoomed) {
      var r = img.getBoundingClientRect();
      var fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
      requestAnimationFrame(function () {
        stage.scrollLeft = img.offsetWidth * fx - stage.clientWidth / 2;
        stage.scrollTop = img.offsetHeight * fy - stage.clientHeight / 2;
      });
    }
  });
  document.addEventListener('keydown', function (e) {
    if (lb.hidden) return;
    if (e.key === 'Escape') closeLb();
    else if (e.key === 'ArrowLeft') show(idx - 1);
    else if (e.key === 'ArrowRight') show(idx + 1);
    else if (e.key === 'Tab') {
      var f = Array.prototype.filter.call(lb.querySelectorAll('button, a[href]'), function (el) { return el.offsetParent !== null; });
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  // 스와이프
  var sx = 0, sy = 0, touching = false;
  stage.addEventListener('touchstart', function (e) {
    if (e.touches.length !== 1 || lb.classList.contains('is-zoomed')) { touching = false; return; }
    touching = true; sx = e.touches[0].clientX; sy = e.touches[0].clientY;
  }, { passive: true });
  stage.addEventListener('touchend', function (e) {
    if (!touching) return;
    touching = false;
    var dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) show(idx + (dx < 0 ? 1 : -1));
    else if (dy > 90 && Math.abs(dy) > Math.abs(dx)) closeLb();
  }, { passive: true });
})();
