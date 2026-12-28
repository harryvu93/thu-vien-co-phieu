import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "data" / "research"
REPORTS_DIR = ROOT / "reports"
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
PRICES_PATH = ROOT / "data" / "prices.json"

REQUIRED_LEGENDS = [
    "graham", "irving_fisher", "philip_fisher", "buffett",
    "munger", "lynch", "dalio", "housel",
]
PROTECTED_SLUGS = [
    "oscr", "nvda", "goog", "amzn", "mu", "saab", "lug",
    "mtrs", "lumi", "unh", "jpm", "sand", "abb",
]


def check_dashes(path, text, errors):
    if "\u2014" in text or "\u2013" in text:
        errors.append(f"DASH_ERR: {path} contains em/en-dash")


def check_md_dollars(path, text, errors):
    # Remove inline code spans `...` and fenced ```...``` blocks first
    stripped = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    stripped = re.sub(r"`[^`]*`", "", stripped)
    # Count unescaped literal $
    unescaped = re.findall(r"(?<!\\)\$", stripped)
    if unescaped:
        errors.append(f"MD_DOLLAR_ERR: {path} has {len(unescaped)} unescaped '$'")


def check_research_json(path, errors):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        errors.append(f"JSON_PARSE_ERR: {path}: {e}")
        return
    slug = path.stem
    for req in [
        "symbol", "name", "category", "sub_sector", "lynch_type", "hero_sub",
        "executive_summary", "subsector_kpis", "subsector_analysis",
        "accounting_audit", "moat_and_macro", "governance_note",
        "institutional_13f", "scenarios", "legends", "verdict_summary",
        "reasons_not_to_buy", "falsification_triggers", "scuttlebutt_questions",
    ]:
        if not d.get(req):
            errors.append(f"SCHEMA_MISSING({slug}): {req}")
    sc = d.get("scenarios", {})
    b, ba, bu = sc.get("bear", {}), sc.get("base", {}), sc.get("bull", {})
    prob_sum = (b.get("prob") or 0) + (ba.get("prob") or 0) + (bu.get("prob") or 0)
    if prob_sum != 100:
        errors.append(f"SCEN_PROB_ERR({slug}): sum={prob_sum}")
    if b.get("price", 0) > ba.get("price", 0) or ba.get("price", 0) > bu.get("price", 0):
        errors.append(f"SCEN_ORDER_ERR({slug}): {b.get('price')} / {ba.get('price')} / {bu.get('price')}")
    lg = d.get("legends", {})
    for k in REQUIRED_LEGENDS:
        if k not in lg or lg[k].get("score") is None or not lg[k].get("verdict"):
            errors.append(f"LEGEND_ERR({slug}): missing {k}")
    if len(d.get("reasons_not_to_buy") or []) < 3:
        errors.append(f"MUNGER_ERR({slug}): <3 reasons_not_to_buy")
    if len(d.get("falsification_triggers") or []) < 3:
        errors.append(f"FALSIFY_ERR({slug}): <3 triggers")


def check_html(slug, path, errors):
    txt = path.read_text(encoding="utf-8")
    check_dashes(path.relative_to(ROOT), txt, errors)
    for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com", "tailwindcss.com"]:
        if bad in txt.lower():
            errors.append(f"CDN_ERR({slug}): found {bad}")
    if slug in PROTECTED_SLUGS:
        req_markers = ['id="hub-back-link"', 'id="market-price-bar"', 'id="sec-scenarios"', 'svg-13f', 'svg-legend']
    else:
        req_markers = [
            'id="hub-back-link"', 'id="market-price-bar"', 'id="sec-segments"',
            'id="sec-catalysts"', 'id="sec-risks"', 'id="sec-13f"',
            'id="sec-scenarios"', 'id="dcf-heatmap"', 'id="sec-legend-audit"',
            'wrap-sankey', 'wrap-future-val', 'wrap-margins', 'wrap-peers', 'wrap-risks',
        ]
    for marker in req_markers + ["CHATBOT_WIDGET_START"]:
        if marker not in txt:
            errors.append(f"SECTION_ERR({slug}): missing {marker}")
    if slug in PROTECTED_SLUGS:
        has_sankey = ("ribbonPath" in txt) or ("Sankey" in txt)
        has_2030 = ("2030" in txt) and ("Định giá Ngược" in txt or "FY2030" in txt)
        if not has_sankey:
            errors.append(f"ORIG_SANKEY_ERR({slug}): missing Sankey module")
        if not has_2030:
            errors.append(f"ORIG_2030_ERR({slug}): missing 2030 Future Valuation module")
    if slug == "nvda" and "google doc" in txt.lower():
        errors.append("NVDA_GDOC_ERR: found 'Google Doc' in nvda/index.html")
    # Check static <svg> XML validity
    for idx, svg_s in enumerate(re.findall(r"<svg\b[^>]*>.*?</svg>", txt, flags=re.DOTALL)):
        try:
            ET.fromstring(svg_s)
        except Exception as e:
            errors.append(f"SVG_XML_ERR({slug}#{idx}): {e}")


