#!/usr/bin/env python3
"""Hardened QA audit script for PhotoKB (photokb.maharashtraboardsolutions.net).

Verifies:
- Root infra, favicons, manifest, CNAME, robots.txt, llms.txt, sw.js, and assets
- Deterministic ?v=<sha256[:8]> cache-busting consistency across HTMLs and sw.js
- Zero em-dashes, zero double-hyphens in prose, zero 'Direct Answer:', zero placeholder tokens
- Zero dead href="#", zero broken internal links, zero missing/extra sitemap.xml URLs
- Valid @graph JSON-LD (no AggregateRating) + verbatim FAQPage match on / and split tools
- Exact required DOM IDs on /, 2 split tools, and 5 legal pages
- dir="rtl" for ar/ur/he/fa/ps and 72-option #lang-switcher + 73-way hreflang
"""

import argparse
import hashlib
import html as html_lib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(r"d:\vehicle speed test blogger")
SITE = ROOT / "photokb.maharashtraboardsolutions.net"
BASE = "https://photokb.maharashtraboardsolutions.net"

sys.path.insert(0, str(ROOT / "templates"))
import translate_template as tt  # noqa: E402

RTL_CODES = {"ar", "fa", "he", "ur", "ps"}

SHARED_IDS = [
    "site-header", "nav-toggle", "main-nav", "nav-start-btn", "lang-switcher", "theme-toggle",
]

WORKBENCH_BASE_IDS = SHARED_IDS + [
    "calculator", "tool-shell", "mobile-sticky-bar", "sticky-dl-btn", "sticky-cta-btn",
    "drop-zone", "file-input", "batch-list", "btn-load-demo", "btn-clear-files", "demo-notice",
    "more-options-drawer", "dim-preset-select", "dim-unit", "dim-width", "dim-height",
    "lock-aspect", "dpi-select", "canvas-action-toolbar", "btn-rot-left", "btn-rot-90",
    "btn-flip-h", "btn-quick-crop", "whiten-bg", "whiten-threshold", "smart-scale",
    "quality-range", "quality-val", "output-max-width", "export-format", "quick-format-pills",
    "result-card", "preview-canvas", "crop-overlay", "split-compare-toggle",
    "ba-slider-range", "ba-slider-handle", "orig-size-badge", "new-size-badge",
    "size-delta-badge", "output-dims", "btn-download", "btn-download-zip", "btn-copy", "i18n-data",
]

HOME_REQUIRED_IDS = WORKBENCH_BASE_IDS + [
    "kb-presets", "target-kb-input", "min-kb-input", "quick-howto",
    "resize-mode-tabs", "tab-panel-kb", "tab-panel-pct", "tab-panel-dims", "tab-panel-crop",
    "pct-presets", "scale-pct-range", "scale-pct-val", "pct-dims-readout",
    "unit-pills", "crop-ratio-pills", "btn-apply-crop", "btn-reset-crop",
]

SPLIT_REQUIRED_IDS = {
    "increase-photo-size-in-kb": WORKBENCH_BASE_IDS + [
        "kb-presets", "increase-kb-input", "upscale-factor", "quick-howto",
    ],
    "passport-photo-signature-kb": WORKBENCH_BASE_IDS + [
        "kb-presets", "target-kb-input", "min-kb-input", "quick-howto",
    ],
}

I18N_REQUIRED_KEYS = (
    "btn_load_demo", "btn_download", "btn_download_short", "btn_download_pdf",
    "btn_download_zip", "btn_copy", "btn_copied", "lbl_orig_badge", "lbl_new_badge",
    "mobile_ready_sub", "mobile_see_result", "sticky_result_btn",
    "toast_cleared", "toast_copied", "toast_crop_applied", "toast_crop_reset",
    "toast_zip_ready", "toast_zip_building", "toast_pdf_ready",
    "toast_err_invalid", "toast_err_batch_max", "toast_err_encode",
    "toast_err_clipboard", "lbl_remove",
)

LEGAL_SLUGS = {"about", "contact", "privacy-policy", "disclaimer", "terms"}


