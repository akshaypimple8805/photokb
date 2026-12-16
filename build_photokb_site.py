#!/usr/bin/env python3
"""Static site generator for PhotoKB (photokb.maharashtraboardsolutions.net).

Generates:
- /index.html (Photo KB Resizer Workbench + Semantic EAVE Guide + 10 PAA FAQs)
- /<lang>/index.html via --render-locales for valid lang/*.json files (72-language rollout)
- 2 dedicated English split tool pages:
  - /increase-photo-size-in-kb/
  - /passport-photo-signature-kb/
- 5 English legal pages (/about/, /contact/, /privacy-policy/, /disclaimer/, /terms/)
- Root infra (CNAME, ads.txt, robots.txt, llms.txt, sw.js with auto CACHE_NAME hash, sitemap.xml)
"""

import argparse
import hashlib
import html as html_lib
import json
import os
import re
import sys

ROOT = r"d:\vehicle speed test blogger\photokb.maharashtraboardsolutions.net"
BASE = "https://photokb.maharashtraboardsolutions.net"
CONTACT_EMAIL = "kpimple234+photokb@gmail.com"
GSC_META = "oMStCj0zk7dWoqtt4HiTJuTRxqi1zZ3og45bGlebfhA"
LAST_UPDATED = "December 13, 2026"
LAST_UPDATED_ISO = "2026-12-13"

TEMPLATE_DIR = r"d:\vehicle speed test blogger\templates"
if TEMPLATE_DIR not in sys.path:
    sys.path.insert(0, TEMPLATE_DIR)

from translate_template import LANGUAGES  # noqa: E402

assert len(LANGUAGES) == 72, f"Expected 72 languages, found {len(LANGUAGES)}"

BRAND_SVG = (
    '<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" fill="none" aria-hidden="true">'
    '<rect width="32" height="32" rx="8" fill="#2563eb"/>'
    '<rect x="6" y="6" width="20" height="20" rx="4" fill="#ffffff"/>'
    '<circle cx="12.2" cy="12.2" r="2" fill="#60a5fa"/>'
    '<path d="M8.5 22l4.4-4.8 3.1 3 3.2-4 4.3 5.8H8.5z" fill="#1d4ed8"/>'
    '<path d="M21 8.5l2.5 2.5M23.5 8.5L21 11" stroke="#2563eb" stroke-width="1.6" stroke-linecap="round"/>'
    "</svg>"
)

UPLOAD_ICON_SVG = (
    '<span class="drop-zone-icon" aria-hidden="true">'
    '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
    '<polyline points="17 8 12 3 7 8"/>'
    '<line x1="12" y1="3" x2="12" y2="15"/>'
    "</svg></span>"
)


def compute_asset_version():
    h = hashlib.sha256()
    for rel in ("styles.css", "js/kb-engine.js", "js/kb-ui.js"):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()[:8]


ASSET_VER = compute_asset_version()

SITE_SCRIPTS = (
    f'  <script src="/js/kb-engine.js?v={ASSET_VER}" defer></script>\n'
    f'  <script src="/js/kb-ui.js?v={ASSET_VER}" defer></script>\n'
    '  <script>if ("serviceWorker" in navigator) { window.addEventListener("load", function () { navigator.serviceWorker.register("/sw.js").catch(function () { }); }); }</script>'
)


def write_file(rel_path, content):
    full = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def sanity_check_text(obj, context="", is_html=False):
    if isinstance(obj, dict):
        for k, v in obj.items():
            sanity_check_text(v, f"{context}.{k}", is_html)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            sanity_check_text(v, f"{context}[{i}]", is_html)
    elif isinstance(obj, str):
        if "\u2014" in obj:
            raise ValueError(f"Forbidden em-dash in {context}")
        text_only = re.sub(r"<!--[\s\S]*?-->", " ", obj) if is_html else obj
        if is_html:
            text_only = re.sub(r"<script[\s\S]*?</script>", " ", text_only, flags=re.I)
            text_only = re.sub(r"<style[\s\S]*?</style>", " ", text_only, flags=re.I)
            text_only = re.sub(r"<[^>]+>", " ", text_only)
        if "--" in text_only:
            raise ValueError(f"Forbidden double-hyphen in {context}")
        if "Direct Answer:" in obj:
            raise ValueError(f"Forbidden boilerplate 'Direct Answer:' in {context}")


