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
CONTACT_EMAIL = "marathijosh143@gmail.com"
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
                    </select>
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="dpi-select">{html_lib.escape(t['lbl_dpi'])}</label>
                    <select id="dpi-select" class="studio-select">
                      <option value="72"{sel_opt('72', default_dpi)}>72 DPI (Screen)</option>
                      <option value="96"{sel_opt('96', default_dpi)}>96 DPI (Windows)</option>
                      <option value="150"{sel_opt('150', default_dpi)}>150 DPI (Standard Print)</option>
                      <option value="300"{sel_opt('300', default_dpi)}>300 DPI (Passport / Photo Lab)</option>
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
                      <option value="1920">1920 px (Full HD)</option>
                      <option value="1200">1200 px (Blog / Portal)</option>
                      <option value="1080">1080 px (Instagram)</option>
                      <option value="800">800 px (Web Light)</option>
                    </select>
                  </div>
                </div>

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="dim-width">{html_lib.escape(t['lbl_width'])}</label>
                    <input id="dim-width" class="studio-input" type="number" min="1" step="any" value="" placeholder="Auto">
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="dim-height">{html_lib.escape(t['lbl_height'])}</label>
                    <input id="dim-height" class="studio-input" type="number" min="1" step="any" value="" placeholder="Auto">
                  </div>
                </div>

                <div class="slot-actions">
                  <label class="toggle-chip" for="lock-aspect">
                    <input id="lock-aspect" type="checkbox" checked>
                    <span>{html_lib.escape(t['lbl_lock_aspect'])}</span>
                  </label>
                  <button id="btn-rot-90" class="btn-ghost" type="button">{html_lib.escape(t['btn_rotate'])}</button>
                  <button id="btn-flip-h" class="btn-ghost" type="button">{html_lib.escape(t['btn_flip'])}</button>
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

                <div class="controls-2col">
                  <div class="control-block">
                    <div class="control-label-row">
                      <label class="control-label" for="quality-range">{html_lib.escape(t['lbl_quality'])}</label>
                      <span id="quality-val" class="range-val">92%</span>
                    </div>
                    <input id="quality-range" class="studio-range" type="range" min="8" max="100" step="1" value="92">
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="export-format">{html_lib.escape(t['lbl_export_format'])}</label>
                    <select id="export-format" class="studio-select">
                      <option value="image/jpeg" selected>{html_lib.escape(t['opt_jpg'])}</option>
                      <option value="image/webp">{html_lib.escape(t['opt_webp'])}</option>
                      <option value="image/png">{html_lib.escape(t['opt_png'])}</option>
                      <option value="application/pdf">{html_lib.escape(t['opt_pdf'])}</option>
                    </select>
                  </div>
                </div>
              </div>
            </details>"""


def result_card_html(t, demo_notice=None, download_label=None):
    d_notice = demo_notice or t["demo_notice"]
    dl_label = download_label or t["btn_download"]
    return f"""        <div id="result-card">
          <div class="result-header">
            <h2 class="panel-title">{html_lib.escape(t['res_title'])}</h2>
            <div class="result-meta">
              <span id="orig-size-badge" class="meta-pill">{html_lib.escape(t['lbl_orig_badge'])}: 0 KB</span>
              <span id="new-size-badge" class="meta-pill meta-pill--ok">{html_lib.escape(t['lbl_new_badge'])}: 0 KB</span>
              <span id="size-delta-badge" class="meta-pill">0%</span>
              <span id="output-dims" class="meta-pill">0 x 0 px</span>
            </div>
          </div>

          <div id="demo-notice">{html_lib.escape(d_notice)}</div>

          <div class="ba-slider-controls">
            <label class="toggle-chip" for="split-compare-toggle">
              <input id="split-compare-toggle" type="checkbox" checked>
              <span>{html_lib.escape(t['lbl_split_compare'])}</span>
            </label>
            <input id="ba-slider-range" class="sr-only" type="range" min="0" max="100" value="50" aria-label="{html_lib.escape(t['lbl_compare_hint'])}">
          </div>

          <div id="ba-export-stage" class="ba-slider-wrap">
            <div id="ba-canvas-box" class="ba-canvas-box">
              <canvas id="preview-canvas" width="900" height="600" aria-label="{html_lib.escape(t['res_title'])}"></canvas>
              <div id="ba-slider-handle" role="slider" aria-label="{html_lib.escape(t['lbl_split_compare'])}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50" tabindex="0"></div>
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

      <div class="studio-grid">
        <div class="controls-panel">
{upload_step_html(t)}

          <div class="control-section">
            <div class="control-block">
              <span class="control-label">{html_lib.escape(t['step2_title'])}</span>
              <div id="kb-presets" class="pill-group" role="group" aria-label="{html_lib.escape(t['step2_title'])}">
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