def compute_asset_version():
    h = hashlib.sha256()
    for rel in ("styles.css", "js/kb-engine.js", "js/kb-ui.js"):
        p = SITE / rel
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:8]


def strip_tags(txt):
    t = re.sub(r"<script[\s\S]*?</script>", " ", txt, flags=re.I)
    t = re.sub(r"<style[\s\S]*?</style>", " ", t, flags=re.I)
    t = re.sub(r"<!--[\s\S]*?-->", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    return html_lib.unescape(re.sub(r"\s+", " ", t)).strip()


def has_id(html_text, dom_id):
    return bool(re.search(rf'\bid=["\']{re.escape(dom_id)}["\']', html_text))


def main():
    parser = argparse.ArgumentParser(description="QA audit for PhotoKB")
    parser.add_argument("--skip-locales", action="store_true", help="Skip missing-key and untranslated-es checks on non-English locales before translation.")
    args = parser.parse_args()

    errors = []

    required_root = [
        "CNAME", "ads.txt", "robots.txt", "llms.txt", "site.webmanifest", "sw.js", "sitemap.xml",
        "favicon.svg", "favicon.ico", "favicon-16x16.png", "favicon-32x32.png",
        "apple-touch-icon.png", "android-chrome-192x192.png", "android-chrome-512x512.png",
        "og-image.png", "styles.css", "js/kb-engine.js", "js/kb-ui.js", "lang/en.json",
    ]
    for fn in required_root:
        p = SITE / fn
        if not p.exists() or p.stat().st_size == 0:
            errors.append(f"MISSING_ROOT:{fn}")

    cname = (SITE / "CNAME").read_text(encoding="utf-8").strip() if (SITE / "CNAME").exists() else ""
    if cname != "photokb.maharashtraboardsolutions.net":
        errors.append(f"BAD_CNAME:{cname}")

    robots_txt = (SITE / "robots.txt").read_text(encoding="utf-8") if (SITE / "robots.txt").exists() else ""
    for bot in ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "ClaudeBot", "Google-Extended", "Applebot-Extended"):
        if bot not in robots_txt:
            errors.append(f"ROBOTS_MISSING_BOT:{bot}")

    asset_ver = compute_asset_version()
    sw_txt = (SITE / "sw.js").read_text(encoding="utf-8") if (SITE / "sw.js").exists() else ""
    if f"photokb-{asset_ver}" not in sw_txt or f"?v={asset_ver}" not in sw_txt:
        errors.append(f"SW_HASH_MISMATCH:expected={asset_ver}")
    if "__VER__" in sw_txt:
        errors.append("PLACEHOLDER_IN_SW")

    en = json.loads((SITE / "lang" / "en.json").read_text(encoding="utf-8"))
    en_plain = {k: tt.plain(v) for k, v in en.items()}
    tech_re = tt.build_preserve_regex(
        en_plain,
        extra_tokens=(
            "PhotoKB", "JPG", "PNG", "WebP", "PDF", "KB", "MB", "DPI", "px", "cm", "mm", "in",
            "HTML5", "Canvas", "SSC", "UPSC", "GDS", "PAN", "RTPS", "ID", "A4", "Ctrl+V", "ZIP",
            "Akshay Pimple", "3.5 x 4.5 cm", "300 DPI", "140 x 60 px", "2 x 2 in", "#ffffff",
            "iPhone", "iPad", "Android", "Samsung", "Windows", "macOS", "Chrome", "Safari", "HEIC",
            "Pi7", "SimpleImageResizer", "11zon", "iLoveIMG", "ReduceImages", "Smart Scale",
            "DEFLATE", "DCT", "JPEG COM", "tEXt", "PKZIP", "PDF 1.4", "0xFF", "0xFE",
            "Aadhaar", "Play Store", "Finder", "Explorer", "Full HD", "RGB", "OCI", "US Visa",
            "round", "Centimeters", "Pixels", "Width", "Height", "Formula", "Instagram", "HD", "Galaxy",
            "YouTube", "Reel", "Demo Photo",
        ),
    )

    if not (115 <= len(en) <= 285):
        errors.append(f"EN_KEY_COUNT_OUT_OF_RANGE:{len(en)}")
    for k, v in en.items():
        if "\u2014" in v or "--" in v or "Direct Answer:" in v:
            errors.append(f"BANNED_TEXT_EN_JSON:{k}")

    present_langs = 0
    for code, *_ in tt.LANGUAGES:
        jp = SITE / "lang" / f"{code}.json"
        if not jp.exists():
            continue
        present_langs += 1
        if code == "en" or args.skip_locales:
            continue
        data = json.loads(jp.read_text(encoding="utf-8"))
        missing = [k for k in en if k not in data]
        bad = []
        for k in en:
            if k not in data:
                continue
            v = data[k]
            if k == "brand_name" and isinstance(v, str) and v.strip():
                continue
            if not tt.is_key_valid(code, k, v, en_plain, tech_re=tech_re):
                bad.append((k, tt.has_contamination(code, v, tech_re=tech_re) or "invalid"))
        if missing or bad:
            errors.append(f"BAD_LOCALE_JSON:{code}:missing={len(missing)}:bad={bad[:5]}")

    htmls = sorted(SITE.rglob("index.html"))
    if not (SITE / "index.html").exists():
        errors.append("MISSING_HOME_HTML")
    for slug in SPLIT_REQUIRED_IDS:
        if not (SITE / slug / "index.html").exists():
            errors.append(f"MISSING_SPLIT:{slug}")
    for slug in LEGAL_SLUGS:
        if not (SITE / slug / "index.html").exists():
            errors.append(f"MISSING_LEGAL:{slug}")

    html_urls = set()
    for hp in htmls:
        rel = hp.relative_to(SITE).as_posix()
        folder = "" if rel == "index.html" else rel[: -len("/index.html")]
        page_url = f"{BASE}/" if folder == "" else f"{BASE}/{folder}/"
        html_urls.add(page_url)

        txt = hp.read_text(encoding="utf-8")
        plain = strip_tags(txt)

        if 'href="#"' in txt:
            errors.append(f"DEAD_HREF:{rel}")
        if "../" in txt:
            errors.append(f"RELATIVE_DOTDOT_PATH:{rel}")
        if "\u2014" in txt or "Direct Answer:" in txt or "Maharashtra, India" in txt:
            errors.append(f"BANNED_TEXT:{rel}")
        if "--" in plain:
            errors.append(f"DOUBLE_HYPHEN_PROSE:{rel}")
        for tok in ("__VER__", "TODO", "FIXME", "pub-XXXXXXXXXXXXXXXX"):
            if tok in txt:
                errors.append(f"PLACEHOLDER_TOKEN:{rel}:{tok}")
        if re.search(r"\{\{[A-Za-z0-9_.-]+\}\}", txt):
            errors.append(f"PLACEHOLDER_TOKEN:{rel}:mustache")
        if "&amp;amp;" in txt:
            errors.append(f"DOUBLE_ESCAPE:{rel}")
        if 'data-theme="day"' not in txt:
            errors.append(f"NO_DAY_THEME_DEFAULT:{rel}")
        if 'class="micro-nav"' in txt or 'class="eyebrow"' in txt:
            errors.append(f"FORBIDDEN_EYEBROW_OR_MICRONAV:{rel}")

        m_dir = re.search(r'<html\s+lang="([^"]+)"\s+dir="([^"]+)"', txt)
        if not m_dir:
            errors.append(f"MISSING_HTML_LANG_DIR:{rel}")
        else:
            expected_dir = "rtl" if folder in RTL_CODES else "ltr"
            if m_dir.group(2) != expected_dir:
                errors.append(f"WRONG_DIR:{rel}:got={m_dir.group(2)}:expected={expected_dir}")

        if f'<link rel="canonical" href="{page_url}">' not in txt:
            errors.append(f"BAD_CANONICAL:{rel}")
        for icon in ("favicon.svg", "favicon.ico", "favicon-32x32.png", "apple-touch-icon.png", "site.webmanifest"):
            if icon not in txt:
                errors.append(f"MISSING_ICON_REF:{rel}:{icon}")
        for asset in (f"styles.css?v={asset_ver}", f"js/kb-engine.js?v={asset_ver}", f"js/kb-ui.js?v={asset_ver}"):
            if asset not in txt:
                errors.append(f"MISSING_CACHE_BUST:{rel}:{asset}")

        for href in re.findall(r'href="(/[^"#?]*)"', txt):
            if href == "/":
                target = SITE / "index.html"
            elif href.endswith("/"):
                target = SITE / href.strip("/") / "index.html"
            else:
                target = SITE / href.lstrip("/")
            if not target.exists():
                errors.append(f"BROKEN_INTERNAL_LINK:{rel}:{href}")

        ld_matches = re.findall(r'<script type="application/ld\+json">([\s\S]*?)</script>', txt)
        if not ld_matches:
            errors.append(f"MISSING_JSONLD:{rel}")
            graph = []
        else:
            try:
                schema = json.loads(ld_matches[0])
                graph = schema.get("@graph", [])
                if not graph:
                    errors.append(f"EMPTY_JSONLD_GRAPH:{rel}")
                raw_ld = ld_matches[0]
                if "AggregateRating" in raw_ld or "reviewCount" in raw_ld:
                    errors.append(f"FAKE_RATING_SCHEMA:{rel}")
            except Exception as exc:
                errors.append(f"INVALID_JSONLD:{rel}:{exc}")
                graph = []

        opt_count = len(re.findall(r'<option value="[^"]+"', txt.split('id="lang-switcher"')[1].split("</select>")[0])) if 'id="lang-switcher"' in txt else 0
        if opt_count != 72:
            errors.append(f"LANG_SWITCHER_COUNT:{rel}:{opt_count}")

        is_home_or_locale = folder == "" or any(c == folder for c, *_ in tt.LANGUAGES)
        if is_home_or_locale:
            hreflang_cnt = len(re.findall(r'<link rel="alternate" hreflang="', txt))
            if hreflang_cnt != 73:
                errors.append(f"HREFLANG_COUNT:{rel}:{hreflang_cnt}")
            for req_id in HOME_REQUIRED_IDS:
                if not has_id(txt, req_id):
                    errors.append(f"MISSING_HOME_ID:{rel}:{req_id}")
            if folder == "":
                words = len(plain.split())
                if words < 2000:
                    errors.append(f"THIN_HOME_WORD_COUNT:{words}")
        elif folder in SPLIT_REQUIRED_IDS:
            for req_id in SPLIT_REQUIRED_IDS[folder]:
                if not has_id(txt, req_id):
                    errors.append(f"MISSING_SPLIT_ID:{rel}:{req_id}")
            if folder == "passport-photo-signature-kb" and not re.search(r'id=["\']whiten-bg["\'][^>]*checked', txt):
                errors.append("PASSPORT_WHITEN_NOT_DEFAULT_CHECKED")
        elif folder in LEGAL_SLUGS:
            for req_id in SHARED_IDS:
                if not has_id(txt, req_id):
                    errors.append(f"MISSING_LEGAL_ID:{rel}:{req_id}")
            if 'href="/#calculator"' not in txt:
                errors.append(f"LEGAL_START_LINK_BAD:{rel}")
            if folder == "contact" and ("kpimple234+photokb@gmail.com" not in txt or not has_id(txt, "contact-form") or not has_id(txt, "btn-copy-email")):
                errors.append("CONTACT_MISSING_EMAIL_OR_FORM")
            if folder == "privacy-policy" and ("policies.google.com/technologies/partner-sites" not in txt or "google.com/settings/ads" not in txt):
                errors.append("PRIVACY_MISSING_GOOGLE_LINKS")
            if folder == "terms" and "laws of India" not in txt:
                errors.append("TERMS_MISSING_INDIA_LAW")

        if is_home_or_locale or folder in SPLIT_REQUIRED_IDS:
            if not (args.skip_locales and is_home_or_locale and folder != ""):
                if ">0 KB<" in txt or ">0 x 0 px<" in txt or ": 0 KB<" in txt:
                    errors.append(f"PLACEHOLDER_0KB_FLASH:{rel}")
                for h2_txt in re.findall(r"<h2[^>]*>([\s\S]*?)</h2>", txt, flags=re.I):
                    if re.search(r"\bGuide\b", strip_tags(h2_txt), flags=re.I):
                        errors.append(f"BANNED_GUIDE_H2:{rel}:{strip_tags(h2_txt)}")
            m_i18n = re.search(r'<script id="i18n-data" type="application/json">([\s\S]*?)</script>', txt)
            if not m_i18n:
                errors.append(f"MISSING_I18N_DATA:{rel}")
            else:
                try:
                    i18n_obj = json.loads(m_i18n.group(1))
                    missing_rt = [k for k in I18N_REQUIRED_KEYS if not i18n_obj.get(k)]
                    if missing_rt:
                        errors.append(f"MISSING_I18N_KEYS:{rel}:{missing_rt[:5]}")
                except Exception as exc:
                    errors.append(f"INVALID_I18N_DATA:{rel}:{exc}")
            vis_faqs = [
                (html_lib.unescape(q).strip(), html_lib.unescape(a).strip())
                for q, a in re.findall(r'<details class="faq-item"[^>]*>\s*<summary>([\s\S]*?)</summary>\s*<p>([\s\S]*?)</p>', txt)
            ]
            faq_nodes = [n for n in graph if n.get("@type") == "FAQPage"]
            if not faq_nodes:
                errors.append(f"MISSING_FAQ_SCHEMA:{rel}")
            else:
                sch_faqs = [
                    (m.get("name", "").strip(), m.get("acceptedAnswer", {}).get("text", "").strip())
                    for m in faq_nodes[0].get("mainEntity", [])
                ]
                min_faqs = 10 if is_home_or_locale else 5
                if vis_faqs != sch_faqs or len(vis_faqs) < min_faqs:
                    errors.append(f"FAQ_SCHEMA_MISMATCH:{rel}:vis={len(vis_faqs)}:sch={len(sch_faqs)}")

    if (SITE / "sitemap.xml").exists():
        tree = ET.fromstring((SITE / "sitemap.xml").read_text(encoding="utf-8"))
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        sm_urls = {el.text.strip() for el in tree.findall("sm:url/sm:loc", ns) if el.text}
        if sm_urls != html_urls:
            missing_sm = sorted(html_urls - sm_urls)
            extra_sm = sorted(sm_urls - html_urls)
            errors.append(f"SITEMAP_PARITY_ERR:missing={missing_sm[:5]}:extra={extra_sm[:5]}")

    if not args.skip_locales and (SITE / "es" / "index.html").exists() and (SITE / "index.html").exists():
        def body_chunks(html_text):
            m = re.search(r"<main[^>]*>([\s\S]*?)</main>", html_text)
            t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", m.group(1) if m else html_text)
            chunks = [
                re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip()
                for c in re.findall(r"<(?:p|li|td|th|h1|h2|h3|button|label|summary)[^>]*>[\s\S]*?</(?:p|li|td|th|h1|h2|h3|button|label|summary)>", t)
            ]
            return [c for c in chunks if len(c.split()) >= 5]
        en_chunks = set(body_chunks((SITE / "index.html").read_text(encoding="utf-8")))
        es_chunks = body_chunks((SITE / "es" / "index.html").read_text(encoding="utf-8"))
        untranslated = [
            c for c in es_chunks
            if c in en_chunks and len(re.sub(r"[^a-zA-Z]+", "", tech_re.sub("", c))) > 6
        ]
        if untranslated:
            errors.append(f"UNTRANSLATED_ES_BLOCKS:{len(untranslated)}:{untranslated[:2]}")

    print(
        f"QA_AUDIT_SUMMARY asset_ver={asset_ver} en_keys={len(en)} present_langs={present_langs} "
        f"html_files={len(htmls)} errors={len(errors)}"
    )
    for err in errors[:50]:
        print("ERR:", err)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
