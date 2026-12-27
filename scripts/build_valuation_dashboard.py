import html
import json
import math
import statistics
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CHAT_INDEX_PATH = ROOT / "data" / "chat_index.json"
PRICES_PATH = ROOT / "data" / "prices.json"
ORIG12_PATH = ROOT / "data" / "orig_12_nvda_metrics.json"
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
JSON_OUT = ROOT / "data" / "valuation_screener.json"
VAL_DIR = ROOT / "valuation"
VAL_DIR.mkdir(parents=True, exist_ok=True)
HTML_OUT = VAL_DIR / "index.html"

CET_TZ = ZoneInfo("Europe/Berlin")

PRESETS = {
    "standard": {"label": "Chuẩn 8 Huyền thoại", "under": 10.0, "over": -5.0},
    "graham": {"label": "Graham Khắt khe", "under": 15.0, "over": -5.0},
    "symmetric": {"label": "Đối xứng", "under": 10.0, "over": -10.0},
}


def sanitize(s):
    if s is None:
        return ""
    return str(s).replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def esc(s):
    return html.escape(sanitize(s), quote=True)


def market_bucket(yf_ticker):
    t = (yf_ticker or "").upper()
    if t.endswith((".ST", ".OL", ".CO", ".HE", ".DE", ".PA", ".MI", ".L", ".SW", ".AS")):
        return "eu"
    if t.endswith((".KS", ".TO", ".T")):
        return "other"
    return "us"


def fmt_vi(num, dec=2):
    s = f"{float(num):,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def round_opt(val, dec=2):
    if val is None:
        return None
    try:
        v = float(val)
        if not math.isfinite(v):
            return None
        return round(v, dec)
    except (TypeError, ValueError):
        return None


def classify(ev_upside, under_thr=10.0, over_thr=-5.0):
    if ev_upside >= under_thr:
        return "under"
    if ev_upside < over_thr:
        return "over"
    return "fair"


def compute_metrics(price, bear, base, bull, ev, w52_low, w52_high, score_avg, audit_flags):
    ev_upside = ((ev / price) - 1.0) * 100.0 if price and ev else 0.0
    base_upside = ((base / price) - 1.0) * 100.0 if price and base else 0.0
    downside_bear = ((bear / price) - 1.0) * 100.0 if price and bear else 0.0
    mos_pct = (1.0 - (price / ev)) * 100.0 if price and ev else 0.0
    rr_ratio = None
    if price and bear is not None and base is not None and price > bear and base > price:
        rr_ratio = (base - price) / (price - bear)
    w52_pos = None
    if price and w52_low is not None and w52_high is not None and w52_high > w52_low:
        w52_pos = max(0.0, min(100.0, ((price - w52_low) / (w52_high - w52_low)) * 100.0))
    tier = classify(ev_upside, PRESETS["standard"]["under"], PRESETS["standard"]["over"])
    flags = list(audit_flags or [])
    sc = float(score_avg or 0.0)
    is_deep_under = ev_upside >= 20.0
    is_gem = tier == "under" and sc >= 7.0
    is_trap_risk = tier == "under" and (sc < 6.0 or "neg_fcf" in flags)
    return {
        "ev_upside": round(ev_upside, 2),
        "base_upside": round(base_upside, 2),
        "downside_bear": round(downside_bear, 2),
        "mos_pct": round(mos_pct, 2),
        "rr_ratio": round_opt(rr_ratio, 2),
        "w52_pos": round_opt(w52_pos, 1),
        "tier": tier,
        "is_deep_under": is_deep_under,
        "is_gem": is_gem,
        "is_trap_risk": is_trap_risk,
    }


def build_dataset():
    ci = json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8"))
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8")) if PRICES_PATH.exists() else {"fetchedAtCET": "", "quotes": {}}
    orig12 = json.loads(ORIG12_PATH.read_text(encoding="utf-8")) if ORIG12_PATH.exists() else {}
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8")) if PROGRESS_PATH.exists() else {}
    quotes = prices.get("quotes") or {}

    stocks_out = []
    for s in ci.get("stocks", []):
        slug = s["slug"]
        q = quotes.get(slug) or {}
        price = q.get("price") if q.get("price") is not None else s.get("price")
        if price is None or float(price) <= 0:
            raise ValueError(f"Invalid price for {slug}: {price}")
        price = float(price)
        bear = float(s["bear"]) if s.get("bear") is not None else None
        base = float(s["base"]) if s.get("base") is not None else None
        bull = float(s["bull"]) if s.get("bull") is not None else None
        ev = float(s["ev"]) if s.get("ev") is not None else None
        if None in (bear, base, bull, ev):
            raise ValueError(f"Missing scenario price for {slug}")

        w52_low = q.get("week52Low") if q.get("week52Low") is not None else s.get("w52_low")
        w52_high = q.get("week52High") if q.get("week52High") is not None else s.get("w52_high")
        chg_pct = q.get("changePct") if q.get("changePct") is not None else s.get("change_pct")

        rev_growth = s.get("rev_growth")
        ebit_margin = s.get("ebit_margin")
        if s.get("is_original") and slug in orig12:
            o = orig12[slug]
            if rev_growth is None and o.get("rev_growth_pct") is not None:
                rev_growth = float(o["rev_growth_pct"]) / 100.0
            if ebit_margin is None and o.get("ebit_margin_pct") is not None:
                ebit_margin = float(o["ebit_margin_pct"]) / 100.0

        score_avg = round(float(s.get("score_avg") or 0.0), 1)
        audit_flags = [sanitize(f) for f in (s.get("audit_flags") or [])]
        metrics = compute_metrics(price, bear, base, bull, ev, w52_low, w52_high, score_avg, audit_flags)

        stocks_out.append({
            "slug": slug,
            "symbol": sanitize(s.get("symbol") or slug.upper()),
            "yf_ticker": sanitize(s.get("yf_ticker") or ""),
            "name": sanitize(s.get("name") or ""),
            "category": sanitize(s.get("category") or "Khác"),
            "sub_sector": sanitize(s.get("sub_sector") or ""),
            "lynch_type": sanitize(s.get("lynch_type") or ""),
            "exchange": sanitize(q.get("exchange") or s.get("exchange") or ""),
            "market": market_bucket(s.get("yf_ticker") or ""),
            "currency": sanitize(s.get("currency") or "USD"),
            "is_original": bool(s.get("is_original")),
            "price": round(price, 4),
            "change_pct": round_opt(chg_pct, 2),
            "w52_low": round_opt(w52_low, 4),
            "w52_high": round_opt(w52_high, 4),
            "bear": round(bear, 4),
            "base": round(base, 4),
            "bull": round(bull, 4),
            "bear_prob": int(s.get("bear_prob") or 25),
            "base_prob": int(s.get("base_prob") or 50),
            "bull_prob": int(s.get("bull_prob") or 25),
            "ev": round(ev, 4),
            "ev_upside": metrics["ev_upside"],
            "base_upside": metrics["base_upside"],
            "downside_bear": metrics["downside_bear"],
            "mos_pct": metrics["mos_pct"],
            "rr_ratio": metrics["rr_ratio"],
            "w52_pos": metrics["w52_pos"],
            "pe_trail": round_opt(s.get("pe_trail"), 2),
            "pe_fwd": round_opt(s.get("pe_fwd"), 2),
            "pb": round_opt(s.get("pb"), 2),
            "ev_ebitda": round_opt(s.get("ev_ebitda"), 2),
            "roe": round_opt(s.get("roe"), 4),
            "rev_growth": round_opt(rev_growth, 4),
            "ebit_margin": round_opt(ebit_margin, 4),
            "div_yield": round_opt(s.get("div_yield"), 2),
            "target_mean": round_opt(s.get("target_mean"), 2),
            "score_avg": score_avg,
            "audit_flags": audit_flags,
            "tier": metrics["tier"],
            "is_deep_under": metrics["is_deep_under"],
            "is_gem": metrics["is_gem"],
            "is_trap_risk": metrics["is_trap_risk"],
            "buy_zone": sanitize(s.get("buy_zone") or ""),
            "hold_zone": sanitize(s.get("hold_zone") or ""),
            "trim_zone": sanitize(s.get("trim_zone") or ""),
        })

    stocks_out.sort(key=lambda x: x["ev_upside"], reverse=True)

    counts = {
        "total": len(stocks_out),
        "under": sum(1 for x in stocks_out if x["tier"] == "under"),
        "deep_under": sum(1 for x in stocks_out if x["is_deep_under"]),
        "gems": sum(1 for x in stocks_out if x["is_gem"]),
        "trap_risk": sum(1 for x in stocks_out if x["is_trap_risk"]),
        "fair": sum(1 for x in stocks_out if x["tier"] == "fair"),
        "over": sum(1 for x in stocks_out if x["tier"] == "over"),
    }

    ev_list = [x["ev_upside"] for x in stocks_out]
    over_list = [x["ev_upside"] for x in stocks_out if x["tier"] == "over"]
    under_list = [x["ev_upside"] for x in stocks_out if x["tier"] == "under"]
    median_ev_upside = round(statistics.median(ev_list), 2) if ev_list else 0.0
    avg_over_downside = round(sum(over_list) / len(over_list), 2) if over_list else 0.0
    avg_under_upside = round(sum(under_list) / len(under_list), 2) if under_list else 0.0

    sector_map = {}
    for x in stocks_out:
        cat = x["category"]
        if cat not in sector_map:
            sector_map[cat] = {"category": cat, "total": 0, "under": 0, "fair": 0, "over": 0, "sum_ev": 0.0}
        b = sector_map[cat]
        b["total"] += 1
        b[x["tier"]] += 1
        b["sum_ev"] += x["ev_upside"]

    sector_breakdown = []
    for cat, b in sector_map.items():
        sector_breakdown.append({
            "category": cat,
            "total": b["total"],
            "under": b["under"],
            "fair": b["fair"],
            "over": b["over"],
            "avg_ev_upside": round(b["sum_ev"] / b["total"], 2) if b["total"] else 0.0,
        })
    sector_breakdown.sort(key=lambda x: x["avg_ev_upside"], reverse=True)

    now_cet = datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET")
    dataset = {
        "generated_at_cet": now_cet,
        "prices_at_cet": sanitize(prices.get("fetchedAtCET") or ci.get("generated_at_cet") or now_cet),
        "default_preset": "standard",
        "presets": PRESETS,
        "expected_total": progress.get("total_unique_public", len(stocks_out)),
        "counts": counts,
        "median_ev_upside": median_ev_upside,
        "avg_under_upside": avg_under_upside,
        "avg_over_downside": avg_over_downside,
        "sector_breakdown": sector_breakdown,
        "stocks": stocks_out,
    }
    return dataset