{more_options_drawer_html(t)}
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
      <p>{html_lib.escape(t['intro_p'])} Every workflow here is designed to keep faces sharp, documents readable, and exact byte counts verified in real time inside your browser with zero sign up and no app install.</p>
      <p><strong>Author &amp; Verification:</strong> {html_lib.escape(t['author_bio'])} Read full details on our <a href="/about/">About &amp; Engineering Methodology</a> page.</p>

      <h2 id="sec-compression">{html_lib.escape(t['guide_s1_h2'])}</h2>
      <p>Most free photo KB resize websites use naive one-shot compression. When you ask for a <strong>20 kb photo resize</strong>, legacy tools hardcode quality to 0.25 and silently shrink a 400 x 300 portrait down to 114 x 85 pixels, producing a blurry 6.8 KB file that wastes 65% of your allowed clarity budget. PhotoKB fixes both problems with an 11-step binary search across JPEG and WebP quality levels (`0.96` down to `0.08`) at your exact requested pixels first.</p>
      <p>If a 413 x 531 passport image fits cleanly under 20 KB at quality `0.68`, our image size reducer in KB picks `0.68` (`~18.4 KB`), keeping skin texture, glasses, and dates crisp. Only when quality `0.08` still exceeds your cap (and Smart Scale is enabled) does PhotoKB gently scale dimensions down proportionally using square-root byte math until the output lands just inside your byte limit.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Capability / Metric</th>
              <th>PhotoKB (Local Binary Search)</th>
              <th>Pi7 / SimpleImageResizer / 11zon</th>
              <th>Generic Suites (iLoveIMG / ReduceImages)</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Exact 20 KB Accuracy</strong></td><td>~18 to 19.8 KB (highest quality fit)</td><td>Often undershoots to 6.8 to 12.8 KB (blurry)</td><td>No direct target KB selector</td></tr>
            <tr><td><strong>Silent Dimension Shrink</strong></td><td>Never unless Smart Scale fallback is required</td><td>Silent 400x300 to 114x85 shrink</td><td>Manual pixel box only, no byte cap</td></tr>
            <tr><td><strong>Min to Max KB Range</strong></td><td>Built-in (10 to 20 KB, 20 to 50 KB + padding)</td><td>Missing minimum KB enforcement</td><td>Missing</td></tr>
            <tr><td><strong>Server Upload &amp; Privacy</strong></td><td>0% upload (100% browser RAM Canvas)</td><td>Remote server upload + heavy ad overlays</td><td>Cloud queue + login walls for batch</td></tr>
            <tr><td><strong>Batch ZIP &amp; PDF Export</strong></td><td>Up to 20 images in 1 pure-JS ZIP or PDF 1.4</td><td>Single-file only or CORS/hang errors on PNG</td><td>Paid tier for batch or PDF limits</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-mb-to-kb">{html_lib.escape(t['guide_s2_h2'])}</h2>
      <p>Modern smartphone cameras shoot 12 MP to 48 MP photos weighing 3 MB to 8 MB (`3,072 KB` to `8,192 KB`), while scholarship forms, job portals, and visa applications routinely enforce strict limits such as <strong>20 KB</strong>, <strong>50 KB</strong>, <strong>100 KB</strong>, or <strong>200 KB</strong>. Converting MB to KB cleanly requires understanding binary kilobyte thresholds (`1 KB = 1,024 bytes`, `1 MB = 1,024 KB`) so portal validators never reject a 50.4 KB file that looked like 50 KB in Finder or Explorer.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Target Size Preset</th>
              <th>Exact Byte Limit (1024 Basis)</th>
              <th>Typical Pixel Sweet Spot</th>
              <th>Common Real-World Use Case</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>10 KB to 20 KB</strong></td><td>10,240 to 20,480 bytes</td><td>140 x 60 px to 300 x 150 px (Sign) or 250 x 320 px</td><td>Exam signatures, thumb impressions, tight bank KYC icons</td></tr>
            <tr><td><strong>20 KB to 50 KB</strong></td><td>20,480 to 51,200 bytes</td><td>3.5 x 4.5 cm (413 x 531 px) @ 300 DPI</td><td>SSC, UPSC, India Post GDS, university admit card passport photos</td></tr>
            <tr><td><strong>100 KB Target</strong></td><td>102,400 bytes max</td><td>600 x 600 px to 1080 px wide JPG</td><td>PAN card documents, scholarship PDFs, government portal attachments</td></tr>
            <tr><td><strong>200 KB to 500 KB</strong></td><td>204,800 to 512,000 bytes</td><td>1200 to 1920 px Full HD JPG / WebP</td><td>Resume portraits, property listings, fast WordPress blog images</td></tr>
          </tbody>
        </table>
      </div>

      <div class="eave-grid">
        <div class="eave-box">
          <h3>Compress JPG Without Losing Quality</h3>
          <p>JPG uses discrete cosine transform (DCT) blocks tuned for natural photography. Keeping pixel dimensions intact while lowering JPEG quality from `0.95` to `0.78` often reduces a 2.4 MB photo down to ~180 KB with virtually zero visible banding to human eyes.</p>
        </div>
        <div class="eave-box">
          <h3>When WebP Beats JPG</h3>
          <p>Publishing blog heroes, e-commerce thumbnails, or portfolio galleries? Switching output format to <strong>WebP</strong> typically achieves 25% to 35% smaller KB sizes than JPG at matching visual sharpness while preserving alpha transparency.</p>
        </div>
      </div>

      <h2 id="sec-units-dpi">{html_lib.escape(t['guide_s3_h2'])}</h2>
      <p>Official instructions rarely ask for pixels directly. Instead, passport offices and exam boards specify physical print units in centimeters (`cm`), millimeters (`mm`), or inches (`in`) paired with a Dots Per Inch (`DPI`) density such as `300 DPI`. Inside Step 3 More Options, switching `#dim-unit` between `px`, `cm`, `mm`, and `in` recalculates exact integer pixels automatically using `1 inch = 2.54 cm = 25.4 mm`.</p>

      <div class="formula-box">
        <strong>Worked Unit-to-Pixel &amp; KB Math (Passport Size Photo 3.5 x 4.5 cm @ 300 DPI):</strong><br>
        Formula: <code>Pixels = round((Centimeters / 2.54) * DPI)</code><br>
        Width: <code>round((3.5 / 2.54) * 300) = round(413.38) = 413 px</code><br>
        Height: <code>round((4.5 / 2.54) * 300) = round(531.49) = 531 px</code><br>
        US Visa / OCI (2 x 2 in @ 300 DPI): <code>2 * 300 = 600 x 600 px</code><br>
        Uncompressed RGB Bitmap = <code>413 * 531 * 3 bytes = 657,909 bytes (~642 KB)</code><br>
        Binary-Search JPEG @ q=0.72 (~14:1 compression) = <code>~45 KB</code> (fits squarely inside a 20 to 50 KB portal window).
      </div>

      <h2 id="sec-passport-sign">{html_lib.escape(t['guide_s4_h2'])}</h2>
      <p>Rejected exam applications almost always fail on three details: wrong aspect ratio, shadows across white paper backgrounds, or falling just outside a strict Min-Max KB range (for example, an image compressed down to 14 KB when the portal demands 20 KB to 50 KB). Use our dedicated <a href="/passport-photo-signature-kb/">Passport Photo &amp; Signature KB Resizer</a> to lock dimensions, whiten gray studio or notebook backgrounds to pure `#ffffff`, and enforce both Minimum KB and Maximum KB in one click.</p>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Portal / Document Type</th>
              <th>Physical / Pixel Dimensions</th>
              <th>DPI / Aspect</th>
              <th>Required KB Range</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Passport Size Photo (IN / EU)</strong></td><td>3.5 x 4.5 cm (413 x 531 px)</td><td>300 DPI (7:9)</td><td>20 KB to 50 KB JPG</td></tr>
            <tr><td><strong>US Visa / OCI Square Photo</strong></td><td>2 x 2 in (600 x 600 px)</td><td>300 DPI (1:1)</td><td>50 KB to 240 KB JPG</td></tr>
            <tr><td><strong>Exam Signature (Standard)</strong></td><td>140 x 60 px (or 3.5 x 1.5 cm)</td><td>Landscape</td><td>10 KB to 20 KB JPG</td></tr>
            <tr><td><strong>SSC / UPSC / GDS / RTPS Photo</strong></td><td>3.5 x 4.5 cm (or 200 x 230 px)</td><td>300 DPI</td><td>20 KB to 50 KB JPG</td></tr>
            <tr><td><strong>NSDL / UTIITSL PAN Card</strong></td><td>2.5 x 3.5 cm (213 x 213 px PAN)</td><td>200 to 300 DPI</td><td>Under 50 KB JPG</td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="sec-increase-pdf">{html_lib.escape(t['guide_s5_h2'])}</h2>
      <p>Two common portal edge cases trip up standard compressors: undersized photos that fail a minimum KB check, and portals that require a single-page PDF under 100 KB or 200 KB.</p>
      <ul>
        <li><strong>Increase Image Size in KB Cleanly:</strong> When a sharp 12 KB scan gets rejected for being under 20 KB or 50 KB, open <a href="/increase-photo-size-in-kb/">Increase Image Size in KB</a> (or fill Optional Min KB on this page). PhotoKB raises quality to `1.0`, optionally applies crisp proportional upscaling, or injects a valid JPEG COM (`0xFF 0xFE`) or PNG `tEXt` chunk so the file opens everywhere at your exact minimum KB without pixelating faces.</li>
        <li><strong>Resize Image in PDF Without Server Uploads:</strong> Select <strong>PDF</strong> in the output format pills under the preview card. PhotoKB first runs its binary-search JPEG encoder to hit your target KB and embeds the resulting image inside a zero-dependency PDF 1.4 `/DCTDecode` container locally in RAM.</li>
      </ul>

      <h2 id="sec-devices">{html_lib.escape(t['guide_s6_h2'])}</h2>
      <p>PhotoKB needs no app download, no Play Store permissions, and no account registration across phones or desktops:</p>
      <ul>
        <li><strong>iPhone &amp; iPad (Safari):</strong> Tap the upload box and select <em>Photo Library</em> or <em>Choose File</em>. Safari decodes Apple HEIC photos locally into HTML5 Canvas pixels so you can convert a 4 MB iPhone shot down to 50 KB or 100 KB JPG instantly.</li>
        <li><strong>Android &amp; Samsung Galaxy (Chrome):</strong> Select up to 20 pictures from Samsung Gallery or Google Photos, pick a preset such as 20 KB or 100 KB, and download individual JPGs or one batch ZIP straight into your Downloads folder.</li>
        <li><strong>Windows 10 / 11 &amp; macOS:</strong> Take a screenshot with <code>Win + Shift + S</code> (Windows) or <code>Cmd + Ctrl + Shift + 4</code> (Mac), click anywhere on PhotoKB, and press <code>Ctrl + V</code> (or <code>Cmd + V</code>) to compress directly from your clipboard.</li>
      </ul>

      <h2 id="sec-mistakes">{html_lib.escape(t['guide_s7_h2'])}</h2>
      <ol>
        <li><strong>Leaving PNG selected when aiming for 20 KB or 50 KB:</strong> PNG is lossless DEFLATE compression and rarely drops under 120 KB for real camera portraits. Always switch Output Format to <strong>JPG</strong> for small KB targets.</li>
        <li><strong>Uploading gray, shadowy phone scans of signatures:</strong> Indoor bulbs turn white notebook paper dark gray, wasting bytes and failing automated white-background checks. Toggle <strong>White Background Photo Cleaner</strong> on before downloading.</li>
        <li><strong>Using 72 DPI measurements for 300 DPI print specs:</strong> Resizing 3.5 x 4.5 cm at 72 DPI yields only 99 x 127 pixels, which looks blocky when printed. Keep Print DPI at <strong>300 DPI</strong> for passports and exam forms.</li>
        <li><strong>Ignoring Minimum KB rules:</strong> Portals that specify "20 KB to 50 KB" reject 16 KB files just as strictly as 55 KB files. Enter `20` in Optional Min KB and `50` in Target Max KB so PhotoKB guarantees both bounds.</li>
        <li><strong>Distorting aspect ratios on portrait headshots:</strong> Unchecking Lock Aspect Ratio stretches faces vertically or horizontally. Keep Lock Aspect Ratio checked unless an exact rectangular signature box requires trimming first.</li>
        <li><strong>Sending Aadhaar, passports, or bank documents to random cloud compressors:</strong> Local Canvas compression matches or beats server quality while keeping private ID bytes strictly inside your browser memory.</li>
        <li><strong>Uploading raw 4000 x 3000 px files without checking dimensions:</strong> Keeping a 12 MP pixel grid inside 20 KB forces extreme compression artifacts. Enable Smart Scale or cap Max Width to `800 px` or `1200 px` for crisp small files.</li>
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
                "name": f'{t["brand_name"]} Exact Image Size Reducer in KB',
                "url": page_url,
                "applicationCategory": "MultimediaApplication",
                "applicationSubCategory": "SoftwareApplication",
                "operatingSystem": "All",
                "browserRequirements": "Requires HTML5 Canvas and JavaScript",
                "featureList": [
                    "11-step binary-search exact KB compression (10 KB, 20 KB, 50 KB, 100 KB, 200 KB, or custom Min-Max KB)",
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
      <strong id="sticky-kb-val" class="num" data-sticky-kb>0 KB</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>{html_lib.escape(t['mobile_ready_sub'])}</span>
    </div>
    <a href="#result-card" class="mobile-sticky-cta">{html_lib.escape(t['mobile_see_result'])} &darr;</a>
  </div>
{footer_html(t_local)}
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

      <div class="studio-grid">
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

{result_card_html(en, demo_notice="Sample lightweight 140 x 110 px image loaded under 18 KB so you can test increasing photo KB up to 100 KB or 500 KB instantly.", download_label="Download Increased Photo")}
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

      <div class="studio-grid">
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

                <div class="controls-2col">
                  <div class="control-block">
                    <label class="control-label" for="dim-width">Width</label>
                    <input id="dim-width" class="studio-input" type="number" min="0.1" step="any" value="3.5">
                  </div>
                  <div class="control-block">
                    <label class="control-label" for="dim-height">Height</label>
                    <input id="dim-height" class="studio-input" type="number" min="0.1" step="any" value="4.5">
                  </div>
                </div>

                <div class="slot-actions">
                  <label class="toggle-chip" for="lock-aspect">
                    <input id="lock-aspect" type="checkbox" checked>
                    <span>Lock Aspect Ratio</span>
                  </label>
                  <button id="btn-rot-90" class="btn-ghost" type="button">Rotate 90&deg;</button>
                  <button id="btn-flip-h" class="btn-ghost" type="button">Flip H</button>
                </div>

                <div class="controls-2col">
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
                  <div class="control-block">
                    <label class="control-label" for="export-format">Output Format</label>
                    <select id="export-format" class="studio-select">
                      <option value="image/jpeg" selected>JPG (Required by Exam Portals)</option>
                      <option value="image/webp">WebP</option>
                      <option value="image/png">PNG</option>
                      <option value="application/pdf">PDF</option>
                    </select>
                  </div>
                </div>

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

{result_card_html(en, demo_notice="Sample portrait loaded with off-white studio backdrop so you can see White Background Cleaner and 20 to 50 KB passport resizing right away.", download_label="Download Passport / Sign JPG")}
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
      <strong id="sticky-kb-val" class="num" data-sticky-kb>Ready</strong>
      <span id="mobile-size-sub" class="mobile-sticky-sub" data-mobile-size>Local KB preview ready</span>
    </div>
    <a href="#result-card" class="mobile-sticky-cta">See Result &darr;</a>
  </div>
{footer_html(en)}
{SITE_SCRIPTS}
</body>
</html>
"""
        sanity_check_text(html, sp["slug"], is_html=True)
        write_file(f'{sp["slug"]}/index.html', html)
    return [sp["slug"] for sp in splits]


def build_legal_pages(en):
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
<body data-page="legal">
{header_html(nav_key, "en", en)}
  <main class="container">
    <nav class="breadcrumb-bar" aria-label="Breadcrumb">
      <a href="/">{html_lib.escape(en['nav_home'])}</a>
      <span aria-hidden="true">/</span>
      <span>{html_lib.escape(crumb)}</span>
    </nav>
    <section class="section-card">
{body}
    </section>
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
                "name": f'About Us | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "mainEntity": {"@id": f"{BASE}/#person"},
                "about": {"@id": f"{BASE}/#organization"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Meet Akshay Pimple, creator of PhotoKB. Learn how our client-side binary-search KB compressor, DPI unit converter, and ZIP/PDF builders protect privacy.",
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
    about_body = f"""      <h1>About Us | {en["brand_name"]}</h1>
      <p><em>Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) is engineered and maintained by <strong>Akshay Pimple</strong>, an independent software developer building fast, privacy-first browser utilities. Traditional online photo KB resizers upload private ID scans and portraits to remote servers, clutter screens with intrusive overlays, or silently destroy sharpness by undershooting a 20 KB target down to 6 KB. PhotoKB eliminates those failures with zero-dependency HTML5 Canvas tools running completely in device memory.</p>

      <h2>1. Client-Side Engineering &amp; Verification Methodology</h2>
      <p>Every function inside <code>js/kb-engine.js</code> is deterministic, inspectable in browser DevTools, and verified by automated unit tests:</p>
      <ul>
        <li><strong>11-Step Binary-Search KB Compression:</strong> <code>encodeExactKB()</code> searches JPEG and WebP quality between <code>0.96</code> and <code>0.08</code> at your requested pixel grid first, selecting the highest quality that fits under your KB limit before gently scaling dimensions only when necessary.</li>
        <li><strong>Precision Unit &amp; 300 DPI Geometry:</strong> <code>toPixels()</code> converts <code>px</code>, <code>cm</code>, <code>mm</code>, and <code>in</code> cleanly using exact <code>2.54 cm/in</code> constants so <code>3.5 x 4.5 cm @ 300 DPI</code> maps accurately to <code>413 x 531 px</code>.</li>
        <li><strong>Zero-Dependency Padding, ZIP &amp; PDF 1.4:</strong> <code>padImageBytesToMinKB()</code> enforces minimum KB limits with valid JPEG COM or PNG <code>tEXt</code> chunks, while <code>buildZipBlob()</code> and <code>buildPdfBlob()</code> create CRC-32 PKZIP archives and valid PDF 1.4 documents locally.</li>
      </ul>

      <h2>2. Zero Uploads, Accuracy Limits &amp; Advertising Disclosure</h2>
      <p>Your photographs, signatures, and identity cards never touch any server. Because different government portals use slightly different decoders (1024-byte vs 1000-byte KB rounding), always inspect your downloaded file before submission. PhotoKB stays free with zero sign up and may display clearly marked Google AdSense ads to fund hosting and ongoing localization updates. Corrections and bug reports are reviewed promptly.</p>

      <h2>3. Worldwide Remote Support</h2>
      <p>We offer worldwide remote support via <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> or our <a href="/contact/">Contact Us</a> page with a 24 to 48 hour response SLA. Connect with Akshay Pimple on <a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Portfolio</a>, <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a>, <a href="https://www.instagram.com/_akshay_pimpale/?hl=en" target="_blank" rel="noopener">Instagram</a>, or <a href="https://mr.quora.com/profile/Akshay-Pimpale-14" target="_blank" rel="noopener">Quora</a>.</p>"""
    sanity_check_text(about_body, "about", is_html=True)
    write_file("about/index.html", legal_shell("about", "", "About Us", f'About Us | {en["brand_name"]}', "Meet Akshay Pimple and review PhotoKB client-side HTML5 Canvas KB resizing and privacy standards.", about_schema, about_body))

    contact_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "ContactPage",
                "@id": f"{BASE}/contact/#webpage",
                "url": f"{BASE}/contact/",
                "name": f'Contact Us | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": f"Contact Akshay Pimple at {CONTACT_EMAIL} for Worldwide remote support (24 to 48 hour SLA) on PhotoKB.",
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
    contact_body = f"""      <h1>Contact Us &amp; Bug Reports</h1>
      <p><em>Last updated: {LAST_UPDATED}</em></p>
      <p>Found a browser quirk, exam preset request, or translation improvement? Email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> directly or draft your message locally below. We provide Worldwide remote support with a 24 to 48 hour response SLA. Please never attach private passport scans, signatures, or sensitive IDs to support messages.</p>

      <form id="contact-form">
        <div class="field">
          <label for="cf-name">Your Name</label>
          <input id="cf-name" type="text" required placeholder="Enter your name">
        </div>
        <div class="field">
          <label for="cf-email">Your Email</label>
          <input id="cf-email" type="email" required placeholder="you@example.com">
        </div>
        <div class="field field--full">
          <label for="cf-topic">Topic</label>
          <select id="cf-topic">
            <option value="Photo KB Resizer Bug or Browser Issue">Photo KB Resizer Bug or Browser Issue</option>
            <option value="Exam Preset or Unit Request">Exam Preset or Unit Request</option>
            <option value="72-Language Translation Feedback">72-Language Translation Feedback</option>
            <option value="General Inquiry">General Inquiry</option>
          </select>
        </div>
        <div class="field field--full">
          <label for="cf-msg">Message</label>
          <textarea id="cf-msg" required placeholder="Describe your browser, device, or feature feedback..."></textarea>
        </div>
        <div class="field--full" style="display:flex;flex-wrap:wrap;gap:10px">
          <button type="submit" class="btn-primary">Prepare Email Locally</button>
          <button id="btn-copy-email" type="button" class="btn-secondary" data-email="{CONTACT_EMAIL}">Copy Support Email</button>
        </div>
        <div id="cf-status" hidden role="status"></div>
      </form>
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
          s.innerHTML='Prepared locally with zero server upload. <a href="'+mail+'">Open in your email app</a> or send to {CONTACT_EMAIL}.';
        }});
      }})();
      </script>

      <div class="trust-strip" style="margin-top:20px">
        <div class="trust-item">
          <strong>Direct Support Email</strong>
          <p><a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></p>
        </div>
        <div class="trust-item">
          <strong>Worldwide Support SLA</strong>
          <p>Remote worldwide response within 24 to 48 hours</p>
        </div>
        <div class="trust-item">
          <strong>Maintainer</strong>
          <p><a href="https://akshaypimple8805.github.io/" target="_blank" rel="noopener">Akshay Pimple</a> &bull; <a href="https://github.com/akshaypimple8805" target="_blank" rel="noopener">GitHub</a></p>
        </div>
      </div>"""
    sanity_check_text(contact_body, "contact", is_html=True)
    write_file("contact/index.html", legal_shell("contact", "contact", "Contact Us", f'Contact Us | {en["brand_name"]}', f"Contact Akshay Pimple at {CONTACT_EMAIL} for 24-48h Worldwide remote support.", contact_schema, contact_body))

    priv_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/privacy-policy/#webpage",
                "url": f"{BASE}/privacy-policy/",
                "name": f'Privacy Policy | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Privacy Policy explaining zero server photo uploads, local HTML5 Canvas processing, Google Partner Sites disclosure, GDPR, CCPA, and COPPA.",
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
    priv_body = f"""      <h1>Privacy Policy</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) is built to protect your image privacy. This Privacy Policy explains how local browser resizing, local storage preferences, and third-party advertising cookies operate on this website.</p>

      <h2>1. Zero Server Uploads of Your Photos, Signatures, or PDFs</h2>
      <p>Every image you select, drop, or paste (<code>Ctrl+V</code>) is read strictly inside your browser using local JavaScript and rendered on an HTML5 Canvas in device RAM. We never upload, store, inspect, or log your photographs, passport scans, or signatures on any remote server. Only your Light/Dark theme preference remains saved locally in browser <code>localStorage</code>.</p>

      <h2>2. Google AdSense &amp; Partner Sites Disclosure</h2>
      <ul>
        <li>Third-party vendors, including Google, use cookies (such as the DoubleClick cookie) to serve ads based on a user's prior visits to this website or other websites on the internet.</li>
        <li>Learn how Google uses data when you use our partners' sites or apps: <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">https://policies.google.com/technologies/partner-sites</a>.</li>
        <li>Users may opt out of personalized advertising anytime by visiting <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>.</li>
      </ul>

      <h2>3. GDPR, CCPA &amp; COPPA Compliance</h2>
      <p>Under GDPR (EEA/UK) and CCPA/CPRA (California), we do not sell personal data, and visitors may request deletion of any direct support emails sent to <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>. Under COPPA, this utility is not directed to children under age 13, and we do not knowingly collect personal registration information from minors.</p>"""
    sanity_check_text(priv_body, "privacy-policy", is_html=True)
    write_file("privacy-policy/index.html", legal_shell("privacy-policy", "", "Privacy Policy", f'Privacy Policy | {en["brand_name"]}', "Privacy Policy covering local HTML5 Canvas photo KB processing, Google Partner Sites disclosure, GDPR, CCPA, and COPPA.", priv_schema, priv_body))

    disc_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/disclaimer/#webpage",
                "url": f"{BASE}/disclaimer/",
                "name": f'Disclaimer | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Disclaimer covering exam portal acceptance, print scaling verification, and explicit non-affiliation for PhotoKB.",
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
    disc_body = f"""      <h1>Disclaimer</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p><strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>) is provided free as a general-purpose browser image resizing, KB optimization, background cleaning, and PDF/ZIP export utility.</p>

      <h2>1. Official Portal &amp; Print Verification</h2>
      <p>Examination boards, passport offices, visa centers, banks, and print shops enforce changing pixel, DPI, background, and file-size rules. Always inspect your downloaded JPG, WebP, PNG, or PDF output visually and verify its exact file properties before submitting any official form or printing physical photographs.</p>

      <h2>2. Explicit Non-Affiliation Statement</h2>
      <p>{en["brand_name"]} is an independent static web project built by Akshay Pimple and is <strong>not affiliated with, endorsed by, or sponsored by Google, Apple, Microsoft, Samsung, Adobe, SSC, UPSC, India Post GDS, NSDL, or any government passport or identity authority</strong>.</p>"""
    sanity_check_text(disc_body, "disclaimer", is_html=True)
    write_file("disclaimer/index.html", legal_shell("disclaimer", "", "Disclaimer", f'Disclaimer | {en["brand_name"]}', "Disclaimer covering portal rule verification and explicit non-affiliation.", disc_schema, disc_body))

    terms_schema = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": f"{BASE}/#website", "name": en["brand_name"], "url": f"{BASE}/"},
            {
                "@type": "WebPage",
                "@id": f"{BASE}/terms/#webpage",
                "url": f"{BASE}/terms/",
                "name": f'Terms & Conditions | {en["brand_name"]}',
                "isPartOf": {"@id": f"{BASE}/#website"},
                "datePublished": LAST_UPDATED_ISO,
                "dateModified": LAST_UPDATED_ISO,
                "description": "Terms and Conditions for PhotoKB governed by the laws of India.",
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
    terms_body = f"""      <h1>Terms &amp; Conditions</h1>
      <p><em>Effective Date: {LAST_UPDATED} &bull; Last updated: {LAST_UPDATED}</em></p>
      <p>By accessing or using <strong>{en["brand_name"]}</strong> (<code>{BASE}/</code>), you agree to these Terms along with our <a href="/privacy-policy/">Privacy Policy</a> and <a href="/disclaimer/">Disclaimer</a>.</p>

      <h2>1. Acceptable Use &amp; User Content</h2>
      <p>You retain full ownership and responsibility for all images you process locally in your browser. Automated scraping, cloning site source files for mirror sites, or unlawful use is prohibited.</p>

      <h2>2. Limitation of Liability &amp; As-Is Warranty</h2>
      <p>All tools and exports are provided strictly <strong>"as is"</strong> and <strong>"as available"</strong> without warranty of fitness for any specific application portal or commercial print job. In no event shall the maintainer be liable for rejected uploads, formatting issues, or data loss resulting from browser usage.</p>

      <h2>3. Governing Law &amp; Remote Support</h2>
      <p>These Terms are governed by the <strong>laws of India</strong>. Worldwide remote user support is provided via <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>"""
    sanity_check_text(terms_body, "terms", is_html=True)
    write_file("terms/index.html", legal_shell("terms", "", "Terms & Conditions", f'Terms & Conditions | {en["brand_name"]}', "Terms and Conditions for PhotoKB governed by the laws of India.", terms_schema, terms_body))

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