def load_en():
    en_path = os.path.join(ROOT, "lang", "en.json")
    with open(en_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    sanity_check_text(data, "en.json")
    return data


def hreflang_block():
    lines = []
    for code, href, _, _ in LANGUAGES:
        u = f"{BASE}/" if code == "en" else f"{BASE}/{code}/"
        lines.append(f'  <link rel="alternate" hreflang="{href}" href="{u}">')
    lines.append(f'  <link rel="alternate" hreflang="x-default" href="{BASE}/">')
    return "\n".join(lines)


def lang_options_html(selected_code="en"):
    opts = []
    for code, _, native, _ in LANGUAGES:
        sel = " selected" if code == selected_code else ""
        opts.append(f'<option value="{code}"{sel}>{html_lib.escape(native)}</option>')
    return "".join(opts)


def head_icons_html():
    return (
        '  <link rel="icon" type="image/svg+xml" href="/favicon.svg">\n'
        '  <link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png">\n'
        '  <link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png">\n'
        '  <link rel="shortcut icon" href="/favicon.ico">\n'
        '  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">\n'
        '  <link rel="manifest" href="/site.webmanifest">\n'
        f'  <link rel="stylesheet" href="/styles.css?v={ASSET_VER}">'
    )


def header_html(active="home", selected_lang="en", t=None, is_home=False):
    home_href = "/" if selected_lang == "en" else f"/{selected_lang}/"
    guide_href = "#kb-guide" if is_home else "/#kb-guide"
    start_href = "#calculator" if active in ("home", "increase", "passport") else "/#calculator"
    cls = lambda k: ' class="active" aria-current="page"' if active == k else ""
    return f"""  <header id="site-header" class="site-header">
    <div class="container header-inner">
      <a href="{home_href}" class="brand" aria-label="{html_lib.escape(t['brand_name'])} Home">
        {BRAND_SVG}
        <span class="brand-name">{html_lib.escape(t['brand_name'])}</span>
      </a>
      <nav id="main-nav" aria-label="Primary navigation">
        <a href="{home_href}"{cls('home')}>{html_lib.escape(t['nav_home'])}</a>
        <a href="/increase-photo-size-in-kb/"{cls('increase')}>{html_lib.escape(t['nav_increase'])}</a>
        <a href="/passport-photo-signature-kb/"{cls('passport')}>{html_lib.escape(t['nav_passport'])}</a>
        <a href="{guide_href}">{html_lib.escape(t['nav_guide'])}</a>
        <a href="/contact/"{cls('contact')}>{html_lib.escape(t['nav_contact'])}</a>
      </nav>
      <div class="header-controls">
        <a id="nav-start-btn" href="{start_href}" aria-label="Jump to photo KB tool">{html_lib.escape(t['start_cta'])}</a>
        <select id="lang-switcher" aria-label="Choose language">
          {lang_options_html(selected_lang)}
        </select>
        <button id="theme-toggle" type="button" aria-label="Switch to Dark Mode" aria-pressed="false" title="Switch to Dark Mode">
          <svg id="icon-sun" class="icon-sun" data-theme-icon="sun" style="display:none" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32l1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32l1.41-1.41"/></svg>
          <svg id="icon-moon" class="icon-moon" data-theme-icon="moon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        </button>
        <button id="nav-toggle" type="button" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="main-nav">Menu</button>
      </div>
    </div>
  </header>"""


def footer_html(t):
    return f"""  <footer id="site-footer" class="site-footer">
    <div class="container footer-inner">
      <p>&copy; 2026 {html_lib.escape(t['brand_name'])} | Developed by <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener"><strong>Akshay Pimple</strong></a> &bull; {html_lib.escape(t['footer_note'])}</p>
      <div class="footer-links">
        <a href="/about/">About Us</a>
        <a href="/contact/">Contact Us</a>
        <a href="/privacy-policy/">Privacy Policy</a>
        <a href="/disclaimer/">Disclaimer</a>
        <a href="/terms/">Terms &amp; Conditions</a>
      </div>
    </div>
  </footer>"""


def upload_step_html(t, drop_title=None, drop_hint=None):
    d_title = drop_title or t["drop_title"]
    d_hint = drop_hint or t["drop_hint"]
    return f"""          <div class="panel-title-row">
            <h2 class="panel-title">{html_lib.escape(t['step1_title'])}</h2>
            <span class="privacy-badge">{html_lib.escape(t['privacy_badge'])}</span>
          </div>

          <div id="drop-zone" class="drop-zone" role="button" tabindex="0" aria-label="{html_lib.escape(d_title)}">
            <input id="file-input" type="file" accept="image/*" multiple aria-label="{html_lib.escape(d_title)}">
            {UPLOAD_ICON_SVG}
            <span class="drop-zone-title">{html_lib.escape(d_title)}</span>
            <span class="drop-zone-hint">{html_lib.escape(d_hint)}</span>
          </div>

          <div class="utility-bar">
            <button id="btn-load-demo" class="btn-ghost" type="button">{html_lib.escape(t['btn_load_demo'])}</button>
            <button id="btn-clear-files" class="btn-ghost" type="button">{html_lib.escape(t['btn_clear_files'])}</button>
          </div>

          <div id="batch-list" class="batch-list" hidden aria-label="{html_lib.escape(t['lbl_batch_count'])}"></div>"""


def i18n_script_html(t):
    keys = (
        "btn_load_demo", "btn_download", "btn_download_short", "btn_download_pdf",
        "btn_download_zip", "btn_copy", "btn_copied", "lbl_orig_badge", "lbl_new_badge",
        "mobile_ready_sub", "mobile_see_result", "sticky_result_btn",
        "toast_cleared", "toast_copied", "toast_crop_applied", "toast_crop_reset",
        "toast_zip_ready", "toast_zip_building", "toast_pdf_ready",
        "toast_err_invalid", "toast_err_batch_max", "toast_err_encode",
        "toast_err_clipboard", "lbl_remove",
    )
    payload = {k: t[k] for k in keys if k in t}
    raw = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f'  <script id="i18n-data" type="application/json">{raw}</script>'


def more_options_drawer_html(t, default_preset="original", default_unit="px", default_dpi="300", whiten_checked=False, whiten_threshold=208, drawer_open=False):
    open_attr = " open" if drawer_open else ""
    whiten_attr = " checked" if whiten_checked else ""
    sel_opt = lambda val, cur: " selected" if val == cur else ""
    return f"""            <details id="more-options-drawer" class="more-options-drawer"{open_attr}>
              <summary class="more-options-summary">{html_lib.escape(t['more_options_title'])}</summary>
              <div class="more-options-body">
                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="dim-preset-select">{html_lib.escape(t['lbl_exam_preset'])}</label>
                    <select id="dim-preset-select" class="studio-select">
                      <option value="original"{sel_opt('original', default_preset)}>{html_lib.escape(t['opt_preset_orig'])}</option>
                      <option value="passport-35x45"{sel_opt('passport-35x45', default_preset)}>{html_lib.escape(t['opt_preset_passport'])}</option>
                      <option value="visa-2x2"{sel_opt('visa-2x2', default_preset)}>{html_lib.escape(t['opt_preset_visa'])}</option>
                      <option value="sig-140x60"{sel_opt('sig-140x60', default_preset)}>{html_lib.escape(t['opt_preset_sig'])}</option>
                      <option value="ig-1080"{sel_opt('ig-1080', default_preset)}>{html_lib.escape(t['opt_preset_ig'])}</option>
                      <option value="yt-1280x720"{sel_opt('yt-1280x720', default_preset)}>{html_lib.escape(t['opt_preset_yt'])}</option>
                      <option value="ig-story-1080x1920"{sel_opt('ig-story-1080x1920', default_preset)}>{html_lib.escape(t['opt_preset_ig_story'])}</option>
                      <option value="a4-300"{sel_opt('a4-300', default_preset)}>{html_lib.escape(t['opt_preset_a4'])}</option>
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="dpi-select">{html_lib.escape(t['lbl_dpi'])}</label>
                    <select id="dpi-select" class="studio-select">
                      <option value="72"{sel_opt('72', default_dpi)}>{html_lib.escape(t.get('opt_dpi_72', '72 DPI (Screen)'))}</option>
                      <option value="96"{sel_opt('96', default_dpi)}>{html_lib.escape(t.get('opt_dpi_96', '96 DPI (Windows)'))}</option>
                      <option value="150"{sel_opt('150', default_dpi)}>{html_lib.escape(t.get('opt_dpi_150', '150 DPI (Standard Print)'))}</option>
                      <option value="300"{sel_opt('300', default_dpi)}>{html_lib.escape(t.get('opt_dpi_300', '300 DPI (Passport / Photo Lab)'))}</option>
                    </select>
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="dim-unit">{html_lib.escape(t['lbl_unit'])}</label>
                    <select id="dim-unit" class="studio-select">
                      <option value="px"{sel_opt('px', default_unit)}>{html_lib.escape(t['opt_unit_px'])}</option>
                      <option value="cm"{sel_opt('cm', default_unit)}>{html_lib.escape(t['opt_unit_cm'])}</option>
                      <option value="mm"{sel_opt('mm', default_unit)}>{html_lib.escape(t['opt_unit_mm'])}</option>
                      <option value="in"{sel_opt('in', default_unit)}>{html_lib.escape(t['opt_unit_in'])}</option>
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="output-max-width">{html_lib.escape(t['lbl_max_width'])}</label>
                    <select id="output-max-width" class="studio-select">
                      <option value="0" selected>{html_lib.escape(t['opt_max_native'])}</option>
                      <option value="1920">{html_lib.escape(t.get('opt_mw_1920', '1920 px (Full HD)'))}</option>
                      <option value="1200">{html_lib.escape(t.get('opt_mw_1200', '1200 px (Blog / Portal)'))}</option>
                      <option value="1080">{html_lib.escape(t.get('opt_mw_1080', '1080 px (Instagram)'))}</option>
                      <option value="800">{html_lib.escape(t.get('opt_mw_800', '800 px (Web Light)'))}</option>
                    </select>
                  </div>
                </div>

                <div class="controls-lock-row">
                  <div class="control-block">
                    <label class="control-label" for="dim-width">{html_lib.escape(t['lbl_width'])}</label>
                    <input id="dim-width" class="studio-input" type="number" min="1" step="any" value="" placeholder="{html_lib.escape(t.get('ph_auto', 'Auto'))}">
                  </div>
                  <label class="lock-padlock-btn" for="lock-aspect" title="{html_lib.escape(t['lbl_lock_aspect'])}" aria-label="{html_lib.escape(t['lbl_lock_aspect'])}">
                    <input id="lock-aspect" type="checkbox" checked class="sr-only">
                    <svg class="icon-lock" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                  </label>
                  <div class="control-block">
                    <label class="control-label" for="dim-height">{html_lib.escape(t['lbl_height'])}</label>
                    <input id="dim-height" class="studio-input" type="number" min="1" step="any" value="" placeholder="{html_lib.escape(t.get('ph_auto', 'Auto'))}">
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="toggle-chip" for="whiten-bg">
                      <input id="whiten-bg" type="checkbox"{whiten_attr}>
                      <span>{html_lib.escape(t['lbl_whiten_bg'])}</span>
                    </label>
                  </div>
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="whiten-threshold">{html_lib.escape(t['lbl_whiten_thresh'])}</label>
                      <span id="whiten-threshold-val" class="range-val">{whiten_threshold}</span>
                    </div>
                    <input id="whiten-threshold" class="studio-range" type="range" min="140" max="248" step="1" value="{whiten_threshold}">
                  </div>
                </div>

                <div class="control-block">
                  <label class="toggle-chip" for="smart-scale">
                    <input id="smart-scale" type="checkbox" checked>
                    <span>{html_lib.escape(t['lbl_smart_scale'])}</span>
                  </label>
                </div>

                <div class="control-block">
                  <div class="control-label-row">
                    <label class="control-label" for="quality-range">{html_lib.escape(t['lbl_quality'])}</label>
                    <span id="quality-val" class="range-val">92%</span>
                  </div>
                  <input id="quality-range" class="studio-range" type="range" min="8" max="100" step="1" value="92">
                </div>
                <select id="export-format" class="sr-only" tabindex="-1" aria-hidden="true">
                  <option value="image/jpeg" selected>{html_lib.escape(t['opt_jpg'])}</option>
                  <option value="image/webp">{html_lib.escape(t['opt_webp'])}</option>
                  <option value="image/png">{html_lib.escape(t['opt_png'])}</option>
                  <option value="application/pdf">{html_lib.escape(t['opt_pdf'])}</option>
                </select>
              </div>
            </details>"""


def result_card_html(t, demo_notice=None, download_label=None):
    d_notice = demo_notice or t["demo_notice"]
    dl_label = download_label or t["btn_download"]
    return f"""        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">{html_lib.escape(t['res_title'])}</h2>
            <div class="result-meta">
              <span id="orig-size-badge" class="meta-pill">{html_lib.escape(t['lbl_orig_badge'])}: ...</span>
              <span id="new-size-badge" class="meta-pill meta-pill--ok">{html_lib.escape(t['lbl_new_badge'])}: ...</span>
              <span id="size-delta-badge" class="meta-pill">...</span>
              <span id="output-dims" class="meta-pill">...</span>
            </div>
          </div>

          <div id="demo-notice" hidden>{html_lib.escape(d_notice)}</div>

          <div id="canvas-action-toolbar" class="canvas-toolbar" role="toolbar" aria-label="Canvas quick actions">
            <button id="btn-rot-left" type="button" class="toolbar-btn" title="{html_lib.escape(t['btn_rot_left'])}" aria-label="{html_lib.escape(t['btn_rot_left'])}">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>
              <span>{html_lib.escape(t['btn_rot_left'])}</span>
            </button>
            <button id="btn-rot-90" type="button" class="toolbar-btn" title="{html_lib.escape(t['btn_rotate'])}" aria-label="{html_lib.escape(t['btn_rotate'])}">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/></svg>
              <span>+90&deg;</span>
            </button>
            <button id="btn-flip-h" type="button" class="toolbar-btn" title="{html_lib.escape(t['btn_flip'])}" aria-label="{html_lib.escape(t['btn_flip'])}" aria-pressed="false">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18"/><path d="M8 7l-5 5 5 5V7z"/><path d="M16 7l5 5-5 5V7z"/></svg>
              <span>{html_lib.escape(t['btn_flip'])}</span>
            </button>
            <button id="btn-quick-crop" type="button" class="toolbar-btn" title="{html_lib.escape(t['btn_crop_tool'])}" aria-label="{html_lib.escape(t['btn_crop_tool'])}" aria-pressed="false">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 2v14a2 2 0 0 0 2 2h14"/><path d="M18 22V8a2 2 0 0 0-2-2H2"/></svg>
              <span>{html_lib.escape(t['btn_crop_tool'])}</span>
            </button>
            <button id="split-compare-toggle" type="button" class="toolbar-btn active" title="{html_lib.escape(t['lbl_split_compare'])}" aria-label="{html_lib.escape(t['lbl_split_compare'])}" aria-pressed="true">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="12" y1="3" x2="12" y2="21"/><polyline points="8 8 4 12 8 16"/><polyline points="16 8 20 12 16 16"/></svg>
              <span>{html_lib.escape(t['btn_compare'])}</span>
            </button>
            <input id="ba-slider-range" class="sr-only" type="range" min="0" max="100" value="50" aria-label="{html_lib.escape(t['lbl_compare_hint'])}">
          </div>

          <div id="ba-export-stage" class="ba-slider-wrap">
            <div id="ba-canvas-box" class="ba-canvas-box">
              <canvas id="preview-canvas" width="900" height="600" aria-label="{html_lib.escape(t['res_title'])}"></canvas>
              <div id="ba-slider-handle" role="slider" aria-label="{html_lib.escape(t['lbl_split_compare'])}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" tabindex="0"></div>
              <div id="crop-overlay" class="crop-overlay" hidden>
                <div class="crop-box">
                  <div class="crop-grid" aria-hidden="true"><span></span><span></span><span></span><span></span></div>
                  <span class="crop-handle crop-handle--nw" data-crop-handle="nw"></span>
                  <span class="crop-handle crop-handle--n" data-crop-handle="n"></span>
                  <span class="crop-handle crop-handle--ne" data-crop-handle="ne"></span>
                  <span class="crop-handle crop-handle--e" data-crop-handle="e"></span>
                  <span class="crop-handle crop-handle--se" data-crop-handle="se"></span>
                  <span class="crop-handle crop-handle--s" data-crop-handle="s"></span>
                  <span class="crop-handle crop-handle--sw" data-crop-handle="sw"></span>
                  <span class="crop-handle crop-handle--w" data-crop-handle="w"></span>
                </div>
              </div>
            </div>
          </div>

          <div class="quick-format-row">
            <div id="quick-format-pills" class="quick-format-pills" role="group" aria-label="{html_lib.escape(t['lbl_export_format'])}">
              <button type="button" class="pill-btn active" data-format="image/jpeg" aria-pressed="true">JPG</button>
              <button type="button" class="pill-btn" data-format="image/webp" aria-pressed="false">WebP</button>
              <button type="button" class="pill-btn" data-format="image/png" aria-pressed="false">PNG</button>
              <button type="button" class="pill-btn" data-format="application/pdf" aria-pressed="false">PDF</button>
            </div>
          </div>

          <div class="export-actions">
            <button id="btn-download" type="button">{html_lib.escape(dl_label)}</button>
            <button id="btn-download-zip" type="button" hidden>{html_lib.escape(t['btn_download_zip'])}</button>
            <button id="btn-copy" type="button">{html_lib.escape(t['btn_copy'])}</button>
          </div>
          <div id="export-status" class="export-status toast" hidden role="status">{html_lib.escape(t['toast_copied'])}</div>
        </div>"""


def home_workbench_html(t):
    return f"""    <section id="calculator" data-tool-mode="compress" aria-label="{html_lib.escape(t['h1'])}">
      <div class="hero-strip">
        <h1>{html_lib.escape(t['h1'])}</h1>
        <p class="hero-subtitle">{html_lib.escape(t['subtitle'])}</p>
      </div>

      <div id="tool-shell" class="studio-grid">
        <div class="controls-panel">
{upload_step_html(t)}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">{html_lib.escape(t['step2_title'])}</span>
              <div id="resize-mode-tabs" class="mode-tabs" role="tablist" aria-label="{html_lib.escape(t['step2_title'])}">
                <button type="button" role="tab" class="mode-tab-btn active" data-mode="kb" aria-selected="true" aria-controls="tab-panel-kb">{html_lib.escape(t['tab_exact_kb'])}</button>
                <button type="button" role="tab" class="mode-tab-btn" data-mode="pct" aria-selected="false" aria-controls="tab-panel-pct">{html_lib.escape(t['tab_by_pct'])}</button>
                <button type="button" role="tab" class="mode-tab-btn" data-mode="dims" aria-selected="false" aria-controls="tab-panel-dims">{html_lib.escape(t['tab_dimensions'])}</button>
                <button type="button" role="tab" class="mode-tab-btn" data-mode="crop" aria-selected="false" aria-controls="tab-panel-crop">{html_lib.escape(t['tab_crop_bg'])}</button>
              </div>
            </div>

            <div id="tab-panel-kb" class="mode-panel" data-mode-panel="kb" role="tabpanel">
              <div class="control-block">
                <div id="kb-presets" class="pill-group" role="group" aria-label="{html_lib.escape(t['tab_exact_kb'])}">
                  <button type="button" class="pill-btn" data-kb="10" aria-pressed="false">{html_lib.escape(t['preset_10kb'])}</button>
                  <button type="button" class="pill-btn" data-kb="20" aria-pressed="false">{html_lib.escape(t['preset_20kb'])}</button>
                  <button type="button" class="pill-btn active" data-kb="50" aria-pressed="true">{html_lib.escape(t['preset_50kb'])}</button>
                  <button type="button" class="pill-btn" data-kb="100" aria-pressed="false">{html_lib.escape(t['preset_100kb'])}</button>
                  <button type="button" class="pill-btn" data-kb="200" aria-pressed="false">{html_lib.escape(t['preset_200kb'])}</button>
                  <button type="button" class="pill-btn" data-kb="custom" aria-pressed="false">{html_lib.escape(t['preset_custom'])}</button>
                </div>
              </div>
              <div class="controls-2col">
                <div class="control-block">
                  <label class="control-label" for="target-kb-input">{html_lib.escape(t['lbl_target_kb'])}</label>
                  <input id="target-kb-input" class="studio-input" type="number" min="1" max="20480" step="1" value="50">
                </div>
                <div class="control-block">
                  <label class="control-label" for="min-kb-input">{html_lib.escape(t['lbl_min_kb'])}</label>
                  <input id="min-kb-input" class="studio-input" type="number" min="0" max="10240" step="1" value="0" placeholder="{html_lib.escape(t['ph_min_kb'])}">
                </div>
              </div>
            </div>

            <div id="tab-panel-pct" class="mode-panel" data-mode-panel="pct" role="tabpanel" hidden>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="scale-pct-range">{html_lib.escape(t['lbl_scale_pct'])}</label>
                  <span id="scale-pct-val" class="range-val">100%</span>
                </div>
                <div id="pct-presets" class="pill-group" role="group" aria-label="{html_lib.escape(t['lbl_scale_pct'])}">
                  <button type="button" class="pill-btn" data-pct="25" aria-pressed="false">25%</button>
                  <button type="button" class="pill-btn" data-pct="50" aria-pressed="false">50%</button>
                  <button type="button" class="pill-btn" data-pct="75" aria-pressed="false">75%</button>
                  <button type="button" class="pill-btn" data-pct="90" aria-pressed="false">90%</button>
                </div>
                <input id="scale-pct-range" class="studio-range" type="range" min="10" max="150" step="1" value="100">
                <div id="pct-dims-readout" class="pct-dims-readout num">440 &times; 330 px</div>
              </div>
            </div>

            <div id="tab-panel-dims" class="mode-panel" data-mode-panel="dims" role="tabpanel" hidden>
              <div class="control-block">
                <label class="control-label" for="dim-preset-select">{html_lib.escape(t['lbl_exam_preset'])}</label>
                <select id="dim-preset-select" class="studio-select">
                  <option value="original" selected>{html_lib.escape(t['opt_preset_orig'])}</option>
                  <option value="passport-35x45">{html_lib.escape(t['opt_preset_passport'])}</option>
                  <option value="visa-2x2">{html_lib.escape(t['opt_preset_visa'])}</option>
                  <option value="sig-140x60">{html_lib.escape(t['opt_preset_sig'])}</option>
                  <option value="ig-1080">{html_lib.escape(t['opt_preset_ig'])}</option>
                  <option value="yt-1280x720">{html_lib.escape(t['opt_preset_yt'])}</option>
                  <option value="ig-story-1080x1920">{html_lib.escape(t['opt_preset_ig_story'])}</option>
                  <option value="a4-300">{html_lib.escape(t['opt_preset_a4'])}</option>
                </select>
              </div>

              <div class="controls-lock-row">
                <div class="control-block">
                  <label class="control-label" for="dim-width">{html_lib.escape(t['lbl_width'])}</label>
                  <input id="dim-width" class="studio-input" type="number" min="1" step="any" value="" placeholder="{html_lib.escape(t.get('ph_auto', 'Auto'))}">
                </div>
                <label class="lock-padlock-btn" for="lock-aspect" title="{html_lib.escape(t['lbl_lock_aspect'])}" aria-label="{html_lib.escape(t['lbl_lock_aspect'])}">
                  <input id="lock-aspect" type="checkbox" checked class="sr-only">
                  <svg class="icon-lock" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                </label>
                <div class="control-block">
                  <label class="control-label" for="dim-height">{html_lib.escape(t['lbl_height'])}</label>
                  <input id="dim-height" class="studio-input" type="number" min="1" step="any" value="" placeholder="{html_lib.escape(t.get('ph_auto', 'Auto'))}">
                </div>
              </div>

              <div class="controls-2col">
                <div class="control-block">
                  <span class="control-label">{html_lib.escape(t['lbl_unit'])}</span>
                  <div id="unit-pills" class="segmented-pills" role="group" aria-label="{html_lib.escape(t['lbl_unit'])}">
                    <button type="button" class="seg-btn active" data-unit="px" aria-pressed="true">px</button>
                    <button type="button" class="seg-btn" data-unit="cm" aria-pressed="false">cm</button>
                    <button type="button" class="seg-btn" data-unit="mm" aria-pressed="false">mm</button>
                    <button type="button" class="seg-btn" data-unit="in" aria-pressed="false">in</button>
                  </div>
                  <select id="dim-unit" class="sr-only" tabindex="-1" aria-hidden="true">
                    <option value="px" selected>{html_lib.escape(t['opt_unit_px'])}</option>
                    <option value="cm">{html_lib.escape(t['opt_unit_cm'])}</option>
                    <option value="mm">{html_lib.escape(t['opt_unit_mm'])}</option>
                    <option value="in">{html_lib.escape(t['opt_unit_in'])}</option>
                  </select>
                </div>
                <div class="control-block">
                  <label class="control-label" for="dpi-select">{html_lib.escape(t['lbl_dpi'])}</label>
                  <select id="dpi-select" class="studio-select">
                    <option value="72">{html_lib.escape(t.get('opt_dpi_72', '72 DPI (Screen)'))}</option>
                    <option value="96">{html_lib.escape(t.get('opt_dpi_96', '96 DPI (Windows)'))}</option>
                    <option value="150">{html_lib.escape(t.get('opt_dpi_150', '150 DPI (Standard Print)'))}</option>
                    <option value="300" selected>{html_lib.escape(t.get('opt_dpi_300', '300 DPI (Passport / Photo Lab)'))}</option>
                  </select>
                </div>
              </div>
            </div>

            <div id="tab-panel-crop" class="mode-panel" data-mode-panel="crop" role="tabpanel" hidden>
              <div class="control-block">
                <span class="control-label">{html_lib.escape(t['lbl_crop_ratio'])}</span>
                <div id="crop-ratio-pills" class="pill-group" role="group" aria-label="{html_lib.escape(t['lbl_crop_ratio'])}">
                  <button type="button" class="pill-btn active" data-ratio="free" aria-pressed="true">{html_lib.escape(t['crop_free'])}</button>
                  <button type="button" class="pill-btn" data-ratio="1:1" aria-pressed="false">1:1</button>
                  <button type="button" class="pill-btn" data-ratio="4:3" aria-pressed="false">4:3</button>
                  <button type="button" class="pill-btn" data-ratio="16:9" aria-pressed="false">16:9</button>
                  <button type="button" class="pill-btn" data-ratio="3:2" aria-pressed="false">3:2</button>
                  <button type="button" class="pill-btn" data-ratio="7:9" aria-pressed="false">7:9</button>
                  <button type="button" class="pill-btn" data-ratio="2:2" aria-pressed="false">2:2</button>
                </div>
              </div>
              <div class="slot-actions">
                <button id="btn-apply-crop" class="btn-ghost btn-ghost--accent" type="button">{html_lib.escape(t['btn_apply_crop'])}</button>
                <button id="btn-reset-crop" class="btn-ghost" type="button">{html_lib.escape(t['btn_reset_crop'])}</button>
              </div>
              <div class="controls-2col">
                <div class="control-block">
                  <label class="toggle-chip" for="whiten-bg">
                    <input id="whiten-bg" type="checkbox">
                    <span>{html_lib.escape(t['lbl_whiten_bg'])}</span>
                  </label>
                </div>
                <div class="control-block">
                  <div class="control-label-row">
                    <label class="control-label" for="whiten-threshold">{html_lib.escape(t['lbl_whiten_thresh'])}</label>
                    <span id="whiten-threshold-val" class="range-val">208</span>
                  </div>
                  <input id="whiten-threshold" class="studio-range" type="range" min="140" max="248" step="1" value="208">
                </div>
              </div>
            </div>

            <details id="more-options-drawer" class="more-options-drawer">
              <summary class="more-options-summary">{html_lib.escape(t['more_options_title'])}</summary>
              <div class="more-options-body">
                <div class="controls-2col">
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="quality-range">{html_lib.escape(t['lbl_quality'])}</label>
                      <span id="quality-val" class="range-val">92%</span>
                    </div>
                    <input id="quality-range" class="studio-range" type="range" min="8" max="100" step="1" value="92">
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="output-max-width">{html_lib.escape(t['lbl_max_width'])}</label>
                    <select id="output-max-width" class="studio-select">
                      <option value="0" selected>{html_lib.escape(t['opt_max_native'])}</option>
                      <option value="1920">{html_lib.escape(t.get('opt_mw_1920', '1920 px (Full HD)'))}</option>
                      <option value="1200">{html_lib.escape(t.get('opt_mw_1200', '1200 px (Blog / Portal)'))}</option>
                      <option value="1080">{html_lib.escape(t.get('opt_mw_1080', '1080 px (Instagram)'))}</option>
                      <option value="800">{html_lib.escape(t.get('opt_mw_800', '800 px (Web Light)'))}</option>
                    </select>
                  </div>
                </div>
                <div class="control-block">
                  <label class="toggle-chip" for="smart-scale">
                    <input id="smart-scale" type="checkbox" checked>
                    <span>{html_lib.escape(t['lbl_smart_scale'])}</span>
                  </label>
                </div>
                <select id="export-format" class="sr-only" tabindex="-1" aria-hidden="true">
                  <option value="image/jpeg" selected>{html_lib.escape(t['opt_jpg'])}</option>
                  <option value="image/webp">{html_lib.escape(t['opt_webp'])}</option>
                  <option value="image/png">{html_lib.escape(t['opt_png'])}</option>
                  <option value="application/pdf">{html_lib.escape(t['opt_pdf'])}</option>
                </select>
              </div>
            </details>
          </div>
        </div>

{result_card_html(t)}
      </div>
    </section>

    <section id="quick-howto" class="helpful-tool-card" aria-label="{html_lib.escape(t['quick_howto_h2'])}">
      <h2>{html_lib.escape(t['quick_howto_h2'])}</h2>
      <ol class="helpful-steps">
        <li><strong>1.</strong> {html_lib.escape(t['quick_howto_step1'])}</li>
        <li><strong>2.</strong> {html_lib.escape(t['quick_howto_step2'])}</li>
        <li><strong>3.</strong> {html_lib.escape(t['quick_howto_step3'])}</li>
      </ol>
      <p class="helpful-tool-note">{html_lib.escape(t['quick_howto_note'])}</p>
    </section>"""


def home_editorial_and_faqs_html(t):
    faq_blocks = []
    for i in range(1, 11):
        open_attr = " open" if i <= 2 else ""
        faq_blocks.append(
            f'        <details class="faq-item"{open_attr}>\n'
            f'          <summary>{html_lib.escape(t[f"q{i}"])}</summary>\n'
            f'          <p>{html_lib.escape(t[f"a{i}"])}</p>\n'
            f"        </details>"
        )
    faqs_html = "\n".join(faq_blocks)

    return f"""    <section class="trust-strip" aria-label="Privacy and quality highlights">
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_1_t'])}</strong>
        <p>{html_lib.escape(t['trust_1_p'])}</p>
      </div>
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_2_t'])}</strong>
        <p>{html_lib.escape(t['trust_2_p'])}</p>
      </div>
      <div class="trust-item">
        <strong>{html_lib.escape(t['trust_3_t'])}</strong>
        <p>{html_lib.escape(t['trust_3_p'])}</p>
      </div>
    </section>

    <section aria-label="Specialized Photo KB Tools">
      <h2>{html_lib.escape(t['related_h2'])}</h2>
      <div class="related-tools-grid">
        <a class="tool-card" href="/increase-photo-size-in-kb/">
          <span class="tool-card-title">{html_lib.escape(t['card_inc_title'])}</span>
          <span class="tool-card-desc">{html_lib.escape(t['card_inc_desc'])}</span>
          <span class="tool-card-cta">{html_lib.escape(t['card_cta'])} &rarr;</span>
        </a>
        <a class="tool-card" href="/passport-photo-signature-kb/">
          <span class="tool-card-title">{html_lib.escape(t['card_pass_title'])}</span>
          <span class="tool-card-desc">{html_lib.escape(t['card_pass_desc'])}</span>
          <span class="tool-card-cta">{html_lib.escape(t['card_cta'])} &rarr;</span>
        </a>
      </div>
    </section>

    <nav class="toc-card" aria-label="Table of contents">
      <h2 class="toc-title">{html_lib.escape(t['toc_title'])}</h2>
      <ul class="toc-list">
        <li><a href="#sec-compression">{html_lib.escape(t['guide_s1_h2'])}</a></li>
        <li><a href="#sec-mb-to-kb">{html_lib.escape(t['guide_s2_h2'])}</a></li>
        <li><a href="#sec-units-dpi">{html_lib.escape(t['guide_s3_h2'])}</a></li>
        <li><a href="#sec-passport-sign">{html_lib.escape(t['guide_s4_h2'])}</a></li>
        <li><a href="#sec-increase-pdf">{html_lib.escape(t['guide_s5_h2'])}</a></li>
        <li><a href="#sec-devices">{html_lib.escape(t['guide_s6_h2'])}</a></li>
        <li><a href="#sec-mistakes">{html_lib.escape(t['guide_s7_h2'])}</a></li>
        <li><a href="#faq">{html_lib.escape(t['faq_h2'])}</a></li>
      </ul>
    </nav>

    <article id="kb-guide" class="editorial-article">
      <h2>{html_lib.escape(t['guide_h2'])}</h2>
      <p>{html_lib.escape(t['intro_p'])} {html_lib.escape(t['intro_p2'])}</p>

      <h2 id="sec-compression">{html_lib.escape(t['guide_s1_h2'])}</h2>
      <p>{html_lib.escape(t['s1_p1'])}</p>
      <p>{html_lib.escape(t['s1_p2'])}</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{html_lib.escape(t['t1_h1'])}</th>
              <th>{html_lib.escape(t['t1_h2'])}</th>
              <th>{html_lib.escape(t['t1_h3'])}</th>
              <th>{html_lib.escape(t['t1_h4'])}</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>{html_lib.escape(t['t1_r1_1'])}</strong></td><td>{html_lib.escape(t['t1_r1_2'])}</td><td>{html_lib.escape(t['t1_r1_3'])}</td><td>{html_lib.escape(t['t1_r1_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t1_r2_1'])}</strong></td><td>{html_lib.escape(t['t1_r2_2'])}</td><td>{html_lib.escape(t['t1_r2_3'])}</td><td>{html_lib.escape(t['t1_r2_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t1_r3_1'])}</strong></td><td>{html_lib.escape(t['t1_r3_2'])}</td><td>{html_lib.escape(t['t1_r3_3'])}</td><td>{html_lib.escape(t['t1_r3_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t1_r4_1'])}</strong></td><td>{html_lib.escape(t['t1_r4_2'])}</td><td>{html_lib.escape(t['t1_r4_3'])}</td><td>{html_lib.escape(t['t1_r4_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t1_r5_1'])}</strong></td><td>{html_lib.escape(t['t1_r5_2'])}</td><td>{html_lib.escape(t['t1_r5_3'])}</td><td>{html_lib.escape(t['t1_r5_4'])}</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-mb-to-kb">{html_lib.escape(t['guide_s2_h2'])}</h2>
      <p>{html_lib.escape(t['s2_p1'])}</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{html_lib.escape(t['t2_h1'])}</th>
              <th>{html_lib.escape(t['t2_h2'])}</th>
              <th>{html_lib.escape(t['t2_h3'])}</th>
              <th>{html_lib.escape(t['t2_h4'])}</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>{html_lib.escape(t['t2_r1_1'])}</strong></td><td>{html_lib.escape(t['t2_r1_2'])}</td><td>{html_lib.escape(t['t2_r1_3'])}</td><td>{html_lib.escape(t['t2_r1_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t2_r2_1'])}</strong></td><td>{html_lib.escape(t['t2_r2_2'])}</td><td>{html_lib.escape(t['t2_r2_3'])}</td><td>{html_lib.escape(t['t2_r2_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t2_r3_1'])}</strong></td><td>{html_lib.escape(t['t2_r3_2'])}</td><td>{html_lib.escape(t['t2_r3_3'])}</td><td>{html_lib.escape(t['t2_r3_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t2_r4_1'])}</strong></td><td>{html_lib.escape(t['t2_r4_2'])}</td><td>{html_lib.escape(t['t2_r4_3'])}</td><td>{html_lib.escape(t['t2_r4_4'])}</td></tr>
          </tbody>
        </table>
      </div>

      <div class="eave-grid">
        <div class="eave-box">
          <h3>{html_lib.escape(t['s2_b1_h3'])}</h3>
          <p>{html_lib.escape(t['s2_b1_p'])}</p>
        </div>
        <div class="eave-box">
          <h3>{html_lib.escape(t['s2_b2_h3'])}</h3>
          <p>{html_lib.escape(t['s2_b2_p'])}</p>
        </div>
      </div>

      <h2 id="sec-units-dpi">{html_lib.escape(t['guide_s3_h2'])}</h2>
      <p>{html_lib.escape(t['s3_p1'])}</p>

      <div class="formula-box">
        <strong>{html_lib.escape(t['s3_f_t'])}</strong><br>
        <code>{html_lib.escape(t['s3_f_1'])}</code><br>
        <code>{html_lib.escape(t['s3_f_2'])}</code><br>
        <code>{html_lib.escape(t['s3_f_3'])}</code><br>
        <code>{html_lib.escape(t['s3_f_4'])}</code><br>
        <code>{html_lib.escape(t['s3_f_5'])}</code><br>
        <code>{html_lib.escape(t['s3_f_6'])}</code>
      </div>

      <h2 id="sec-passport-sign">{html_lib.escape(t['guide_s4_h2'])}</h2>
      <p>{html_lib.escape(t['s4_p1_pre'])} <a href="/passport-photo-signature-kb/">{html_lib.escape(t['card_pass_title'])}</a> {html_lib.escape(t['s4_p1_post'])}</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>{html_lib.escape(t['t4_h1'])}</th>
              <th>{html_lib.escape(t['t4_h2'])}</th>
              <th>{html_lib.escape(t['t4_h3'])}</th>
              <th>{html_lib.escape(t['t4_h4'])}</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>{html_lib.escape(t['t4_r1_1'])}</strong></td><td>{html_lib.escape(t['t4_r1_2'])}</td><td>300 DPI (7:9)</td><td>{html_lib.escape(t['t4_r1_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t4_r2_1'])}</strong></td><td>{html_lib.escape(t['t4_r2_2'])}</td><td>300 DPI (1:1)</td><td>{html_lib.escape(t['t4_r2_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t4_r3_1'])}</strong></td><td>{html_lib.escape(t['t4_r3_2'])}</td><td>{html_lib.escape(t['t4_r3_3'])}</td><td>{html_lib.escape(t['t4_r3_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t4_r4_1'])}</strong></td><td>{html_lib.escape(t['t4_r4_2'])}</td><td>{html_lib.escape(t['t4_r4_3'])}</td><td>{html_lib.escape(t['t4_r4_4'])}</td></tr>
            <tr><td><strong>{html_lib.escape(t['t4_r5_1'])}</strong></td><td>{html_lib.escape(t['t4_r5_2'])}</td><td>{html_lib.escape(t['t4_r5_3'])}</td><td>{html_lib.escape(t['t4_r5_4'])}</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-increase-pdf">{html_lib.escape(t['guide_s5_h2'])}</h2>
      <p>{html_lib.escape(t['s5_p1'])}</p>
      <ul>
        <li><strong>{html_lib.escape(t['s5_li1_t'])}</strong> {html_lib.escape(t['s5_li1_b'])} (<a href="/increase-photo-size-in-kb/">{html_lib.escape(t['card_inc_title'])}</a>)</li>
        <li><strong>{html_lib.escape(t['s5_li2_t'])}</strong> {html_lib.escape(t['s5_li2_b'])}</li>
      </ul>

      <h2 id="sec-devices">{html_lib.escape(t['guide_s6_h2'])}</h2>
      <p>{html_lib.escape(t['s6_p1'])}</p>
      <ul>
        <li><strong>{html_lib.escape(t['s6_li1_t'])}</strong> {html_lib.escape(t['s6_li1_b'])}</li>
        <li><strong>{html_lib.escape(t['s6_li2_t'])}</strong> {html_lib.escape(t['s6_li2_b'])}</li>
        <li><strong>{html_lib.escape(t['s6_li3_t'])}</strong> {html_lib.escape(t['s6_li3_b'])}</li>
      </ul>

      <h2 id="sec-mistakes">{html_lib.escape(t['guide_s7_h2'])}</h2>
      <ol>
        <li><strong>{html_lib.escape(t['s7_li1_t'])}</strong> {html_lib.escape(t['s7_li1_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li2_t'])}</strong> {html_lib.escape(t['s7_li2_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li3_t'])}</strong> {html_lib.escape(t['s7_li3_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li4_t'])}</strong> {html_lib.escape(t['s7_li4_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li5_t'])}</strong> {html_lib.escape(t['s7_li5_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li6_t'])}</strong> {html_lib.escape(t['s7_li6_b'])}</li>
        <li><strong>{html_lib.escape(t['s7_li7_t'])}</strong> {html_lib.escape(t['s7_li7_b'])}</li>
      </ol>
    </article>

    <section id="faq" class="section-card">
      <h2>{html_lib.escape(t['faq_h2'])}</h2>
      <div class="faq-list">
{faqs_html}
      </div>
    </section>"""


def render_homepage_html(lang_code, href_code, is_rtl, t):
    dir_attr = "rtl" if is_rtl else "ltr"
    page_url = f"{BASE}/" if lang_code == "en" else f"{BASE}/{lang_code}/"
    t_local = dict(t)
    t_local["_lang_code"] = lang_code
    faqs = [(t[f"q{i}"], t[f"a{i}"]) for i in range(1, 11)]

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": t["brand_name"], "url": f"{BASE}/", "inLanguage": href_code},
            {"@type": "ImageObject", "@id": f"{BASE}/#ogimage", "url": f"{BASE}/og-image.png", "width": 1200, "height": 630},
            {
                "@type": "WebPage",
                "@id": f"{page_url}#webpage",
                "url": page_url,
                "name": t["title"],
                "inLanguage": href_code,
                "isPartOf": {"@id": f"{BASE}/#website"},
                "primaryImageOfPage": {"@id": f"{BASE}/#ogimage"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": t["description"],
            },
            {
                "@type": "WebApplication",
                "@id": f"{page_url}#app",
                "name": f'{t["brand_name"]} Photo Resizer in KB',
                "url": page_url,
                "applicationCategory": "MultimediaApplication",
                "applicationSubCategory": "SoftwareApplication",
                "operatingSystem": "All",
                "browserRequirements": "Requires HTML5 Canvas and JavaScript",
                "featureList": [
                    "11-step binary-search exact KB compression (10 KB, 20 KB, 50 KB, 100 KB, 200 KB, or custom Min-Max KB)",
                    "Percentage scaling (10% to 150%) and interactive 8-handle visual aspect cropping",
                    "Unit conversion across px, cm, mm, and inches at 72, 96, 150, and 300 DPI",
                    "Batch compression for up to 20 images with pure JavaScript ZIP and single-page PDF 1.4 export",
                    "White background cleaner for passport photos and handwritten exam signatures locally in browser RAM",
                ],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                "description": t["description"],
            },
            {
                "@type": "HowTo",
                "@id": f"{page_url}#howto",
                "name": t["quick_howto_h2"],
                "step": [
                    {"@type": "HowToStep", "position": 1, "name": "Upload or Drop Photos", "text": t["quick_howto_step1"]},
                    {"@type": "HowToStep", "position": 2, "name": "Select Target KB Size", "text": t["quick_howto_step2"]},
                    {"@type": "HowToStep", "position": 3, "name": "Download Resized Photo", "text": t["quick_howto_step3"]},
                ],
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{page_url}#breadcrumb",
                "itemListElement": [{"@type": "ListItem", "position": 1, "name": t["nav_home"], "item": page_url}],
            },
            {
                "@type": "FAQPage",
                "@id": f"{page_url}#faq",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in faqs
                ],
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="{href_code}" dir="{dir_attr}" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(t['title'])}</title>
  <meta name="description" content="{html_lib.escape(t['description'])}">
  <meta name="theme-color" content="#2563eb">
  <meta name="google-site-verification" content="{GSC_META}">
  <link rel="canonical" href="{page_url}">
{hreflang_block()}
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(t['title'])}">
  <meta property="og:description" content="{html_lib.escape(t['description'])}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(t['title'])}">
  <meta name="twitter:description" content="{html_lib.escape(t['description'])}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body data-page="home" class="has-sticky-bar">
{header_html("home", lang_code, t_local, is_home=True)}
  <main class="container">
{home_workbench_html(t_local)}
{home_editorial_and_faqs_html(t_local)}
  </main>
  <div id="mobile-sticky-bar" class="mobile-sticky-bar" aria-live="polite">
    <div class="mobile-sticky-info">
      <strong id="sticky-kb-val" class="num" data-sticky-kb>{html_lib.escape(t_local['lbl_new_badge'])}</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>{html_lib.escape(t_local['mobile_ready_sub'])}</span>
    </div>
    <div class="mobile-sticky-actions">
      <button id="sticky-dl-btn" type="button" class="mobile-sticky-dl">{html_lib.escape(t_local['btn_download_short'])}</button>
      <a id="sticky-cta-btn" href="#result-card" class="mobile-sticky-cta">{html_lib.escape(t_local['sticky_result_btn'])} &darr;</a>
    </div>
  </div>
{footer_html(t_local)}
{i18n_script_html(t_local)}
{SITE_SCRIPTS}
</body>
</html>
"""


def build_split_pages(en):
    inc_widget = f"""    <section id="calculator" data-tool-mode="increase" aria-label="Increase Photo Size in KB">
      <div class="hero-strip">
        <h1>Increase Image Size in KB Online Free</h1>
        <p class="hero-subtitle">Boost undersized JPG, PNG, WebP, or PDF photos cleanly up to 20 KB, 50 KB, 100 KB, 200 KB, 500 KB, or 1024 KB without losing visual sharpness.</p>
      </div>

      <div id="tool-shell" class="studio-grid">
        <div class="controls-panel">
{upload_step_html(en, drop_title="Drop small photos (e.g. 8 KB or 15 KB) to increase KB", drop_hint="Supports 1 to 20 JPG, PNG, WebP images or Ctrl+V paste")}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">2. Target Minimum Size (KB)</span>
              <div id="kb-presets" class="pill-group" role="group" aria-label="Increase KB Presets">
                <button type="button" class="pill-btn" data-kb="20" aria-pressed="false">20 KB</button>
                <button type="button" class="pill-btn" data-kb="50" aria-pressed="false">50 KB</button>
                <button type="button" class="pill-btn active" data-kb="100" aria-pressed="true">100 KB</button>
                <button type="button" class="pill-btn" data-kb="200" aria-pressed="false">200 KB</button>
                <button type="button" class="pill-btn" data-kb="500" aria-pressed="false">500 KB</button>
                <button type="button" class="pill-btn" data-kb="1024" aria-pressed="false">1024 KB</button>
                <button type="button" class="pill-btn" data-kb="custom" aria-pressed="false">Custom</button>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="increase-kb-input">Target Minimum KB</label>
                <input id="increase-kb-input" class="studio-input" type="number" min="5" max="20480" step="1" value="100">
              </div>
              <div class="control-block">
                <label class="control-label" for="upscale-factor">Resolution Upscale Factor</label>
                <select id="upscale-factor" class="studio-select">
                  <option value="1" selected>1x Original Pixels (Clean Padding)</option>
                  <option value="1.25">1.25x Gentle Upscale</option>
                  <option value="1.5">1.5x Resolution Boost</option>
                  <option value="2">2x High-Res Upscale</option>
                </select>
              </div>
            </div>