def render_html(dataset):
    data_json = json.dumps(dataset, ensure_ascii=False).replace("</", "<\\/")
    cnt = dataset["counts"]
    prices_at = esc(dataset["prices_at_cet"])
    total = cnt["total"]

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <title>Bảng Định giá Undervalued / Fair Value / Overvalued ({total} Mã Cổ phiếu)</title>
  <style>
    :root {{
      --bg-page: #f8fafc;
      --bg-card: #ffffff;
      --bg-subtle: #f1f5f9;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --fg: #0f172a;
      --muted: #475569;
      --primary: #1d4ed8;
      --primary-soft: rgba(29, 78, 216, 0.10);
      --success: #059669;
      --success-soft: rgba(5, 150, 105, 0.12);
      --error: #dc2626;
      --error-soft: rgba(220, 38, 38, 0.12);
      --warning: #b45309;
      --warning-soft: rgba(180, 83, 9, 0.12);
      --purple: #7c3aed;
      --purple-soft: rgba(124, 58, 237, 0.12);
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
    }}
    html.dark {{
      color-scheme: dark;
      --bg-page: #020617;
      --bg-card: #0f172a;
      --bg-subtle: #1e293b;
      --border: #1e293b;
      --border-strong: #334155;
      --fg: #f8fafc;
      --muted: #94a3b8;
      --primary: #3b82f6;
      --primary-soft: rgba(59, 130, 246, 0.16);
      --success: #10b981;
      --success-soft: rgba(16, 185, 129, 0.14);
      --error: #ef4444;
      --error-soft: rgba(239, 68, 68, 0.14);
      --warning: #f59e0b;
      --warning-soft: rgba(245, 158, 11, 0.14);
      --purple: #a78bfa;
      --purple-soft: rgba(167, 139, 250, 0.14);
      --shadow: 0 1px 4px rgba(0, 0, 0, 0.45);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg-page);
      color: var(--fg);
      line-height: 1.5;
      font-size: 14px;
    }}
    a {{ color: inherit; text-decoration: none; }}
    .topbar {{
      position: sticky;
      top: 0;
      z-index: 40;
      background: var(--bg-card);
      border-bottom: 1px solid var(--border);
      box-shadow: var(--shadow);
    }}
    .topbar-inner {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 10px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .brand-badge {{
      display: inline-block;
      padding: 4px 10px;
      border-radius: 7px;
      font-size: 11.5px;
      font-weight: 800;
      background: linear-gradient(135deg, #059669, #0284c7);
      color: #ffffff;
    }}
    .brand-title {{ font-weight: 700; font-size: 15px; }}
    .top-actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .btn {{
      border: 1px solid var(--border-strong);
      background: var(--bg-card);
      color: var(--fg);
      padding: 6px 11px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }}
    .btn:hover {{ background: var(--bg-subtle); }}
    .btn-primary {{ background: var(--primary); border-color: var(--primary); color: #ffffff; }}
    .btn-primary:hover {{ opacity: 0.92; background: var(--primary); }}
    .btn-back {{ background: var(--primary-soft); color: var(--primary); border-color: var(--primary); font-weight: 700; }}
    .chip {{
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--muted);
    }}
    .status-dot {{
      display: inline-block;
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--success);
      margin-right: 5px;
    }}
    .container {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 20px 18px 64px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    .card {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      box-shadow: var(--shadow);
    }}
    .hero h1 {{ margin: 0 0 6px; font-size: clamp(20px, 2.3vw, 27px); letter-spacing: -0.02em; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 13.5px; }}
    .sync-bar {{
      margin-top: 12px;
      padding: 10px 12px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 10px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font-size: 12.5px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
    }}
    @media (max-width: 900px) {{
      .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 520px) {{
      .kpi-grid {{ grid-template-columns: 1fr; }}
    }}
    .kpi-card {{
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 14px 16px;
      cursor: pointer;
      transition: transform 0.12s ease, border-color 0.12s ease;
      border-left: 4px solid var(--border-strong);
      text-align: left;
    }}
    .kpi-card:hover {{ transform: translateY(-1px); border-color: var(--primary); }}
    .kpi-card.active {{ outline: 2px solid var(--primary); outline-offset: 1px; }}
    .kpi-card.kpi-under {{ border-left-color: var(--success); }}
    .kpi-card.kpi-fair {{ border-left-color: var(--primary); }}
    .kpi-card.kpi-over {{ border-left-color: var(--error); }}
    .kpi-label {{ font-size: 12px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
    .kpi-val {{ font-size: 28px; font-weight: 800; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }}
    .kpi-sub {{ font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }}
    .text-under {{ color: var(--success); }}
    .text-fair {{ color: var(--primary); }}
    .text-over {{ color: var(--error); }}
    .text-warn {{ color: var(--warning); }}

    .charts-grid {{
      display: grid;
      grid-template-columns: 1.25fr 1fr;
      gap: 16px;
    }}
    @media (max-width: 1060px) {{
      .charts-grid {{ grid-template-columns: 1fr; }}
    }}
    .chart-head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .chart-head h2 {{ margin: 0; font-size: 15.5px; }}
    .chart-head p {{ margin: 2px 0 0; font-size: 12px; color: var(--muted); }}
    .svg-wrap {{ width: 100%; overflow-x: auto; }}
    .svg-wrap svg {{ display: block; width: 100%; height: auto; }}

    .controls-grid {{
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .ctrl-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }}
    .ctrl-input, .ctrl-select {{
      padding: 7px 11px;
      border-radius: 8px;
      border: 1px solid var(--border-strong);
      background: var(--bg-page);
      color: var(--fg);
      font-size: 13px;
      font-weight: 500;
    }}
    .ctrl-input {{ flex: 1 1 250px; min-width: 210px; }}
    .ctrl-select {{ font-weight: 600; cursor: pointer; }}
    .pill-btn {{
      border: 1px solid var(--border-strong);
      background: var(--bg-subtle);
      color: var(--fg);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }}
    .pill-btn.active {{
      background: var(--primary);
      border-color: var(--primary);
      color: #ffffff;
    }}
    .pill-btn.gem.active {{ background: var(--success); border-color: var(--success); }}
    .pill-btn.trap.active {{ background: var(--warning); border-color: var(--warning); color: #0b1120; }}

    .tier-section {{ display: flex; flex-direction: column; gap: 10px; }}
    .tier-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      padding-bottom: 8px;
      border-bottom: 2px solid var(--border);
    }}
    .tier-head.under {{ border-bottom-color: var(--success); }}
    .tier-head.fair {{ border-bottom-color: var(--primary); }}
    .tier-head.over {{ border-bottom-color: var(--error); }}
    .tier-head h2 {{ margin: 0; font-size: 17px; display: flex; align-items: center; gap: 8px; }}
    .tier-count {{
      font-size: 12px;
      padding: 2px 9px;
      border-radius: 999px;
      font-weight: 800;
    }}
    .tier-count.under {{ background: var(--success-soft); color: var(--success); }}
    .tier-count.fair {{ background: var(--primary-soft); color: var(--primary); }}
    .tier-count.over {{ background: var(--error-soft); color: var(--error); }}
    .tier-desc {{ font-size: 12px; color: var(--muted); }}

    .table-wrap {{
      width: 100%;
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12.6px;
      min-width: 1060px;
    }}
    thead th {{
      background: var(--bg-subtle);
      color: var(--muted);
      font-weight: 700;
      text-align: left;
      padding: 9px 10px;
      border-bottom: 1px solid var(--border-strong);
      white-space: nowrap;
      user-select: none;
    }}
    thead th.sortable {{ cursor: pointer; }}
    thead th.sortable:hover {{ color: var(--fg); }}
    thead th.num, tbody td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    tbody td {{
      padding: 8px 10px;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }}
    tbody tr:last-child td {{ border-bottom: none; }}
    tbody tr:hover {{ background: var(--bg-subtle); }}
    .sym-link {{ font-weight: 800; color: var(--primary); font-size: 13.5px; }}
    .sym-link:hover {{ text-decoration: underline; }}
    .sub-name {{ font-size: 11.3px; color: var(--muted); max-width: 240px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
    .mini-badges {{ display: flex; flex-wrap: wrap; gap: 4px; margin-top: 3px; }}
    .badge-sm {{
      font-size: 10px;
      font-weight: 700;
      padding: 1px 6px;
      border-radius: 5px;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--muted);
    }}
    .badge-gem {{ background: var(--success-soft); color: var(--success); border-color: rgba(16, 185, 129, 0.35); }}
    .badge-deep {{ background: #059669; color: #ffffff; border-color: #059669; }}
    .badge-trap {{ background: var(--warning-soft); color: var(--warning); border-color: rgba(245, 158, 11, 0.45); }}
    .badge-over {{ background: var(--error-soft); color: var(--error); border-color: rgba(239, 68, 68, 0.35); }}
    .badge-fair {{ background: var(--primary-soft); color: var(--primary); border-color: rgba(59, 130, 246, 0.35); }}
    .badge-under {{ background: var(--success-soft); color: var(--success); border-color: rgba(16, 185, 129, 0.35); }}
    .badge-flag {{ background: var(--purple-soft); color: var(--purple); border-color: transparent; }}
    .w52-bar {{
      width: 78px;
      height: 5px;
      border-radius: 999px;
      background: var(--border-strong);
      position: relative;
      margin: 3px 0 0 auto;
    }}
    .w52-dot {{
      position: absolute;
      top: -2px;
      width: 9px;
      height: 9px;
      border-radius: 999px;
      background: var(--primary);
      border: 1.5px solid var(--bg-card);
      transform: translateX(-50%);
    }}
    .chg-sm {{ font-size: 11px; font-weight: 700; }}
    .empty-row {{ text-align: center; padding: 18px !important; color: var(--muted); font-style: italic; }}

    .methodology-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-top: 10px;
    }}
    @media (max-width: 900px) {{
      .methodology-grid {{ grid-template-columns: 1fr; }}
    }}
    .method-box {{
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      font-size: 12.6px;
    }}
    .method-box h3 {{ margin: 0 0 6px; font-size: 13.5px; }}
    .method-box ul {{ margin: 0; padding-left: 18px; }}
    .method-box li {{ margin-bottom: 4px; }}

    #val-tooltip {{
      position: fixed;
      z-index: 999;
      pointer-events: none;
      background: var(--bg-card);
      border: 1px solid var(--border-strong);
      border-radius: 9px;
      padding: 9px 12px;
      box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
      font-size: 12px;
      color: var(--fg);
      max-width: 300px;
      display: none;
      line-height: 1.45;
    }}
    .hidden {{ display: none !important; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <a id="hub-back-link" class="btn btn-back" href="../index.html">&lt;- Hub Chính</a>
        <span class="brand-badge">VALUATION SCREENER</span>
        <span class="brand-title">Bảng Quét Định giá Under / Fair / Overvalue ({total} Mã)</span>
      </div>
      <div class="top-actions">
        <a class="btn" href="../macro/index.html">Vĩ mô</a>
        <a class="btn" href="../rotation/index.html">Sector RRG</a>
        <a class="btn" href="../rates/index.html">Lãi suất &amp; M2</a>
        <span class="chip" id="auto-sync-badge">Tự làm mới: 15:00</span>
        <button class="btn" id="btn-manual-refresh" type="button">Làm mới</button>
        <button class="btn" id="theme-toggle" type="button">Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="card hero">
      <h1>Quét Định giá Toàn Danh mục: Undervalued - Fair Value - Overvalued</h1>
      <p>
        Phân loại tự động toàn bộ <strong>{total} doanh nghiệp niêm yết</strong> theo chênh lệch giữa <strong>thị giá trực tiếp</strong> và <strong>Giá trị Kỳ vọng có trọng số 12 tháng (Bear/Base/Bull EV)</strong>, kết hợp Biên an toàn (MoS %), Tỷ lệ Lợi nhuận/Rủi ro (R/R), Forward P/E và Điểm chất lượng 8 Huyền thoại.
      </p>
      <div class="sync-bar">
        <span><span class="status-dot"></span><strong>Cập nhật giá thị trường:</strong> <span id="sync-time">{prices_at}</span> · Ngưỡng hiện tại: <strong id="preset-label-live">Under &gt;= +10% | Fair -5%..+10% | Over &lt; -5%</strong></span>
        <span style="color:var(--muted);">Nguồn: Yahoo Finance + Mô hình 12T Bear/Base/Bull · Bấm vào mã cổ phiếu để mở báo cáo chi tiết</span>
      </div>
    </section>

    <section class="kpi-grid" id="kpi-grid">
      <button type="button" class="kpi-card active" data-jump="all" id="kpi-total">
        <div class="kpi-label">Tổng Danh mục Quét</div>
        <div class="kpi-val" id="kpi-total-val">{total}</div>
        <div class="kpi-sub" id="kpi-total-sub">Trung vị EV Upside: --</div>
      </button>
      <button type="button" class="kpi-card kpi-under" data-jump="under" id="kpi-under">
        <div class="kpi-label text-under">Undervalued (Định giá Thấp)</div>
        <div class="kpi-val text-under" id="kpi-under-val">{cnt['under']}</div>
        <div class="kpi-sub" id="kpi-under-sub">--</div>
      </button>
      <button type="button" class="kpi-card kpi-fair" data-jump="fair" id="kpi-fair">
        <div class="kpi-label text-fair">Fair Value (Hợp lý)</div>
        <div class="kpi-val text-fair" id="kpi-fair-val">{cnt['fair']}</div>
        <div class="kpi-sub" id="kpi-fair-sub">--</div>
      </button>
      <button type="button" class="kpi-card kpi-over" data-jump="over" id="kpi-over">
        <div class="kpi-label text-over">Overvalued (Định giá Cao)</div>
        <div class="kpi-val text-over" id="kpi-over-val">{cnt['over']}</div>
        <div class="kpi-sub" id="kpi-over-sub">--</div>
      </button>
    </section>

    <section class="charts-grid">
      <div class="card">
        <div class="chart-head">
          <div>
            <h2>Ma trận Chất lượng vs. Định giá (Buffett Matrix)</h2>
            <p>Trục X: EV Upside (%) · Trục Y: Điểm 8 Huyền thoại (/10) · Di chuột xem chi tiết, bấm chấm để mở báo cáo</p>
          </div>
          <span class="chip" id="scatter-count-chip">{total} mã</span>
        </div>
        <div class="svg-wrap" id="wrap-val-scatter"></div>
      </div>

      <div class="card">
        <div class="chart-head">
          <div>
            <h2>Phân bổ Under / Fair / Over theo Ngành</h2>
            <p>Tỷ trọng % mỗi nhóm định giá &amp; EV Upside trung bình · Bấm dòng ngành để lọc bảng</p>
          </div>
          <span class="chip" id="sector-reset-chip" style="cursor:pointer;">Tất cả ngành</span>
        </div>
        <div class="svg-wrap" id="wrap-sector-val"></div>
      </div>
    </section>

    <section class="card controls-grid">
      <div class="ctrl-row">
        <input id="val-search" class="ctrl-input" type="search" placeholder="Tìm mã, tên công ty, ngành, sub-sector, Lynch type (VD: NVDA, LRCX, Bank, Turnaround)..." />
        <select id="preset-select" class="ctrl-select" title="Chọn ngưỡng phân loại">
          <option value="standard">Chuẩn 8 Huyền thoại: Under &gt;= +10% | Fair -5%..+10% | Over &lt; -5%</option>
          <option value="graham">Graham Khắt khe: Under &gt;= +15% | Fair -5%..+15% | Over &lt; -5%</option>
          <option value="symmetric">Đối xứng: Under &gt;= +10% | Fair -10%..+10% | Over &lt; -10%</option>
        </select>
        <select id="val-sector" class="ctrl-select"></select>
        <select id="val-lynch" class="ctrl-select"></select>
        <button id="btn-export-csv" class="btn btn-primary" type="button">Xuất CSV</button>
      </div>
      <div class="ctrl-row">
        <button class="pill-btn active" data-mkt="all" type="button">Tất cả Thị trường</button>
        <button class="pill-btn" data-mkt="us" type="button">Mỹ</button>
        <button class="pill-btn" data-mkt="eu" type="button">Bắc Âu &amp; Châu Âu</button>
        <button class="pill-btn" data-mkt="other" type="button">Châu Á / Canada</button>
        <span style="width:1px;height:18px;background:var(--border-strong);margin:0 2px;"></span>
        <button class="pill-btn active" data-qual="all" type="button">Tất cả Chất lượng</button>
        <button class="pill-btn gem" data-qual="gem" type="button">Quality Gems (Rẻ &amp; &gt;=7,0đ)</button>
        <button class="pill-btn trap" data-qual="trap" type="button">Cảnh báo Trap (Rẻ &amp; &lt;6,0đ/FCF âm)</button>
        <span style="margin-left:auto;display:inline-flex;gap:6px;flex-wrap:wrap;align-items:center;">
          <button class="pill-btn active" id="view-split" type="button">3 Bảng Tách biệt</button>
          <button class="pill-btn" id="view-all" type="button">Bảng Tổng hợp</button>
          <span class="chip" id="vis-count-chip">Hiển thị: {total} mã</span>
        </span>
      </div>
    </section>

    <div id="split-view-wrap" style="display:flex;flex-direction:column;gap:18px;">
      <section class="card tier-section" id="sec-under">
        <div class="tier-head under">
          <h2>Undervalued - Định giá Thấp <span class="tier-count under" id="hdr-under-cnt">0 mã</span></h2>
          <span class="tier-desc" id="hdr-under-desc">EV Upside đạt chuẩn biên an toàn mua vào (Deep Value &gt;= +20%)</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mã &amp; Doanh nghiệp</th>
                <th>Ngành</th>
                <th class="num">Thị giá &amp; 52W</th>
                <th class="num">Bear / Base / Bull</th>
                <th class="num">EV &amp; Upside</th>
                <th class="num">Base Upside</th>
                <th class="num">MoS % / R:R</th>
                <th class="num">Fwd P/E</th>
                <th class="num">Điểm 8HT</th>
                <th>Phân loại &amp; Cảnh báo</th>
              </tr>
            </thead>
            <tbody id="val-under-body"></tbody>
          </table>
        </div>
      </section>

      <section class="card tier-section" id="sec-fair">
        <div class="tier-head fair">
          <h2>Fair Value - Định giá Hợp lý <span class="tier-count fair" id="hdr-fair-cnt">0 mã</span></h2>
          <span class="tier-desc" id="hdr-fair-desc">Thị giá sát vùng giá trị kỳ vọng 12 tháng, phù hợp nắm giữ hoặc chờ điểm mua tốt hơn</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mã &amp; Doanh nghiệp</th>
                <th>Ngành</th>
                <th class="num">Thị giá &amp; 52W</th>
                <th class="num">Bear / Base / Bull</th>
                <th class="num">EV &amp; Upside</th>
                <th class="num">Base Upside</th>
                <th class="num">MoS % / R:R</th>
                <th class="num">Fwd P/E</th>
                <th class="num">Điểm 8HT</th>
                <th>Phân loại &amp; Cảnh báo</th>
              </tr>
            </thead>
            <tbody id="val-fair-body"></tbody>
          </table>
        </div>
      </section>

      <section class="card tier-section" id="sec-over">
        <div class="tier-head over">
          <h2>Overvalued - Định giá Cao <span class="tier-count over" id="hdr-over-cnt">0 mã</span></h2>
          <span class="tier-desc" id="hdr-over-desc">Thị giá vượt giá trị kỳ vọng 12 tháng, biên an toàn âm, ưu tiên thận trọng hoặc chốt lời</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Mã &amp; Doanh nghiệp</th>
                <th>Ngành</th>
                <th class="num">Thị giá &amp; 52W</th>
                <th class="num">Bear / Base / Bull</th>
                <th class="num">EV &amp; Upside</th>
                <th class="num">Base Upside</th>
                <th class="num">MoS % / R:R</th>
                <th class="num">Fwd P/E</th>
                <th class="num">Điểm 8HT</th>
                <th>Phân loại &amp; Cảnh báo</th>
              </tr>
            </thead>
            <tbody id="val-over-body"></tbody>
          </table>
        </div>
      </section>
    </div>

    <section class="card tier-section hidden" id="all-view-wrap">
      <div class="tier-head">
        <h2>Bảng Tổng hợp Toàn bộ Danh mục <span class="tier-count fair" id="hdr-all-cnt">0 mã</span></h2>
        <span class="tier-desc">Bấm vào tiêu đề cột để sắp xếp tăng/giảm</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="sortable" data-sort="symbol">Mã &amp; Doanh nghiệp</th>
              <th class="sortable" data-sort="category">Ngành</th>
              <th class="num sortable" data-sort="price">Thị giá &amp; 52W</th>
              <th class="num">Bear / Base / Bull</th>
              <th class="num sortable" data-sort="ev_upside">EV &amp; Upside</th>
              <th class="num sortable" data-sort="base_upside">Base Upside</th>
              <th class="num sortable" data-sort="mos_pct">MoS % / R:R</th>
              <th class="num sortable" data-sort="pe_fwd">Fwd P/E</th>
              <th class="num sortable" data-sort="score_avg">Điểm 8HT</th>
              <th>Phân loại &amp; Cảnh báo</th>
            </tr>
          </thead>
          <tbody id="val-all-body"></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2 style="margin:0 0 4px;font-size:16px;">Phương pháp Luận &amp; Phản đề Charlie Munger (Tách bạch 3 Lớp Thông tin)</h2>
      <div class="methodology-grid">
        <div class="method-box">
          <h3>1. Sự thật &amp; Dữ liệu Đầu vào (Facts)</h3>
          <ul>
            <li>Thị giá, biên độ 52 tuần và biến động ngày lấy trực tiếp từ Yahoo Finance (<code>data/prices.json</code>, tự làm mới 15 phút).</li>
            <li>Forward P/E, Trailing P/E, P/B, ROE, FCF và cờ kiểm toán lấy nguyên bản từ dữ liệu nghiên cứu; chỉ số khuyết hiển thị <code>-</code> (không nội suy).</li>
            <li>Đơn vị tiền tệ hiển thị theo đúng sàn niêm yết gốc (<code>USD</code>, <code>SEK</code>, <code>NOK</code>, <code>EUR</code>, <code>DKK</code>, <code>CHF</code>, <code>GBP</code>, <code>GBp</code>, <code>JPY</code>, <code>KRW</code>, <code>CAD</code>).</li>
          </ul>
        </div>
        <div class="method-box">
          <h3>2. Giả định Mô hình (Assumptions)</h3>
          <ul>
            <li>Giá trị kỳ vọng <code>EV = pBear*Bear + pBase*Base + pBull*Bull</code> phản ánh kịch bản 12 tháng của từng báo cáo.</li>
            <li><code>MoS % = (1 - Price / EV) * 100</code>; <code>R:R = (Base - Price) / (Price - Bear)</code> khi <code>Bear &lt; Price &lt; Base</code>.</li>
            <li>Bạn có thể đổi giữa 3 bộ ngưỡng: <strong>Chuẩn 8HT</strong> (<code>+10% / -5%</code>), <strong>Graham Khắt khe</strong> (<code>+15% / -5%</code>) và <strong>Đối xứng</strong> (<code>+10% / -10%</code>).</li>
          </ul>
        </div>
        <div class="method-box">
          <h3>3. Phản đề &amp; Điều kiện Bác bỏ (Counter-thesis)</h3>
          <ul>
            <li><strong>Bẫy P/E chu kỳ &amp; Bẫy giá trị:</strong> Cổ phiếu có EV Upside cao nhưng <code>score_avg &lt; 6,0</code> hoặc dính cờ <code>neg_fcf</code> được gắn nhãn <strong>Trap?</strong>.</li>
            <li><strong>Độ trễ giá mục tiêu (<code>price_drift</code>):</strong> Khi cổ phiếu tăng/giảm mạnh vì tin mới (KQKD, pháp lý, IPO), mục tiêu 12T cũ có thể chưa kịp phản ánh thực tế.</li>
            <li>Luôn mở báo cáo chi tiết của từng mã để đọc phần Rủi ro, Scuttlebutt và Lý do KHÔNG NÊN MUA trước khi ra quyết định.</li>
          </ul>
        </div>
      </div>
    </section>
  </main>

  <div id="val-tooltip"></div>

  <script id="valuation-snapshot-data" type="application/json">{data_json}</script>
  <script>
    (function () {{
      try {{
        if (localStorage.getItem("tvcp_theme") === "light") {{
          document.documentElement.classList.remove("dark");
        }}
      }} catch (e) {{}}

      var SNAP = JSON.parse(document.getElementById("valuation-snapshot-data").textContent || "{{}}");
      var PRESETS = SNAP.presets || {{
        standard: {{ label: "Chuẩn 8 Huyền thoại", under: 10.0, over: -5.0 }},
        graham: {{ label: "Graham Khắt khe", under: 15.0, over: -5.0 }},
        symmetric: {{ label: "Đối xứng", under: 10.0, over: -10.0 }}
      }};
      var STOCKS = (SNAP.stocks || []).map(function (s) {{ return Object.assign({{}}, s); }});
      var state = {{
        preset: "standard",
        market: "all",
        sector: "all",
        lynch: "all",
        qual: "all",
        jump: "all",
        view: "split",
        search: "",
        sortKey: "ev_upside",
        sortDir: "desc"
      }};

      function fmtVi(n, dec) {{
        return Number(n).toLocaleString("vi-VN", {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
      }}
      function fmtMoney(val, cur) {{
        if (val == null || isNaN(val)) return "-";
        var n = Number(val);
        var av = Math.abs(n);
        var dec = (cur === "KRW" || cur === "JPY") ? 0 : (cur === "GBp" ? (av >= 100 ? 1 : 2) : (av >= 1 ? 2 : 3));
        var absStr = fmtVi(av, dec);
        var sg = n < 0 ? "-" : "";
        if (cur === "USD") return sg + "$" + absStr;
        if (cur === "EUR") return sg + "€" + absStr;
        if (cur === "GBP") return sg + "£" + absStr;
        return sg + absStr + " " + cur;
      }}
      function fmtMoneyCompact(val, cur) {{
        if (val == null || isNaN(val)) return "-";
        var n = Number(val);
        var av = Math.abs(n);
        var dec = (cur === "KRW" || cur === "JPY") ? 0 : (av >= 100 ? 0 : (av >= 1 ? 1 : 2));
        var absStr = fmtVi(av, dec);
        var sg = n < 0 ? "-" : "";
        if (cur === "USD") return sg + "$" + absStr;
        if (cur === "EUR") return sg + "€" + absStr;
        if (cur === "GBP") return sg + "£" + absStr;
        return sg + absStr;
      }}
      function fmtPct(val, dec) {{
        if (val == null || isNaN(val)) return "-";
        var n = Number(val);
        return (n > 0 ? "+" : (n < 0 ? "-" : "")) + fmtVi(Math.abs(n), dec == null ? 1 : dec) + "%";
      }}
      function escHtml(str) {{
        return String(str == null ? "" : str)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      }}

      function recalcStock(s) {{
        var p = Number(s.price);
        var ev = Number(s.ev);
        var ba = Number(s.base);
        var be = Number(s.bear);
        var pr = PRESETS[state.preset] || PRESETS.standard;
        s.ev_upside = (p > 0 && ev > 0) ? ((ev / p) - 1) * 100 : 0;
        s.base_upside = (p > 0 && ba > 0) ? ((ba / p) - 1) * 100 : 0;
        s.downside_bear = (p > 0 && be > 0) ? ((be / p) - 1) * 100 : 0;
        s.mos_pct = (p > 0 && ev > 0) ? (1 - (p / ev)) * 100 : 0;
        s.rr_ratio = (p > be && ba > p) ? ((ba - p) / (p - be)) : null;
        if (s.w52_low != null && s.w52_high != null && s.w52_high > s.w52_low) {{
          s.w52_pos = Math.max(0, Math.min(100, ((p - s.w52_low) / (s.w52_high - s.w52_low)) * 100));
        }} else {{
          s.w52_pos = null;
        }}
        if (s.ev_upside >= pr.under) s.tier = "under";
        else if (s.ev_upside < pr.over) s.tier = "over";
        else s.tier = "fair";
        s.is_deep_under = s.ev_upside >= Math.max(20, pr.under + 10);
        s.is_gem = (s.tier === "under" && Number(s.score_avg || 0) >= 7.0);
        var flags = s.audit_flags || [];
        s.is_trap_risk = (s.tier === "under" && (Number(s.score_avg || 0) < 6.0 || flags.indexOf("neg_fcf") !== -1));
      }}

      function recalcAll() {{
        STOCKS.forEach(recalcStock);
      }}

      function populateDropdowns() {{
        var secEl = document.getElementById("val-sector");
        var lynEl = document.getElementById("val-lynch");
        var secs = {{}};
        var lyns = {{}};
        STOCKS.forEach(function (s) {{
          secs[s.category] = (secs[s.category] || 0) + 1;
          var lt = s.lynch_type || "Khác";
          lyns[lt] = (lyns[lt] || 0) + 1;
        }});
        var secOpts = ['<option value="all">Tất cả ' + Object.keys(secs).length + ' Ngành</option>'];
        Object.keys(secs).sort().forEach(function (k) {{
          secOpts.push('<option value="' + escHtml(k) + '">' + escHtml(k) + ' (' + secs[k] + ')</option>');
        }});
        secEl.innerHTML = secOpts.join("");

        var lynOpts = ['<option value="all">Tất cả Lynch Type</option>'];
        Object.keys(lyns).sort().forEach(function (k) {{
          lynOpts.push('<option value="' + escHtml(k) + '">' + escHtml(k) + ' (' + lyns[k] + ')</option>');
        }});
        lynEl.innerHTML = lynOpts.join("");
      }}

      function getFiltered() {{
        var q = state.search.trim().toLowerCase();
        return STOCKS.filter(function (s) {{
          if (state.market !== "all" && s.market !== state.market) return false;
          if (state.sector !== "all" && s.category !== state.sector) return false;
          if (state.lynch !== "all" && (s.lynch_type || "Khác") !== state.lynch) return false;
          if (state.qual === "gem" && !s.is_gem) return false;
          if (state.qual === "trap" && !s.is_trap_risk) return false;
          if (q) {{
            var hay = (s.symbol + " " + s.name + " " + s.category + " " + s.sub_sector + " " + s.lynch_type).toLowerCase();
            if (hay.indexOf(q) === -1) return false;
          }}
          return true;
        }});
      }}

      function median(arr) {{
        if (!arr.length) return 0;
        var a = arr.slice().sort(function (x, y) {{ return x - y; }});
        var m = Math.floor(a.length / 2);
        return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2;
      }}

      function buildRowHtml(s) {{
        var cur = s.currency || "USD";
        var chg = s.change_pct;
        var chgCls = (chg != null && chg >= 0) ? "text-under" : "text-over";
        var evCls = s.ev_upside >= 0 ? "text-under" : "text-over";
        var baseCls = s.base_upside >= 0 ? "text-under" : "text-over";
        var mosCls = s.mos_pct >= 0 ? "text-under" : "text-over";
        var scoreCls = s.score_avg >= 7.0 ? "text-under" : (s.score_avg < 6.0 ? "text-warn" : "");
        var flags = (s.audit_flags || []).slice(0, 2);
        var tierBadge = "";
        if (s.tier === "under") {{
          tierBadge = s.is_deep_under
            ? '<span class="badge-sm badge-deep">Deep Value</span>'
            : '<span class="badge-sm badge-under">Undervalued</span>';
        }} else if (s.tier === "fair") {{
          tierBadge = '<span class="badge-sm badge-fair">Fair Value</span>';
        }} else {{
          tierBadge = '<span class="badge-sm badge-over">Overvalued</span>';
        }}
        var extraBadges = "";
        if (s.is_gem) extraBadges += '<span class="badge-sm badge-gem">Gem</span>';
        if (s.is_trap_risk) extraBadges += '<span class="badge-sm badge-trap">Trap?</span>';
        flags.forEach(function (fl) {{
          if (fl === "neg_fcf") extraBadges += '<span class="badge-sm badge-flag">FCF-</span>';
          else if (fl === "price_drift") extraBadges += '<span class="badge-sm badge-flag">Drift</span>';
          else if (fl === "recent_ipo_no_13f") extraBadges += '<span class="badge-sm badge-flag">IPO</span>';
        }});
        var w52Bar = s.w52_pos != null
          ? '<div class="w52-bar" title="Vị trí 52W: ' + fmtVi(s.w52_pos, 0) + '%"><span class="w52-dot" style="left:' + s.w52_pos.toFixed(1) + '%"></span></div>'
          : '';
        var lynBadge = s.lynch_type ? '<span class="badge-sm">' + escHtml(s.lynch_type) + '</span>' : '';
        var peFwdStr = s.pe_fwd != null ? fmtVi(s.pe_fwd, 1) + "x" : "-";
        var rrStr = s.rr_ratio != null ? fmtVi(s.rr_ratio, 2) + "x" : "-";
        var scenStr = fmtMoneyCompact(s.bear, cur) + " / <strong>" + fmtMoneyCompact(s.base, cur) + "</strong> / " + fmtMoneyCompact(s.bull, cur);
        return '<tr>'
          + '<td><a class="sym-link" href="../' + escHtml(s.slug) + '/index.html">' + escHtml(s.symbol) + '</a>'
          + '<div class="sub-name" title="' + escHtml(s.name) + '">' + escHtml(s.name) + '</div>'
          + '<div class="mini-badges">' + lynBadge + (s.is_original ? '<span class="badge-sm badge-flag">Gốc</span>' : '') + '</div></td>'
          + '<td><div style="font-weight:600;font-size:12px;">' + escHtml(s.category) + '</div><div class="sub-name" style="max-width:140px;">' + escHtml(s.exchange || s.market.toUpperCase()) + '</div></td>'
          + '<td class="num"><div style="font-weight:800;">' + fmtMoney(s.price, cur) + '</div><div class="chg-sm ' + chgCls + '">' + (chg != null ? fmtPct(chg, 2) : "-") + '</div>' + w52Bar + '</td>'
          + '<td class="num" style="white-space:nowrap;font-size:12px;">' + scenStr + '</td>'
          + '<td class="num"><div style="font-weight:700;">' + fmtMoney(s.ev, cur) + '</div><div class="chg-sm ' + evCls + '">' + fmtPct(s.ev_upside, 1) + '</div></td>'
          + '<td class="num ' + baseCls + '" style="font-weight:700;">' + fmtPct(s.base_upside, 1) + '</td>'
          + '<td class="num"><div class="' + mosCls + '" style="font-weight:700;">' + fmtPct(s.mos_pct, 1) + '</div><div style="font-size:11px;color:var(--muted);">R:R ' + rrStr + '</div></td>'
          + '<td class="num">' + peFwdStr + '</td>'
          + '<td class="num ' + scoreCls + '" style="font-weight:800;">' + fmtVi(s.score_avg, 1) + '</td>'
          + '<td><div class="mini-badges">' + tierBadge + extraBadges + '</div></td>'
          + '</tr>';
      }}

      function themeColors() {{
        var dark = document.documentElement.classList.contains("dark");
        return {{
          bg: dark ? "#0f172a" : "#ffffff",
          subtle: dark ? "#1e293b" : "#f1f5f9",
          grid: dark ? "#1e293b" : "#e2e8f0",
          fg: dark ? "#f8fafc" : "#0f172a",
          muted: dark ? "#94a3b8" : "#475569",
          under: dark ? "#10b981" : "#059669",
          fair: dark ? "#3b82f6" : "#1d4ed8",
          over: dark ? "#ef4444" : "#dc2626",
          warn: dark ? "#f59e0b" : "#b45309",
          border: dark ? "#334155" : "#cbd5e1"
        }};
      }}

      var tipEl = document.getElementById("val-tooltip");
      function bindTip(el, htmlStr) {{
        el.addEventListener("mousemove", function (e) {{
          tipEl.innerHTML = htmlStr;
          tipEl.style.display = "block";
          var x = e.clientX + 14;
          var y = e.clientY + 14;
          if (x + 310 > window.innerWidth) x = e.clientX - 310;
          if (y + 150 > window.innerHeight) y = e.clientY - 140;
          tipEl.style.left = x + "px";
          tipEl.style.top = y + "px";
        }});
        el.addEventListener("mouseleave", function () {{
          tipEl.style.display = "none";
        }});
      }}

      function renderScatter(list) {{
        var wrap = document.getElementById("wrap-val-scatter");
        var T = themeColors();
        var pr = PRESETS[state.preset] || PRESETS.standard;
        var W = 680, H = 370;
        var padL = 46, padR = 20, padT = 26, padB = 40;
        var pw = W - padL - padR, ph = H - padT - padB;
        var xMin = -35, xMax = 60;
        var yMin = 4.0, yMax = 9.0;
        function sx(v) {{
          var cv = Math.max(xMin, Math.min(xMax, v));
          return padL + ((cv - xMin) / (xMax - xMin)) * pw;
        }}
        function sy(v) {{
          var cv = Math.max(yMin, Math.min(yMax, v));
          return padT + (1 - (cv - yMin) / (yMax - yMin)) * ph;
        }}
        var xOver = sx(pr.over), xUnder = sx(pr.under), yQ = sy(7.0);
        var parts = [];
        parts.push('<svg viewBox="0 0 ' + W + ' ' + H + '" xmlns="http://www.w3.org/2000/svg">');
        parts.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" rx="8" fill="' + T.bg + '"/>');
        // Shaded quadrants
        parts.push('<rect x="' + padL + '" y="' + padT + '" width="' + (xOver - padL).toFixed(1) + '" height="' + ph + '" fill="' + T.over + '" fill-opacity="0.08"/>');
        parts.push('<rect x="' + xOver.toFixed(1) + '" y="' + padT + '" width="' + (xUnder - xOver).toFixed(1) + '" height="' + ph + '" fill="' + T.fair + '" fill-opacity="0.06"/>');
        parts.push('<rect x="' + xUnder.toFixed(1) + '" y="' + padT + '" width="' + (padL + pw - xUnder).toFixed(1) + '" height="' + (yQ - padT).toFixed(1) + '" fill="' + T.under + '" fill-opacity="0.11"/>');
        parts.push('<rect x="' + xUnder.toFixed(1) + '" y="' + yQ.toFixed(1) + '" width="' + (padL + pw - xUnder).toFixed(1) + '" height="' + (padT + ph - yQ).toFixed(1) + '" fill="' + T.warn + '" fill-opacity="0.07"/>');
        // Gridlines
        [-30, -20, -10, 0, 10, 20, 30, 40, 50].forEach(function (xv) {{
          var gx = sx(xv);
          parts.push('<line x1="' + gx.toFixed(1) + '" y1="' + padT + '" x2="' + gx.toFixed(1) + '" y2="' + (padT + ph) + '" stroke="' + T.grid + '" stroke-width="1"/>');
          parts.push('<text x="' + gx.toFixed(1) + '" y="' + (H - 18) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + (xv > 0 ? "+" : "") + xv + '%</text>');
        }});
        [4.5, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5].forEach(function (yv) {{
          var gy = sy(yv);
          parts.push('<line x1="' + padL + '" y1="' + gy.toFixed(1) + '" x2="' + (padL + pw) + '" y2="' + gy.toFixed(1) + '" stroke="' + T.grid + '" stroke-width="1"/>');
          parts.push('<text x="' + (padL - 8) + '" y="' + (gy + 3).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + yv.toFixed(1) + '</text>');
        }});
        // Threshold lines
        parts.push('<line x1="' + xOver.toFixed(1) + '" y1="' + padT + '" x2="' + xOver.toFixed(1) + '" y2="' + (padT + ph) + '" stroke="' + T.over + '" stroke-width="1.4" stroke-dasharray="4,3"/>');
        parts.push('<line x1="' + xUnder.toFixed(1) + '" y1="' + padT + '" x2="' + xUnder.toFixed(1) + '" y2="' + (padT + ph) + '" stroke="' + T.under + '" stroke-width="1.4" stroke-dasharray="4,3"/>');
        parts.push('<line x1="' + padL + '" y1="' + yQ.toFixed(1) + '" x2="' + (padL + pw) + '" y2="' + yQ.toFixed(1) + '" stroke="' + T.warn + '" stroke-width="1.2" stroke-dasharray="4,3"/>');
        // Quadrant labels
        parts.push('<text x="' + (padL + 6) + '" y="' + (padT + 14) + '" fill="' + T.over + '" font-size="10.5" font-weight="700">VÙNG ĐẮT (OVER)</text>');
        parts.push('<text x="' + ((xOver + xUnder) / 2).toFixed(1) + '" y="' + (padT + 14) + '" text-anchor="middle" fill="' + T.fair + '" font-size="10.5" font-weight="700">HỢP LÝ (FAIR)</text>');
        parts.push('<text x="' + (padL + pw - 6) + '" y="' + (padT + 14) + '" text-anchor="end" fill="' + T.under + '" font-size="10.5" font-weight="700">KIM CƯƠNG GIÁ TRỊ (GEM)</text>');
        parts.push('<text x="' + (padL + pw - 6) + '" y="' + (padT + ph - 8) + '" text-anchor="end" fill="' + T.warn + '" font-size="10" font-weight="700">RẺ NHƯNG CẦN KIỂM TRA TRAP</text>');
        parts.push('<text x="' + (padL + pw / 2) + '" y="' + (H - 3) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10.5" font-weight="600">EV Upside 12 tháng (%) so với Thị giá</text>');
        parts.push('<text x="13" y="' + (padT + ph / 2) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10.5" font-weight="600" transform="rotate(-90 13 ' + (padT + ph / 2) + ')">Điểm 8 Huyền thoại (/10)</text>');
        // Points
        list.forEach(function (s, idx) {{
          var cx = sx(s.ev_upside);
          var cy = sy(s.score_avg);
          var col = s.tier === "under" ? (s.is_gem ? T.under : (s.is_trap_risk ? T.warn : T.under)) : (s.tier === "fair" ? T.fair : T.over);
          var rad = s.is_gem || s.ev_upside <= -10 || s.ev_upside >= 25 ? 5.6 : 4.3;
          parts.push('<circle class="sc-dot" data-idx="' + idx + '" cx="' + cx.toFixed(1) + '" cy="' + cy.toFixed(1) + '" r="' + rad + '" fill="' + col + '" fill-opacity="0.82" stroke="' + T.bg + '" stroke-width="1" style="cursor:pointer;"/>');
        }});
        parts.push('</svg>');
        wrap.innerHTML = parts.join("");
        document.getElementById("scatter-count-chip").textContent = list.length + " mã";

        var dots = wrap.querySelectorAll(".sc-dot");
        dots.forEach(function (d) {{
          var idx = Number(d.getAttribute("data-idx"));
          var s = list[idx];
          if (!s) return;
          var tipHtml = '<strong>' + escHtml(s.symbol) + '</strong> (' + escHtml(s.category) + ')<br/>'
            + escHtml(s.name) + '<br/>'
            + 'Thị giá: <strong>' + fmtMoney(s.price, s.currency) + '</strong> · EV: <strong>' + fmtMoney(s.ev, s.currency) + '</strong><br/>'
            + 'EV Upside: <strong>' + fmtPct(s.ev_upside, 1) + '</strong> · Base: ' + fmtPct(s.base_upside, 1) + '<br/>'
            + 'MoS: ' + fmtPct(s.mos_pct, 1) + ' · Điểm 8HT: <strong>' + fmtVi(s.score_avg, 1) + '/10</strong><br/>'
            + '<span style="color:var(--muted);">Bấm để mở báo cáo chi tiết</span>';
          bindTip(d, tipHtml);
          d.addEventListener("click", function () {{
            window.location.href = "../" + s.slug + "/index.html";
          }});
        }});
      }}

      function renderSectorBars(allList) {{
        var wrap = document.getElementById("wrap-sector-val");
        var T = themeColors();
        var map = {{}};
        allList.forEach(function (s) {{
          if (!map[s.category]) map[s.category] = {{ cat: s.category, total: 0, under: 0, fair: 0, over: 0, sum: 0 }};
          var b = map[s.category];
          b.total += 1;
          b[s.tier] += 1;
          b.sum += s.ev_upside;
        }});
        var rows = Object.keys(map).map(function (k) {{
          var b = map[k];
          b.avg = b.sum / b.total;
          return b;
        }}).sort(function (a, b) {{ return b.avg - a.avg; }});

        var rowH = 26, padT = 18, padB = 18;
        var W = 540, H = Math.max(220, padT + padB + rows.length * rowH);
        var labelW = 182, rightW = 72, barW = W - labelW - rightW - 10;
        var parts = [];
        parts.push('<svg viewBox="0 0 ' + W + ' ' + H + '" xmlns="http://www.w3.org/2000/svg">');
        parts.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" rx="8" fill="' + T.bg + '"/>');
        rows.forEach(function (r, idx) {{
          var y = padT + idx * rowH;
          var active = state.sector === r.cat;
          var lbl = r.cat.length > 24 ? r.cat.slice(0, 23) + "..." : r.cat;
          var uw = (r.under / r.total) * barW;
          var fw = (r.fair / r.total) * barW;
          var ow = (r.over / r.total) * barW;
          parts.push('<g class="sec-row" data-cat="' + escHtml(r.cat) + '" style="cursor:pointer;">');
          if (active) {{
            parts.push('<rect x="2" y="' + (y - 2) + '" width="' + (W - 4) + '" height="' + (rowH - 2) + '" rx="5" fill="' + T.subtle + '" stroke="' + T.fair + '" stroke-width="1"/>');
          }}
          parts.push('<text x="8" y="' + (y + 14) + '" fill="' + (active ? T.fair : T.fg) + '" font-size="11" font-weight="' + (active ? "800" : "600") + '">' + escHtml(lbl) + ' (' + r.total + ')</text>');
          var bx = labelW;
          if (uw > 0) parts.push('<rect x="' + bx.toFixed(1) + '" y="' + (y + 3) + '" width="' + uw.toFixed(1) + '" height="14" fill="' + T.under + '"/>');
          if (fw > 0) parts.push('<rect x="' + (bx + uw).toFixed(1) + '" y="' + (y + 3) + '" width="' + fw.toFixed(1) + '" height="14" fill="' + T.fair + '"/>');
          if (ow > 0) parts.push('<rect x="' + (bx + uw + fw).toFixed(1) + '" y="' + (y + 3) + '" width="' + ow.toFixed(1) + '" height="14" fill="' + T.over + '"/>');
          var avgCol = r.avg >= 10 ? T.under : (r.avg < 0 ? T.over : T.muted);
          parts.push('<text x="' + (W - 8) + '" y="' + (y + 14) + '" text-anchor="end" fill="' + avgCol + '" font-size="11" font-weight="800">' + fmtPct(r.avg, 1) + '</text>');
          parts.push('</g>');
        }});
        parts.push('</svg>');
        wrap.innerHTML = parts.join("");

        wrap.querySelectorAll(".sec-row").forEach(function (g, idx) {{
          var r = rows[idx];
          bindTip(g, '<strong>' + escHtml(r.cat) + '</strong> (' + r.total + ' mã)<br/>'
            + '<span style="color:var(--success);">Under: ' + r.under + '</span> · '
            + '<span style="color:var(--primary);">Fair: ' + r.fair + '</span> · '
            + '<span style="color:var(--error);">Over: ' + r.over + '</span><br/>'
            + 'EV Upside TB: <strong>' + fmtPct(r.avg, 1) + '</strong><br/>'
            + '<span style="color:var(--muted);">Bấm để lọc riêng ngành này</span>');
          g.addEventListener("click", function () {{
            state.sector = (state.sector === r.cat) ? "all" : r.cat;
            document.getElementById("val-sector").value = state.sector;
            renderAll();
          }});
        }});
      }}

      function renderTableBody(id, arr, emptyMsg) {{
        var el = document.getElementById(id);
        if (!arr.length) {{
          el.innerHTML = '<tr><td colspan="10" class="empty-row">' + escHtml(emptyMsg) + '</td></tr>';
          return;
        }}
        el.innerHTML = arr.map(buildRowHtml).join("");
      }}

      function renderAll() {{
        recalcAll();
        var pr = PRESETS[state.preset] || PRESETS.standard;
        document.getElementById("preset-label-live").textContent =
          "Under >= " + (pr.under > 0 ? "+" : "") + pr.under + "% | Fair " + pr.over + "%..+" + pr.under + "% | Over < " + pr.over + "%";

        var list = getFiltered();
        var underArr = list.filter(function (x) {{ return x.tier === "under"; }}).sort(function (a, b) {{ return b.ev_upside - a.ev_upside; }});
        var fairArr = list.filter(function (x) {{ return x.tier === "fair"; }}).sort(function (a, b) {{ return b.ev_upside - a.ev_upside; }});
        var overArr = list.filter(function (x) {{ return x.tier === "over"; }}).sort(function (a, b) {{ return a.ev_upside - b.ev_upside; }});

        var tot = list.length || 1;
        var gems = underArr.filter(function (x) {{ return x.is_gem; }}).length;
        var traps = underArr.filter(function (x) {{ return x.is_trap_risk; }}).length;
        var medAll = median(list.map(function (x) {{ return x.ev_upside; }}));
        var medFair = median(fairArr.map(function (x) {{ return x.ev_upside; }}));
        var avgOver = overArr.length ? overArr.reduce(function (acc, x) {{ return acc + x.ev_upside; }}, 0) / overArr.length : 0;

        document.getElementById("kpi-total-val").textContent = list.length;
        document.getElementById("kpi-total-sub").textContent = "Trung vị EV Upside: " + fmtPct(medAll, 1);
        document.getElementById("kpi-under-val").textContent = underArr.length;
        document.getElementById("kpi-under-sub").textContent = fmtVi(underArr.length / tot * 100, 1) + "% · " + gems + " Gems · " + traps + " Trap?";
        document.getElementById("kpi-fair-val").textContent = fairArr.length;
        document.getElementById("kpi-fair-sub").textContent = fmtVi(fairArr.length / tot * 100, 1) + "% · Trung vị: " + fmtPct(medFair, 1);
        document.getElementById("kpi-over-val").textContent = overArr.length;
        document.getElementById("kpi-over-sub").textContent = fmtVi(overArr.length / tot * 100, 1) + "% · TB Downside: " + fmtPct(avgOver, 1);

        document.getElementById("vis-count-chip").textContent = "Hiển thị: " + list.length + " / " + STOCKS.length + " mã";
        document.getElementById("hdr-under-cnt").textContent = underArr.length + " mã";
        document.getElementById("hdr-fair-cnt").textContent = fairArr.length + " mã";
        document.getElementById("hdr-over-cnt").textContent = overArr.length + " mã";
        document.getElementById("hdr-all-cnt").textContent = list.length + " mã";

        document.getElementById("hdr-under-desc").textContent =
          "EV Upside >= " + (pr.under > 0 ? "+" : "") + pr.under + "% (Deep Value >= +" + Math.max(20, pr.under + 10) + "%) · " + gems + " Quality Gems, " + traps + " cảnh báo Trap";
        document.getElementById("hdr-fair-desc").textContent =
          "EV Upside từ " + pr.over + "% đến dưới +" + pr.under + "% · Phù hợp nắm giữ hoặc theo dõi";
        document.getElementById("hdr-over-desc").textContent =
          "EV Upside < " + pr.over + "% · Thị giá cao hơn giá trị kỳ vọng 12 tháng";

        renderTableBody("val-under-body", underArr, "Không có cổ phiếu nào trong nhóm Undervalued với bộ lọc hiện tại.");
        renderTableBody("val-fair-body", fairArr, "Không có cổ phiếu nào trong nhóm Fair Value với bộ lọc hiện tại.");
        renderTableBody("val-over-body", overArr, "Không có cổ phiếu nào trong nhóm Overvalued với bộ lọc hiện tại.");

        var sortedAll = list.slice().sort(function (a, b) {{
          var k = state.sortKey;
          var dir = state.sortDir === "asc" ? 1 : -1;
          var av = a[k], bv = b[k];
          if (typeof av === "string" || typeof bv === "string") {{
            return String(av || "").localeCompare(String(bv || "")) * dir;
          }}
          var an = (av == null || isNaN(av)) ? (dir === 1 ? 1e12 : -1e12) : Number(av);
          var bn = (bv == null || isNaN(bv)) ? (dir === 1 ? 1e12 : -1e12) : Number(bv);
          return (an - bn) * dir;
        }});
        renderTableBody("val-all-body", sortedAll, "Không có cổ phiếu nào khớp bộ lọc.");

        renderScatter(list);
        // Sector bars ignore sector filter so user can switch sectors freely
        var savedSec = state.sector;
        state.sector = "all";
        var sectorList = getFiltered();
        state.sector = savedSec;
        renderSectorBars(sectorList);
      }}

      function exportCsv() {{
        var list = getFiltered();
        var cols = ["symbol", "name", "category", "market", "currency", "price", "bear", "base", "bull", "ev", "ev_upside", "base_upside", "mos_pct", "rr_ratio", "pe_fwd", "score_avg", "tier", "is_gem", "is_trap_risk"];
        var lines = [cols.join(",")];
        list.forEach(function (s) {{
          var row = cols.map(function (c) {{
            var v = s[c] == null ? "" : String(s[c]);
            return '"' + v.replace(/"/g, '""') + '"';
          }});
          lines.push(row.join(","));
        }});
        var blob = new Blob(["\\uFEFF" + lines.join("\\n")], {{ type: "text/csv;charset=utf-8;" }});
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = "valuation-screener-" + state.preset + ".csv";
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(function () {{ URL.revokeObjectURL(url); }}, 1000);
      }}

      // Events
      document.getElementById("theme-toggle").addEventListener("click", function () {{
        var isDark = document.documentElement.classList.toggle("dark");
        try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        renderAll();
      }});
      document.getElementById("val-search").addEventListener("input", function (e) {{
        state.search = e.target.value || "";
        renderAll();
      }});
      document.getElementById("preset-select").addEventListener("change", function (e) {{
        state.preset = e.target.value || "standard";
        renderAll();
      }});
      document.getElementById("val-sector").addEventListener("change", function (e) {{
        state.sector = e.target.value || "all";
        renderAll();
      }});
      document.getElementById("val-lynch").addEventListener("change", function (e) {{
        state.lynch = e.target.value || "all";
        renderAll();
      }});
      document.getElementById("sector-reset-chip").addEventListener("click", function () {{
        state.sector = "all";
        document.getElementById("val-sector").value = "all";
        renderAll();
      }});
      document.getElementById("btn-export-csv").addEventListener("click", exportCsv);

      document.querySelectorAll(".pill-btn[data-mkt]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".pill-btn[data-mkt]").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.market = b.getAttribute("data-mkt") || "all";
          renderAll();
        }});
      }});
      document.querySelectorAll(".pill-btn[data-qual]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".pill-btn[data-qual]").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.qual = b.getAttribute("data-qual") || "all";
          renderAll();
        }});
      }});
      document.getElementById("view-split").addEventListener("click", function () {{
        state.view = "split";
        document.getElementById("view-split").classList.add("active");
        document.getElementById("view-all").classList.remove("active");
        document.getElementById("split-view-wrap").classList.remove("hidden");
        document.getElementById("all-view-wrap").classList.add("hidden");
      }});
      document.getElementById("view-all").addEventListener("click", function () {{
        state.view = "all";
        document.getElementById("view-all").classList.add("active");
        document.getElementById("view-split").classList.remove("active");
        document.getElementById("all-view-wrap").classList.remove("hidden");
        document.getElementById("split-view-wrap").classList.add("hidden");
      }});
      document.querySelectorAll("#all-view-wrap th.sortable").forEach(function (th) {{
        th.addEventListener("click", function () {{
          var k = th.getAttribute("data-sort");
          if (state.sortKey === k) state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
          else {{ state.sortKey = k; state.sortDir = (k === "symbol" || k === "category") ? "asc" : "desc"; }}
          renderAll();
        }});
      }});
      document.querySelectorAll(".kpi-card[data-jump]").forEach(function (btn) {{
        btn.addEventListener("click", function () {{
          var target = btn.getAttribute("data-jump");
          document.querySelectorAll(".kpi-card").forEach(function (x) {{ x.classList.remove("active"); }});
          btn.classList.add("active");
          if (target === "all") {{
            document.getElementById("view-all").click();
          }} else {{
            document.getElementById("view-split").click();
            var secEl = document.getElementById("sec-" + target);
            if (secEl) secEl.scrollIntoView({{ behavior: "smooth", block: "start" }});
          }}
        }});
      }});

      // Live 15m hydration from ../data/prices.json
      var syncBadge = document.getElementById("auto-sync-badge");
      var manualBtn = document.getElementById("btn-manual-refresh");
      var isHttp = window.location.protocol === "http:" || window.location.protocol === "https:";
      var remainSec = 900;

      function fmtCountdown(sec) {{
        var s = Math.max(0, Math.floor(sec));
        var m = Math.floor(s / 60);
        var r = s % 60;
        return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
      }}

      function hydratePrices(data) {{
        if (!data || !data.quotes) return;
        if (data.fetchedAtCET) document.getElementById("sync-time").textContent = data.fetchedAtCET;
        STOCKS.forEach(function (s) {{
          var q = data.quotes[s.slug];
          if (!q || q.price == null) return;
          s.price = Number(q.price);
          if (q.changePct != null) s.change_pct = Number(q.changePct);
          if (q.week52Low != null) s.w52_low = Number(q.week52Low);
          if (q.week52High != null) s.w52_high = Number(q.week52High);
        }});
        renderAll();
      }}

      function fetchLive(isManual) {{
        if (!isHttp) {{
          if (isManual) window.location.reload();
          return;
        }}
        if (manualBtn && isManual) {{
          manualBtn.disabled = true;
          manualBtn.textContent = "Đang tải...";
        }}
        fetch("../data/prices.json?t=" + Date.now(), {{ cache: "no-store" }})
          .then(function (r) {{ return r.ok ? r.json() : null; }})
          .then(function (d) {{
            if (d) hydratePrices(d);
            remainSec = 900;
            if (syncBadge) syncBadge.textContent = "Tự làm mới: " + fmtCountdown(remainSec);
          }})
          .catch(function () {{}})
          .finally(function () {{
            if (manualBtn && isManual) {{
              manualBtn.disabled = false;
              manualBtn.textContent = "Làm mới";
            }}
          }});
      }}

      populateDropdowns();
      renderAll();

      if (isHttp) {{
        fetchLive(false);
        setInterval(function () {{
          remainSec -= 1;
          if (remainSec <= 0) {{
            remainSec = 900;
            fetchLive(false);
          }} else if (syncBadge) {{
            syncBadge.textContent = "Tự làm mới: " + fmtCountdown(remainSec);
          }}
        }}, 1000);
      }} else if (syncBadge) {{
        syncBadge.textContent = "Local File";
      }}
      if (manualBtn) manualBtn.addEventListener("click", function () {{ fetchLive(true); }});
    }})();
  </script>
<!-- CHATBOT_WIDGET_START -->
<link rel="stylesheet" href="../assets/chatbot.css?v=1" />
<script src="../assets/chatbot.js?v=1" data-root=".." data-slug="" defer></script>
<!-- CHATBOT_WIDGET_END -->
</body>
</html>"""
    return sanitize(html_doc)


def main():
    dataset = build_dataset()
    JSON_OUT.write_text(sanitize(json.dumps(dataset, ensure_ascii=False, indent=2)), encoding="utf-8")
    HTML_OUT.write_text(render_html(dataset), encoding="utf-8")
    c = dataset["counts"]
    print(
        f"VALUATION_BUILT total={c['total']} under={c['under']} (gems={c['gems']} trap={c['trap_risk']}) "
        f"fair={c['fair']} over={c['over']} median_ev={dataset['median_ev_upside']:+.2f}% "
        f"html_kb={HTML_OUT.stat().st_size / 1024:.1f}"
    )


if __name__ == "__main__":
    main()
