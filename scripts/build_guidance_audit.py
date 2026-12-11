import json
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from build_sankey_8q import (
    HEADERS_WEB,
    NON_STOCK_DIRS,
    build_sa_candidates,
    clean_num,
    fetch_url_text,
    parse_js_array,
    sanitize,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_YF_DIR = DATA_DIR / "raw_yf"
RESEARCH_DIR = DATA_DIR / "research"
SANKEY_DIR = DATA_DIR / "sankey_8q"
PRICES_PATH = DATA_DIR / "prices.json"
CHAT_INDEX_PATH = DATA_DIR / "chat_index.json"
ORIG12_PATH = DATA_DIR / "orig_12_nvda_metrics.json"
OUT_ALL_PATH = DATA_DIR / "guidance_audit.json"
OUT_DIR = DATA_DIR / "guidance_audit"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CET_TZ = ZoneInfo("Europe/Berlin")


def fmt_vi(num, dec=1):
    if num is None or (isinstance(num, float) and (math.isnan(num) or math.isinf(num))):
        return "N/A"
    s = f"{float(num):,.{dec}f}"
    return s.replace(",", "_TMP_").replace(".", ",").replace("_TMP_", ".")


def fmt_scale_b(val_b, cur="USD"):
    if val_b is None or (isinstance(val_b, float) and (math.isnan(val_b) or math.isinf(val_b))):
        return "N/A"
    v = float(val_b)
    sg = "-" if v < 0 else ""
    av = abs(v)
    c = cur or "USD"
    pre = "$" if c == "USD" else ("€" if c == "EUR" else ("£" if c == "GBP" else ""))
    suf = "" if c in ("USD", "EUR", "GBP") else f" {c}"
    if av >= 1000:
        return f"{sg}{pre}{fmt_vi(av / 1000, 2)}T{suf}"
    if av >= 1:
        return f"{sg}{pre}{fmt_vi(av, 2)}B{suf}"
    return f"{sg}{pre}{fmt_vi(av * 1000, 1)}M{suf}"


def fmt_pct(val, signed=True, dec=1):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return "N/A"
    v = float(val)
    sg = ("+" if v > 0 else ("-" if v < 0 else "")) if signed else ("-" if v < 0 else "")
    return f"{sg}{fmt_vi(abs(v), dec)}%"


def extract_balanced_obj(text, key_prefix):
    idx = text.find(key_prefix)
    if idx == -1:
        return None
    start = text.find("{", idx)
    if start == -1:
        return None
    depth = 0
    in_str = None
    esc_ch = False
    for i in range(start, min(len(text), start + 35000)):
        ch = text[i]
        if in_str:
            if esc_ch:
                esc_ch = False
            elif ch == "\\":
                esc_ch = True
            elif ch == in_str:
                in_str = None
            continue
        if ch in ('"', "'"):
            in_str = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def js_obj_to_json(raw):
    # Protect quoted strings before transforming unquoted JS keys/numbers
    tokens = []

    def mask_str(m):
        tokens.append(m.group(0))
        return f"__STR_{len(tokens) - 1}__"

    s = re.sub(r'"(?:\\.|[^"\\])*"', mask_str, raw)
    s = re.sub(r'(^|[,:\s\[])(-?)\.(\d)', r'\g<1>\g<2>0.\3', s)
    s = re.sub(r'\b(undefined|NaN|Infinity|-Infinity)\b', 'null', s)
    s = re.sub(r'([{\[,]\s*)([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', s)
    for idx_t, val in enumerate(tokens):
        s = s.replace(f"__STR_{idx_t}__", val)
    return s


def extract_forecast_from_html(html_text):
    if not html_text:
        return None
    stats_parsed = None
    raw_stats = extract_balanced_obj(html_text, "stats:{")
    if raw_stats:
        try:
            stats_parsed = json.loads(js_obj_to_json(raw_stats))
        except Exception:
            stats_parsed = None

    tbl_parsed = {}
    raw_tbl = extract_balanced_obj(html_text, "table:{")
    if raw_tbl:
        raw_ann = extract_balanced_obj(raw_tbl, "annual:{") or raw_tbl
        for key in ("fiscalYear", "revenue", "netIncome", "grossMargin", "freeCashFlow", "analysts", "dps", "epsGrowth", "revenueGrowth"):
            mk = re.search(rf'(?<![a-zA-Z0-9_]){key}:\[([^\]]*)\]', raw_ann)
            if mk:
                tbl_parsed[key] = parse_js_array(mk.group(1))
        m_ld = re.search(r'lastDate:(\d+)', raw_ann)
        tbl_parsed["lastDate"] = int(m_ld.group(1)) if m_ld else None

    targets = None
    raw_tgt = extract_balanced_obj(html_text, "targets:{")
    if raw_tgt:
        try:
            targets = json.loads(js_obj_to_json(raw_tgt))
        except Exception:
            targets = None

    m_cur = re.search(r'currency:"([A-Z]{3})"', html_text)
    fc_cur = m_cur.group(1).upper() if m_cur else None

    if not stats_parsed and not tbl_parsed:
        return None
    return {"stats": stats_parsed, "table": tbl_parsed, "targets": targets, "currency": fc_cur}


def fetch_forecast(slug, yf_ticker):
    for p in build_sa_candidates(slug, yf_ticker):
        url = f"https://stockanalysis.com/{p}/forecast/"
        txt = fetch_url_text(url, HEADERS_WEB, retries=2)
        if txt:
            parsed = extract_forecast_from_html(txt)
            if parsed:
                return parsed
    return None


def safe_stat(block, key, field):
    if not block or key not in block or not isinstance(block[key], dict):
        return None
    return clean_num(block[key].get(field))


def num_at(arr, idx):
    if not arr or idx is None or idx < 0 or idx >= len(arr):
        return None
    v = arr[idx]
    if isinstance(v, str):
        return None
    return clean_num(v)


def build_audit_for_slug(item, sa_fc):
    slug = item["slug"]
    symbol = item["symbol"]
    fin_cur = item["fin_cur"]
    price_cur = item["price_cur"]
    cur_price = item["cur_price"]
    s8q = item["s8q"]
    res = item["res"]
    raw_yf = item["raw_yf"]
    chat = item["chat"]

    qs = s8q.get("quarters") or []
    ttm = s8q.get("ttm") or (qs[0] if qs else {})
    q0 = qs[0] if len(qs) > 0 else {}
    q2 = qs[2] if len(qs) > 2 else {}

    ttm_rev_b = clean_num(ttm.get("revB"))
    q0_rev_b = clean_num(q0.get("revB"))
    q0_yoy = clean_num(q0.get("revYoyPct"))
    q2_yoy = clean_num(q2.get("revYoyPct"))
    ttm_om = clean_num(ttm.get("omPct"))
    ttm_nm = clean_num(ttm.get("nmPct"))
    ttm_gm = clean_num(ttm.get("gmPct"))
    ttm_fcf_b = clean_num(ttm.get("fcfB"))
    ttm_fcf_pct = clean_num(ttm.get("fcfPct"))
    run_rate_b = round(q0_rev_b * 4.0, 3) if q0_rev_b else None

    ann = (sa_fc or {}).get("stats", {}).get("annual") if (sa_fc and sa_fc.get("stats")) else None
    qrt = (sa_fc or {}).get("stats", {}).get("quarterly") if (sa_fc and sa_fc.get("stats")) else None
    tbl = (sa_fc or {}).get("table") or {}

    # Check currency consistency against sankey_8q (reject raw currency mismatch if > 5x discrepancy)
    fy0_raw = safe_stat(ann, "revenueThis", "this")
    fy1_raw = safe_stat(ann, "revenueNext", "this")
    fy0_rev_b = round(fy0_raw / 1e9, 3) if fy0_raw else None
    fy1_rev_b = round(fy1_raw / 1e9, 3) if fy1_raw else None

    if fy0_rev_b and ttm_rev_b and (fy0_rev_b / max(0.01, ttm_rev_b) > 4.0 or fy0_rev_b / max(0.01, ttm_rev_b) < 0.25):
        fy0_rev_b = None
        fy1_rev_b = None

    fy0_rev_g = safe_stat(ann, "revenueThis", "growth")
    fy1_rev_g = safe_stat(ann, "revenueNext", "growth")
    fy0_eps = safe_stat(ann, "epsThis", "this")
    fy1_eps = safe_stat(ann, "epsNext", "this")
    fy0_eps_g = safe_stat(ann, "epsThis", "growth")
    fy1_eps_g = safe_stat(ann, "epsNext", "growth")

    q1e_raw = safe_stat(qrt, "revenueThis", "this")
    q2e_raw = safe_stat(qrt, "revenueNext", "this")
    q1e_rev_b = round(q1e_raw / 1e9, 3) if (q1e_raw and (not q0_rev_b or (0.2 <= q1e_raw / 1e9 / q0_rev_b <= 5.0))) else None
    q2e_rev_b = round(q2e_raw / 1e9, 3) if (q2e_raw and (not q0_rev_b or (0.2 <= q2e_raw / 1e9 / q0_rev_b <= 5.0))) else None
    q1e_rev_g = safe_stat(qrt, "revenueThis", "growth")
    q2e_rev_g = safe_stat(qrt, "revenueNext", "growth")
    q1e_eps = safe_stat(qrt, "epsThis", "this")
    q2e_eps = safe_stat(qrt, "epsNext", "this")
    q1e_eps_g = safe_stat(qrt, "epsThis", "growth")
    q2e_eps_g = safe_stat(qrt, "epsNext", "growth")

    ld = tbl.get("lastDate")
    idx_fy0 = (ld + 1) if ld is not None else None
    idx_fy1 = (ld + 2) if ld is not None else None
    fy_years = tbl.get("fiscalYear") or []
    fy0_lbl = f"FY{fy_years[idx_fy0]}E" if (idx_fy0 is not None and idx_fy0 < len(fy_years)) else "FY Hiện tại (E)"
    fy1_lbl = f"FY{fy_years[idx_fy1]}E" if (idx_fy1 is not None and idx_fy1 < len(fy_years)) else "FY Kế tiếp (E)"

    fy0_fcf_raw = num_at(tbl.get("freeCashFlow"), idx_fy0)
    fy0_fcf_b = round(fy0_fcf_raw / 1e9, 3) if (fy0_fcf_raw is not None and (not fy0_rev_b or abs(fy0_fcf_raw / 1e9) < fy0_rev_b * 3)) else None
    fy0_gm_pct = num_at(tbl.get("grossMargin"), idx_fy0)
    analyst_cnt = num_at(tbl.get("analysts"), idx_fy0)

    # Price target consensus (SA first, then raw_yf)
    sa_t = (sa_fc or {}).get("targets") or {}
    yf_t = (raw_yf or {}).get("analyst_targets") or {}
    tgt_cnt = sa_t.get("count") or yf_t.get("number_of_analyst_opinions") or (int(analyst_cnt) if analyst_cnt else 0)
    tgt_avg = clean_num(sa_t.get("average")) or clean_num(yf_t.get("target_mean"))
    tgt_med = clean_num(sa_t.get("median")) or clean_num(yf_t.get("target_median"))
    tgt_low = clean_num(sa_t.get("low")) or clean_num(yf_t.get("target_low"))
    tgt_high = clean_num(sa_t.get("high")) or clean_num(yf_t.get("target_high"))
    if sa_t.get("currency") and sa_t.get("currency") != price_cur and clean_num(yf_t.get("target_mean")):
        # Prefer raw_yf target when SA target currency differs from listing currency
        tgt_avg = clean_num(yf_t.get("target_mean"))
        tgt_med = clean_num(yf_t.get("target_median"))
        tgt_low = clean_num(yf_t.get("target_low"))
        tgt_high = clean_num(yf_t.get("target_high"))
        tgt_cnt = yf_t.get("number_of_analyst_opinions") or tgt_cnt
    tgt_upside = round(((tgt_avg / cur_price) - 1.0) * 100.0, 1) if (tgt_avg and cur_price and cur_price > 0) else None

    # Fallback if FY0E missing from SA (e.g., private SPACEX/ANTHROPIC or missing analyst consensus)
    if fy0_rev_b is None and ttm_rev_b:
        est_g = clean_num(chat.get("rev_growth_pct")) if chat else None
        g_rate = (est_g / 100.0) if est_g is not None else 0.08
        fy0_rev_b = round(ttm_rev_b * (1.0 + g_rate * 0.5), 3)
        fy0_rev_g = round(g_rate * 100.0, 1)
    if fy1_rev_b is None and fy0_rev_b:
        est_g = clean_num(chat.get("rev_growth_pct")) if chat else None
        g_rate = max(-15.0, min(40.0, (est_g if est_g is not None else 8.0) * 0.85))
        fy1_rev_b = round(fy0_rev_b * (1.0 + g_rate / 100.0), 3)
        fy1_rev_g = round(g_rate, 1)

    run_rate_ratio = round((run_rate_b / fy0_rev_b) * 100.0, 1) if (run_rate_b and fy0_rev_b) else None
    ttm_vs_fy0 = round((ttm_rev_b / fy0_rev_b) * 100.0, 1) if (ttm_rev_b and fy0_rev_b) else None
    if run_rate_ratio is not None:
        if run_rate_ratio >= 98.0:
            rr_status = "ahead"
            rr_badge = f"Đạt {fmt_vi(run_rate_ratio, 1)}% mục tiêu năm (Vượt / Đúng tốc độ)"
        elif run_rate_ratio >= 90.0:
            rr_status = "on_track"
            rr_badge = f"Đạt {fmt_vi(run_rate_ratio, 1)}% mục tiêu năm (Trong tầm với)"
        else:
            rr_status = "back_end_loaded"
            rr_badge = f"Run-rate mới đạt {fmt_vi(run_rate_ratio, 1)}% - Cần tăng tốc cuối năm"
    else:
        rr_status = "on_track"
        rr_badge = "Theo dõi sát tiến độ quý kế tiếp"

    # Demand momentum
    g_ref = fy0_rev_g if fy0_rev_g is not None else q0_yoy
    g_next = fy1_rev_g if fy1_rev_g is not None else g_ref
    if (q0_yoy or 0) >= 20.0 and (g_next or 0) >= 12.0:
        demand_regime = "Mở rộng bứt phá"
        demand_tone = "pos"
    elif (q0_yoy or 0) >= 5.0 and (g_next or 0) >= 4.0:
        demand_regime = "Tăng trưởng ổn định"
        demand_tone = "pos"
    elif q0_yoy is not None and q2_yoy is not None and (q0_yoy - q2_yoy) >= 8.0:
        demand_regime = "Phục hồi từ đáy chu kỳ"
        demand_tone = "warn"
    else:
        demand_regime = "Chững lại / Phân hóa theo chu kỳ"
        demand_tone = "warn"

    # Feasibility score 0-100
    score = 54
    if run_rate_ratio is not None:
        if run_rate_ratio >= 98.0:
            score += 18
        elif run_rate_ratio >= 90.0:
            score += 11
        elif run_rate_ratio < 84.0:
            score -= 12
    if q0_yoy is not None and fy1_rev_g is not None:
        accel_req = fy1_rev_g - q0_yoy
        if accel_req <= 3.0:
            score += 8
        elif accel_req > 15.0:
            score -= 10
    if (ttm_om or 0) >= 15.0 and (ttm_fcf_b or 0) > 0:
        score += 12
    elif (ttm_fcf_b or 0) > 0:
        score += 6
    elif (ttm_om or 0) < 0 and (ttm_fcf_b or 0) <= 0:
        score -= 12
    if (tgt_cnt or 0) >= 12:
        score += 8
    elif (tgt_cnt or 0) >= 4:
        score += 4
    score = max(24, min(94, int(round(score))))

    if score >= 70:
        verdict_level = "high"
        verdict_label = "Khả thi cao (High Visibility)"
    elif score >= 48:
        verdict_level = "conditional"
        verdict_label = "Khả thi có điều kiện (Conditional)"
    else:
        verdict_level = "stretched"
        verdict_label = "Thách thức cao / Kỳ vọng căng"

    # Extract qualitative guidance / assumptions / triggers from research or chat_index
    ec = res.get("earnings_call_highlights") or {}
    guidance_txt = ec.get("guidance") or ""
    tone_txt = ec.get("management_tone") or ""
    debates = ec.get("key_debates") or []
    assumptions = res.get("assumptions_list") or []
    triggers = res.get("falsification_triggers") or []
    reasons_not = res.get("reasons_not_to_buy") or []
    sub_sec = res.get("sub_sector") or (chat.get("sub_sector") if chat else None) or item["category"]
    lynch = res.get("lynch_type") or (chat.get("lynch_type") if chat else None) or "Stalwart"

    # Build 4 grounded analytical pillars
    p1_notes = []
    if guidance_txt:
        p1_notes.append(guidance_txt)
    p1_notes.append(
        f"Kiểm tra tốc độ thực tế: Doanh thu quý gần nhất ({q0.get('label', 'Q0')}) đạt {fmt_scale_b(q0_rev_b, fin_cur)} "
        f"(quy đổi năm run-rate {fmt_scale_b(run_rate_b, fin_cur)}), TTM đạt {fmt_scale_b(ttm_rev_b, fin_cur)}. "
        f"So với kỳ vọng năm {fy0_lbl} ({fmt_scale_b(fy0_rev_b, fin_cur)}, {fmt_pct(fy0_rev_g)}), run-rate hiện đạt "
        f"{fmt_vi(run_rate_ratio, 1) if run_rate_ratio is not None else 'N/A'}% ({rr_badge})."
    )
    if fy1_rev_b:
        p1_notes.append(
            f"Dự phóng {fy1_lbl} đạt {fmt_scale_b(fy1_rev_b, fin_cur)} ({fmt_pct(fy1_rev_g)}); biên gộp dự phóng {fmt_pct(fy0_gm_pct, False) if fy0_gm_pct else fmt_pct(ttm_gm, False)}."
        )

    p2_notes = [
        f"Động lực nhu cầu ngành ({sub_sec} · {lynch}): Doanh thu Q0 tăng {fmt_pct(q0_yoy)} YoY (so với mức {fmt_pct(q2_yoy)} YoY cách đây 2 quý), "
        f"định vị trạng thái '{demand_regime}'."
    ]
    if q1e_rev_b:
        p2_notes.append(
            f"Quý kế tiếp (Q+1E) kỳ vọng đạt {fmt_scale_b(q1e_rev_b, fin_cur)} ({fmt_pct(q1e_rev_g)} YoY) và Q+2E đạt "
            f"{fmt_scale_b(q2e_rev_b, fin_cur)} ({fmt_pct(q2e_rev_g)} YoY), cho phép kiểm chứng độ bền đơn hàng qua từng quý."
        )
    if tone_txt:
        p2_notes.append(f"Thái độ ban điều hành & cung cầu: {tone_txt}")
    elif assumptions:
        p2_notes.append(f"Điều kiện cầu cốt lõi: {assumptions[0]}")

    d_e = clean_num((raw_yf or {}).get("profitability_and_balance", {}).get("debt_to_equity"))
    p3_notes = [
        f"Chất lượng lợi nhuận thực hiện: Biên EBIT TTM đạt {fmt_pct(ttm_om, False)}, biên ròng {fmt_pct(ttm_nm, False)} và "
        f"FCF TTM đạt {fmt_scale_b(ttm_fcf_b, fin_cur)} (biên FCF {fmt_pct(ttm_fcf_pct, False)})."
    ]
    if fy0_fcf_b is not None:
        p3_notes.append(
            f"Consensus dự phóng FCF {fy0_lbl} đạt {fmt_scale_b(fy0_fcf_b, fin_cur)} cùng tăng trưởng EPS {fmt_pct(fy0_eps_g)} "
            f"(sang {fy1_lbl}: EPS {fmt_pct(fy1_eps_g)})."
        )
    if d_e is not None:
        p3_notes.append(f"Đệm bảng cân đối kế toán: D/E ở mức {fmt_vi(d_e, 1)}% quyết định khả năng tự tài trợ CapEx/R&D nếu cầu chững lại.")
    if debates:
        p3_notes.append(f"Tranh luận biên lợi nhuận lớn nhất: {debates[0]}")

    p4_conds = list(assumptions[:2])
    p4_risks = list(triggers[:2]) or list(reasons_not[:2])
    if not p4_conds:
        p4_conds = [
            f"Duy trì tăng trưởng doanh thu thực tế quanh nhịp {fmt_pct(fy1_rev_g)} và bảo toàn biên EBIT quanh {fmt_pct(ttm_om, False)}.",
            "Không phát sinh gián đoạn chuỗi cung ứng hoặc sụt giảm đơn hàng từ khách hàng chủ lực.",
        ]
    if not p4_risks:
        p4_risks = [
            "Tăng trưởng Q+1E/Q+2E trượt dưới kỳ vọng consensus trên 500 bps hoặc biên lợi nhuận thu hẹp liên tiếp 2 quý.",
            "Dòng tiền tự do (FCF) không theo kịp tốc độ tăng trưởng EPS kế toán do tồn kho/phải thu phình to.",
        ]

    return sanitize({
        "slug": slug,
        "symbol": symbol,
        "name": item["name"],
        "finCur": fin_cur,
        "priceCur": price_cur,
        "curPrice": cur_price,
        "subSector": sub_sec,
        "lynchType": lynch,
        "updatedCET": datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET"),
        "score": score,
        "verdictLevel": verdict_level,
        "verdictLabel": verdict_label,
        "demandRegime": demand_regime,
        "demandTone": demand_tone,
        "runRateStatus": rr_status,
        "runRateBadge": rr_badge,
        "runRateRatioPct": run_rate_ratio,
        "ttmVsFy0Pct": ttm_vs_fy0,
        "actuals": {
            "q0Label": q0.get("label") or "Q0",
            "q0RevB": q0_rev_b,
            "q0YoyPct": q0_yoy,
            "q2YoyPct": q2_yoy,
            "runRateRevB": run_rate_b,
            "ttmRevB": ttm_rev_b,
            "ttmGmPct": ttm_gm,
            "ttmOmPct": ttm_om,
            "ttmNmPct": ttm_nm,
            "ttmFcfB": ttm_fcf_b,
            "ttmFcfPct": ttm_fcf_pct,
        },
        "consensus": {
            "source": "stockanalysis_forecast" if sa_fc else "fallback_model",
            "fy0Label": fy0_lbl,
            "fy1Label": fy1_lbl,
            "fy0RevB": fy0_rev_b,
            "fy0RevGrowth": fy0_rev_g,
            "fy1RevB": fy1_rev_b,
            "fy1RevGrowth": fy1_rev_g,
            "fy0Eps": fy0_eps,
            "fy0EpsGrowth": fy0_eps_g,
            "fy1Eps": fy1_eps,
            "fy1EpsGrowth": fy1_eps_g,
            "fy0FcfB": fy0_fcf_b,
            "fy0GmPct": fy0_gm_pct,
            "q1eRevB": q1e_rev_b,
            "q1eRevGrowth": q1e_rev_g,
            "q1eEps": q1e_eps,
            "q1eEpsGrowth": q1e_eps_g,
            "q2eRevB": q2e_rev_b,
            "q2eRevGrowth": q2e_rev_g,
            "q2eEps": q2e_eps,
            "q2eEpsGrowth": q2e_eps_g,
            "analystCount": int(tgt_cnt or analyst_cnt or 0),
            "targetLow": tgt_low,
            "targetAvg": tgt_avg,
            "targetMedian": tgt_med,
            "targetHigh": tgt_high,
            "targetUpsidePct": tgt_upside,
        },
        "pillars": {
            "guidanceAndRunRate": p1_notes,
            "demandOutlook": p2_notes,
            "marginAndCashReality": p3_notes,
            "conditions": p4_conds,
            "risks": p4_risks,
        },
    })


def main():
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    quotes = prices.get("quotes", {})
    chat_idx = json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8")) if CHAT_INDEX_PATH.exists() else {}
    chat_by_slug = {c["slug"]: c for c in (chat_idx.get("stocks") or []) if "slug" in c}
    orig12 = json.loads(ORIG12_PATH.read_text(encoding="utf-8")) if ORIG12_PATH.exists() else {}

    slugs = sorted([
        p.parent.name for p in ROOT.glob("*/index.html")
        if p.parent.name not in NON_STOCK_DIRS
    ])

    items = []
    for slug in slugs:
        q = quotes.get(slug, {})
        yf_ticker = q.get("ticker") or slug.upper()
        symbol = q.get("symbol") or yf_ticker.split(".")[0]
        s8q_path = SANKEY_DIR / f"{slug}.json"
        s8q = json.loads(s8q_path.read_text(encoding="utf-8")) if s8q_path.exists() else {}
        res_path = RESEARCH_DIR / f"{slug}.json"
        res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        raw_path = RAW_YF_DIR / f"{slug}.json"
        raw_yf = json.loads(raw_path.read_text(encoding="utf-8")) if raw_path.exists() else {}
        chat = chat_by_slug.get(slug, {})
        o12 = orig12.get(slug, {})
        items.append({
            "slug": slug,
            "symbol": symbol,
            "yf_ticker": yf_ticker,
            "name": (res.get("name") or raw_yf.get("name") or chat.get("name") or symbol),
            "category": (res.get("category") or chat.get("category") or ""),
            "fin_cur": s8q.get("finCur") or o12.get("fin_cur") or q.get("currency") or "USD",
            "price_cur": q.get("currency") or "USD",
            "cur_price": clean_num(q.get("price")),
            "s8q": s8q,
            "res": res,
            "raw_yf": raw_yf,
            "chat": chat,
        })

    sa_results = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fetch_forecast, it["slug"], it["yf_ticker"]): it["slug"] for it in items}
        for fut in as_completed(futs):
            slug = futs[fut]
            try:
                sa_results[slug] = fut.result()
            except Exception:
                sa_results[slug] = None

    all_out = {}
    lv_cnt = {"high": 0, "conditional": 0, "stretched": 0}
    sa_cnt = 0
    for it in items:
        sa_fc = sa_results.get(it["slug"])
        if sa_fc:
            sa_cnt += 1
        rec = build_audit_for_slug(it, sa_fc)
        all_out[it["slug"]] = rec
        lv_cnt[rec["verdictLevel"]] += 1
        (OUT_DIR / f"{it['slug']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

    bundle = {
        "updatedCET": datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET"),
        "totalStocks": len(all_out),
        "stocks": {k: all_out[k] for k in sorted(all_out)},
    }
    OUT_ALL_PATH.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    print(f"GUIDANCE_AUDIT_BUILT total={len(all_out)}/{len(slugs)} sa_forecast={sa_cnt} levels={lv_cnt}")


if __name__ == "__main__":
    main()