{more_options_drawer_html(en)}
          </div>
        </div>

{result_card_html(en, demo_notice="Sample lightweight 140 x 110 px image loaded under 18 KB so you can test increasing photo KB up to 100 KB or 500 KB instantly.", download_label="Download JPG")}
      </div>
    </section>

    <section id="quick-howto" class="helpful-tool-card" aria-label="How to increase image size in KB">
      <h2>How to Increase Photo Size in KB Without Pixelating</h2>
      <ol class="helpful-steps">
        <li><strong>1.</strong> Drop or paste your undersized JPG, PNG, or WebP photo into the upload box.</li>
        <li><strong>2.</strong> Tap 20 KB, 50 KB, 100 KB, 200 KB, 500 KB, or 1024 KB (or enter any custom Target Minimum KB).</li>
        <li><strong>3.</strong> Pick 1x Original Pixels for clean metadata padding or 1.25x to 2x Upscale, then tap Download.</li>
      </ol>
      <p class="helpful-tool-note">PhotoKB writes valid JPEG COM (0xFF 0xFE) or PNG tEXt padding segments when pixels are already sharp so your image opens cleanly in every exam portal and editor.</p>
    </section>"""

    pass_widget = f"""    <section id="calculator" data-tool-mode="passport" aria-label="Passport Photo and Signature KB Resizer">
      <div class="hero-strip">
        <h1>Passport Photo &amp; Signature KB Resizer</h1>
        <p class="hero-subtitle">Resize passport size photo 3.5 x 4.5 cm at 300 DPI, US Visa 2 x 2 in, or 140 x 60 px exam signatures with white background cleanup and 10 to 20 KB or 20 to 50 KB limits.</p>
      </div>

      <div id="tool-shell" class="studio-grid">
        <div class="controls-panel">
{upload_step_html(en, drop_title="Drop passport photo or handwritten signature image", drop_hint="Clean gray backgrounds automatically to pure #ffffff white")}

          <div class="control-section">
            <div class="control-block">
              <label class="control-label" for="dim-preset-select">2. Exam / Passport Dimension Preset</label>
              <select id="dim-preset-select" class="studio-select">
                <option value="passport-35x45" selected>Passport / SSC / UPSC / GDS (3.5 x 4.5 cm @ 300 DPI = 413 x 531 px)</option>
                <option value="visa-2x2">US Visa / OCI / PAN Square (2 x 2 in @ 300 DPI = 600 x 600 px)</option>
                <option value="sig-140x60">Exam Signature Standard (140 x 60 px)</option>
                <option value="ig-1080">Large Document Sheet (1080 px Max)</option>
                <option value="yt-1280x720">YouTube Thumbnail (1280 x 720 px)</option>
                <option value="ig-story-1080x1920">Instagram Story (1080 x 1920 px)</option>
                <option value="a4-300">A4 Print Sheet (2480 x 3508 px @ 300 DPI)</option>
                <option value="original">Keep Original Pixel Dimensions</option>
              </select>
            </div>

            <div class="control-block">
              <span class="control-label">Min to Max KB Range Presets</span>
              <div id="kb-presets" class="pill-group" role="group" aria-label="Exam KB Range Presets">
                <button type="button" class="pill-btn" data-min-kb="10" data-max-kb="20" data-kb="20" data-preset-dim="sig-140x60" aria-pressed="false">10 to 20 KB (Sign)</button>
                <button type="button" class="pill-btn active" data-min-kb="20" data-max-kb="50" data-kb="50" data-preset-dim="passport-35x45" aria-pressed="true">20 to 50 KB (Photo)</button>
                <button type="button" class="pill-btn" data-min-kb="0" data-max-kb="50" data-kb="50" aria-pressed="false">Max 50 KB</button>
                <button type="button" class="pill-btn" data-min-kb="0" data-max-kb="100" data-kb="100" aria-pressed="false">Max 100 KB</button>
                <button type="button" class="pill-btn" data-kb="custom" aria-pressed="false">Custom</button>
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="control-label" for="min-kb-input">Minimum KB</label>
                <input id="min-kb-input" class="studio-input" type="number" min="0" max="10240" step="1" value="20">
              </div>
              <div class="control-block">
                <label class="control-label" for="target-kb-input">Maximum KB</label>
                <input id="target-kb-input" class="studio-input" type="number" min="1" max="20480" step="1" value="50">
              </div>
            </div>

            <div class="controls-2col">
              <div class="control-block">
                <label class="toggle-chip" for="whiten-bg">
                  <input id="whiten-bg" type="checkbox" checked>
                  <span>White Background Photo Cleaner (#ffffff)</span>
                </label>
              </div>
              <div class="control-block">
                <div class="control-label-row">
                  <label class="control-label" for="whiten-threshold">Paper Threshold</label>
                  <span id="whiten-threshold-val" class="range-val">208</span>
                </div>
                <input id="whiten-threshold" class="studio-range" type="range" min="140" max="248" step="1" value="208">
              </div>
            </div>

            <details id="more-options-drawer" class="more-options-drawer">
              <summary class="more-options-summary">3. Fine-Tune cm / mm / px, 300 DPI, Rotate &amp; Quality</summary>
              <div class="more-options-body">
                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="dim-unit">Unit</label>
                    <select id="dim-unit" class="studio-select">
                      <option value="px">Pixels (px)</option>
                      <option value="cm" selected>Centimeters (cm)</option>
                      <option value="mm">Millimeters (mm)</option>
                      <option value="in">Inches (in)</option>
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="dpi-select">Print DPI</label>
                    <select id="dpi-select" class="studio-select">
                      <option value="72">72 DPI</option>
                      <option value="96">96 DPI</option>
                      <option value="150">150 DPI</option>
                      <option value="300" selected>300 DPI (Passport Standard)</option>
                    </select>
                  </div>
                </div>

                <div class="controls-lock-row">
                  <div class="control-block">
                    <label class="control-label" for="dim-width">Width</label>
                    <input id="dim-width" class="studio-input" type="number" min="0.1" step="any" value="3.5">
                  </div>
                  <label class="lock-padlock-btn" for="lock-aspect" title="Lock Aspect Ratio" aria-label="Lock Aspect Ratio">
                    <input id="lock-aspect" type="checkbox" checked class="sr-only">
                    <svg class="icon-lock" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                  </label>
                  <div class="control-block">
                    <label class="control-label" for="dim-height">Height</label>
                    <input id="dim-height" class="studio-input" type="number" min="0.1" step="any" value="4.5">
                  </div>
                </div>

                <div class="control-block">
                  <label class="control-label" for="output-max-width">Max Width Cap</label>
                  <select id="output-max-width" class="studio-select">
                    <option value="0" selected>Exact Preset Width</option>
                    <option value="1920">1920 px</option>
                    <option value="1200">1200 px</option>
                    <option value="1080">1080 px</option>
                    <option value="800">800 px</option>
                  </select>
                </div>

                <select id="export-format" class="sr-only" tabindex="-1" aria-hidden="true">
                  <option value="image/jpeg" selected>JPG (Required by Exam Portals)</option>
                  <option value="image/webp">WebP</option>
                  <option value="image/png">PNG</option>
                  <option value="application/pdf">PDF</option>
                </select>

                <div class="control-block">
                  <label class="toggle-chip" for="smart-scale">
                    <input id="smart-scale" type="checkbox" checked>
                    <span>Smart Scale (Shrink dimensions only if quality floor is reached)</span>
                  </label>
                </div>

                <div class="control-block">
                  <div class="control-label-row">
                    <label class="control-label" for="quality-range">Initial JPEG Quality</label>
                    <span id="quality-val" class="range-val">92%</span>
                  </div>
                  <input id="quality-range" class="studio-range" type="range" min="8" max="100" step="1" value="92">
                </div>
              </div>
            </details>
          </div>
        </div>

{result_card_html(en, demo_notice="Sample portrait loaded with off-white studio backdrop so you can see White Background Cleaner and 20 to 50 KB passport resizing right away.", download_label="Download JPG")}
      </div>
    </section>

    <section id="quick-howto" class="helpful-tool-card" aria-label="How to resize passport photo and signature in KB">
      <h2>How to Format a Passport Photo or Exam Signature in 3 Steps</h2>
      <ol class="helpful-steps">
        <li><strong>1.</strong> Upload your portrait photo or handwritten ink signature from your phone or PC.</li>
        <li><strong>2.</strong> Pick Passport 3.5 x 4.5 cm (300 DPI), US Visa 2 x 2 in, or Signature 140 x 60 px, plus 10 to 20 KB or 20 to 50 KB.</li>
        <li><strong>3.</strong> Keep White Background Cleaner checked to brighten gray paper to #ffffff, then tap Download.</li>
      </ol>
      <p class="helpful-tool-note">Ideal for SSC, UPSC, India Post GDS, NSDL PAN, RTPS state forms, and passport renewals where both pixel size and exact Min-Max KB limits are enforced.</p>
    </section>"""

    splits = [
        {
            "slug": "increase-photo-size-in-kb",
            "page_attr": "increase",
            "active_key": "increase",
            "crumb": "Increase KB",
            "title": "Increase Image Size in KB Free | Raise Photo Size to 20KB, 50KB, 100KB, 500KB",
            "description": "Free online tool to increase photo size in KB without losing clarity. Boost 10 KB or 15 KB images cleanly to 20 KB, 50 KB, 100 KB, 200 KB, or 1024 KB locally in your browser.",
            "app_name": "PhotoKB Increase Image Size in KB Tool",
            "widget_html": inc_widget,
            "guide_h2": "How Increasing Image Size in KB Works Without Blurring Your Photo",
            "body_html": """      <p>Online recruitment forms, visa portals, and academic uploads frequently reject sharp photos simply because their file size falls slightly below a minimum byte threshold, such as uploading a 14 KB portrait when the validator asks for <strong>20 KB to 50 KB</strong> or <strong>100 KB minimum</strong>. Simply resaving an image in Paint or basic gallery apps rarely boosts the byte size predictably.</p>
      <p>PhotoKB solves this cleanly inside your browser RAM using two complementary techniques inside <code>kb-engine.js</code>:</p>
      <ul>
        <li><strong>Quality Maximization &amp; Gentle Upscaling:</strong> Raising JPEG quality to `1.0` eliminates lossy compression discard. When dimensions are tiny (such as a `140 x 110 px` thumbnail), picking <strong>1.25x</strong>, <strong>1.5x</strong>, or <strong>2x</strong> proportionally enlarges pixel density smoothly via bicubic canvas interpolation.</li>
        <li><strong>Lossless Standards-Compliant Byte Padding (`padImageBytesToMinKB`):</strong> If your photo already looks crisp at its native dimensions (`1x`), PhotoKB inserts a valid JPEG COM (`0xFF 0xFE`) comment segment or PNG `tEXt` chunk to reach your exact target minimum KB while preserving 100% original pixel clarity.</li>
      </ul>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Original Photo Size</th>
              <th>Portal Minimum Required</th>
              <th>Recommended Upscale Mode</th>
              <th>Resulting Output</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>8 KB to 16 KB (Sharp Portrait)</strong></td><td>20 KB to 50 KB</td><td>1x Original Pixels (Clean Padding)</td><td>Exact 22 KB to 45 KB valid JPG, zero pixel blur</td></tr>
            <tr><td><strong>15 KB Tiny Thumbnail</strong></td><td>100 KB or 200 KB</td><td>1.5x or 2x High-Res Upscale</td><td>Larger crisp canvas + quality 1.0 + exact KB pad</td></tr>
            <tr><td><strong>45 KB Scanned Document</strong></td><td>100 KB to 500 KB</td><td>1x or 1.25x + JPG / PNG</td><td>Meets strict 100 KB+ portal floor cleanly</td></tr>
          </tbody>
        </table>
      </div>

      <p>Need to go the other direction and shrink a multi-megabyte photo down to 20 KB or 50 KB, or format a 3.5 x 4.5 cm passport picture? Switch to the <a href="/">Main Photo KB Resizer</a> or open our <a href="/passport-photo-signature-kb/">Passport &amp; Signature KB Tool</a>.</p>""",
            "faqs": [
                ("How can I increase image size in KB from 10 KB to 50 KB or 100 KB free?", "Upload your image, select 50 KB or 100 KB (or type any number into Target Minimum KB), leave 1x Original Pixels or pick 1.5x Upscale, and click Download Increased Photo."),
                ("Does increasing photo KB with padding keep the image valid for portals?", "Yes. PhotoKB writes a standard JPEG COM (0xFF 0xFE) segment or PNG tEXt metadata block inside valid file boundaries, so Chrome, Windows, macOS, Photoshop, and government upload validators open the file normally."),
                ("When should I choose 1x Original Pixels vs 1.5x or 2x Upscale?", "Keep 1x Original Pixels when your photo already has crisp resolution (like 413 x 531 px) and only needs more file weight. Choose 1.25x, 1.5x, or 2x when the source image is physically tiny in pixels."),
                ("Can I increase a JPG or PNG size in KB on iPhone or Android without an app?", "Yes. Open PhotoKB in Safari on iPhone or Chrome on Android and Samsung, pick your image from the gallery, select your target KB, and download straight to your device."),
                ("Are my photos uploaded to a server when increasing KB?", "No. All upscaling, encoding, and byte padding happen locally in your browser via HTML5 Canvas and typed arrays. Zero files leave your device."),
            ],
        },
        {
            "slug": "passport-photo-signature-kb",
            "page_attr": "passport",
            "active_key": "passport",
            "crumb": "Passport & Sign",
            "title": "Passport Size Photo 3.5 x 4.5 cm & Signature KB Resizer | White Background",
            "description": "Resize passport photo 3.5 x 4.5 cm at 300 DPI, US Visa 2 x 2 in, and 140 x 60 px exam signatures. Clean gray paper into pure white background photo and hit 10 to 20 KB or 20 to 50 KB.",
            "app_name": "PhotoKB Passport Photo and Signature Resizer",
            "widget_html": pass_widget,
            "guide_h2": "Official Passport, Visa & Exam Signature Specs (300 DPI & White Background)",
            "body_html": """      <p>Applying for SSC, UPSC, India Post GDS, PAN cards, RTPS state certificates, or international visas requires meeting three simultaneous rules: exact physical print geometry at `300 DPI`, a clean plain white backdrop, and a strict minimum-to-maximum file weight in kilobytes.</p>
      <p>When you photograph a passport picture or ink signature on a desk with a smartphone, indoor lighting casts warm yellow or gray shadows across white paper. PhotoKB enables <strong>White Background Photo Cleaner</strong> by default on this page, analyzing pixel luminance against your adjustable Paper Threshold slider (`170` to `250`) to promote neutral light backgrounds cleanly to `#ffffff` while leaving dark ink strokes and hair details intact.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Preset / Application</th>
              <th>Physical / Pixel Size</th>
              <th>300 DPI Equivalent</th>
              <th>Recommended KB Range</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Passport / SSC / UPSC / GDS</strong></td><td>3.5 x 4.5 cm</td><td>413 x 531 px</td><td>20 to 50 KB JPG</td></tr>
            <tr><td><strong>US Visa / OCI / PAN Square</strong></td><td>2 x 2 in (51 x 51 mm)</td><td>600 x 600 px</td><td>50 to 240 KB JPG</td></tr>
            <tr><td><strong>Exam Signature Standard</strong></td><td>140 x 60 px (or 3.5 x 1.5 cm)</td><td>Exact 140 x 60 px</td><td>10 to 20 KB JPG</td></tr>
            <tr><td><strong>RTPS / State Portal Photo</strong></td><td>3.5 x 4.5 cm</td><td>413 x 531 px</td><td>20 to 50 KB JPG</td></tr>
          </tbody>
        </table>
      </div>

      <p>Need to compress a general camera picture from MB to KB without exam presets, or pad an undersized file up to 500 KB? Return to our <a href="/">Main Photo KB Resizer</a> or open <a href="/increase-photo-size-in-kb/">Increase Image Size in KB</a>.</p>""",
            "faqs": [
                ("What are the pixel dimensions for a 3.5 x 4.5 cm passport photo at 300 DPI?", "At 300 DPI, 3.5 cm equals 413 pixels and 4.5 cm equals 531 pixels (computed as centimeters divided by 2.54 times 300). Selecting the Passport preset applies 413 x 531 px automatically."),
                ("How do I resize an exam signature to 10 to 20 KB with a white background?", "Choose Exam Signature Standard (140 x 60 px), tap the 10 to 20 KB preset button, and keep White Background Photo Cleaner checked. Adjust Paper Threshold slightly if light blue ink needs extra contrast."),
                ("How does PhotoKB guarantee my photo stays between 20 KB and 50 KB?", "PhotoKB runs an 11-step binary search to stay at or below 50 KB, and if the crisp result drops below 20 KB, it raises quality or applies valid JPEG metadata padding so the final byte size lands strictly inside 20 to 50 KB."),
                ("Does White Background Photo Cleaner work on smartphone photos of paper signatures?", "Yes. Even if indoor shadows turned notebook paper light gray, the luminance threshold converts bright neutral paper pixels to pure #ffffff white while keeping blue or black ink crisp."),
                ("Are my passport photos or signatures uploaded to any external server?", "No. All resizing, background cleaning, and KB encoding happen strictly inside your browser memory using HTML5 Canvas with zero uploads."),
            ],
        },
    ]

    for sp in splits:
        url = f'{BASE}/{sp["slug"]}/'
        schema = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/", "inLanguage": "en"},
                {"@type": "ImageObject", "@id": f"{BASE}/#ogimage", "url": f"{BASE}/og-image.png", "width": 1200, "height": 630},
                {
                    "@type": "WebPage",
                    "@id": f"{url}#webpage",
                    "url": url,
                    "name": sp["title"],
                    "isPartOf": {"@id": f"{BASE}/#website"},
                    "primaryImageOfPage": {"@id": f"{BASE}/#ogimage"},
                    "datePublished": LAST_UPDATED_ISO,
                    "dateModified": LAST_UPDATED_ISO,
                    "description": sp["description"],
                },
                {
                    "@type": "WebApplication",
                    "@id": f"{url}#app",
                    "name": sp["app_name"],
                    "url": url,
                    "applicationCategory": "MultimediaApplication",
                    "applicationSubCategory": "SoftwareApplication",
                    "operatingSystem": "All",
                    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
                    "description": sp["description"],
                },
                {
                    "@type": "BreadcrumbList",
                    "@id": f"{url}#breadcrumb",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                        {"@type": "ListItem", "position": 2, "name": sp["crumb"], "item": url},
                    ],
                },
                {
                    "@type": "FAQPage",
                    "@id": f"{url}#faq",
                    "mainEntity": [
                        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                        for q, a in sp["faqs"]
                    ],
                },
            ],
        }
        sanity_check_text(sp["title"], sp["slug"])
        sanity_check_text(sp["description"], sp["slug"])
        sanity_check_text(sp["faqs"], sp["slug"])
        sanity_check_text(sp["body_html"], sp["slug"], is_html=True)
        faq_items = "\n".join(
            f'        <details class="faq-item"><summary>{html_lib.escape(q)}</summary><p>{html_lib.escape(a)}</p></details>'
            for q, a in sp["faqs"]
        )
        html = f"""<!DOCTYPE html>
<html lang="en" dir="ltr" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(sp["title"])}</title>
  <meta name="description" content="{html_lib.escape(sp["description"])}">
  <meta name="theme-color" content="#2563eb">
  <link rel="canonical" href="{url}">
  <link rel="alternate" hreflang="en" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(sp["title"])}">
  <meta property="og:description" content="{html_lib.escape(sp["description"])}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(sp["title"])}">
  <meta name="twitter:description" content="{html_lib.escape(sp["description"])}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