def main():
    errors = []
    # Check JSON data files
    for p in sorted(RES_DIR.glob("*.json")):
        check_dashes(p.relative_to(ROOT), p.read_text(encoding="utf-8"), errors)
        check_research_json(p, errors)

    for jf in [PROGRESS_PATH, PRICES_PATH, ROOT / "data" / "chat_index.json", ROOT / "data" / "macro_matrix.json", ROOT / "data" / "valuation_screener.json", ROOT / "assets" / "chatbot.css", ROOT / "assets" / "chatbot.js"]:
        if jf.exists():
            check_dashes(jf.relative_to(ROOT), jf.read_text(encoding="utf-8"), errors)

    # Check Macro Matrix JSON & macro/index.html
    expected_stocks = json.loads(PROGRESS_PATH.read_text(encoding="utf-8")).get("total_unique_public", 145)
    mm_path = ROOT / "data" / "macro_matrix.json"
    if mm_path.exists():
        mm = json.loads(mm_path.read_text(encoding="utf-8"))
        if len(mm.get("scenarios") or []) != 11 or len(mm.get("stocks") or []) != expected_stocks:
            errors.append(f"MACRO_MATRIX_ERR: scenarios={len(mm.get('scenarios') or [])} stocks={len(mm.get('stocks') or [])} expected={expected_stocks}")
        inds = mm.get("indicators") or []
        if len(inds) != 8:
            errors.append(f"MACRO_INDICATORS_ERR: count={len(inds)}")
        for ind in inds:
            if len(ind.get("zones") or []) < 3 or not ind.get("cb_target") or not ind.get("rate_transmission") or not ind.get("pitfall"):
                errors.append(f"MACRO_IND_FIELDS_ERR({ind.get('id')})")
        for sc in mm.get("scenarios") or []:
            an = sc.get("analysis") or {}
            if (
                len(an.get("transmission") or []) < 3
                or len(an.get("regional_split") or []) < 2
                or len(an.get("counter_thesis") or []) < 3
                or len(an.get("watch_indicators") or []) < 3
            ):
                errors.append(f"MACRO_ANALYSIS_ERR({sc.get('id')})")
        for ms in mm.get("stocks") or []:
            if not ms.get("region"):
                errors.append(f"MACRO_REGION_ERR({ms.get('slug')})")
            for sc in mm.get("scenarios") or []:
                ent = (ms.get("scores") or {}).get(sc["id"])
                if (
                    not ent
                    or not isinstance(ent.get("score"), int)
                    or not (-3 <= ent["score"] <= 3)
                    or not ent.get("reason")
                    or not ent.get("caveat")
                ):
                    errors.append(f"MACRO_SCORE_ERR({ms.get('slug')}:{sc['id']})")
                    break

    macro_html_p = ROOT / "macro" / "index.html"
    if not macro_html_p.exists():
        errors.append("MISSING_HTML: macro/index.html")
    else:
        mtxt = macro_html_p.read_text(encoding="utf-8")
        check_dashes("macro/index.html", mtxt, errors)
        for req_m in ['id="hub-back-link"', 'CHATBOT_WIDGET_START', 'wrap-sector-impact', 'wrap-portfolio-stress', 'tvcp_my_portfolio', 'sc-deep-analysis', 'filter-region', 'tbl-neutral', 'tab-indicators', 'wrap-rate-meter', 'ind-sliders-grid', 'core_pce']:
            if req_m not in mtxt:
                errors.append(f"MACRO_HTML_ERR: missing {req_m}")
        for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com"]:
            if bad in mtxt.lower():
                errors.append(f"MACRO_CDN_ERR: found {bad}")

    # Check Hub HTML
    hub_path = ROOT / "index.html"
    if hub_path.exists():
        hub_txt = hub_path.read_text(encoding="utf-8")
        check_dashes("index.html", hub_txt, errors)
        if "CHATBOT_WIDGET_START" not in hub_txt:
            errors.append("HUB_CHATBOT_ERR: missing CHATBOT_WIDGET_START")
        for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com"]:
            if bad in hub_txt.lower():
                errors.append(f"HUB_CDN_ERR: found {bad}")

    # Check RRG Rotation JSON & HTML
    rrg_json_p = ROOT / "data" / "rrg_latest.json"
    if rrg_json_p.exists():
        rtxt = rrg_json_p.read_text(encoding="utf-8")
        check_dashes("data/rrg_latest.json", rtxt, errors)
        rj = json.loads(rtxt)
        if not rj.get("us") or not rj.get("nordic") or not rj.get("regime"):
            errors.append("RRG_JSON_ERR: missing us/nordic/regime")
    rrg_html_p = ROOT / "rotation" / "index.html"
    if rrg_html_p.exists():
        rhtxt = rrg_html_p.read_text(encoding="utf-8")
        check_dashes("rotation/index.html", rhtxt, errors)
        for req_r in ['id="hub-back-link"', 'CHATBOT_WIDGET_START', 'wrap-rrg', 'rrg-table-body', 'alloc-nav-input']:
            if req_r not in rhtxt:
                errors.append(f"RRG_HTML_ERR: missing {req_r}")
        for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com"]:
            if bad in rhtxt.lower():
                errors.append(f"RRG_CDN_ERR: found {bad}")

    # Check Rates & M2 JSON & HTML
    rates_json_p = ROOT / "data" / "rates_m2_dataset.json"
    if rates_json_p.exists():
        rt = rates_json_p.read_text(encoding="utf-8")
        check_dashes("data/rates_m2_dataset.json", rt, errors)
        rj2 = json.loads(rt)
        if len(rj2.get("series") or []) < 27 or not rj2.get("central_banks"):
            errors.append("RATES_JSON_ERR: incomplete series or central_banks")
    rates_html_p = ROOT / "rates" / "index.html"
    if rates_html_p.exists():
        rhtxt2 = rates_html_p.read_text(encoding="utf-8")
        check_dashes("rates/index.html", rhtxt2, errors)
        for req_k in ['id="hub-back-link"', 'CHATBOT_WIDGET_START', 'corr-matrix-wrap', 'btn-method-level', 'btn-rate-real']:
            if req_k not in rhtxt2:
                errors.append(f"RATES_HTML_ERR: missing {req_k}")
        for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com"]:
            if bad in rhtxt2.lower():
                errors.append(f"RATES_CDN_ERR: found {bad}")

    # Check Valuation Screener JSON & HTML
    val_json_p = ROOT / "data" / "valuation_screener.json"
    if not val_json_p.exists():
        errors.append("MISSING_JSON: data/valuation_screener.json")
    else:
        vj = json.loads(val_json_p.read_text(encoding="utf-8"))
        v_stocks = vj.get("stocks") or []
        if len(v_stocks) != expected_stocks:
            errors.append(f"VAL_JSON_ERR: stocks={len(v_stocks)} expected={expected_stocks}")
        for vs in v_stocks:
            if vs.get("tier") not in {"under", "fair", "over"}:
                errors.append(f"VAL_TIER_ERR({vs.get('slug')}): {vs.get('tier')}")
                break
    val_html_p = ROOT / "valuation" / "index.html"
    if not val_html_p.exists():
        errors.append("MISSING_HTML: valuation/index.html")
    else:
        vhtxt = val_html_p.read_text(encoding="utf-8")
        check_dashes("valuation/index.html", vhtxt, errors)
        for req_v in ['id="hub-back-link"', 'CHATBOT_WIDGET_START', 'wrap-val-scatter', 'wrap-sector-val', 'val-under-body', 'val-fair-body', 'val-over-body']:
            if req_v not in vhtxt:
                errors.append(f"VAL_HTML_ERR: missing {req_v}")
        for bad in ["cdn.jsdelivr", "unpkg.com", "cdnjs.cloudflare", "fonts.googleapis.com"]:
            if bad in vhtxt.lower():
                errors.append(f"VAL_CDN_ERR: found {bad}")

    # Check all completed pages (13 originals + research slugs)
    slugs = sorted(set(PROTECTED_SLUGS) | {p.stem for p in RES_DIR.glob("*.json") if (ROOT / p.stem / "index.html").exists()})
    for slug in slugs:
        p = ROOT / slug / "index.html"
        if not p.exists():
            errors.append(f"MISSING_HTML: {slug}/index.html")
        else:
            check_html(slug, p, errors)

    # Check Markdown reports
    for md in sorted(REPORTS_DIR.glob("*.md")):
        mtxt = md.read_text(encoding="utf-8")
        check_dashes(md.relative_to(ROOT), mtxt, errors)
        check_md_dollars(md.relative_to(ROOT), mtxt, errors)

    print(f"VALIDATE_SUMMARY checked_pages={len(slugs)} research_jsons={len(list(RES_DIR.glob('*.json')))} errors={len(errors)}")
    for e in errors[:30]:
        print(" -", e)
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
