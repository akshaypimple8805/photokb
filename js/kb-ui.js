/*!
 * PhotoKB - Client-Side Studio UI Controller
 * Wires global shell (#theme-toggle, #nav-toggle, #nav-start-btn, #lang-switcher,
 * #mobile-sticky-bar, #btn-copy-email), procedural high-res Demo Samples per tool mode,
 * 1-20 batch upload/drag-drop/paste, exact KB & unit/DPI controls, background whitener,
 * interactive Before/After split slider, ZIP batch archive, and PDF export.
 */
(function () {
  'use strict';

  var THEME_KEY = 'pkb_theme';
  var MAX_BATCH_FILES = 20;

  function $(id) {
    return document.getElementById(id);
  }

  function qs(root, sel) {
    return root ? root.querySelector(sel) : null;
  }

  function qsa(root, sel) {
    return root ? Array.prototype.slice.call(root.querySelectorAll(sel)) : [];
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
        var sun = qs(btn, '.icon-sun, [data-theme-icon="sun"]');
        var moon = qs(btn, '.icon-moon, [data-theme-icon="moon"]');
        if (sun && moon) {
          sun.style.display = isDark ? 'inline-flex' : 'none';
          moon.style.display = isDark ? 'none' : 'inline-flex';
        } else if (!qs(btn, 'svg')) {
          btn.textContent = isDark ? 'Light' : 'Dark';
        } else {
          btn.innerHTML = isDark
            ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>'
            : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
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
        var target = $('drop-zone') || calc;
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
        target.classList.add('is-highlighted');
        setTimeout(function () {
          target.classList.remove('is-highlighted');
        }, 1200);
        if (typeof target.focus === 'function') {
          try {
            target.focus({ preventScroll: true });
          } catch (err) {
            // Ignore focus option fallback
          }
        }
      });
    }

    var stickyBar = $('mobile-sticky-bar');
    if (stickyBar) {
      var jumpTarget = qs(stickyBar, 'a, button') || stickyBar;
      jumpTarget.addEventListener('click', function (e) {
        var res = $('result-card');
        if (!res) return;
        e.preventDefault();
        res.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    }
  }

  function initContactCopyEmail() {
    var btn = $('btn-copy-email');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var email = btn.getAttribute('data-email') || 'marathijosh143@gmail.com';
      var orig = btn.dataset.origLabel || btn.textContent;
      btn.dataset.origLabel = orig;

      function onCopied() {
        btn.textContent = 'Copied!';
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
     Procedural High-Res Demo Sample Generators per Tool Mode
     ======================================================================== */
  function makeCanvas(w, h) {
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    return c;
  }

  function buildCompressDemoCanvas() {
    // Rich 440x330 detailed landscape/architectural scene (~150-280KB at high-Q JPEG/PNG)
    var w = 440;
    var h = 330;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    // Warm sunset sky gradient
    var sky = ctx.createLinearGradient(0, 0, 0, h * 0.65);
    sky.addColorStop(0, '#1d4ed8');
    sky.addColorStop(0.42, '#60a5fa');
    sky.addColorStop(0.75, '#fde68a');
    sky.addColorStop(1, '#fb923c');
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, w, h);

    // Sun glow
    var sun = ctx.createRadialGradient(w * 0.72, h * 0.34, 6, w * 0.72, h * 0.34, 95);
    sun.addColorStop(0, 'rgba(255,255,240,0.98)');
    sun.addColorStop(0.35, 'rgba(254,215,170,0.65)');
    sun.addColorStop(1, 'rgba(251,146,60,0)');
    ctx.fillStyle = sun;
    ctx.fillRect(0, 0, w, h);

    // Distant ridges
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

    // Midground alpine mountain range with facets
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

    // Lake reflection
    var water = ctx.createLinearGradient(0, h * 0.66, 0, h);
    water.addColorStop(0, '#1e3a5f');
    water.addColorStop(0.5, '#2563eb');
    water.addColorStop(1, '#0f172a');
    ctx.fillStyle = water;
    ctx.fillRect(0, h * 0.66, w, h * 0.34);

    // Water ripples & highlights
    for (var ry = Math.floor(h * 0.67); ry < h; ry += 3) {
      var alpha = 0.08 + ((ry * 13) % 10) * 0.015;
      ctx.fillStyle = ry % 6 === 0 ? 'rgba(254,243,199,' + alpha + ')' : 'rgba(147,197,253,' + alpha + ')';
      var rw = 24 + ((ry * 37) % 90);
      var rx = (w * 0.72 - rw * 0.5) + Math.sin(ry * 0.4) * 28;
      ctx.fillRect(rx, ry, rw, 1.5);
    }

    // Pine trees silhouette & texture detail for realistic entropy (~180KB+ photo)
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

    // Subtle organic grain so JPEG compression behaves like a real camera photo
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
    // Small crisp 140x110 sample (<18 KB) so increase KB tool shows real growth
    var w = 140;
    var h = 110;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    var bg = ctx.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, '#eff6ff');
    bg.addColorStop(1, '#dbeafe');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Clean portrait avatar card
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
    // Crisp studio portrait (413x531) with realistic off-white background (#dfe3ea)
    // so Background Whitener visibly cleans it into pure #ffffff
    var w = 413;
    var h = 531;
    var c = makeCanvas(w, h);
    var ctx = c.getContext('2d');

    var wall = ctx.createRadialGradient(w * 0.5, h * 0.35, 30, w * 0.5, h * 0.45, w * 0.85);
    wall.addColorStop(0, '#ebedf2');
    wall.addColorStop(1, '#d4d9e2');
    ctx.fillStyle = wall;
    ctx.fillRect(0, 0, w, h);

    // Subtle soft shadow behind shoulders
    var sh = ctx.createRadialGradient(w * 0.53, h * 0.5, 20, w * 0.53, h * 0.5, 190);
    sh.addColorStop(0, 'rgba(148,163,184,0.28)');
    sh.addColorStop(1, 'rgba(148,163,184,0)');
    ctx.fillStyle = sh;
    ctx.fillRect(0, 0, w, h);

    // Formal blazer shoulders
    ctx.fillStyle = '#1e293b';
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.95, 148, 130, 0, Math.PI, Math.PI * 2);
    ctx.fill();

    // Crisp shirt collar
    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.moveTo(w * 0.39, h * 0.72);
    ctx.lineTo(w * 0.5, h * 0.88);
    ctx.lineTo(w * 0.61, h * 0.72);
    ctx.closePath();
    ctx.fill();

    // Tie
    ctx.fillStyle = '#1d4ed8';
    ctx.beginPath();
    ctx.moveTo(w * 0.48, h * 0.75);
    ctx.lineTo(w * 0.52, h * 0.75);
    ctx.lineTo(w * 0.53, h * 0.92);
    ctx.lineTo(w * 0.5, h * 0.96);
    ctx.lineTo(w * 0.47, h * 0.92);
    ctx.closePath();
    ctx.fill();

    // Neck
    ctx.fillStyle = '#d49a73';
    ctx.fillRect(w * 0.43, h * 0.61, w * 0.14, h * 0.15);

    // Head
    var skin = ctx.createRadialGradient(w * 0.47, h * 0.41, 12, w * 0.5, h * 0.45, 95);
    skin.addColorStop(0, '#eec09d');
    skin.addColorStop(1, '#d09269');
    ctx.fillStyle = skin;
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.44, 68, 88, 0, 0, Math.PI * 2);
    ctx.fill();

    // Hair
    ctx.fillStyle = '#1e1b18';
    ctx.beginPath();
    ctx.ellipse(w * 0.5, h * 0.30, 72, 46, 0, Math.PI, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(w * 0.41, h * 0.34, 24, 0, Math.PI * 2);
    ctx.arc(w * 0.59, h * 0.34, 24, 0, Math.PI * 2);
    ctx.fill();

    // Eyes & eyebrows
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

    // Subtle smile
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
      // PNG or high-Q JPEG ensures ~160-320KB original sample size
      mime = 'image/png';
      q = 1.0;
      name = 'demo-landscape.png';
    }

    return new Promise(function (resolve) {
      canvas.toBlob(function (blob) {
        var b = blob || new Blob([], { type: mime });
        var url = URL.createObjectURL(b);
        var img = new Image();
        img.onload = function () {
          resolve({
            id: 'demo-' + Date.now(),
            name: name,
            img: img,
            natW: canvas.width,
            natH: canvas.height,
            origBytes: b.size,
            origMime: mime,
            thumbUrl: url,
            isDemo: true
          });
        };
        img.onerror = function () {
          resolve({
            id: 'demo-' + Date.now(),
            name: name,
            img: canvas,
            natW: canvas.width,
            natH: canvas.height,
            origBytes: b.size,
            origMime: mime,
            thumbUrl: '',
            isDemo: true
          });
        };
        img.src = url;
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
      items: [],
      activeIndex: 0,
      targetKB: mode === 'increase' ? 100 : (mode === 'passport' ? 50 : 50),
      minKB: mode === 'increase' ? 100 : (mode === 'passport' ? 20 : 0),
      increaseKB: 100,
      upscaleFactor: 1,
      preset: mode === 'passport' ? 'passport-35x45' : 'original',
      unit: mode === 'passport' ? 'cm' : 'px',
      width: mode === 'passport' ? 3.5 : 0,
      height: mode === 'passport' ? 4.5 : 0,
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
      lastOutputCanvas: null,
      lastOrigCanvas: null,
      lastDecodedImg: null,
      lastEncoded: null,
      lastDims: null,
      renderToken: 0,
      renderTimer: null
    };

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
      var presetEl = $('dim-preset-select');
      if (presetEl && presetEl.value) {
        state.preset = presetEl.value;
      }
      var unitEl = $('dim-unit');
      if (unitEl && unitEl.value) {
        state.unit = unitEl.value;
      }
      var wEl = $('dim-width');
      if (wEl && Number(wEl.value) > 0) {
        state.width = Number(wEl.value);
      }
      var hEl = $('dim-height');
      if (hEl && Number(hEl.value) > 0) {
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
      updateQualityReadout();
      syncKbPillUI();
      syncFormatUI(state.format, true);
      syncSplitUI();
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
        dlBtn.textContent = state.format === 'application/pdf' ? 'Download PDF' : dlBtn.dataset.origLabel;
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
          toggle.setAttribute('aria-pressed', state.splitCompare ? 'true' : 'false');
        }
      }
      var range = $('ba-slider-range');
      if (range) {
        range.value = String(state.splitPct);
        range.disabled = !state.splitCompare;
      }
      var handle = $('ba-slider-handle');
      if (handle) {
        handle.hidden = !state.splitCompare;
        handle.style.left = state.splitPct + '%';
        handle.setAttribute('aria-valuenow', String(state.splitPct));
      }
    }

    function renderBatchList() {
      var listEl = $('batch-list');
      var zipBtn = $('btn-download-zip');
      var count = state.items.length;

      if (zipBtn) {
        zipBtn.hidden = count <= 1;
      }

      if (!listEl) return;

      var onlyDemo = count === 1 && state.items[0].isDemo;
      if (count === 0 || onlyDemo) {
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
        sz.textContent = formatKB(item.origBytes);
        info.appendChild(title);
        info.appendChild(sz);
        card.appendChild(info);

        var rm = document.createElement('button');
        rm.type = 'button';
        rm.className = 'batch-remove';
        rm.setAttribute('aria-label', 'Remove ' + item.name);
        rm.textContent = 'x';
        rm.addEventListener('click', function (e) {
          e.stopPropagation();
          removeBatchItem(idx);
        });
        card.appendChild(rm);

        card.addEventListener('click', function () {
          state.activeIndex = idx;
          renderBatchList();
          scheduleRender(true);
        });
        card.addEventListener('keydown', function (e) {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            state.activeIndex = idx;
            renderBatchList();
            scheduleRender(true);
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
      scheduleRender(true);
    }

    function clearPreviewState() {
      state.lastOutputCanvas = null;
      state.lastOrigCanvas = null;
      state.lastDecodedImg = null;
      state.lastEncoded = null;
      state.lastDims = null;
      var ctx = previewCanvas.getContext('2d');
      if (ctx) {
        ctx.clearRect(0, 0, previewCanvas.width, previewCanvas.height);
      }
      if ($('orig-size-badge')) $('orig-size-badge').textContent = '0 KB';
      if ($('new-size-badge')) $('new-size-badge').textContent = '0 KB';
      if ($('size-delta-badge')) $('size-delta-badge').textContent = '0%';
      if ($('output-dims')) $('output-dims').textContent = '0 x 0 px';
      renderBatchList();
      updateStickyBar(0);
    }

    function updateStickyBar(newBytes) {
      var bar = $('mobile-sticky-bar');
      if (!bar) return;
      var valEl = qs(bar, '#sticky-kb-val, .sticky-kb-val, [data-sticky-kb]');
      if (valEl) {
        valEl.textContent = newBytes > 0 ? formatKB(newBytes) : 'Ready';
      }
    }

    function buildEncodeOpts() {
      var targetKB = state.targetKB;
      var minKB = state.minKB;
      var allowIncrease = minKB > 0;
      var allowUpscale = false;
      var preserveDims = state.preset !== 'original' || state.width > 0 || state.height > 0;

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
      ctx.drawImage(item.img, -drawW / 2, -drawH / 2, drawW, drawH);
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

      if (state.splitCompare && origC) {
        var splitX = Math.round((state.splitPct / 100) * w);

        // Left: Original (transformed geometry, before compression/whitening)
        ctx.save();
        ctx.beginPath();
        ctx.rect(0, 0, splitX, h);
        ctx.clip();
        ctx.drawImage(origC, 0, 0, w, h);
        ctx.restore();

        // Right: Compressed / Whitened output
        ctx.save();
        ctx.beginPath();
        ctx.rect(splitX, 0, w - splitX, h);
        ctx.clip();
        ctx.drawImage(rightSrc, 0, 0, w, h);
        ctx.restore();

        // Crisp divider line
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

    function processItem(item) {
      var dims = Engine.computeTargetDims(item.natW, item.natH, {
        unit: state.unit,
        width: state.width,
        height: state.height,
        dpi: state.dpi,
        lockAspect: state.lockAspect,
        rot: state.rot,
        preset: state.preset,
        maxWidth: state.maxWidth,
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
      var item = state.items[state.activeIndex];
      if (!item) {
        clearPreviewState();
        return;
      }

      var token = ++state.renderToken;
      processItem(item).then(function (res) {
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

        if (origBadge) origBadge.textContent = formatKB(item.origBytes);
        if (newBadge) newBadge.textContent = formatKB(res.finalBytes);
        if (deltaBadge) {
          var deltaTxt = formatDeltaPct(item.origBytes, res.finalBytes);
          deltaBadge.textContent = deltaTxt;
          deltaBadge.classList.toggle('is-smaller', res.finalBytes <= item.origBytes);
          deltaBadge.classList.toggle('is-larger', res.finalBytes > item.origBytes);
        }
        if (dimsBadge) {
          var dimStr = res.encRes.width + ' x ' + res.encRes.height + ' px';
          if (state.unit !== 'px') {
            var uw = Engine.fromPixels(res.encRes.width, state.unit, state.dpi);
            var uh = Engine.fromPixels(res.encRes.height, state.unit, state.dpi);
            dimStr += ' (' + uw + ' x ' + uh + ' ' + state.unit + ')';
          }
          dimsBadge.textContent = dimStr;
        }
        updateStickyBar(res.finalBytes);

        // Decode actual compressed blob so split view shows real quality/compression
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
          setStatusToast('Could not process image preview.', true);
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

    function loadFiles(fileList) {
      var files = [];
      for (var i = 0; i < fileList.length; i++) {
        var f = fileList[i];
        if (f && (!f.type || f.type.indexOf('image/') === 0)) {
          files.push(f);
        }
      }
      if (!files.length) {
        setStatusToast('Please select valid image files (JPG, PNG, WebP).', true);
        return;
      }

      var hasOnlyDemo = state.items.length === 1 && state.items[0].isDemo;
      var existingCount = hasOnlyDemo ? 0 : state.items.length;
      var room = MAX_BATCH_FILES - existingCount;
      if (room <= 0) {
        setStatusToast('Maximum 20 images allowed per batch.', true);
        return;
      }
      if (files.length > room) {
        files = files.slice(0, room);
        setStatusToast('Added first ' + room + ' images (limit 20 per batch).', false);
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
          setStatusToast('Could not read the selected image.', true);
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
        setStatusToast('Cleared images. Drop files or click Load Demo.', false);
      });
    }

    /* ====================================================================
       Wire KB Presets, Target/Min KB, Increase KB, Upscale Factor
       ==================================================================== */
    var kbPresets = $('kb-presets');
    var targetKbInput = $('target-kb-input');
    var minKbInput = $('min-kb-input');
    var increaseKbInput = $('increase-kb-input');
    var upscaleFactorEl = $('upscale-factor');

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
            state.unit = pObj.unit || 'px';
            state.width = pObj.width || 0;
            state.height = pObj.height || 0;
            if ($('dim-preset-select')) $('dim-preset-select').value = presetDimAttr;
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

    /* ====================================================================
       Wire Dimensions, Units, DPI, Presets, Rotate/Flip, Whitener, Quality
       ==================================================================== */
    var dimPresetEl = $('dim-preset-select');
    var dimUnitEl = $('dim-unit');
    var dimWidthEl = $('dim-width');
    var dimHeightEl = $('dim-height');
    var lockAspectEl = $('lock-aspect');
    var dpiSelectEl = $('dpi-select');

    if (dimPresetEl) {
      dimPresetEl.addEventListener('change', function () {
        var key = dimPresetEl.value || 'original';
        state.preset = key;
        var p = Engine.EXAM_PRESETS[key];
        if (p && key !== 'original') {
          state.unit = p.unit || 'px';
          state.dpi = p.dpi || 300;
          state.width = p.width || 0;
          state.height = p.height || 0;
          if (dimUnitEl) dimUnitEl.value = state.unit;
          if (dpiSelectEl) dpiSelectEl.value = String(state.dpi);
          if (dimWidthEl) dimWidthEl.value = state.width ? String(state.width) : '';
          if (dimHeightEl) dimHeightEl.value = state.height ? String(state.height) : '';
          if (mode === 'passport' && p.targetKB > 0) {
            state.minKB = p.minKB || 0;
            state.targetKB = p.targetKB || 0;
            if (minKbInput) minKbInput.value = String(state.minKB);
            if (targetKbInput) targetKbInput.value = String(state.targetKB);
            syncKbPillUI();
          }
        } else {
          state.width = 0;
          state.height = 0;
          if (dimWidthEl) dimWidthEl.value = '';
          if (dimHeightEl) dimHeightEl.value = '';
        }
        scheduleRender(true);
      });
    }

    if (dimUnitEl) {
      dimUnitEl.addEventListener('change', function () {
        var prevUnit = state.unit;
        var nextUnit = dimUnitEl.value || 'px';
        if (state.width > 0) {
          var wPx = Engine.toPixels(state.width, prevUnit, state.dpi);
          state.width = Engine.fromPixels(wPx, nextUnit, state.dpi);
          if (dimWidthEl) dimWidthEl.value = String(state.width);
        }
        if (state.height > 0) {
          var hPx = Engine.toPixels(state.height, prevUnit, state.dpi);
          state.height = Engine.fromPixels(hPx, nextUnit, state.dpi);
          if (dimHeightEl) dimHeightEl.value = String(state.height);
        }
        state.unit = nextUnit;
        scheduleRender();
      });
    }

    function getActiveAspect() {
      var item = state.items[state.activeIndex];
      if (!item) return 1;
      var swapped = state.rot === 90 || state.rot === 270;
      var w = swapped ? item.natH : item.natW;
      var h = swapped ? item.natW : item.natH;
      return w > 0 && h > 0 ? w / h : 1;
    }

    if (dimWidthEl) {
      dimWidthEl.addEventListener('input', function () {
        state.preset = 'original';
        if (dimPresetEl) dimPresetEl.value = 'original';
        var val = Math.max(0, Number(dimWidthEl.value || 0));
        state.width = val;
        if (state.lockAspect && val > 0) {
          var ratio = getActiveAspect();
          var paired = state.unit === 'px' ? Math.max(1, Math.round(val / ratio)) : Number((val / ratio).toFixed(2));
          state.height = paired;
          if (dimHeightEl) dimHeightEl.value = String(paired);
        }
        scheduleRender();
      });
    }

    if (dimHeightEl) {
      dimHeightEl.addEventListener('input', function () {
        state.preset = 'original';
        if (dimPresetEl) dimPresetEl.value = 'original';
        var val = Math.max(0, Number(dimHeightEl.value || 0));
        state.height = val;
        if (state.lockAspect && val > 0) {
          var ratio = getActiveAspect();
          var paired = state.unit === 'px' ? Math.max(1, Math.round(val * ratio)) : Number((val * ratio).toFixed(2));
          state.width = paired;
          if (dimWidthEl) dimWidthEl.value = String(paired);
        }
        scheduleRender();
      });
    }

    if (lockAspectEl) {
      lockAspectEl.addEventListener('change', function () {
        state.lockAspect = Boolean(lockAspectEl.checked);
      });
    }

    if (dpiSelectEl) {
      dpiSelectEl.addEventListener('change', function () {
        state.dpi = Math.max(72, Number(dpiSelectEl.value || 300));
        scheduleRender(true);
      });
    }

    var rotBtn = $('btn-rot-90');
    if (rotBtn) {
      rotBtn.addEventListener('click', function () {
        state.rot = (state.rot + 90) % 360;
        scheduleRender(true);
      });
    }

    var flipBtn = $('btn-flip-h');
    if (flipBtn) {
      flipBtn.addEventListener('click', function () {
        state.flipH = !state.flipH;
        flipBtn.classList.toggle('active', state.flipH);
        flipBtn.setAttribute('aria-pressed', state.flipH ? 'true' : 'false');
        scheduleRender(true);
      });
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
       Wire Format Pills, Select, Split Compare Slider & Actions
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
        if (!state.splitCompare) return;
        var rect = previewCanvas.getBoundingClientRect();
        if (!rect.width) return;
        var pct = clamp(((clientX - rect.left) / rect.width) * 100, 2, 98);
        state.splitPct = Math.round(pct);
        syncSplitUI();
        paintPreviewCanvas();
      };

      var onPointerDownSplit = function (e) {
        if (!state.splitCompare) return;
        e.preventDefault();
        draggingSplit = true;
        document.body.classList.add('is-dragging-split');
        updateSplitFromX(e.clientX);
      };

      if (baHandle) {
        baHandle.addEventListener('pointerdown', onPointerDownSplit);
        baHandle.addEventListener('keydown', function (e) {
          if (!state.splitCompare) return;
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
      btnDownload.addEventListener('click', function () {
        var item = state.items[state.activeIndex];
        if (!item) {
          setStatusToast('Please add an image before downloading.', true);
          return;
        }
        processItem(item).then(function (res) {
          var ext = getExtForMime(state.format);
          var fname = sanitizeBaseName(item.name) + '-photokb.' + ext;
          triggerDownload(res.finalBlob, fname);
          setStatusToast(
            'Downloaded ' + res.encRes.width + ' x ' + res.encRes.height + ' px (' + formatKB(res.finalBytes) + ').',
            false
          );
        }).catch(function () {
          setStatusToast('Could not encode image for download.', true);
        });
      });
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
        btnZip.textContent = 'Building ZIP...';

        var usedNames = {};
        var entries = [];
        var ext = getExtForMime(state.format);

        state.items.reduce(function (chain, item, idx) {
          return chain.then(function () {
            return processItem(item).then(function (res) {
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
          setStatusToast('Downloaded ZIP with ' + entries.length + ' files (' + formatKB(zipBlob.size) + ').', false);
        }).catch(function () {
          setStatusToast('Batch ZIP export failed.', true);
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
          setStatusToast('Please add an image first.', true);
          return;
        }
        if (!navigator.clipboard || typeof navigator.clipboard.write !== 'function' || typeof ClipboardItem === 'undefined') {
          setStatusToast('Clipboard image copy is unavailable in this browser. Use Download instead.', true);
          return;
        }
        state.lastOutputCanvas.toBlob(function (blob) {
          if (!blob) {
            setStatusToast('Unable to copy image. Use Download instead.', true);
            return;
          }
          navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]).then(function () {
            var orig = btnCopy.dataset.origLabel || btnCopy.textContent;
            btnCopy.dataset.origLabel = orig;
            btnCopy.textContent = 'Copied!';
            setStatusToast('Processed image copied to clipboard.', false);
            setTimeout(function () {
              btnCopy.textContent = orig;
            }, 2000);
          }).catch(function () {
            setStatusToast('Clipboard permission was blocked. Use Download instead.', true);
          });
        }, 'image/png');
      });
    }

    // Startup sequence
    readInitialDOM();
    loadDemoSample();
  }

  function boot() {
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