</head>
<body data-page="{sp["page_attr"]}" class="has-sticky-bar">
{header_html(sp["active_key"], "en", en)}
  <main class="container">
{sp["widget_html"]}

    <article class="editorial-article">
      <h2>{html_lib.escape(sp["guide_h2"])}</h2>
{sp["body_html"]}
      <p><strong>Author &amp; Verification:</strong> Engineered and verified by <a href="/about/">Akshay Pimple</a>. Last updated {LAST_UPDATED}.</p>
    </article>

    <section class="section-card">
      <h2>Frequently Asked Questions</h2>
      <div class="faq-list">
{faq_items}
      </div>
    </section>
  </main>
  <div id="mobile-sticky-bar" class="mobile-sticky-bar" aria-live="polite">
    <div class="mobile-sticky-info">
      <strong id="sticky-kb-val" class="num" data-sticky-kb>{html_lib.escape(en['lbl_new_badge'])}</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>Local KB preview ready</span>
    </div>
    <div class="mobile-sticky-actions">
      <button id="sticky-dl-btn" type="button" class="mobile-sticky-dl">Download</button>
      <a id="sticky-cta-btn" href="#result-card" class="mobile-sticky-cta">Result &darr;</a>
    </div>
  </div>
{footer_html(en)}
{i18n_script_html(en)}
{SITE_SCRIPTS}
</body>
</html>
"""
        sanity_check_text(html, sp["slug"], is_html=True)
        write_file(f'{sp["slug"]}/index.html', html)
    return [sp["slug"] for sp in splits]


def build_legal_pages(en):
    def legal_nav_pills(current_slug):
        items = [
            ("about", "About PhotoKB"),
            ("contact", "Contact & Bug Reports"),
            ("privacy-policy", "Privacy & RAM Ledger"),
            ("disclaimer", "Portal Disclaimer"),
            ("terms", "Terms of Service"),
        ]
        pills = []
        for s, label in items:
            cur = ' aria-current="page"' if s == current_slug else ""
            pills.append(f'<a href="/{s}/"{cur}>{label}</a>')
        return f'<nav class="legal-pill-nav" aria-label="Trust and policy pages">{"".join(pills)}</nav>'

    def legal_shell(slug, nav_key, crumb, title, desc, schema_obj, body):
        url = f"{BASE}/{slug}/"
        return f"""<!DOCTYPE html>
