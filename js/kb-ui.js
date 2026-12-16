/*!
 * PhotoKB - Client-Side Studio UI Controller
 * Wires global shell (#theme-toggle, #nav-toggle, #nav-start-btn, #lang-switcher,
 * #mobile-sticky-bar, #btn-copy-email), procedural high-res Demo Samples per tool mode,
 * 1-20 batch upload/drag-drop/paste with inline thumbnail chips, 4-tab mode switcher
 * (Exact KB | By % | Dimensions | Crop & Bg), interactive 8-handle crop overlay,
 * on-canvas quick toolbar, Before/After split slider, ZIP batch archive, and PDF export.
 */
(function () {
  'use strict';

  var THEME_KEY = 'pkb_theme';
  var MAX_BATCH_FILES = 20;
  var I18N = {};

  function $(id) {
    return document.getElementById(id);
  }

  function qs(root, sel) {
    return root ? root.querySelector(sel) : null;
  }

  function qsa(root, sel) {
    return root ? Array.prototype.slice.call(root.querySelectorAll(sel)) : [];
  }

  function loadI18nData() {
    var el = $('i18n-data');
    if (!el) return {};
    try {
      var parsed = JSON.parse(el.textContent || '{}');
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch (e) {
      return {};
    }
  }

  function tx(key, fallback) {
    var v = I18N && I18N[key];
    return typeof v === 'string' && v.trim() ? v : fallback;
  }

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  function formatKB(bytes) {
    var b = Math.max(0, Number(bytes) || 0);
    var kb = b / 1024;
    if (kb >= 1024) {
      return (kb / 1024).toFixed(2) + ' MB (' + Math.round(kb) + ' KB)';
    }
    return kb.toFixed(1) + ' KB';
  }

  function formatDeltaPct(origBytes, newBytes) {
    if (!origBytes || origBytes <= 0) return '0%';
    var pct = ((newBytes - origBytes) / origBytes) * 100;
    var rounded = Math.round(pct);
    if (rounded > 0) return '+' + rounded + '%';
    return rounded + '%';
  }

  function stripExt(name) {
    var s = String(name || 'photo');
    var idx = s.lastIndexOf('.');
    return idx > 0 ? s.slice(0, idx) : s;
  }

  function sanitizeBaseName(name) {
    var clean = stripExt(name).replace(/[^a-zA-Z0-9._-]+/g, '-').replace(/^-+|-+$/g, '');
    return clean || 'photo';
  }

  function getExtForMime(mime) {
    if (mime === 'image/png') return 'png';
    if (mime === 'image/webp') return 'webp';
    if (mime === 'application/pdf') return 'pdf';
    return 'jpg';
  }

  function blobToUint8Array(blob) {
    if (!blob) return Promise.resolve(new Uint8Array(0));
    if (typeof blob.arrayBuffer === 'function') {
      return blob.arrayBuffer().then(function (buf) {
        return new Uint8Array(buf);
      });
    }
    return new Response(blob).arrayBuffer().then(function (buf) {
      return new Uint8Array(buf);
    });
  }

  function triggerDownload(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1500);
  }

  function setStatusToast(msg, isError) {
    var box = $('export-status') || $('toast-status');
    if (!box) {
      var resCard = $('result-card');
      if (!resCard) return;
      box = document.createElement('div');
      box.id = 'export-status';
      box.className = 'export-status';
      box.setAttribute('role', 'status');
      box.setAttribute('aria-live', 'polite');
      resCard.appendChild(box);
    }
    box.textContent = msg;
    box.hidden = false;
    box.classList.toggle('is-error', Boolean(isError));
    clearTimeout(box._hideTimer);
    box._hideTimer = setTimeout(function () {
      box.hidden = true;
    }, 3400);
  }

  function getHeaderOffset() {
    var header = $('site-header');
    var h = header ? header.getBoundingClientRect().height : 64;
    return Math.max(40, Math.round(h || 64)) + 10;
  }

  function smoothScrollWithOffset(target) {
    if (!target) return;
    var top = window.scrollY + target.getBoundingClientRect().top - getHeaderOffset();
    window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
  }

  function fallbackCopyText(txt) {
    var ta = document.createElement('textarea');
    ta.value = txt;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand('copy');
    } catch (e) {
      // Ignore
    }
    document.body.removeChild(ta);
  }

  /* ========================================================================
     Global Shell Controls: Theme, Mobile Nav, Start CTA, Language, Email Copy
     ======================================================================== */
  function initThemeToggle() {
    var html = document.documentElement;
    var btn = $('theme-toggle');
    var saved = '';
    try {
      saved = localStorage.getItem(THEME_KEY) || '';
    } catch (e) {
      saved = '';
    }
    var initial = saved === 'dark' || saved === 'day'
      ? saved
      : (html.getAttribute('data-theme') || 'day');

    function applyTheme(theme) {
      html.setAttribute('data-theme', theme);
      if (btn) {
        var isDark = theme === 'dark';
        btn.setAttribute('aria-pressed', isDark ? 'true' : 'false');
        var sun = $('icon-sun') || qs(btn, '.icon-sun, [data-theme-icon="sun"]');
        var moon = $('icon-moon') || qs(btn, '.icon-moon, [data-theme-icon="moon"]');
        if (sun && moon) {
          sun.style.display = isDark ? 'inline-flex' : 'none';
          moon.style.display = isDark ? 'none' : 'inline-flex';
          sun.toggleAttribute('hidden', !isDark);
          moon.toggleAttribute('hidden', isDark);
        } else if (!qs(btn, 'svg')) {
          btn.textContent = isDark ? 'Light' : 'Dark';
        }
      }
      try {
        localStorage.setItem(THEME_KEY, theme);
      } catch (e) {
        // Ignore storage error
      }
    }

    applyTheme(initial);

    if (btn) {
      btn.addEventListener('click', function () {
        var cur = html.getAttribute('data-theme') === 'dark' ? 'dark' : 'day';
        applyTheme(cur === 'dark' ? 'day' : 'dark');
      });
    }
  }

  function initMobileNav() {
    var toggle = $('nav-toggle');
    var nav = $('main-nav');
    if (!toggle || !nav) return;

    function setOpen(open) {
      nav.classList.toggle('is-open', open);
      nav.classList.toggle('open', open);
      nav.setAttribute('data-open', open ? 'true' : 'false');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    toggle.addEventListener('click', function (e) {
      e.stopPropagation();
      var isOpen = nav.classList.contains('is-open') || nav.classList.contains('open');
      setOpen(!isOpen);
    });

    qsa(nav, 'a').forEach(function (link) {
      link.addEventListener('click', function () {
        setOpen(false);
      });
    });

    document.addEventListener('click', function (e) {
      if (!nav.contains(e.target) && e.target !== toggle) {
        setOpen(false);
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        setOpen(false);
      }
    });
  }

  function initLangSwitcher() {
    var sel = $('lang-switcher');
    if (!sel) return;
    sel.addEventListener('change', function () {
      var val = String(sel.value || '').trim();
      if (!val) return;
      var target = '';
      if (val.indexOf('/') === 0 || val.indexOf('http') === 0) {
        target = val;
      } else if (val === 'en') {
        target = '/';
      } else {
        target = '/' + val + '/';
      }
      if (window.location.pathname !== target) {
        window.location.href = target;
      }
    });
  }

  function initNavStartAndSticky() {
    var startBtn = $('nav-start-btn');
    var calc = $('calculator');
    if (startBtn) {
      startBtn.addEventListener('click', function (e) {
        if (!calc) return;
        var tag = startBtn.tagName;
        if (tag === 'A' || tag === 'BUTTON') {
          e.preventDefault();
        }
        var scrollTarget = $('tool-shell') || $('drop-zone') || calc;
        var focusTarget = $('drop-zone') || scrollTarget;
        smoothScrollWithOffset(scrollTarget);
        focusTarget.classList.add('is-highlighted');
        setTimeout(function () {
          focusTarget.classList.remove('is-highlighted');
        }, 1200);
        if (typeof focusTarget.focus === 'function') {
          try {
            focusTarget.focus({ preventScroll: true });
          } catch (err) {
            // Ignore focus option fallback
          }
        }
      });
    }

    var stickyBar = $('mobile-sticky-bar');
    if (stickyBar) {
      var ctaBtn = $('sticky-cta-btn') || qs(stickyBar, 'a[href="#result-card"], .mobile-sticky-cta');
      if (ctaBtn) {
        ctaBtn.addEventListener('click', function (e) {
          var res = $('result-card');
          if (!res) return;
          e.preventDefault();
          smoothScrollWithOffset(res);
        });
      }

      var watchTarget = $('btn-download') || qs(document, '.export-actions');
      if (watchTarget) {
        var checkStickyVis = function () {
          var r = watchTarget.getBoundingClientRect();
          var inView = r.top < (window.innerHeight - 4) && r.bottom > 56;
          stickyBar.classList.toggle('is-hidden', inView);
        };
        if (typeof IntersectionObserver !== 'undefined') {
          var obs = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
              if (entry.isIntersecting) {
                stickyBar.classList.add('is-hidden');
              } else {
                checkStickyVis();
              }
            });
          }, { threshold: 0.01, rootMargin: '0px 0px -4px 0px' });
          obs.observe(watchTarget);
        }
        window.addEventListener('scroll', checkStickyVis, { passive: true });
        window.addEventListener('resize', checkStickyVis, { passive: true });
        checkStickyVis();
      }
    }
  }

  function initContactCopyEmail() {
    var btn = $('btn-copy-email');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var email = btn.getAttribute('data-email') || 'kpimple234+photokb@gmail.com';
      var orig = btn.dataset.origLabel || btn.textContent;
      btn.dataset.origLabel = orig;

      function onCopied() {
        btn.textContent = tx('btn_copied', 'Copied!');
        setTimeout(function () {
          btn.textContent = orig;
        }, 2000);
      }

      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        navigator.clipboard.writeText(email).then(onCopied).catch(function () {
          fallbackCopyText(email);
          onCopied();
        });
      } else {
        fallbackCopyText(email);
        onCopied();
      }
    });
  }

  /* ========================================================================
     Procedural High-Res Demo Sample Generators per Tool Mode
     ======================================================================== */
  function makeCanvas(w, h) {
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    return c;
  }

  function buildCompressDemoCanvas() {
    var w = 440;
    var h = 330;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    var sky = ctx.createLinearGradient(0, 0, 0, h * 0.65);
    sky.addColorStop(0, '#1d4ed8');
    sky.addColorStop(0.42, '#60a5fa');
    sky.addColorStop(0.75, '#fde68a');
    sky.addColorStop(1, '#fb923c');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    var sun = ctx.createRadialGradient(w * 0.72, h * 0.34, 6, w * 0.72, h * 0.34, 95);
    sun.addColorStop(0, 'rgba(255,255,240,0.98)');
    sun.addColorStop(0.35, 'rgba(254,215,170,0.65)');
    sun.addColorStop(1, 'rgba(251,146,60,0)');
    ctx.fillStyle = sun;
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#3b5998';
    ctx.beginPath();
    ctx.moveTo(0, h * 0.56);
    for (var x1 = 0; x1 <= w; x1 += 10) {
      var y1 = h * 0.48 + Math.sin(x1 * 0.025) * 18 + Math.cos(x1 * 0.07) * 8;
      ctx.lineTo(x1, y1);
    }
    ctx.lineTo(w, h);
    ctx.lineTo(0, h);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.moveTo(0, h * 0.68);
    for (var x2 = 0; x2 <= w; x2 += 8) {
      var y2 = h * 0.57 + Math.sin(x2 * 0.032 + 1.2) * 24 + Math.cos(x2 * 0.09) * 10;
      ctx.lineTo(x2, y2);
    }
    ctx.lineTo(w, h);
    ctx.lineTo(0, h);
    ctx.closePath();
    ctx.fill();

    var water = ctx.createLinearGradient(0, h * 0.66, 0, h);
    water.addColorStop(0, '#1e3a5f');
    water.addColorStop(0.5, '#2563eb');
    water.addColorStop(1, '#0f172a');
    ctx.fillStyle = water;
    ctx.fillRect(0, h * 0.66, w, h * 0.34);

    for (var ry = Math.floor(h * 0.67); ry < h; ry += 3) {
      var alpha = 0.08 + ((ry * 13) % 10) * 0.015;
      ctx.fillStyle = ry % 6 === 0 ? 'rgba(254,243,199,' + alpha + ')' : 'rgba(147,197,253,' + alpha + ')';
      var rw = 24 + ((ry * 37) % 90);
      var rx = (w * 0.72 - rw * 0.5) + Math.sin(ry * 0.4) * 28;
      ctx.fillRect(rx, ry, rw, 1.5);
    }

    for (var t = 0; t < 28; t++) {
      var tx = (t * 17 + 9) % w;
      var th = 22 + ((t * 29) % 34);
      var ty = h * 0.68;
      ctx.fillStyle = t % 2 === 0 ? '#0f172a' : '#14532d';
      ctx.beginPath();
      ctx.moveTo(tx, ty - th);
      ctx.lineTo(tx - th * 0.28, ty);
      ctx.lineTo(tx + th * 0.28, ty);
      ctx.closePath();
      ctx.fill();
    }

    var imgData = ctx.getImageData(0, 0, w, h);
    var d = imgData.data;
    var seed = 1337;
    for (var i = 0; i < d.length; i += 4) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      var n = ((seed >>> 24) & 31) - 16;
      d[i] = clamp(d[i] + n, 0, 255);
      d[i + 1] = clamp(d[i + 1] + n, 0, 255);
      d[i + 2] = clamp(d[i + 2] + n, 0, 255);
    }
    ctx.putImageData(imgData, 0, 0);
    return c;
  }

  function buildIncreaseDemoCanvas() {
    var w = 140;
    var h = 110;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    var bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, '#eff6ff');
    bg.addColorStop(1, '#dbeafe');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#2563eb';
    ctx.beginPath();
    ctx.arc(w / 2, h * 0.42, 22, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#1e40af';
    ctx.beginPath();
    ctx.arc(w / 2, h * 0.96, 36, Math.PI, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(w / 2, h * 0.39, 9, 0, Math.PI * 2);
    ctx.fill();

    return c;
  }

  function buildPassportDemoCanvas() {
    var w = 413;
    var h = 531;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    var wall = ctx.createRadialGradient(w * 0.5, h * 0.35, 30, w * 0.5, h * 0.45, w * 0.85);
    wall.addColorStop(0, '#ebedf2');
    wall.addColorStop(1, '#d4d9e2');
    ctx.fillStyle = wall;
    ctx.fillRect(0, 0, w, h);

    var sh = ctx.createRadialGradient(w * 0.53, h * 0.5, 20, w * 0.53, h * 0.5, 190);
    sh.addColorStop(0, 'rgba(148,163,184,0.28)');
    sh.addColorStop(1, 'rgba(148,163,184,0)');
    ctx.fillStyle = sh;
    ctx.fillRect(0, 0, w, h);

    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.95, 148, 130, 0, Math.PI, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.moveTo(w * 0.39, h * 0.72);
    ctx.lineTo(w * 0.5, h * 0.88);
    ctx.lineTo(w * 0.61, h * 0.72);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#1d4ed8';
    ctx.beginPath();
    ctx.moveTo(w * 0.48, h * 0.75);
    ctx.lineTo(w * 0.52, h * 0.75);
    ctx.lineTo(w * 0.53, h * 0.92);
    ctx.lineTo(w * 0.5, h * 0.96);
    ctx.lineTo(w * 0.47, h * 0.92);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#d49a73';
    ctx.fillRect(w * 0.43, h * 0.61, w * 0.14, h * 0.15);

    var skin = ctx.createRadialGradient(w * 0.47, h * 0.41, 12, w * 0.5, h * 0.45, 95);
    skin.addColorStop(0, '#eec09d');
    skin.addColorStop(1, '#d09269');
    ctx.fillStyle = skin;
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.44, 68, 88, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#1e1b18';
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.30, 72, 46, 0, Math.PI, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(w * 0.41, h * 0.34, 24, 0, Math.PI * 2);
    ctx.arc(w * 0.59, h * 0.34, 24, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#1e1b18';
    ctx.beginPath();
    ctx.ellipse(w * 0.43, h * 0.42, 6, 4.5, 0, 0, Math.PI * 2);
    ctx.ellipse(w * 0.57, h * 0.42, 6, 4.5, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.lineWidth = 3.5;
    ctx.strokeStyle = '#1e1b18';
    ctx.beginPath();
    ctx.moveTo(w * 0.39, h * 0.38);
    ctx.quadraticCurveTo(w * 0.43, h * 0.36, w * 0.47, h * 0.38);
    ctx.moveTo(w * 0.53, h * 0.38);
    ctx.quadraticCurveTo(w * 0.57, h * 0.36, w * 0.61, h * 0.38);
    ctx.stroke();

    ctx.lineWidth = 2.5;
    ctx.strokeStyle = '#8b4a39';
    ctx.beginPath();
    ctx.arc(w * 0.5, h * 0.51, 16, 0.15 * Math.PI, 0.85 * Math.PI);
    ctx.stroke();

    return c;
  }

  function createDemoItem(mode) {
    var canvas;
    var mime = 'image/jpeg';
    var q = 0.94;
    var name = 'demo-photo.jpg';

    if (mode === 'increase') {
      canvas = buildIncreaseDemoCanvas();
      q = 0.68;
      name = 'small-sample.jpg';
    } else if (mode === 'passport') {
      canvas = buildPassportDemoCanvas();
      q = 0.94;
      name = 'passport-sample.jpg';
    } else {
      canvas = buildCompressDemoCanvas();
      mime = 'image/png';
      q = 1.0;
      name = 'demo-landscape.png';
    }

    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) {
        var b = blob || new Blob([], { type: mime });
        var url = URL.createObjectURL(b);
        resolve({
          id: 'demo-' + Date.now(),
          name: name,
          img: canvas,
          natW: canvas.width,
          natH: canvas.height,
          origBytes: b.size,
          origMime: mime,
          thumbUrl: url,
          cropRect: { x: 0, y: 0, w: 1, h: 1 },
          isDemo: true
        });
      }, mime, q);
    });
  }

  /* ========================================================================
     PhotoKB Studio Initializer
     ======================================================================== */
  function initStudio() {
    var calc = $('calculator');
    if (!calc) return;

    var Engine = window.PhotoKBEngine;
    if (!Engine) {
      setStatusToast('PhotoKB Engine failed to load. Please refresh the page.', true);
      return;
    }

    var mode = (calc.getAttribute('data-tool-mode') || 'compress').toLowerCase();
    var previewCanvas = $('preview-canvas');
    if (!previewCanvas) return;

    var state = {
      mode: mode,
      activeTab: 'kb',
      items: [],
      activeIndex: 0,
      targetKB: mode === 'increase' ? 100 : (mode === 'passport' ? 50 : 50),
      minKB: mode === 'increase' ? 100 : (mode === 'passport' ? 20 : 0),
      increaseKB: 100,
      upscaleFactor: 1,
      scalePercent: 100,
      preset: mode === 'passport' ? 'passport-35x45' : 'original',
      unit: mode === 'passport' ? 'cm' : 'px',
      width: mode === 'passport' ? 3.5 : 0,
      height: mode === 'passport' ? 4.5 : 0,
      dimDirty: mode === 'passport',
      lockAspect: true,
      dpi: 300,
      rot: 0,
      flipH: false,
      whitenBg: mode === 'passport',
      whitenThreshold: 208,
      maxWidth: 0,
      smartScale: true,
      quality: 0.92,
      format: 'image/jpeg',
      splitCompare: true,
      splitPct: 50,
      cropOverlayOpen: false,
      cropAspect: null,
      cropRatioKey: 'free',
      draftVisCrop: { x: 0, y: 0, w: 1, h: 1 },
      lastOutputCanvas: null,
      lastOrigCanvas: null,
      lastDecodedImg: null,
      lastEncoded: null,
      lastDims: null,
      lastFinalBlob: null,
      renderToken: 0,
      renderTimer: null
    };

    function getActiveItem() {
      return state.items[state.activeIndex] || null;
    }

    function getActiveCropRect(item) {
      var target = item || getActiveItem();
      if (!target || !target.cropRect) {
        return { x: 0, y: 0, w: 1, h: 1 };
      }
      return Engine.normalizeCropRect(target.cropRect);
    }

    function getEffectiveNatDims(item, includeCrop) {
      var it = item || getActiveItem();
      if (!it) return { w: 0, h: 0 };
      var cr = includeCrop !== false ? getActiveCropRect(it) : { x: 0, y: 0, w: 1, h: 1 };
      var cInfo = Engine.computeCroppedDims(it.natW, it.natH, cr);
      var r = Engine.normRot(state.rot);
      var swapped = r === 90 || r === 270;
      return {
        w: swapped ? cInfo.sh : cInfo.sw,
        h: swapped ? cInfo.sw : cInfo.sh
      };
    }

    function getActiveAspect() {
      var eff = getEffectiveNatDims(getActiveItem(), true);
      return eff.w > 0 && eff.h > 0 ? eff.w / eff.h : 1;
    }

    function formatUnitValue(pxVal, unit, dpi) {
      var v = Engine.fromPixels(pxVal, unit, dpi);
      return v > 0 ? String(v) : '';
    }

    function syncUnitUI(unitVal) {
      var u = String(unitVal || 'px').toLowerCase();
      var dimUnitEl = $('dim-unit');
      if (dimUnitEl && dimUnitEl.value !== u) {
        dimUnitEl.value = u;
      }
      var unitPills = $('unit-pills');
      if (unitPills) {
        qsa(unitPills, 'button').forEach(function (btn) {
          var hit = (btn.getAttribute('data-unit') || '').toLowerCase() === u;
          btn.classList.toggle('active', hit);
          btn.classList.toggle('is-active', hit);
          btn.setAttribute('aria-pressed', hit ? 'true' : 'false');
        });
      }
    }

    function syncPctUI() {
      var range = $('scale-pct-range');
      if (range && Number(range.value) !== state.scalePercent) {
        range.value = String(state.scalePercent);
      }
      var valEl = $('scale-pct-val');
      if (valEl) {
        valEl.textContent = state.scalePercent + '%';
      }
      var pctPresets = $('pct-presets');
      if (pctPresets) {
        qsa(pctPresets, 'button').forEach(function (btn) {
          var p = Number(btn.getAttribute('data-pct') || 0);
          var hit = p === state.scalePercent;
          btn.classList.toggle('active', hit);
          btn.classList.toggle('is-active', hit);
          btn.setAttribute('aria-pressed', hit ? 'true' : 'false');
        });
      }
      updatePctReadout();
    }

    function updatePctReadout() {
      var el = $('pct-dims-readout');
      if (!el) return;
      var item = getActiveItem();
      if (!item) {
        el.textContent = '0 × 0 → 0 × 0 px';
        return;
      }
      var eff = getEffectiveNatDims(item, true);
      var out = Engine.computeTargetDims(item.natW, item.natH, {
        cropRect: getActiveCropRect(item),
        rot: state.rot,
        scalePercent: state.scalePercent,
        preferScalePercent: true,
        preset: 'original',
        maxWidth: state.maxWidth
      });
      el.textContent = eff.w + ' × ' + eff.h + ' → ' + out.width + ' × ' + out.height + ' px';
    }

    function syncDimInputsFromActive(forcePrefill) {
      var dimWidthEl = $('dim-width');
      var dimHeightEl = $('dim-height');
      if (!dimWidthEl && !dimHeightEl) return;

      var item = getActiveItem();
      if (!item) return;

      var eff = getEffectiveNatDims(item, true);
      if (state.preset !== 'original' && Engine.EXAM_PRESETS[state.preset]) {
        var p = Engine.EXAM_PRESETS[state.preset];
        var pDpi = state.dpi || p.dpi || 300;
        var target = Engine.computeTargetDims(item.natW, item.natH, {
          cropRect: getActiveCropRect(item),
          rot: state.rot,
          preset: state.preset,
          unit: state.unit,
          dpi: pDpi,
          maxWidth: state.maxWidth
        });
        if (dimWidthEl) dimWidthEl.value = formatUnitValue(target.width, state.unit, pDpi);
        if (dimHeightEl) dimHeightEl.value = formatUnitValue(target.height, state.unit, pDpi);
        return;
      }

      if (!state.dimDirty || forcePrefill) {
        var scaledW = Math.max(1, Math.round(eff.w * (state.scalePercent / 100)));
        var scaledH = Math.max(1, Math.round(eff.h * (state.scalePercent / 100)));
        if (dimWidthEl) dimWidthEl.value = formatUnitValue(scaledW, state.unit, state.dpi);
        if (dimHeightEl) dimHeightEl.value = formatUnitValue(scaledH, state.unit, state.dpi);
      } else {
        if (dimWidthEl) dimWidthEl.value = state.width > 0 ? String(state.width) : formatUnitValue(eff.w, state.unit, state.dpi);
        if (dimHeightEl) dimHeightEl.value = state.height > 0 ? String(state.height) : formatUnitValue(eff.h, state.unit, state.dpi);
      }
    }

    function updateQualityReadout() {
      var qValEl = $('quality-val');
      if (qValEl) {
        qValEl.textContent = Math.round(state.quality * 100) + '%';
      }
    }

    function syncKbPillUI() {
      var group = $('kb-presets');
      if (!group) return;
      var activeKB = mode === 'increase' ? state.increaseKB : state.targetKB;
      var matched = false;
      var customBtn = null;

      qsa(group, 'button').forEach(function (btn) {
        var kbAttr = btn.getAttribute('data-kb');
        var minAttr = btn.getAttribute('data-min-kb');
        var maxAttr = btn.getAttribute('data-max-kb');
        var isHit = false;

        if (kbAttr === 'custom') {
          customBtn = btn;
        } else if (minAttr != null && maxAttr != null) {
          isHit = Number(minAttr) === state.minKB && Number(maxAttr) === state.targetKB;
        } else if (kbAttr != null) {
          isHit = Number(kbAttr) === activeKB && (mode !== 'passport' || state.minKB === 0);
        }

        if (isHit) matched = true;
        btn.classList.toggle('active', isHit);
        btn.classList.toggle('is-active', isHit);
        btn.setAttribute('aria-pressed', isHit ? 'true' : 'false');
      });

      if (customBtn && !matched) {
        customBtn.classList.add('active', 'is-active');
        customBtn.setAttribute('aria-pressed', 'true');
      }
    }

    function syncFormatUI(fmtVal, skipRender) {
      state.format = fmtVal || 'image/jpeg';
      var qEl = $('quality-range');
      if (qEl) {
        qEl.disabled = state.format === 'image/png';
      }
      var fmtSelect = $('export-format');
      if (fmtSelect && fmtSelect.value !== state.format) {
        fmtSelect.value = state.format;
      }
      var quickGroup = $('quick-format-pills');
      if (quickGroup) {
        qsa(quickGroup, 'button').forEach(function (b) {
          var v = b.getAttribute('data-format') || b.getAttribute('data-value');
          var hit = v === state.format;
          b.classList.toggle('active', hit);
          b.classList.toggle('is-active', hit);
          b.setAttribute('aria-pressed', hit ? 'true' : 'false');
        });
      }
      var dlBtn = $('btn-download');
      if (dlBtn) {
        if (!dlBtn.dataset.origLabel) dlBtn.dataset.origLabel = dlBtn.textContent;
        dlBtn.textContent = state.format === 'application/pdf'
          ? tx('btn_download_pdf', 'Download PDF')
          : dlBtn.dataset.origLabel;
      }
      if (!skipRender) {
        scheduleRender();
      }
    }

    function syncSplitUI() {
      var toggle = $('split-compare-toggle');
      if (toggle) {
        if (toggle.type === 'checkbox') {
          toggle.checked = state.splitCompare;
        } else {
          toggle.classList.toggle('active', state.splitCompare);
          toggle.classList.toggle('is-active', state.splitCompare);
          toggle.setAttribute('aria-pressed', state.splitCompare ? 'true' : 'false');
        }
      }
      var range = $('ba-slider-range');
      if (range) {
        range.value = String(state.splitPct);
        range.disabled = !state.splitCompare || state.cropOverlayOpen;
      }
      var handle = $('ba-slider-handle');
      if (handle) {
        handle.hidden = !state.splitCompare || state.cropOverlayOpen;
        handle.style.left = state.splitPct + '%';
        handle.setAttribute('aria-valuenow', String(state.splitPct));
      }
    }

    function parseCropRatio(ratioKey) {
      var k = String(ratioKey || 'free').toLowerCase();
      if (k === 'free' || k === '0') return null;
      if (k === '1:1' || k === '2:2') return 1;
      var parts = k.split(':');
      if (parts.length === 2) {
        var a = Number(parts[0]);
        var b = Number(parts[1]);
        if (a > 0 && b > 0) return a / b;
      }
      return null;
    }

    function syncCropRatioPills() {
      var group = $('crop-ratio-pills');
      if (!group) return;
      qsa(group, 'button').forEach(function (btn) {
        var r = (btn.getAttribute('data-ratio') || 'free').toLowerCase();
        var hit = r === state.cropRatioKey;
        btn.classList.toggle('active', hit);
        btn.classList.toggle('is-active', hit);
        btn.setAttribute('aria-pressed', hit ? 'true' : 'false');
      });
    }

    function syncCropOverlayBox() {
      var overlay = $('crop-overlay');
      if (!overlay) return;
      var box = qs(overlay, '.crop-box');
      if (!box) return;
      var vr = Engine.normalizeCropRect(state.draftVisCrop);
      box.style.left = (vr.x * 100) + '%';
      box.style.top = (vr.y * 100) + '%';
      box.style.width = (vr.w * 100) + '%';
      box.style.height = (vr.h * 100) + '%';
    }

    function fitDraftCropToAspect(aspectVal) {
      if (!aspectVal || aspectVal <= 0) return;
      var eff = getEffectiveNatDims(getActiveItem(), false);
      var imgW = eff.w || previewCanvas.width || 440;
      var imgH = eff.h || previewCanvas.height || 330;
      var normR = aspectVal * (imgH / imgW);
      var w = 0.84;
      var h = w / normR;
      if (h > 0.88) {
        h = 0.88;
        w = h * normR;
      }
      if (w > 0.92) {
        w = 0.92;
        h = w / normR;
      }
      state.draftVisCrop = Engine.normalizeCropRect({
        x: (1 - w) / 2,
        y: (1 - h) / 2,
        w: w,
        h: h
      });
      syncCropOverlayBox();
    }

    function setCropOverlayOpen(open, skipRender) {
      var overlay = $('crop-overlay');
      var quickCropBtn = $('btn-quick-crop');
      state.cropOverlayOpen = Boolean(open) && Boolean(overlay) && Boolean(getActiveItem());
      if (overlay) {
        overlay.hidden = !state.cropOverlayOpen;
        overlay.style.touchAction = 'none';
      }
      if (quickCropBtn) {
        quickCropBtn.classList.toggle('active', state.cropOverlayOpen);
        quickCropBtn.classList.toggle('is-active', state.cropOverlayOpen);
        quickCropBtn.setAttribute('aria-pressed', state.cropOverlayOpen ? 'true' : 'false');
      }
      if (state.cropOverlayOpen) {
        var curSrcCrop = getActiveCropRect();
        state.draftVisCrop = Engine.sourceCropToVisualRect(curSrcCrop, state.rot, state.flipH);
        syncCropOverlayBox();
      }
      syncSplitUI();
      if (!skipRender) {
        scheduleRender(true);
      }
    }

    function switchModeTab(nextMode) {
      var tabsWrap = $('resize-mode-tabs');
      if (!tabsWrap) return;
      var validModes = ['kb', 'pct', 'dims', 'crop'];
      var targetMode = validModes.indexOf(nextMode) !== -1 ? nextMode : 'kb';
      var prevMode = state.activeTab;
      state.activeTab = targetMode;

      qsa(tabsWrap, '[data-mode]').forEach(function (btn) {
        var m = btn.getAttribute('data-mode');
        var hit = m === targetMode;
        btn.classList.toggle('active', hit);
        btn.classList.toggle('is-active', hit);
        btn.setAttribute('aria-selected', hit ? 'true' : 'false');
        btn.setAttribute('tabindex', hit ? '0' : '-1');
      });

      validModes.forEach(function (m) {
        var panel = $('tab-panel-' + m) || $('panel-mode-' + m) || qs(calc, '[data-mode-panel="' + m + '"]');
        if (panel) {
          panel.hidden = m !== targetMode;
        }
      });

      if (targetMode === 'dims') {
        syncDimInputsFromActive(false);
        syncUnitUI(state.unit);
      } else if (targetMode === 'pct') {
        syncPctUI();
      } else if (targetMode === 'crop') {
        setCropOverlayOpen(true);
      }
      if (prevMode === 'crop' && targetMode !== 'crop' && state.cropOverlayOpen) {
        setCropOverlayOpen(false);
      }
    }

    // Read initial values from HTML DOM if already set by template
    function readInitialDOM() {
      var targetEl = $('target-kb-input');
      if (targetEl && Number(targetEl.value) > 0) {
        state.targetKB = Number(targetEl.value);
      }
      var minEl = $('min-kb-input');
      if (minEl && Number(minEl.value) >= 0 && minEl.value !== '') {
        state.minKB = Number(minEl.value);
      }
      var incEl = $('increase-kb-input');
      if (incEl && Number(incEl.value) > 0) {
        state.increaseKB = Number(incEl.value);
        if (mode === 'increase') {
          state.minKB = state.increaseKB;
        }
      }
      var upEl = $('upscale-factor');
      if (upEl && Number(upEl.value) > 0) {
        state.upscaleFactor = Number(upEl.value);
      }
      var scaleRange = $('scale-pct-range');
      if (scaleRange && Number(scaleRange.value) > 0) {
        state.scalePercent = clamp(Number(scaleRange.value), 10, 150);
      }
      var presetEl = $('dim-preset-select');
      if (presetEl && presetEl.value) {
        state.preset = presetEl.value;
        if (state.preset !== 'original') {
          state.dimDirty = true;
        }
      }
      var unitEl = $('dim-unit');
      if (unitEl && unitEl.value) {
        state.unit = unitEl.value;
      }
      var wEl = $('dim-width');
      if (wEl && Number(wEl.value) > 0 && state.preset !== 'original') {
        state.width = Number(wEl.value);
      }
      var hEl = $('dim-height');
      if (hEl && Number(hEl.value) > 0 && state.preset !== 'original') {
        state.height = Number(hEl.value);
      }
      var lockEl = $('lock-aspect');
      if (lockEl) {
        state.lockAspect = Boolean(lockEl.checked);
      }
      var dpiEl = $('dpi-select');
      if (dpiEl && Number(dpiEl.value) > 0) {
        state.dpi = Number(dpiEl.value);
      }
      var whitenEl = $('whiten-bg');
      if (whitenEl) {
        state.whitenBg = Boolean(whitenEl.checked);
      }
      var threshEl = $('whiten-threshold');
      if (threshEl && Number(threshEl.value) > 0) {
        state.whitenThreshold = Number(threshEl.value);
      }
      var maxWEl = $('output-max-width');
      if (maxWEl) {
        state.maxWidth = Math.max(0, Number(maxWEl.value || 0));
      }
      var smartEl = $('smart-scale');
      if (smartEl) {
        state.smartScale = Boolean(smartEl.checked);
      }
      var qEl = $('quality-range');
      if (qEl) {
        var qRaw = Number(qEl.value || 92);
        state.quality = Number(qEl.max) <= 1.5 ? qRaw : qRaw / 100;
      }
      var fmtEl = $('export-format');
      if (fmtEl && fmtEl.value) {
        state.format = fmtEl.value;
      }
      var splitToggleEl = $('split-compare-toggle');
      if (splitToggleEl) {
        if (splitToggleEl.type === 'checkbox') {
          state.splitCompare = Boolean(splitToggleEl.checked);
        } else {
          state.splitCompare = splitToggleEl.getAttribute('aria-pressed') !== 'false';
        }
      }
      var baRange = $('ba-slider-range');
      if (baRange && baRange.value !== '') {
        state.splitPct = clamp(Number(baRange.value), 2, 98);
      }

      var tabsWrap = $('resize-mode-tabs');
      if (tabsWrap) {
        var activeTabBtn = qs(tabsWrap, '[aria-selected="true"], .active[data-mode]');
        if (activeTabBtn) {
          state.activeTab = activeTabBtn.getAttribute('data-mode') || 'kb';
        }
        switchModeTab(state.activeTab);
      }

      updateQualityReadout();
      syncKbPillUI();
      syncUnitUI(state.unit);
      syncPctUI();
      syncCropRatioPills();
      syncFormatUI(state.format, true);
      syncSplitUI();
    }

    function renderBatchList() {
      var dropZone = $('drop-zone');
      var listEl = $('batch-list');
      var zipBtn = $('btn-download-zip');
      var count = state.items.length;

      if (dropZone) {
        dropZone.classList.toggle('has-files', count > 0);
      }
      if (zipBtn) {
        zipBtn.hidden = count <= 1;
      }
      if (!listEl) return;

      if (count === 0) {
        listEl.innerHTML = '';
        listEl.hidden = true;
        return;
      }

      listEl.hidden = false;
      listEl.innerHTML = '';

      state.items.forEach(function (item, idx) {
        var card = document.createElement('div');
        card.className = 'batch-item' + (idx === state.activeIndex ? ' is-active active' : '');
        card.setAttribute('role', 'button');
        card.setAttribute('tabindex', '0');

        var thumb = document.createElement('img');
        thumb.className = 'batch-thumb';
        thumb.width = 40;
        thumb.height = 40;
        thumb.src = item.thumbUrl;
        thumb.alt = item.name;
        card.appendChild(thumb);

        var info = document.createElement('div');
        info.className = 'batch-meta';
        var title = document.createElement('span');
        title.className = 'batch-name';
        title.textContent = item.name;
        var sz = document.createElement('span');
        sz.className = 'batch-size';
        sz.textContent = item.natW + '×' + item.natH + ' px · ' + formatKB(item.origBytes);
        info.appendChild(title);
        info.appendChild(sz);
        card.appendChild(info);

        var rm = document.createElement('button');
        rm.type = 'button';
        rm.className = 'batch-remove';
        rm.setAttribute('aria-label', tx('lbl_remove', tx('lbl_remove_file', 'Remove')) + ' ' + item.name);
        rm.textContent = '×';
        rm.addEventListener('click', function (e) {
          e.stopPropagation();
          removeBatchItem(idx);
        });
        card.appendChild(rm);

        var selectItem = function () {
          state.activeIndex = idx;
          renderBatchList();
          syncDimInputsFromActive(false);
          updatePctReadout();
          if (state.cropOverlayOpen) {
            state.draftVisCrop = Engine.sourceCropToVisualRect(getActiveCropRect(item), state.rot, state.flipH);
            syncCropOverlayBox();
          }
          scheduleRender(true);
        };

        card.addEventListener('click', selectItem);
        card.addEventListener('keydown', function (e) {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            selectItem();
          }
        });

        listEl.appendChild(card);
      });
    }

    function revokeItemUrls(items) {
      (items || []).forEach(function (it) {
        if (it && it.thumbUrl && it.thumbUrl.indexOf('blob:') === 0) {
          try {
            URL.revokeObjectURL(it.thumbUrl);
          } catch (e) {
            // Ignore
          }
        }
      });
    }

    function removeBatchItem(idx) {
      var removed = state.items.splice(idx, 1);
      revokeItemUrls(removed);
      if (state.items.length === 0) {
        state.activeIndex = 0;
        clearPreviewState();
        return;
      }
      if (state.activeIndex >= state.items.length) {
        state.activeIndex = state.items.length - 1;
      }
      renderBatchList();
      syncDimInputsFromActive(false);
      updatePctReadout();
      scheduleRender(true);
    }

    function setActionControlsEnabled(hasItem) {
      var ids = [
        'btn-download', 'btn-copy', 'sticky-dl-btn',
        'btn-rot-left', 'btn-rot-90', 'btn-flip-h',
        'btn-quick-crop', 'split-compare-toggle',
        'btn-apply-crop', 'btn-reset-crop'
      ];
      ids.forEach(function (id) {
        var el = $(id);
        if (el) el.disabled = !hasItem;
      });
    }

    function paintEmptyPreviewCanvas() {
      var pw = 900;
      var ph = 520;
      if (previewCanvas.width !== pw || previewCanvas.height !== ph) {
        previewCanvas.width = pw;
        previewCanvas.height = ph;
      }
      var ctx = previewCanvas.getContext('2d');
      if (!ctx) return;
      var isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      ctx.clearRect(0, 0, pw, ph);
      ctx.fillStyle = isDark ? '#131c31' : '#f8fafc';
      ctx.fillRect(0, 0, pw, ph);

      ctx.strokeStyle = isDark ? '#334155' : '#cbd5e1';
      ctx.lineWidth = 3;
      ctx.setLineDash([12, 10]);
      ctx.strokeRect(36, 36, pw - 72, ph - 72);
      ctx.setLineDash([]);

      ctx.fillStyle = isDark ? '#1e293b' : '#eff6ff';
      ctx.beginPath();
      ctx.arc(pw / 2, ph / 2 - 44, 42, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = isDark ? '#60a5fa' : '#2563eb';
      ctx.lineWidth = 4;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(pw / 2, ph / 2 - 26);
      ctx.lineTo(pw / 2, ph / 2 - 62);
      ctx.moveTo(pw / 2 - 14, ph / 2 - 48);
      ctx.lineTo(pw / 2, ph / 2 - 62);
      ctx.lineTo(pw / 2 + 14, ph / 2 - 48);
      ctx.stroke();

      var dzTitle = qs($('drop-zone'), '.drop-zone-title');
      var promptTxt = (dzTitle && dzTitle.textContent) || tx('drop_title', 'Drop 1 to 20 photos here or click to upload');
      var demoHint = tx('btn_load_demo', 'Demo Photo');

      ctx.fillStyle = isDark ? '#e2e8f0' : '#0f172a';
      ctx.font = 'bold 26px system-ui, -apple-system, Segoe UI, Roboto, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(promptTxt.slice(0, 56), pw / 2, ph / 2 + 38);

      ctx.fillStyle = isDark ? '#94a3b8' : '#475569';
      ctx.font = '600 18px system-ui, -apple-system, Segoe UI, Roboto, sans-serif';
      ctx.fillText(demoHint, pw / 2, ph / 2 + 74);
    }

    function clearPreviewState() {
      state.lastOutputCanvas = null;
      state.lastOrigCanvas = null;
      state.lastDecodedImg = null;
      state.lastEncoded = null;
      state.lastDims = null;
      state.lastFinalBlob = null;
      setCropOverlayOpen(false, true);
      setActionControlsEnabled(false);
      var demoNotice = $('demo-notice');
      if (demoNotice) demoNotice.hidden = true;
      var baHandle = $('ba-slider-handle');
      if (baHandle) baHandle.hidden = true;
      paintEmptyPreviewCanvas();
      if ($('orig-size-badge')) $('orig-size-badge').textContent = tx('lbl_orig_badge', 'Before') + ': -- KB';
      if ($('new-size-badge')) $('new-size-badge').textContent = tx('lbl_new_badge', 'After') + ': -- KB';
      if ($('size-delta-badge')) {
        $('size-delta-badge').textContent = '--';
        $('size-delta-badge').classList.remove('is-smaller', 'is-larger');
      }
      if ($('output-dims')) $('output-dims').textContent = '-- × -- px';
      renderBatchList();
      updatePctReadout();
      updateStickyBar(0, null);
    }

    function updateStickyBar(newBytes, encRes) {
      var bar = $('mobile-sticky-bar');
      if (!bar) return;
      var valEl = $('sticky-kb-val') || qs(bar, '.sticky-kb-val, [data-sticky-kb]');
      if (valEl) {
        valEl.textContent = newBytes > 0 ? formatKB(newBytes) : tx('mobile_ready_sub', 'Ready');
      }
      var subEl = $('mobile-size-sub') || qs(bar, '.mobile-sticky-sub, [data-mobile-size]');
      if (subEl) {
        subEl.textContent = encRes && encRes.width > 0
          ? encRes.width + ' × ' + encRes.height + ' px'
          : tx('mobile_ready_sub', 'Live KB preview ready');
      }
    }

    function buildEncodeOpts() {
      var targetKB = state.targetKB;
      var minKB = state.minKB;
      var allowIncrease = minKB > 0;
      var allowUpscale = false;
      var preserveDims = state.preset !== 'original' || state.dimDirty || state.scalePercent !== 100;

      if (mode === 'increase') {
        minKB = Math.max(1, state.increaseKB || state.minKB || 100);
        targetKB = state.targetKB > minKB ? state.targetKB : 0;
        allowIncrease = true;
        allowUpscale = false;
      } else if (mode === 'passport') {
        preserveDims = true;
        allowIncrease = minKB > 0;
      }

      return {
        targetKB: targetKB,
        minKB: minKB,
        initQuality: state.quality,
        smartScale: state.smartScale,
        allowIncrease: allowIncrease,
        allowUpscale: allowUpscale,
        preserveDims: preserveDims
      };
    }

    function drawTransformedItem(item, dims, fillOpaque, applyWhiten) {
      var w = dims.width;
      var h = dims.height;
      var c = makeCanvas(w, h);
      var ctx = c.getContext('2d');

      if (fillOpaque) {
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, w, h);
      }

      var cInfo = dims.crop || Engine.computeCroppedDims(item.natW, item.natH, getActiveCropRect(item));

      ctx.save();
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      ctx.translate(w / 2, h / 2);
      if (dims.rot) {
        ctx.rotate((dims.rot * Math.PI) / 180);
      }
      if (state.flipH) {
        ctx.scale(-1, 1);
      }
      var drawW = (dims.rot === 90 || dims.rot === 270) ? h : w;
      var drawH = (dims.rot === 90 || dims.rot === 270) ? w : h;
      ctx.drawImage(
        item.img,
        cInfo.sx, cInfo.sy, cInfo.sw, cInfo.sh,
        -drawW / 2, -drawH / 2, drawW, drawH
      );
      ctx.restore();

      if (applyWhiten && state.whitenBg) {
        var imgData = ctx.getImageData(0, 0, w, h);
        Engine.applyBackgroundWhitener(imgData, state.whitenThreshold);
        ctx.putImageData(imgData, 0, 0);
      }

      return c;
    }

    function paintPreviewCanvas() {
      var outC = state.lastOutputCanvas;
      var origC = state.lastOrigCanvas;
      if (!outC) return;

      var w = outC.width;
      var h = outC.height;
      if (previewCanvas.width !== w || previewCanvas.height !== h) {
        previewCanvas.width = w;
        previewCanvas.height = h;
      }
      var ctx = previewCanvas.getContext('2d');
      ctx.clearRect(0, 0, w, h);

      var rightSrc = state.lastDecodedImg || outC;

      if (state.splitCompare && origC && !state.cropOverlayOpen) {
        var splitX = Math.round((state.splitPct / 100) * w);

        ctx.save();
        ctx.beginPath();
        ctx.rect(0, 0, splitX, h);
        ctx.clip();
        ctx.drawImage(origC, 0, 0, w, h);
        ctx.restore();

        ctx.save();
        ctx.beginPath();
        ctx.rect(splitX, 0, w - splitX, h);
        ctx.clip();
        ctx.drawImage(rightSrc, 0, 0, w, h);
        ctx.restore();

        ctx.save();
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = Math.max(2, Math.round(w * 0.004));
        ctx.shadowColor = 'rgba(15,23,42,0.45)';
        ctx.shadowBlur = 4;
        ctx.beginPath();
        ctx.moveTo(splitX, 0);
        ctx.lineTo(splitX, h);
        ctx.stroke();
        ctx.restore();
      } else {
        ctx.drawImage(rightSrc, 0, 0, w, h);
      }
    }

    function processItem(item, forceFullUncropped) {
      var cropRect = forceFullUncropped ? { x: 0, y: 0, w: 1, h: 1 } : getActiveCropRect(item);
      var useScalePct = !state.dimDirty && state.preset === 'original';

      var dims = Engine.computeTargetDims(item.natW, item.natH, {
        cropRect: cropRect,
        unit: state.unit,
        width: state.dimDirty ? state.width : 0,
        height: state.dimDirty ? state.height : 0,
        dpi: state.dpi,
        lockAspect: state.lockAspect,
        rot: state.rot,
        preset: state.preset,
        maxWidth: state.maxWidth,
        scalePercent: useScalePct ? state.scalePercent : 100,
        preferScalePercent: useScalePct && state.scalePercent !== 100,
        upscaleFactor: mode === 'increase' ? state.upscaleFactor : 1
      });

      var isJpgOrPdf = state.format === 'image/jpeg' || state.format === 'application/pdf';
      var origCanvas = drawTransformedItem(item, dims, isJpgOrPdf, false);
      var outCanvas = drawTransformedItem(item, dims, isJpgOrPdf, true);
      var encodeMime = state.format === 'application/pdf' ? 'image/jpeg' : state.format;
      var encOpts = buildEncodeOpts();

      return Engine.encodeExactKB(outCanvas, encodeMime, encOpts).then(function (encRes) {
        if (state.format === 'application/pdf') {
          return blobToUint8Array(encRes.blob).then(function (jpegBytes) {
            var pdfBlob = Engine.buildPdfBlob(jpegBytes, encRes.width, encRes.height, {
              paper: 'a4-portrait',
              marginMm: 10
            });
            return {
              dims: dims,
              origCanvas: origCanvas,
              outCanvas: outCanvas,
              encRes: encRes,
              finalBlob: pdfBlob,
              finalBytes: pdfBlob.size,
              previewBlob: encRes.blob
            };
          });
        }
        return {
          dims: dims,
          origCanvas: origCanvas,
          outCanvas: outCanvas,
          encRes: encRes,
          finalBlob: encRes.blob,
          finalBytes: encRes.sizeBytes,
          previewBlob: encRes.blob
        };
      });
    }

    function runRender() {
      var item = getActiveItem();
      if (!item) {
        clearPreviewState();
        return;
      }
      setActionControlsEnabled(true);
      syncSplitUI();

      var token = ++state.renderToken;
      processItem(item, state.cropOverlayOpen).then(function (res) {
        if (token !== state.renderToken) return;

        state.lastOrigCanvas = res.origCanvas;
        state.lastOutputCanvas = res.outCanvas;
        state.lastEncoded = res.encRes;
        state.lastDims = res.dims;
        state.lastFinalBlob = res.finalBlob;

        var origBadge = $('orig-size-badge');
        var newBadge = $('new-size-badge');
        var deltaBadge = $('size-delta-badge');
        var dimsBadge = $('output-dims');

        if (origBadge) origBadge.textContent = tx('lbl_orig_badge', 'Before') + ': ' + formatKB(item.origBytes);
        if (newBadge) newBadge.textContent = tx('lbl_new_badge', 'After') + ': ' + formatKB(res.finalBytes);
        if (deltaBadge) {
          var deltaTxt = formatDeltaPct(item.origBytes, res.finalBytes);
          deltaBadge.textContent = deltaTxt;
          deltaBadge.classList.toggle('is-smaller', res.finalBytes <= item.origBytes);
          deltaBadge.classList.toggle('is-larger', res.finalBytes > item.origBytes);
        }
        if (dimsBadge) {
          var dimStr = res.encRes.width + ' × ' + res.encRes.height + ' px';
          if (state.unit !== 'px') {
            var uw = Engine.fromPixels(res.encRes.width, state.unit, state.dpi);
            var uh = Engine.fromPixels(res.encRes.height, state.unit, state.dpi);
            dimStr += ' (' + uw + ' × ' + uh + ' ' + state.unit + ')';
          }
          dimsBadge.textContent = dimStr;
        }
        updateStickyBar(res.finalBytes, res.encRes);
        updatePctReadout();

        var previewUrl = URL.createObjectURL(res.previewBlob);
        var decImg = new Image();
        decImg.onload = function () {
          URL.revokeObjectURL(previewUrl);
          if (token !== state.renderToken) return;
          state.lastDecodedImg = decImg;
          paintPreviewCanvas();
        };
        decImg.onerror = function () {
          URL.revokeObjectURL(previewUrl);
          if (token !== state.renderToken) return;
          state.lastDecodedImg = res.outCanvas;
          paintPreviewCanvas();
        };
        decImg.src = previewUrl;
        paintPreviewCanvas();
      }).catch(function () {
        if (token === state.renderToken) {
          setStatusToast(tx('toast_err_encode', 'Could not process image preview.'), true);
        }
      });
    }

    function scheduleRender(immediate) {
      clearTimeout(state.renderTimer);
      if (immediate) {
        runRender();
      } else {
        state.renderTimer = setTimeout(runRender, 55);
      }
    }

    function applyRotation(deltaDeg) {
      state.rot = Engine.rotateDeg(state.rot, deltaDeg);
      if (state.dimDirty && state.preset === 'original' && state.width > 0 && state.height > 0) {
        var tmp = state.width;
        state.width = state.height;
        state.height = tmp;
      }
      if (state.cropOverlayOpen) {
        state.draftVisCrop = Engine.sourceCropToVisualRect(getActiveCropRect(), state.rot, state.flipH);
        syncCropOverlayBox();
      }
      syncDimInputsFromActive(false);
      updatePctReadout();
      scheduleRender(true);
    }

    function downloadActiveItem() {
      var item = getActiveItem();
      if (!item) {
        setStatusToast(tx('toast_err_invalid', 'Please add an image before downloading.'), true);
        return;
      }
      processItem(item, false).then(function (res) {
        var ext = getExtForMime(state.format);
        var fname = sanitizeBaseName(item.name) + '-photokb.' + ext;
        triggerDownload(res.finalBlob, fname);
        var msg = state.format === 'application/pdf'
          ? tx('toast_pdf_ready', 'PDF downloaded') + ' (' + formatKB(res.finalBytes) + ').'
          : res.encRes.width + ' × ' + res.encRes.height + ' px (' + formatKB(res.finalBytes) + ').';
        setStatusToast(msg, false);
      }).catch(function () {
        setStatusToast(tx('toast_err_encode', 'Could not encode image for download.'), true);
      });
    }

    function loadFiles(fileList) {
      var files = [];
      for (var i = 0; i < fileList.length; i++) {
        var f = fileList[i];
        if (f && (!f.type || f.type.indexOf('image/') === 0)) {
          files.push(f);
        }
      }
      if (!files.length) {
        setStatusToast(tx('toast_err_invalid', 'Please select valid image files (JPG, PNG, WebP).'), true);
        return;
      }

      var hasOnlyDemo = state.items.length === 1 && state.items[0].isDemo;
      var existingCount = hasOnlyDemo ? 0 : state.items.length;
      var room = MAX_BATCH_FILES - existingCount;
      if (room <= 0) {
        setStatusToast(tx('toast_err_batch_max', 'Maximum 20 images allowed per batch.'), true);
        return;
      }
      if (files.length > room) {
        files = files.slice(0, room);
        setStatusToast(tx('toast_err_batch_max', 'Added first ' + room + ' images (limit 20 per batch).'), false);
      }

      var promises = files.map(function (file, idx) {
        return new Promise(function (resolve) {
          var url = URL.createObjectURL(file);
          var img = new Image();
          img.onload = function () {
            resolve({
              id: 'file-' + Date.now() + '-' + idx,
              name: file.name || ('image-' + (idx + 1) + '.jpg'),
              img: img,
              natW: img.naturalWidth || img.width,
              natH: img.naturalHeight || img.height,
              origBytes: file.size || 0,
              origMime: file.type || 'image/jpeg',
              thumbUrl: url,
              cropRect: { x: 0, y: 0, w: 1, h: 1 },
              isDemo: false
            });
          };
          img.onerror = function () {
            URL.revokeObjectURL(url);
            resolve(null);
          };
          img.src = url;
        });
      });

      Promise.all(promises).then(function (loaded) {
        var valid = loaded.filter(Boolean);
        if (!valid.length) {
          setStatusToast(tx('toast_err_invalid', 'Could not read the selected image.'), true);
          return;
        }
        if (hasOnlyDemo) {
          revokeItemUrls(state.items);
          state.items = valid;
          state.activeIndex = 0;
        } else {
          state.items = state.items.concat(valid);
          state.activeIndex = state.items.length - valid.length;
        }
        var demoNotice = $('demo-notice');
        if (demoNotice) demoNotice.hidden = true;
        renderBatchList();
        syncDimInputsFromActive(false);
        updatePctReadout();
        scheduleRender(true);
      });
    }

    function loadDemoSample() {
      createDemoItem(mode).then(function (demoItem) {
        revokeItemUrls(state.items);
        state.items = [demoItem];
        state.activeIndex = 0;
        var demoNotice = $('demo-notice');
        if (demoNotice) demoNotice.hidden = false;
        renderBatchList();
        syncDimInputsFromActive(false);
        updatePctReadout();
        scheduleRender(true);
      });
    }

    /* ====================================================================
       Wire File Drop Zone, Input, Paste, Demo & Clear
       ==================================================================== */
    var dropZone = $('drop-zone');
    var fileInput = $('file-input');

    if (dropZone && fileInput) {
      dropZone.addEventListener('click', function (e) {
        if (e.target.closest('button, a, select, input') && e.target !== dropZone) return;
        fileInput.click();
      });
      dropZone.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          fileInput.click();
        }
      });
      dropZone.addEventListener('dragover', function (e) {
        e.preventDefault();
        dropZone.classList.add('is-dragover');
      });
      dropZone.addEventListener('dragleave', function () {
        dropZone.classList.remove('is-dragover');
      });
      dropZone.addEventListener('drop', function (e) {
        e.preventDefault();
        dropZone.classList.remove('is-dragover');
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
          loadFiles(e.dataTransfer.files);
        }
      });
    }

    if (fileInput) {
      fileInput.addEventListener('change', function () {
        if (fileInput.files && fileInput.files.length) {
          loadFiles(fileInput.files);
          fileInput.value = '';
        }
      });
    }

    document.addEventListener('paste', function (e) {
      var activeTag = document.activeElement ? document.activeElement.tagName : '';
      if (activeTag === 'INPUT' || activeTag === 'TEXTAREA') return;
      var dt = e.clipboardData;
      if (!dt || !dt.items) return;
      var imgFiles = [];
      for (var i = 0; i < dt.items.length; i++) {
        if (dt.items[i].type && dt.items[i].type.indexOf('image/') === 0) {
          var f = dt.items[i].getAsFile();
          if (f) imgFiles.push(f);
        }
      }
      if (imgFiles.length) {
        e.preventDefault();
        loadFiles(imgFiles);
      }
    });

    var btnLoadDemo = $('btn-load-demo');
    if (btnLoadDemo) {
      btnLoadDemo.addEventListener('click', function () {
        loadDemoSample();
      });
    }

    var btnClear = $('btn-clear-files');
    if (btnClear) {
      btnClear.addEventListener('click', function () {
        revokeItemUrls(state.items);
        state.items = [];
        state.activeIndex = 0;
        var demoNotice = $('demo-notice');
        if (demoNotice) demoNotice.hidden = true;
        clearPreviewState();
        var demoLbl = tx('btn_load_demo', 'Demo Photo');
        setStatusToast(tx('toast_cleared', 'Cleared images. Drop files or click ' + demoLbl + '.'), false);
      });
    }

    /* ====================================================================
       Wire 4-Tab Handy Mode Switcher (#resize-mode-tabs)
       ==================================================================== */
    var modeTabsEl = $('resize-mode-tabs');
    if (modeTabsEl) {
      modeTabsEl.addEventListener('click', function (e) {
        var btn = e.target.closest('button[data-mode]');
        if (!btn || !modeTabsEl.contains(btn)) return;
        var m = btn.getAttribute('data-mode');
        if (m) switchModeTab(m);
      });
      modeTabsEl.addEventListener('keydown', function (e) {
        var buttons = qsa(modeTabsEl, 'button[data-mode]');
        if (!buttons.length) return;
        var idx = buttons.indexOf(document.activeElement);
        if (idx === -1) return;
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          e.preventDefault();
          var dir = e.key === 'ArrowRight' ? 1 : -1;
          var nextBtn = buttons[(idx + dir + buttons.length) % buttons.length];
          nextBtn.focus();
          switchModeTab(nextBtn.getAttribute('data-mode'));
        }
      });
    }

    /* ====================================================================
       Wire KB Presets, Target/Min KB, Increase KB, Upscale Factor, By %
       ==================================================================== */
    var kbPresets = $('kb-presets');
    var targetKbInput = $('target-kb-input');
    var minKbInput = $('min-kb-input');
    var increaseKbInput = $('increase-kb-input');
    var upscaleFactorEl = $('upscale-factor');
    var scalePctRangeEl = $('scale-pct-range');
    var pctPresetsEl = $('pct-presets');

    if (kbPresets) {
      kbPresets.addEventListener('click', function (e) {
        var btn = e.target.closest('button');
        if (!btn || !kbPresets.contains(btn)) return;

        var kbAttr = btn.getAttribute('data-kb');
        var minAttr = btn.getAttribute('data-min-kb');
        var maxAttr = btn.getAttribute('data-max-kb');
        var presetDimAttr = btn.getAttribute('data-preset-dim');

        if (minAttr != null && maxAttr != null) {
          state.minKB = Math.max(0, Number(minAttr) || 0);
          state.targetKB = Math.max(0, Number(maxAttr) || 0);
          if (minKbInput) minKbInput.value = String(state.minKB);
          if (targetKbInput) targetKbInput.value = String(state.targetKB);
          if (presetDimAttr && Engine.EXAM_PRESETS[presetDimAttr]) {
            var pObj = Engine.EXAM_PRESETS[presetDimAttr];
            state.preset = presetDimAttr;
            state.dimDirty = true;
            state.scalePercent = 100;
            state.unit = pObj.unit || 'px';
            state.dpi = pObj.dpi || 300;
            state.width = pObj.width || 0;
            state.height = pObj.height || 0;
            if ($('dim-preset-select')) $('dim-preset-select').value = presetDimAttr;
            if ($('dpi-select')) $('dpi-select').value = String(state.dpi);
            syncUnitUI(state.unit);
            syncPctUI();
            syncDimInputsFromActive(false);
          }
        } else if (kbAttr === 'custom') {
          var focusEl = mode === 'increase' ? (increaseKbInput || targetKbInput) : targetKbInput;
          if (focusEl) {
            focusEl.focus();
            if (typeof focusEl.select === 'function') focusEl.select();
          }
        } else if (kbAttr != null) {
          var val = Math.max(0, Number(kbAttr) || 0);
          if (mode === 'increase') {
            state.increaseKB = val;
            state.minKB = val;
            if (increaseKbInput) increaseKbInput.value = String(val);
            if (minKbInput) minKbInput.value = String(val);
          } else {
            state.targetKB = val;
            if (targetKbInput) targetKbInput.value = String(val);
            if (mode === 'compress' && minKbInput) {
              state.minKB = 0;
              minKbInput.value = '0';
            }
          }
        }
        syncKbPillUI();
        scheduleRender(true);
      });
    }

    if (targetKbInput) {
      targetKbInput.addEventListener('input', function () {
        state.targetKB = Math.max(0, Number(targetKbInput.value || 0));
        syncKbPillUI();
        scheduleRender();
      });
    }

    if (minKbInput) {
      minKbInput.addEventListener('input', function () {
        state.minKB = Math.max(0, Number(minKbInput.value || 0));
        syncKbPillUI();
        scheduleRender();
      });
    }

    if (increaseKbInput) {
      increaseKbInput.addEventListener('input', function () {
        var v = Math.max(0, Number(increaseKbInput.value || 0));
        state.increaseKB = v;
        state.minKB = v;
        syncKbPillUI();
        scheduleRender();
      });
    }

    if (upscaleFactorEl) {
      upscaleFactorEl.addEventListener('change', function () {
        state.upscaleFactor = Math.max(1, Number(upscaleFactorEl.value || 1));
        scheduleRender(true);
      });
    }

    function applyScalePercent(pctVal, immediate) {
      state.scalePercent = clamp(Math.round(Number(pctVal) || 100), 10, 150);
      state.dimDirty = false;
      state.preset = 'original';
      state.width = 0;
      state.height = 0;
      if ($('dim-preset-select')) $('dim-preset-select').value = 'original';
      syncPctUI();
      syncDimInputsFromActive(true);
      scheduleRender(immediate);
    }

    if (scalePctRangeEl) {
      scalePctRangeEl.addEventListener('input', function () {
        applyScalePercent(scalePctRangeEl.value, false);
      });
    }

    if (pctPresetsEl) {
      pctPresetsEl.addEventListener('click', function (e) {
        var btn = e.target.closest('button[data-pct]');
        if (!btn || !pctPresetsEl.contains(btn)) return;
        applyScalePercent(btn.getAttribute('data-pct'), true);
      });
    }

    /* ====================================================================
       Wire Dimensions, Units, DPI, Presets, Rotate/Flip, Whitener, Quality
       ==================================================================== */
    var dimPresetEl = $('dim-preset-select');
    var dimUnitEl = $('dim-unit');
    var unitPillsEl = $('unit-pills');
    var dimWidthEl = $('dim-width');
    var dimHeightEl = $('dim-height');
    var lockAspectEl = $('lock-aspect');
    var dpiSelectEl = $('dpi-select');

    if (dimPresetEl) {
      dimPresetEl.addEventListener('change', function () {
        var key = dimPresetEl.value || 'original';
        state.preset = key;
        state.scalePercent = 100;
        syncPctUI();
        var p = Engine.EXAM_PRESETS[key];
        if (p && key !== 'original') {
          state.dimDirty = true;
          state.unit = p.unit || 'px';
          state.dpi = p.dpi || 300;
          state.width = p.width || 0;
          state.height = p.height || 0;
          syncUnitUI(state.unit);
          if (dpiSelectEl) dpiSelectEl.value = String(state.dpi);
          if (mode === 'passport' && p.targetKB > 0) {
            state.minKB = p.minKB || 0;
            state.targetKB = p.targetKB || 0;
            if (minKbInput) minKbInput.value = String(state.minKB);
            if (targetKbInput) targetKbInput.value = String(state.targetKB);
            syncKbPillUI();
          }
          syncDimInputsFromActive(false);
        } else {
          state.dimDirty = false;
          state.width = 0;
          state.height = 0;
          syncDimInputsFromActive(true);
        }
        scheduleRender(true);
      });
    }

    function switchDimUnit(nextUnit) {
      var prevUnit = state.unit;
      var u = String(nextUnit || 'px').toLowerCase();
      if (state.dimDirty && state.width > 0) {
        var wPx = Engine.toPixels(state.width, prevUnit, state.dpi);
        state.width = Engine.fromPixels(wPx, u, state.dpi);
      }
      if (state.dimDirty && state.height > 0) {
        var hPx = Engine.toPixels(state.height, prevUnit, state.dpi);
        state.height = Engine.fromPixels(hPx, u, state.dpi);
      }
      state.unit = u;
      syncUnitUI(u);
      syncDimInputsFromActive(false);
      scheduleRender();
    }

    if (dimUnitEl) {
      dimUnitEl.addEventListener('change', function () {
        switchDimUnit(dimUnitEl.value);
      });
    }

    if (unitPillsEl) {
      unitPillsEl.addEventListener('click', function (e) {
        var btn = e.target.closest('button[data-unit]');
        if (!btn || !unitPillsEl.contains(btn)) return;
        switchDimUnit(btn.getAttribute('data-unit'));
      });
    }

    if (dimWidthEl) {
      dimWidthEl.addEventListener('input', function () {
        state.preset = 'original';
        if (dimPresetEl) dimPresetEl.value = 'original';
        state.scalePercent = 100;
        syncPctUI();
        var val = Math.max(0, Number(dimWidthEl.value || 0));
        if (val > 0) {
          state.dimDirty = true;
          state.width = val;
          if (state.lockAspect) {
            var ratio = getActiveAspect();
            var paired = state.unit === 'px' ? Math.max(1, Math.round(val / ratio)) : Number((val / ratio).toFixed(2));
            state.height = paired;
            if (dimHeightEl) dimHeightEl.value = String(paired);
          } else if (!state.height && dimHeightEl && Number(dimHeightEl.value) > 0) {
            state.height = Number(dimHeightEl.value);
          }
        } else {
          state.width = 0;
          if (!state.height) state.dimDirty = false;
        }
        scheduleRender();
      });
    }

    if (dimHeightEl) {
      dimHeightEl.addEventListener('input', function () {
        state.preset = 'original';
        if (dimPresetEl) dimPresetEl.value = 'original';
        state.scalePercent = 100;
        syncPctUI();
        var val = Math.max(0, Number(dimHeightEl.value || 0));
        if (val > 0) {
          state.dimDirty = true;
          state.height = val;
          if (state.lockAspect) {
            var ratio = getActiveAspect();
            var paired = state.unit === 'px' ? Math.max(1, Math.round(val * ratio)) : Number((val * ratio).toFixed(2));
            state.width = paired;
            if (dimWidthEl) dimWidthEl.value = String(paired);
          } else if (!state.width && dimWidthEl && Number(dimWidthEl.value) > 0) {
            state.width = Number(dimWidthEl.value);
          }
        } else {
          state.height = 0;
          if (!state.width) state.dimDirty = false;
        }
        scheduleRender();
      });
    }

    if (lockAspectEl) {
      lockAspectEl.addEventListener('change', function () {
        state.lockAspect = Boolean(lockAspectEl.checked);
        var wrap = lockAspectEl.closest('label');
        if (wrap) wrap.classList.toggle('is-locked', state.lockAspect);
      });
    }

    if (dpiSelectEl) {
      dpiSelectEl.addEventListener('change', function () {
        state.dpi = Math.max(72, Number(dpiSelectEl.value || 300));
        syncDimInputsFromActive(false);
        scheduleRender(true);
      });
    }

    /* ====================================================================
       Wire On-Canvas Toolbar (Rotate Left/Right, Flip H, Quick Crop)
       ==================================================================== */
    var rotLeftBtn = $('btn-rot-left');
    if (rotLeftBtn) {
      rotLeftBtn.addEventListener('click', function () {
        applyRotation(-90);
      });
    }

    var rotBtn = $('btn-rot-90');
    if (rotBtn) {
      rotBtn.addEventListener('click', function () {
        applyRotation(90);
      });
    }

    var flipBtn = $('btn-flip-h');
    if (flipBtn) {
      flipBtn.addEventListener('click', function () {
        state.flipH = !state.flipH;
        flipBtn.classList.toggle('active', state.flipH);
        flipBtn.classList.toggle('is-active', state.flipH);
        flipBtn.setAttribute('aria-pressed', state.flipH ? 'true' : 'false');
        if (state.cropOverlayOpen) {
          state.draftVisCrop = Engine.sourceCropToVisualRect(getActiveCropRect(), state.rot, state.flipH);
          syncCropOverlayBox();
        }
        scheduleRender(true);
      });
    }

    var quickCropBtn = $('btn-quick-crop');
    if (quickCropBtn) {
      quickCropBtn.addEventListener('click', function () {
        setCropOverlayOpen(!state.cropOverlayOpen);
      });
    }

    /* ====================================================================
       Wire Interactive Crop Overlay, Ratio Pills, Apply/Reset, Whitener
       ==================================================================== */
    var cropOverlay = $('crop-overlay');
    var cropRatioPills = $('crop-ratio-pills');
    var btnApplyCrop = $('btn-apply-crop');
    var btnResetCrop = $('btn-reset-crop');

    if (cropRatioPills) {
      cropRatioPills.addEventListener('click', function (e) {
        var btn = e.target.closest('button[data-ratio]');
        if (!btn || !cropRatioPills.contains(btn)) return;
        var rKey = (btn.getAttribute('data-ratio') || 'free').toLowerCase();
        state.cropRatioKey = rKey;
        state.cropAspect = parseCropRatio(rKey);
        syncCropRatioPills();
        if (!state.cropOverlayOpen) {
          setCropOverlayOpen(true);
        }
        if (state.cropAspect) {
          fitDraftCropToAspect(state.cropAspect);
        }
      });
    }

    if (btnApplyCrop) {
      btnApplyCrop.addEventListener('click', function () {
        var item = getActiveItem();
        if (!item) return;
        var visRect = state.cropOverlayOpen
          ? state.draftVisCrop
          : Engine.sourceCropToVisualRect(getActiveCropRect(item), state.rot, state.flipH);
        item.cropRect = Engine.visualRectToSourceCrop(visRect, state.rot, state.flipH);
        if (state.preset === 'original') {
          state.dimDirty = false;
          state.width = 0;
          state.height = 0;
        }
        setCropOverlayOpen(false, true);
        syncDimInputsFromActive(true);
        updatePctReadout();
        setStatusToast(tx('toast_crop_applied', 'Crop applied.'), false);
        scheduleRender(true);
      });
    }

    if (btnResetCrop) {
      btnResetCrop.addEventListener('click', function () {
        var item = getActiveItem();
        if (item) {
          item.cropRect = { x: 0, y: 0, w: 1, h: 1 };
        }
        state.draftVisCrop = { x: 0, y: 0, w: 1, h: 1 };
        state.cropRatioKey = 'free';
        state.cropAspect = null;
        syncCropRatioPills();
        syncCropOverlayBox();
        if (state.preset === 'original') {
          state.dimDirty = false;
          state.width = 0;
          state.height = 0;
        }
        syncDimInputsFromActive(true);
        updatePctReadout();
        setStatusToast(tx('toast_crop_reset', 'Crop reset to full image.'), false);
        scheduleRender(true);
      });
    }

    if (cropOverlay) {
      var cropDrag = null;
      var MIN_CROP_NORM = 0.06;

      cropOverlay.addEventListener('pointerdown', function (e) {
        if (!state.cropOverlayOpen) return;
        var rect = cropOverlay.getBoundingClientRect();
        if (!rect.width || !rect.height) return;

        var handleEl = e.target.closest('[data-crop-handle], [data-handle]');
        var handle = handleEl
          ? (handleEl.getAttribute('data-crop-handle') || handleEl.getAttribute('data-handle'))
          : null;
        var inBox = Boolean(e.target.closest('.crop-box'));
        if (!handle && !inBox) return;

        e.preventDefault();
        e.stopPropagation();
        cropDrag = {
          mode: handle ? 'resize' : 'move',
          handle: handle || '',
          startX: e.clientX,
          startY: e.clientY,
          rect: rect,
          startBox: Engine.normalizeCropRect(state.draftVisCrop)
        };
      });

      window.addEventListener('pointermove', function (e) {
        if (!cropDrag) return;
        var dx = (e.clientX - cropDrag.startX) / cropDrag.rect.width;
        var dy = (e.clientY - cropDrag.startY) / cropDrag.rect.height;
        var sb = cropDrag.startBox;

        if (cropDrag.mode === 'move') {
          state.draftVisCrop = Engine.normalizeCropRect({
            x: clamp(sb.x + dx, 0, 1 - sb.w),
            y: clamp(sb.y + dy, 0, 1 - sb.h),
            w: sb.w,
            h: sb.h
          });
          syncCropOverlayBox();
          return;
        }

        var h = cropDrag.handle;
        var left = sb.x;
        var top = sb.y;
        var right = sb.x + sb.w;
        var bottom = sb.y + sb.h;

        if (h.indexOf('w') !== -1) left = clamp(sb.x + dx, 0, right - MIN_CROP_NORM);
        if (h.indexOf('e') !== -1) right = clamp(sb.x + sb.w + dx, left + MIN_CROP_NORM, 1);
        if (h.indexOf('n') !== -1) top = clamp(sb.y + dy, 0, bottom - MIN_CROP_NORM);
        if (h.indexOf('s') !== -1) bottom = clamp(sb.y + sb.h + dy, top + MIN_CROP_NORM, 1);

        var nw = right - left;
        var nh = bottom - top;

        if (state.cropAspect && state.cropAspect > 0) {
          var normR = state.cropAspect * (cropDrag.rect.height / cropDrag.rect.width);
          if (h === 'n' || h === 's') {
            nw = nh * normR;
            var cx = (left + right) / 2;
            left = cx - nw / 2;
            right = cx + nw / 2;
            if (left < 0) { left = 0; right = Math.min(1, nw); }
            if (right > 1) { right = 1; left = Math.max(0, 1 - nw); }
            nw = right - left;
            nh = nw / normR;
            if (h === 'n') top = bottom - nh;
            else bottom = top + nh;
          } else if (h === 'w' || h === 'e') {
            nh = nw / normR;
            var cy = (top + bottom) / 2;
            top = cy - nh / 2;
            bottom = cy + nh / 2;
            if (top < 0) { top = 0; bottom = Math.min(1, nh); }
            if (bottom > 1) { bottom = 1; top = Math.max(0, 1 - nh); }
            nh = bottom - top;
            nw = nh * normR;
            if (h === 'w') left = right - nw;
            else right = left + nw;
          } else {
            // Corner resize keeping anchor corner fixed
            nh = nw / normR;
            var maxH = h.indexOf('n') !== -1 ? bottom : (1 - top);
            if (nh > maxH) {
              nh = maxH;
              nw = nh * normR;
            }
            if (h.indexOf('w') !== -1) left = right - nw;
            else right = left + nw;
            if (h.indexOf('n') !== -1) top = bottom - nh;
            else bottom = top + nh;
          }
        }

        state.draftVisCrop = Engine.normalizeCropRect({
          x: left,
          y: top,
          w: Math.max(MIN_CROP_NORM, right - left),
          h: Math.max(MIN_CROP_NORM, bottom - top)
        });
        syncCropOverlayBox();
      });

      var endCropDrag = function () {
        cropDrag = null;
      };
      window.addEventListener('pointerup', endCropDrag);
      window.addEventListener('pointercancel', endCropDrag);
    }

    var whitenEl = $('whiten-bg');
    if (whitenEl) {
      whitenEl.addEventListener('change', function () {
        state.whitenBg = Boolean(whitenEl.checked);
        scheduleRender(true);
      });
    }

    var whitenThreshEl = $('whiten-threshold');
    if (whitenThreshEl) {
      whitenThreshEl.addEventListener('input', function () {
        state.whitenThreshold = clamp(Number(whitenThreshEl.value || 208), 140, 248);
        var threshValEl = $('whiten-threshold-val');
        if (threshValEl) threshValEl.textContent = String(state.whitenThreshold);
        scheduleRender();
      });
    }

    var maxWidthEl = $('output-max-width');
    if (maxWidthEl) {
      maxWidthEl.addEventListener('change', function () {
        state.maxWidth = Math.max(0, Number(maxWidthEl.value || 0));
        scheduleRender();
      });
    }

    var smartScaleEl = $('smart-scale');
    if (smartScaleEl) {
      smartScaleEl.addEventListener('change', function () {
        state.smartScale = Boolean(smartScaleEl.checked);
        scheduleRender(true);
      });
    }

    var qualityEl = $('quality-range');
    if (qualityEl) {
      qualityEl.addEventListener('input', function () {
        var raw = Number(qualityEl.value || 92);
        state.quality = Number(qualityEl.max) <= 1.5 ? raw : raw / 100;
        updateQualityReadout();
        scheduleRender();
      });
    }

    /* ====================================================================
       Wire Format Pills, Select, Split Compare Slider & Download/Copy Actions
       ==================================================================== */
    var quickFormats = $('quick-format-pills');
    if (quickFormats) {
      quickFormats.addEventListener('click', function (e) {
        var btn = e.target.closest('button');
        if (!btn || !quickFormats.contains(btn)) return;
        var fmt = btn.getAttribute('data-format') || btn.getAttribute('data-value');
        if (fmt) syncFormatUI(fmt);
      });
    }

    var exportSelect = $('export-format');
    if (exportSelect) {
      exportSelect.addEventListener('change', function () {
        syncFormatUI(exportSelect.value);
      });
    }

    var splitToggle = $('split-compare-toggle');
    if (splitToggle) {
      if (splitToggle.type === 'checkbox') {
        splitToggle.addEventListener('change', function () {
          state.splitCompare = Boolean(splitToggle.checked);
          syncSplitUI();
          paintPreviewCanvas();
        });
      } else {
        splitToggle.addEventListener('click', function () {
          state.splitCompare = !state.splitCompare;
          syncSplitUI();
          paintPreviewCanvas();
        });
      }
    }

    var baRange = $('ba-slider-range');
    if (baRange) {
      baRange.addEventListener('input', function () {
        state.splitPct = clamp(Number(baRange.value || 50), 2, 98);
        if (!state.splitCompare) {
          state.splitCompare = true;
        }
        syncSplitUI();
        paintPreviewCanvas();
      });
    }

    var baHandle = $('ba-slider-handle');
    var baWrap = qs(calc, '.ba-slider-wrap') || previewCanvas.parentElement;
    if (baWrap) {
      var draggingSplit = false;
      var updateSplitFromX = function (clientX) {
        if (!state.splitCompare || state.cropOverlayOpen) return;
        var rect = previewCanvas.getBoundingClientRect();
        if (!rect.width) return;
        var pct = clamp(((clientX - rect.left) / rect.width) * 100, 2, 98);
        state.splitPct = Math.round(pct);
        syncSplitUI();
        paintPreviewCanvas();
      };

      var onPointerDownSplit = function (e) {
        if (!state.splitCompare || state.cropOverlayOpen) return;
        if (cropOverlay && cropOverlay.contains(e.target)) return;
        e.preventDefault();
        draggingSplit = true;
        document.body.classList.add('is-dragging-split');
        updateSplitFromX(e.clientX);
      };

      if (baHandle) {
        baHandle.addEventListener('pointerdown', onPointerDownSplit);
        baHandle.addEventListener('keydown', function (e) {
          if (!state.splitCompare || state.cropOverlayOpen) return;
          if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
            e.preventDefault();
            state.splitPct = clamp(state.splitPct + (e.key === 'ArrowRight' ? 4 : -4), 2, 98);
            syncSplitUI();
            paintPreviewCanvas();
          }
        });
      }
      baWrap.addEventListener('pointerdown', function (e) {
        if (e.target === baRange) return;
        onPointerDownSplit(e);
      });

      window.addEventListener('pointermove', function (e) {
        if (draggingSplit) {
          updateSplitFromX(e.clientX);
        }
      });

      var endSplitDrag = function () {
        if (!draggingSplit) return;
        draggingSplit = false;
        document.body.classList.remove('is-dragging-split');
      };
      window.addEventListener('pointerup', endSplitDrag);
      window.addEventListener('pointercancel', endSplitDrag);
    }

    var btnDownload = $('btn-download');
    if (btnDownload) {
      btnDownload.addEventListener('click', downloadActiveItem);
    }

    var stickyDlBtn = $('sticky-dl-btn');
    if (stickyDlBtn) {
      stickyDlBtn.addEventListener('click', downloadActiveItem);
    }

    var btnZip = $('btn-download-zip');
    if (btnZip) {
      btnZip.addEventListener('click', function () {
        if (state.items.length < 2) {
          setStatusToast('Add 2 or more images to download a batch ZIP.', true);
          return;
        }
        var origLabel = btnZip.textContent;
        btnZip.disabled = true;
        btnZip.textContent = tx('toast_zip_building', 'Building ZIP...');

        var usedNames = {};
        var entries = [];
        var ext = getExtForMime(state.format);

        state.items.reduce(function (chain, item, idx) {
          return chain.then(function () {
            return processItem(item, false).then(function (res) {
              return blobToUint8Array(res.finalBlob).then(function (u8) {
                var base = sanitizeBaseName(item.name || ('photo-' + (idx + 1)));
                var candidate = base + '.' + ext;
                var n = 2;
                while (usedNames[candidate]) {
                  candidate = base + '-' + n + '.' + ext;
                  n += 1;
                }
                usedNames[candidate] = true;
                entries.push({ name: candidate, bytes: u8 });
              });
            });
          });
        }, Promise.resolve()).then(function () {
          var zipBlob = Engine.buildZipBlob(entries);
          triggerDownload(zipBlob, 'photokb-batch-' + entries.length + '.zip');
          setStatusToast(tx('toast_zip_ready', 'Batch ZIP archive downloaded.') + ' (' + entries.length + ' · ' + formatKB(zipBlob.size) + ')', false);
        }).catch(function () {
          setStatusToast(tx('toast_err_encode', 'Batch ZIP export failed.'), true);
        }).finally(function () {
          btnZip.disabled = false;
          btnZip.textContent = origLabel;
        });
      });
    }

    var btnCopy = $('btn-copy');
    if (btnCopy) {
      btnCopy.addEventListener('click', function () {
        if (!state.lastOutputCanvas) {
          setStatusToast(tx('toast_err_invalid', 'Please add an image first.'), true);
          return;
        }
        if (!navigator.clipboard || typeof navigator.clipboard.write !== 'function' || typeof ClipboardItem === 'undefined') {
          setStatusToast(tx('toast_err_clipboard', 'Clipboard image copy is unavailable in this browser. Use Download instead.'), true);
          return;
        }
        state.lastOutputCanvas.toBlob(function (blob) {
          if (!blob) {
            setStatusToast(tx('toast_err_clipboard', 'Unable to copy image. Use Download instead.'), true);
            return;
          }
          navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]).then(function () {
            var orig = btnCopy.dataset.origLabel || btnCopy.textContent;
            btnCopy.dataset.origLabel = orig;
            btnCopy.textContent = tx('btn_copied', 'Copied!');
            setStatusToast(tx('toast_copied', 'Processed image copied to clipboard.'), false);
            setTimeout(function () {
              btnCopy.textContent = orig;
            }, 2000);
          }).catch(function () {
            setStatusToast(tx('toast_err_clipboard', 'Clipboard permission was blocked. Use Download instead.'), true);
          });
        }, 'image/png');
      });
    }

    readInitialDOM();
    clearPreviewState();
  }

  function boot() {
    I18N = loadI18nData();
    initThemeToggle();
    initMobileNav();
    initLangSwitcher();
    initNavStartAndSticky();
    initContactCopyEmail();
    initStudio();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