<html lang="en" dir="ltr" data-theme="day">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(desc)}">
  <meta name="theme-color" content="#2563eb">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html_lib.escape(title)}">
  <meta property="og:description" content="{html_lib.escape(desc)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{BASE}/og-image.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(title)}">
  <meta name="twitter:description" content="{html_lib.escape(desc)}">
  <meta name="twitter:image" content="{BASE}/og-image.png">
{head_icons_html()}
  <script type="application/ld+json">{json.dumps(schema_obj, ensure_ascii=False)}</script>
</head>
<body data-page="legal" data-legal-page="{slug}">
{header_html(nav_key, "en", en)}
  <main class="container">
    <nav class="breadcrumb-bar" aria-label="Breadcrumb">
      <a href="/">{html_lib.escape(en['nav_home'])}</a>
      <span aria-hidden="true">/</span>
      <span>{html_lib.escape(crumb)}</span>
    </nav>
    <article class="editorial-article">
{legal_nav_pills(slug)}
{body}
    </article>
  </main>
{footer_html(en)}
{SITE_SCRIPTS}
</body>
</html>
"""

    about_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "Person",
                "@id": f"{BASE}/#person",
                "name": "Akshay Pimple",
                "jobTitle": "Independent Web Utility Developer",
                "url": "https://akshaypimple8805.github.io/",
                "sameAs": [
                    "https://akshaypimple8805.github.io/",
                    "https://github.com/akshaypimple8805",
                    "https://www.instagram.com/_akshay_pimpale/?hl=en",
                    "https://mr.quora.com/profile/Akshay-Pimpale-14",
                ],
            },
            {
                "@type": "Organization",
                "@id": f"{BASE}/#organization",
                "name": en["brand_name"],
                "url": f"{BASE}/",
                "email": CONTACT_EMAIL,
                "founder": {"@id": f"{BASE}/#person"},
            },
            {
                "@type": "AboutPage",
                "@id": f"{BASE}/about/#webpage",
                "url": f"{BASE}/about/",
                "name": f'About {en["brand_name"]} | Client-Side Binary KB Architecture',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "mainEntity": {"@id": f"{BASE}/#person"},
                "about": {"@id": f"{BASE}/#organization"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Why Akshay Pimple built PhotoKB: solving exam-portal upload rejections, binary KB undershoots, and remote ID-card privacy leaks inside pure browser Canvas.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/about/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "About Us", "item": f"{BASE}/about/"},
                ],
            },
        ],
    }
    about_body = f"""      <div class="legal-hero-split">
        <div>
          <span class="legal-kicker">Engineering Spec &amp; Founder Note</span>
          <h1>Why {en["brand_name"]} Exists &amp; How It Hits Exact KB Limits</h1>
          <p><em>Last updated: {LAST_UPDATED}</em></p>
          <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) was created by independent software developer <strong>Akshay Pimple</strong> after testing more than a dozen popular photo KB compressors for government exams and visa applications and seeing the same three failures everywhere: tools crashing mid-batch, forcing private Aadhaar or passport scans onto unknown cloud servers, or shrinking a crisp 20 KB portrait down to an unreadable 7 KB blur.</p>
          <p>Instead of piping sensitive documents through backend queues, {en["brand_name"]} compiles every binary-search pass, DPI unit conversion, white-background threshold pass, CRC-32 PKZIP archive, and PDF 1.4 export strictly inside your browser's RAM.</p>
        </div>
        <aside class="spec-card" aria-label="PhotoKB Runtime Architecture Specs">
          <h2>Runtime Architecture Sheet</h2>
          <ul class="spec-list">
            <li class="spec-row"><span>Developer</span><strong><a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Akshay Pimple</a></strong></li>
            <li class="spec-row"><span>Processing Location</span><strong>100% Local HTML5 Canvas RAM</strong></li>
            <li class="spec-row"><span>Server Image Uploads</span><strong>Zero Bytes Transmitted</strong></li>
            <li class="spec-row"><span>Compression Solver</span><strong>11-Step Binary Search (0.96 to 0.08)</strong></li>
            <li class="spec-row"><span>Min-KB Byte Padding</span><strong>JPEG COM / PNG tEXt / WebP JUNK</strong></li>
            <li class="spec-row"><span>Batch &amp; Document Output</span><strong>Up to 20 Photos (ZIP / PDF 1.4)</strong></li>
            <li class="spec-row"><span>Support SLA</span><strong>Worldwide Remote (24 to 48h)</strong></li>
          </ul>
        </aside>
      </div>

      <h2>Inside the PhotoKB Engine (4 Core Modules)</h2>
      <div class="legal-bento-grid">
        <div class="legal-bento-card">
          <span class="legal-kicker">Module 01</span>
          <h3>Dimension-Preserving KB Solver</h3>
          <p><code>encodeExactKB()</code> in <code>js/kb-engine.js</code> runs an 11-iteration binary search across JPEG and WebP encoding quality before touching your pixel dimensions, preserving crisp ID numbers and signatures instead of aggressively downscaling first.</p>
        </div>
        <div class="legal-bento-card">
          <span class="legal-kicker">Module 02</span>
          <h3>Physical Print &amp; 300 DPI Geometry</h3>
          <p><code>toPixels()</code> converts centimeters, millimeters, and inches at 72, 96, 150, or 300 DPI using exact <code>2.54 cm/in</code> constants, mapping <code>3.5 x 4.5 cm @ 300 DPI</code> straight to <code>413 x 531 px</code> and <code>2 x 2 in</code> to <code>600 x 600 px</code>.</p>
        </div>
        <div class="legal-bento-card">
          <span class="legal-kicker">Module 03</span>
          <h3>Minimum-KB Container Padding</h3>
          <p>When portals reject undersized scans (such as requiring 20 KB to 50 KB), <code>padImageBytesToMinKB()</code> lifts the byte count safely with standards-compliant JPEG <code>0xFF 0xFE</code> COM, PNG <code>tEXt</code> CRC-32, or WebP <code>JUNK</code> chunks with zero facial blur.</p>
        </div>
        <div class="legal-bento-card">
          <span class="legal-kicker">Module 04</span>
          <h3>Paper Cleaner, PKZIP &amp; PDF 1.4</h3>
          <p>Signature scans on dim paper pass through luminance thresholding inside <code>applyBackgroundWhitener()</code>, while <code>buildZipBlob()</code> and <code>buildPdfBlob()</code> package single or batch files without CDN dependencies.</p>
        </div>
      </div>

      <h2>Pre-Release Verification Benchmarks</h2>
      <p>Every update to <code>js/kb-engine.js</code> is checked against deterministic automated unit assertions and real desktop/mobile Canvas tests before deployment:</p>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Workflow Tested</th>
              <th>Input Case</th>
              <th>Expected Engine Behavior</th>
              <th>Verification Method</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Passport Photo 20 to 50 KB</strong></td><td>3.5 x 4.5 cm @ 300 DPI camera portrait</td><td>Locks 413 x 531 px JPG within strict binary KB bounds</td><td>11-step quality solver + live preview</td></tr>
            <tr><td><strong>Signature Cleaner</strong></td><td>Gray notebook ink scan at 140 x 60 px</td><td>Lifts shadowed paper toward pure #ffffff under 20 KB</td><td>Pixel luminance sweep benchmark</td></tr>
            <tr><td><strong>Undersized Boost</strong></td><td>Sharp 11 KB photo boosted to 50 KB min</td><td>Raises quality / injects valid COM chunk with zero artifacts</td><td>Node unit suite + JPG decode test</td></tr>
            <tr><td><strong>Batch 20-File Export</strong></td><td>Mixed JPG/PNG/WebP uploads</td><td>Builds single CRC-32 ZIP or multi-KB PDF 1.4 in RAM</td><td>Binary offset &amp; xref header check</td></tr>
          </tbody>
        </table>
      </div>

      <h2>Editorial Integrity, Accuracy Boundaries &amp; Sustainability</h2>
      <p>Exam boards, visa centers, and government validators periodically switch between binary kilobytes (1,024 bytes) and decimal kilobytes (1,000 bytes) or tighten pixel ratios. Always inspect your downloaded preview and file byte size before final portal upload. {en["brand_name"]} stays 100% free with zero accounts or watermarks, funded solely by clearly distinguished Google AdSense placements. Bug reports and specification updates sent to <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> are reviewed promptly.</p>

      <h2>Connect Worldwide With the Maintainer</h2>
      <p>Need help with a portal dimension rule or browser encoding quirk? Reach out anytime via <a href="/contact/">Contact Us</a> or connect directly on <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Portfolio</a>, <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a>, <a href="https://www.instagram.com/_akshay_pimpale/?hl=en" target="_blank" rel="noopener">Instagram</a>, and <a href="https://mr.quora.com/profile/Akshay-Pimpale-14" target="_blank" rel="noopener">Quora</a>.</p>"""
    sanity_check_text(about_body, "about", is_html=True)
    write_file("about/index.html", legal_shell("about", "", "About Us", f'About {en["brand_name"]} | Architecture, Testing & Creator', "Meet Akshay Pimple and inspect PhotoKB's client-side binary-search KB compression engine, 300 DPI geometry, and zero-upload standards.", about_schema, about_body))

    contact_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "ContactPage",
                "@id": f"{BASE}/contact/#webpage",
                "url": f"{BASE}/contact/",
                "name": f'Contact Support | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": f"Send PhotoKB bug reports, exam size preset suggestions, or translation notes to Akshay Pimple ({CONTACT_EMAIL}).",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/contact/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Contact Us", "item": f"{BASE}/contact/"},
                ],
            },
        ],
    }
    contact_body = f"""      <span class="legal-kicker">Worldwide Remote Support</span>
      <h1>Contact {en["brand_name"]} &amp; Report Encoding Issues</h1>
      <p><em>Last updated: {LAST_UPDATED}</em></p>
      <p>Spotted an unexpected KB output on an Android, iPhone, or desktop browser, want a specific government exam preset added, or found a wording fix in one of our 72 languages? Draft your message below or email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> directly.</p>

      <div class="legal-contact-split">
        <div class="legal-bento-card">
          <h2>Local Mail Composer</h2>
          <p>Everything in this form formats inside your browser and opens your own email client so zero form data hits third-party relay servers.</p>
          <form id="contact-form">
            <div class="field">
              <label for="cf-name">Your Name</label>
              <input id="cf-name" type="text" required placeholder="Enter your name">
            </div>
            <div class="field">
              <label for="cf-email">Reply Email</label>
              <input id="cf-email" type="email" required placeholder="you@example.com">
            </div>
            <div class="field field--full">
              <label for="cf-topic">Issue Category</label>
              <select id="cf-topic">
                <option value="Exact KB Solver or Output Byte Mismatch">Exact KB Solver or Output Byte Mismatch</option>
                <option value="Exam Preset or DPI Dimension Request">Exam Preset or DPI Dimension Request</option>
                <option value="Background Whitener / Signature Clarity">Background Whitener / Signature Clarity</option>
                <option value="Batch ZIP or PDF 1.4 Export">Batch ZIP or PDF 1.4 Export</option>
                <option value="72-Language Translation Feedback">72-Language Translation Feedback</option>
              </select>
            </div>
            <div class="field field--full">
              <label for="cf-msg">Device, Browser &amp; Target KB Details</label>
              <textarea id="cf-msg" required placeholder="Mention phone/desktop OS, browser name, target KB, and portal rule..."></textarea>
            </div>
            <div class="field--full" style="display:flex;flex-wrap:wrap;gap:10px">
              <button type="submit" class="btn-primary">Compose Email Locally</button>
              <button id="btn-copy-email" type="button" class="btn-secondary" data-email="{CONTACT_EMAIL}">Copy Support Email</button>
            </div>
            <div id="cf-status" hidden role="status"></div>
          </form>
        </div>

        <aside class="legal-aside-stack" aria-label="Pre-flight diagnostics and support SLA">
          <div class="spec-card">
            <h3>Before You Write: 3 Quick Checks</h3>
            <ul class="spec-list">
              <li class="spec-row"><span>Target &lt;= 50 KB stuck?</span><strong>Switch Format from PNG to JPG</strong></li>
              <li class="spec-row"><span>Binary vs Decimal KB?</span><strong>1 KB here = 1,024 bytes</strong></li>
              <li class="spec-row"><span>Private ID Safety</span><strong>Never attach real passports/Aadhaar</strong></li>
            </ul>
          </div>
          <div class="legal-bento-card">
            <h3>Direct Support Desk</h3>
            <p><strong>Email:</strong> <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a><br>
            <strong>Response SLA:</strong> Worldwide remote support within 24 to 48 hours.</p>
            <p style="margin-bottom:0"><strong>Maintainer Profiles:</strong> <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Portfolio</a> &bull; <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a> &bull; <a href="https://mr.quora.com/profile/Akshay-Pimpale-14" target="_blank" rel="noopener">Quora</a></p>
          </div>
        </aside>
      </div>
      <script>
      (function(){{
        var f=document.getElementById("contact-form"), s=document.getElementById("cf-status");
        if(!f||!s) return;
        f.addEventListener("submit",function(e){{
          e.preventDefault();
          var n=(document.getElementById("cf-name")||{{}}).value||"";
          var em=(document.getElementById("cf-email")||{{}}).value||"";
          var tp=(document.getElementById("cf-topic")||{{}}).value||"Feedback";
          var ms=(document.getElementById("cf-msg")||{{}}).value||"";
          var mail="mailto:{CONTACT_EMAIL}?subject="+encodeURIComponent("[PhotoKB] "+tp)+"&body="+encodeURIComponent("Name: "+n+"\\nReply-To: "+em+"\\n\\n"+ms);
          s.hidden=false;
          s.innerHTML='Drafted locally with zero server transmission. <a href="'+mail+'">Launch Email App</a> or send directly to {CONTACT_EMAIL}.';
        }});
      }})();
      </script>"""
    sanity_check_text(contact_body, "contact", is_html=True)
    write_file("contact/index.html", legal_shell("contact", "contact", "Contact Us", f'Contact Us | {en["brand_name"]}', f"Contact Akshay Pimple at {CONTACT_EMAIL} for Worldwide PhotoKB support and preset requests.", contact_schema, contact_body))

    priv_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/privacy-policy/#webpage",
                "url": f"{BASE}/privacy-policy/",
                "name": f'Privacy Policy & RAM Data Ledger | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Data lifecycle ledger for PhotoKB detailing local HTML5 Canvas RAM image processing, Google Partner Sites cookie disclosure, GDPR, CCPA/CPRA, and COPPA.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/privacy-policy/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Privacy Policy", "item": f"{BASE}/privacy-policy/"},
                ],
            },
        ],
    }
    priv_body = f"""      <span class="legal-kicker">Client-Side Privacy Ledger</span>
      <h1>Privacy Policy for {en["brand_name"]}</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) processes passport portraits, identity scans, handwritten signatures, and multi-photo batches directly inside your browser. The ledger below traces every piece of data touched during a session.</p>

      <h2>1. Data Flow &amp; Storage Ledger</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Data Category</th>
              <th>Where Processed</th>
              <th>Server Upload / Storage</th>
              <th>Retention / Cleanup</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Uploaded, Pasted, or Dragged Images</strong></td><td>Local device RAM via File API &amp; HTML5 Canvas</td><td>None (0 image bytes ever leave browser)</td><td>Purged on tab close or clicking Clear</td></tr>
            <tr><td><strong>Exported JPG / WebP / PNG / ZIP / PDF</strong></td><td>Local Blob bytes generated in memory</td><td>None (saved strictly to device Downloads)</td><td>Under your full local control</td></tr>
            <tr><td><strong>Day / Dark Theme Choice</strong></td><td>Browser <code>localStorage</code> key</td><td>Never transmitted off device</td><td>Editable anytime via header toggle</td></tr>
            <tr><td><strong>AdSense Delivery Signals</strong></td><td>Google AdSense partner network scripts</td><td>Handled under Google privacy terms</td><td>Manage via Google Ads Settings below</td></tr>
          </tbody>
        </table>
      </div>

      <h2>2. How Canvas Memory Replaces Cloud Upload Queues</h2>
      <p>When you pick files, drag thumbnails, or press <code>Ctrl+V</code>, {en["brand_name"]} decodes pixels locally with browser APIs, computes binary-search compression on an offscreen HTML5 <code>&lt;canvas&gt;</code>, and lets you inspect the Before/After split slider offline. We maintain no image databases, no user accounts, and no filename telemetry logs.</p>

      <h2>3. Google AdSense &amp; Partner Sites Cookies</h2>
      <div class="callout">
        <p style="margin:0 0 8px">To keep all KB resizing, unit conversion, ZIP archiving, and PDF tools free worldwide, {en["brand_name"]} uses Google AdSense:</p>
        <ul style="margin-bottom:0">
          <li>Third-party vendors, including Google, use cookies (such as the DoubleClick cookie) to serve ads based on your prior visits to this site or other sites on the internet.</li>
          <li>Review how Google processes partner-site data at <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">https://policies.google.com/technologies/partner-sites</a>.</li>
          <li>Disable personalized ads anytime via <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.</li>
        </ul>
      </div>

      <h2>4. EEA/UK GDPR, California CCPA/CPRA &amp; COPPA</h2>
      <div class="legal-bento-grid">
        <div class="legal-bento-card">
          <h3>GDPR (EEA &amp; UK Visitors)</h3>
          <p>Because no images or user profiles reach our servers, you hold direct control over local browser permissions and ad-cookie consent. Any voluntary support correspondence emailed to <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> can be erased on request.</p>
        </div>
        <div class="legal-bento-card">
          <h3>CCPA / CPRA &amp; COPPA (&lt; 13)</h3>
          <p>{en["brand_name"]} never sells or rents personal data to third parties. Furthermore, these utilities are intended for general exam, travel, and web publishing workflows and do not knowingly collect personal information from children under 13.</p>
        </div>
      </div>"""
    sanity_check_text(priv_body, "privacy-policy", is_html=True)
    write_file("privacy-policy/index.html", legal_shell("privacy-policy", "", "Privacy Policy", f'Privacy Policy & Data Ledger | {en["brand_name"]}', "Review PhotoKB's local RAM data ledger, Google Partner Sites ad disclosure, GDPR, CCPA/CPRA, and COPPA commitments.", priv_schema, priv_body))

    disc_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/disclaimer/#webpage",
                "url": f"{BASE}/disclaimer/",
                "name": f'Disclaimer & Portal Boundaries | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Verification notice, 1024-vs-1000 KB decoder differences, and explicit government/brand non-affiliation for PhotoKB.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/disclaimer/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Disclaimer", "item": f"{BASE}/disclaimer/"},
                ],
            },
        ],
    }
    disc_body = f"""      <span class="legal-kicker">Portal Verification Notice</span>
      <h1>Disclaimer &amp; Official Upload Boundaries</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <div class="callout">
        <p style="margin:0"><strong>Pre-Submission Reminder:</strong> {en["brand_name"]} (<code>{BASE}/</code>) is an independent client-side image compression and resizing utility. Always inspect downloaded JPG, WebP, PNG, or PDF files inside the target exam or visa upload preview before submitting an official application.</p>
      </div>

      <h2>Where Official Portals May Differ</h2>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Technical Detail</th>
              <th>How PhotoKB Computes It</th>
              <th>What You Should Double-Check</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Kilobyte Rounding</strong></td><td>Standard binary <code>1 KB = 1,024 bytes</code></td><td>Portals using decimal <code>1,000 bytes/KB</code> may read ~2.4% higher; leave a 2 KB safety buffer.</td></tr>
            <tr><td><strong>Print Dimensions &amp; DPI</strong></td><td>Exact <code>cm / mm / in</code> pixel scaling at selected DPI</td><td>Physical studio prints depend on printer driver margins; browser Canvas writes standard pixels.</td></tr>
            <tr><td><strong>White Background Tool</strong></td><td>Luminance threshold pass on paper scans</td><td>Verify handwritten ink strokes remain clear and unclipped before portal submission.</td></tr>
          </tbody>
        </table>
      </div>

      <h2>Independent Project &amp; Non-Affiliation Statement</h2>
      <p>{en["brand_name"]} is maintained independently by Akshay Pimple for convenient web utility use and is <strong>not affiliated with, authorized by, endorsed by, or officially connected with Google, Apple, Microsoft, Samsung, Adobe, SSC, UPSC, India Post GDS, NSDL, UTIITSL, VFS, or any national passport, immigration, or testing agency</strong>. Trademarks and exam names appear strictly to describe common file-size formats requested by applicants.</p>"""
    sanity_check_text(disc_body, "disclaimer", is_html=True)
    write_file("disclaimer/index.html", legal_shell("disclaimer", "", "Disclaimer", f'Disclaimer & Portal Notice | {en["brand_name"]}', "Review official portal verification boundaries, binary-vs-decimal KB notes, and non-affiliation terms for PhotoKB.", disc_schema, disc_body))

    terms_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/terms/#webpage",
                "url": f"{BASE}/terms/",
                "name": f'Terms of Service | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Terms of Service, user image ownership, zero-warranty terms, and governing law of India for PhotoKB.",
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{BASE}/terms/#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": en["nav_home"], "item": f"{BASE}/"},
                    {"@type": "ListItem", "position": 2, "name": "Terms & Conditions", "item": f"{BASE}/terms/"},
                ],
            },
        ],
    }
    terms_body = f"""      <span class="legal-kicker">Terms of Service</span>
      <h1>Terms &amp; Conditions for Using {en["brand_name"]}</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p>Accessing or running tools on <strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) confirms your acceptance of these Terms alongside our <a href="/privacy-policy/">Privacy Policy</a> and <a href="/disclaimer/">Disclaimer</a>.</p>

      <div class="legal-bento-grid">
        <div class="legal-bento-card">
          <span class="legal-kicker">Permitted Use</span>
          <h3>What You Can Do Freely</h3>
          <ul>
            <li>Compress, enlarge in KB, clean backgrounds, convert units, and export unlimited personal, exam, print, or commercial images free with zero watermarks.</li>
            <li>Keep 100% ownership and copyright of every photo, signature, ZIP archive, and PDF generated locally in your browser.</li>
          </ul>
        </div>
        <div class="legal-bento-card">
          <span class="legal-kicker">Prohibited Conduct</span>
          <h3>What Is Not Allowed</h3>
          <ul>
            <li>Mirroring, re-hosting, scraping, or bundling PhotoKB source scripts into clone websites or automated bulk bots.</li>
            <li>Using browser tools for unlawful falsification of government identification or restricted material.</li>
          </ul>
        </div>
      </div>

      <h2>Availability, As-Is Warranty &amp; Liability Limit</h2>
      <p>{en["brand_name"]} tools are supplied strictly on an <strong>"as is"</strong> and <strong>"as available"</strong> basis without express or implied guarantees of uninterrupted uptime, browser codec parity, or guaranteed portal acceptance. To the fullest extent allowed by applicable law, Akshay Pimple shall not be liable for rejected exam forms, missed deadlines, print inaccuracies, or data loss arising from local browser usage.</p>

      <h2>Governing Law &amp; Remote Support</h2>
      <p>These Terms are governed by the <strong>laws of India</strong> without regard to conflict-of-law principles. For questions regarding licensing, DMCA/copyright notices, or bug reports worldwide, email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>"""
    sanity_check_text(terms_body, "terms", is_html=True)
    write_file("terms/index.html", legal_shell("terms", "", "Terms & Conditions", f'Terms & Conditions | {en["brand_name"]}', "Terms of Service, user image ownership, zero-warranty notice, and governing law of India for PhotoKB.", terms_schema, terms_body))

    return ["about", "contact", "privacy-policy", "disclaimer", "terms"]


def build_root_files(split_slugs, legal_slugs, rendered_locales):
    write_file("CNAME", "photokb.maharashtraboardsolutions.net\n")
    write_file("ads.txt", "google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0\n")

    robots = f"""User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

Sitemap: {BASE}/sitemap.xml
"""
    write_file("robots.txt", robots)

    llms = f"""# PhotoKB
> Free 100% client-side browser tool to resize image in KB (10 KB, 20 KB, 50 KB, 100 KB, 200 KB), increase photo KB size, convert MB to KB, resize 3.5 x 4.5 cm passport photos at 300 DPI, clean gray backgrounds to white, and export batch ZIP or single-page PDF locally.

## Core Tools
- [Photo KB Resizer]({BASE}/): Exact 11-step binary-search image size reducer in KB with px/cm/mm/in units, DPI selector, batch up to 20 images with pure JS ZIP export, and PDF 1.4 output.
- [Increase Image Size in KB]({BASE}/increase-photo-size-in-kb/): Raise undersized images up to 20 KB, 50 KB, 100 KB, 200 KB, 500 KB, or 1024 KB using quality boost, optional proportional upscaling, and valid JPEG/PNG metadata padding.
- [Passport Photo & Signature KB]({BASE}/passport-photo-signature-kb/): Dedicated 3.5 x 4.5 cm (300 DPI), US Visa 2 x 2 in, and 140 x 60 px exam signature resizer with pure #ffffff background whitener and Min-Max KB presets.

## Policies
- Zero server uploads: all HTML5 Canvas, ZIP, and PDF work runs locally in browser RAM.
- Contact: {CONTACT_EMAIL}
- Legal pages: /about/, /contact/, /privacy-policy/, /disclaimer/, /terms/
"""
    write_file("llms.txt", llms)

    sw_js = """const CACHE_NAME = "photokb-__VER__";
const PRECACHE = [
  "/",
  "/styles.css?v=__VER__",
  "/js/kb-engine.js?v=__VER__",
  "/js/kb-ui.js?v=__VER__",
  "/site.webmanifest"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;

  const isVersionedAsset =
    url.search.includes("v=") ||
    url.pathname.endsWith(".png") ||
    url.pathname.endsWith(".svg") ||
    url.pathname.endsWith(".ico") ||
    url.pathname.endsWith(".webmanifest");

  if (isVersionedAsset && event.request.mode !== "navigate") {
    event.respondWith(
      caches.match(event.request).then((cached) => {
        if (cached) return cached;
        return fetch(event.request).then((res) => {
          if (res && res.status === 200) {
            const clone = res.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
          }
          return res;
        });
      })
    );
    return;
  }

  event.respondWith(
    fetch(event.request)
      .then((res) => {
        if (res && res.status === 200) {
          const clone = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone));
        }
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
""".replace("__VER__", ASSET_VER)
    write_file("sw.js", sw_js)

    urls = [f"{BASE}/"]
    urls.extend(f"{BASE}/{s}/" for s in split_slugs)
    urls.extend(f"{BASE}/{s}/" for s in legal_slugs)
    for code in rendered_locales:
        if code != "en":
            urls.append(f"{BASE}/{code}/")

    url_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{LAST_UPDATED_ISO}</lastmod></url>" for u in urls
    )
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
    write_file("sitemap.xml", sitemap)


def render_locales(en):
    """Render valid lang/*.json locales into /<code>/index.html, skipping missing files."""
    rendered = ["en"]
    for code, href, _, is_rtl in LANGUAGES:
        if code == "en":
            continue
        loc_path = os.path.join(ROOT, "lang", f"{code}.json")
        if not os.path.isfile(loc_path):
            continue
        loc_data = dict(en)
        with open(loc_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        if isinstance(loaded, dict):
            for k, v in loaded.items():
                if isinstance(v, str) and v.strip():
                    loc_data[k] = v
        html = render_homepage_html(code, href, is_rtl, loc_data)
        sanity_check_text(html, f"{code}/index.html", is_html=True)
        write_file(f"{code}/index.html", html)
        rendered.append(code)
    return rendered


def main():
    parser = argparse.ArgumentParser(description="Build PhotoKB static site.")
    parser.add_argument("--render-locales", action="store_true", help="Render completed locale homepages from lang/*.json.")
    args = parser.parse_args()

    en = load_en()
    home_html = render_homepage_html("en", "en", False, en)
    sanity_check_text(home_html, "index.html", is_html=True)
    write_file("index.html", home_html)

    split_slugs = build_split_pages(en)
    legal_slugs = build_legal_pages(en)

    rendered_locales = ["en"]
    if args.render_locales:
        rendered_locales = render_locales(en)

    build_root_files(split_slugs, legal_slugs, rendered_locales)
    print(
        f"Built /index.html, {len(split_slugs)} split tools, {len(legal_slugs)} legal pages, "
        f"{len(rendered_locales)} locale homepages, and root infra (v={ASSET_VER})."
    )


if __name__ == "__main__":
    main()
