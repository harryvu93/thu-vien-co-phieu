import html
import json
import math
import sys
from pathlib import Path

from nvda_modules import (
    NVDA_JS_HELPERS,
    build_future_val_html,
    build_pnl_bullets_html,
    compute_future_model_2026_2030,
    compute_sankey_payload,
)

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw_yf"
RES_DIR = ROOT / "data" / "research"
PRICES_PATH = ROOT / "data" / "prices.json"
CHAT_INDEX_PATH = ROOT / "data" / "chat_index.json"
REPORTS_DIR = ROOT / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

PROTECTED_SLUGS = {
    "oscr", "nvda", "goog", "amzn", "mu", "saab", "lug",
    "mtrs", "lumi", "unh", "jpm", "sand", "abb",
}

FX_TO_USD = {
    "USD": 1.0,
    "EUR": 1.055,
    "GBP": 1.27,
    "GBp": 0.0127,
    "SEK": 0.0915,
    "NOK": 0.090,
    "DKK": 0.1415,
    "CHF": 1.13,
    "CAD": 0.71,
    "TWD": 0.0308,
    "KRW": 0.000759,
}

LEGEND_ORDER = [
    ("graham", "Benjamin Graham", "Sinh tồn & Bảng CĐKT"),
    ("irving_fisher", "Irving Fisher", "Dòng tiền & Khiêm tốn"),
    ("philip_fisher", "Philip Fisher", "Scuttlebutt & R&D"),
    ("buffett", "Warren Buffett", "Con hào & ROIC"),
    ("munger", "Charlie Munger", "Đảo ngược & Động lực"),
    ("lynch", "Peter Lynch", "Vòng đời & PEG"),
    ("dalio", "Ray Dalio", "Chu kỳ Vĩ mô & Tín dụng"),
    ("housel", "Morgan Housel", "Trụ vững & Sai số"),
]


def sanitize(text):
    if text is None:
        return ""
    s = str(text)
    return s.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def esc(text):
    return html.escape(sanitize(text), quote=True)


def safe_json_for_script(obj):
    s = json.dumps(sanitize_obj(obj), ensure_ascii=False)
    return s.replace("</", "<\\/")


def sanitize_obj(obj):
    if isinstance(obj, str):
        return sanitize(obj)
    if isinstance(obj, list):
        return [sanitize_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize_obj(v) for k, v in obj.items()}
    return obj


def md_escape_dollars(text):
    """Escape literal $ in Markdown prose outside inline code spans."""
    s = sanitize(text)
    parts = s.split("`")
    for idx in range(0, len(parts), 2):
        parts[idx] = parts[idx].replace("\\$", "$").replace("$", "\\$")
    return "`".join(parts)


def fmt_vi(num, dec=2):
    if num is None or (isinstance(num, float) and (math.isnan(num) or math.isinf(num))):
        return "N/A"
    s = f"{float(num):,.{dec}f}"
    s = s.replace(",", "_TMP_").replace(".", ",").replace("_TMP_", ".")
    return s


def fmt_price(val, cur="USD"):
    if val is None:
        return "N/A"
    cur = sanitize(cur or "USD")
    v = float(val)
    neg = "-" if v < 0 else ""
    av = abs(v)
    if cur in ("KRW", "JPY"):
        dec = 0
    elif cur == "GBp":
        dec = 1 if av >= 100 else 2
    else:
        dec = 2 if av >= 1 else 3
    num_s = fmt_vi(av, dec)
    if cur == "USD":
        return f"{neg}${num_s}"
    if cur == "EUR":
        return f"{neg}€{num_s}"
    if cur == "GBP":
        return f"{neg}£{num_s}"
    return f"{neg}{num_s} {cur}"


def fx_fin_to_trade(fin_cur, trade_cur):
    if fin_cur == trade_cur:
        return 1.0
    r_fin = FX_TO_USD.get(fin_cur, 1.0)
    r_trade = FX_TO_USD.get(trade_cur, 1.0)
    return round(r_fin / r_trade, 6)


def fmt_scale_money(val, cur="USD"):
    if val is None:
        return "N/A"
    cur = sanitize(cur or "USD")
    v = float(val)
    sign = "-" if v < 0 else ""
    av = abs(v)
    prefix = "$" if cur == "USD" else ""
    suffix = "" if cur == "USD" else f" {cur}"
    if av >= 1e12:
        return f"{sign}{prefix}{fmt_vi(av / 1e12, 2)}T{suffix}"
    if av >= 1e9:
        return f"{sign}{prefix}{fmt_vi(av / 1e9, 2)}B{suffix}"
    if av >= 1e6:
        return f"{sign}{prefix}{fmt_vi(av / 1e6, 1)}M{suffix}"
    if av >= 1e3:
        return f"{sign}{prefix}{fmt_vi(av / 1e3, 1)}K{suffix}"
    return f"{sign}{prefix}{fmt_vi(av, 2)}{suffix}"


def fmt_pct_ratio(val, dec=1):
    if val is None:
        return "N/A"
    return f"{fmt_vi(float(val) * 100.0, dec)}%"


def fmt_signed_pct(val, dec=1):
    if val is None:
        return "N/A"
    v = float(val)
    sign = "+" if v > 0 else ("-" if v < 0 else "")
    return f"{sign}{fmt_vi(abs(v), dec)}%"


def fmt_num_plain(val, dec=1):
    if val is None:
        return "N/A"
    return fmt_vi(float(val), dec)


def fmt_int_shares(val):
    if val is None:
        return "N/A"
    v = float(val)
    if v >= 1e9:
        return f"{fmt_vi(v / 1e9, 2)}B cp"
    if v >= 1e6:
        return f"{fmt_vi(v / 1e6, 2)}M cp"
    if v >= 1e3:
        return f"{fmt_vi(v / 1e3, 1)}K cp"
    return f"{int(round(v))} cp"


def short_period(p):
    if not p:
        return "N/A"
    if len(p) >= 7:
        return f"{p[5:7]}/{p[:4]}"
    return p


def load_live_prices():
    if PRICES_PATH.exists():
        try:
            return sanitize_obj(json.loads(PRICES_PATH.read_text(encoding="utf-8")))
        except Exception:
            return {}
    return {}


def load_peer_catalog():
    """Load standardized comparable metrics across all 135 library stocks."""
    catalog = {}
    if CHAT_INDEX_PATH.exists():
        try:
            ci = sanitize_obj(json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8")))
            for st in ci.get("stocks") or []:
                s = st["slug"]
                cur = st.get("currency") or "USD"
                mcap = st.get("market_cap")
                mcap_usd = float(mcap) * FX_TO_USD.get(cur, 1.0) if mcap is not None else None
                catalog[s] = {
                    "slug": s,
                    "symbol": st.get("symbol") or s.upper(),
                    "name": st.get("name") or s.upper(),
                    "category": st.get("category") or "",
                    "currency": cur,
                    "mcap": mcap,
                    "mcap_usd": mcap_usd,
                    "pe_fwd": st.get("pe_fwd"),
                    "pe_trail": st.get("pe_trail"),
                    "ev_ebitda": st.get("ev_ebitda"),
                    "gross_margin": st.get("gross_margin"),
                    "ebit_margin": st.get("ebit_margin"),
                    "rev_growth": st.get("rev_growth"),
                    "roe": st.get("roe"),
                    "score_avg": st.get("score_avg"),
                    "has_full_raw": False,
                }
        except Exception:
            pass

    for rp in RAW_DIR.glob("*.json"):
        slug = rp.stem
        try:
            raw = sanitize_obj(json.loads(rp.read_text(encoding="utf-8")))
        except Exception:
            continue
        q = raw.get("quote") or {}
        m = raw.get("multiples") or {}
        pb = raw.get("profitability_and_balance") or {}
        cur = q.get("currency") or "USD"
        mcap = q.get("market_cap")
        mcap_usd = float(mcap) * FX_TO_USD.get(cur, 1.0) if mcap is not None else None

        score_avg = (catalog.get(slug) or {}).get("score_avg")
        res_p = RES_DIR / f"{slug}.json"
        if res_p.exists():
            try:
                rj = json.loads(res_p.read_text(encoding="utf-8"))
                lg = rj.get("legends") or {}
                vals = [float(lg[k]["score"]) for k, _, _ in LEGEND_ORDER if k in lg and lg[k].get("score") is not None]
                if len(vals) == 8:
                    score_avg = round(sum(vals) / 8.0, 1)
                cat = rj.get("category") or raw.get("category") or ""
            except Exception:
                cat = raw.get("category") or ""
        else:
            cat = raw.get("category") or ""

        catalog[slug] = {
            "slug": slug,
            "symbol": raw.get("symbol") or slug.upper(),
            "name": raw.get("name") or slug.upper(),
            "category": cat,
            "currency": cur,
            "mcap": mcap,
            "mcap_usd": mcap_usd,
            "pe_fwd": m.get("forward_pe") or m.get("trailing_pe"),
            "pe_trail": m.get("trailing_pe"),
            "ev_ebitda": m.get("ev_to_ebitda"),
            "gross_margin": pb.get("gross_margins"),
            "ebit_margin": pb.get("operating_margins"),
            "rev_growth": pb.get("revenue_growth"),
            "roe": pb.get("roe"),
            "score_avg": score_avg,
            "has_full_raw": True,
        }
    return catalog


def select_peers(slug, category, res, catalog):
    """Return [target_peer_dict, peer1, peer2, ...] (target first for consistent highlight)."""
    target = catalog.get(slug)
    if not target:
        return []
    chosen = []
    seen = {slug}
    for ps in (res.get("peer_slugs") or []):
        if ps in catalog and ps not in seen:
            chosen.append(catalog[ps])
            seen.add(ps)
            if len(chosen) >= 5:
                break

    if len(chosen) < 4:
        t_mcap = target.get("mcap_usd") or 1e10
        same_cat = [
            v for k, v in catalog.items()
            if k not in seen and v.get("category") == category and v.get("has_full_raw")
        ]
        same_cat.sort(key=lambda x: abs(math.log10(max(1e6, x.get("mcap_usd") or 1e9)) - math.log10(max(1e6, t_mcap))))
        for item in same_cat:
            chosen.append(item)
            seen.add(item["slug"])
            if len(chosen) >= 5:
                break

    return [target] + chosen[:5]


def build_market_price_bar_html(slug, raw, base_date, live_q=None, live_meta=None):
    q = raw["quote"]
    cur = (live_q or {}).get("currency") or q.get("currency") or "USD"
    price = float((live_q or {}).get("price") or q.get("price") or 0.0)
    prev_close = float((live_q or {}).get("prevClose") or q.get("prev_close") or price)
    chg_abs = (live_q or {}).get("changeAbs")
    if chg_abs is None:
        chg_abs = q.get("change_abs")
    if chg_abs is None:
        chg_abs = price - prev_close
    chg_pct = (live_q or {}).get("changePct")
    if chg_pct is None:
        chg_pct = q.get("change_pct")
    if chg_pct is None:
        chg_pct = ((price - prev_close) / prev_close * 100.0) if prev_close else 0.0
    pill_cls = "pos" if chg_pct >= 0 else "neg"
    sign_abs = "+" if chg_abs > 0 else ("-" if chg_abs < 0 else "")
    abs_money = fmt_price(abs(chg_abs), cur)
    chg_text = f"{sign_abs}{abs_money} / {fmt_signed_pct(chg_pct, 2)}"
    exch = (live_q or {}).get("exchange") or q.get("exchange") or "Market"
    low52_v = (live_q or {}).get("week52Low") if (live_q or {}).get("week52Low") is not None else q.get("week52_low")
    high52_v = (live_q or {}).get("week52High") if (live_q or {}).get("week52High") is not None else q.get("week52_high")
    low52 = fmt_price(low52_v, cur) if low52_v is not None else "N/A"
    high52 = fmt_price(high52_v, cur) if high52_v is not None else "N/A"
    fetched_cet = (live_q or {}).get("quoteTimeCET") or (live_meta or {}).get("fetchedAtCET") or raw.get("fetched_at_cet") or f"{base_date} CET"
    base_price_v = float((live_q or {}).get("basePrice") or q.get("price") or price)
    base_str = f"{fmt_price(base_price_v, cur)} ({base_date})"
    vs_base = float((live_q or {}).get("vsBasePct") if (live_q or {}).get("vsBasePct") is not None else (((price / base_price_v) - 1.0) * 100.0 if base_price_v else 0.0))
    return f"""<!-- MARKET_PRICE_BAR_START -->
<div class="market-price-bar" id="market-price-bar" data-price-key="{esc(slug)}">
  <div class="mpb-grid">
    <div class="mpb-cell">
      <div class="mpb-k">Thị giá mới nhất ({esc(exch)}: {esc(raw['symbol'])})</div>
      <div class="mpb-v"><span id="mpb-price">{esc(fmt_price(price, cur))}</span><span id="mpb-chg" class="mpb-pill {pill_cls}">{esc(chg_text)}</span></div>
      <div class="mpb-sub" id="mpb-prev">Đóng cửa phiên trước: {esc(fmt_price(prev_close, cur))}</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Ngày &amp; Giờ chốt giá</div>
      <div class="mpb-v"><span class="mpb-dot live" id="mpb-dot"></span><span id="mpb-time-cet">{esc(fetched_cet)}</span></div>
      <div class="mpb-sub" id="mpb-session">{esc(exch)} · Phiên tham chiếu Yahoo Finance</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Biên độ 52 tuần &amp; Đồng bộ</div>
      <div class="mpb-v" id="mpb-52w">{esc(low52)} - {esc(high52)}</div>
      <div class="mpb-sub" id="mpb-sync">Đồng bộ: {esc(fetched_cet)} · Yahoo Finance (v8/finance/chart)</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Mốc giá nền lập BCTC</div>
      <div class="mpb-v" id="mpb-base">{esc(base_str)}</div>
      <div class="mpb-sub" id="mpb-vs-base">Biến động từ ngày lập: {esc(fmt_signed_pct(vs_base, 1))} (bảng định giá neo giá nền)</div>
    </div>
  </div>
</div>
<!-- MARKET_PRICE_BAR_END -->"""


def compute_stress_fallback(rev_b, ebit_margin, tax_rate, target_pe, shares_m, net_cash_b, fx, cur, price, pb):
    sh = max(1.0, shares_m)
    cash = pb.get("total_cash") or 0.0
    debt = pb.get("total_debt") or 0.0
    cr = pb.get("current_ratio")
    surv_note = (
        f"Tiền mặt gộp {fmt_scale_money(cash, 'USD')} / Nợ {fmt_scale_money(debt, 'USD')}"
        + (f" (Current Ratio {fmt_num_plain(cr, 2)}x)" if cr else "")
    )
    layers = []
    specs = [
        ("Tầng 1 - Cơ sở Chuẩn hóa", "Doanh thu giữ nền TTM, biên EBIT bình thường hóa theo Base Case, bội số mục tiêu giữ nguyên.", 1.0, 1.0, 1.0),
        ("Tầng 2 - Nén Biên LN (-25% EBIT)", "Tăng trưởng chậm lại (-6% doanh thu) và áp lực cạnh tranh/chi phí ép biên EBIT giảm 25%, bội số nén 18%.", 0.94, 0.75, 0.82),
        ("Tầng 3 - Suy thoái Vĩ mô (-45% EBIT)", "Cú sốc cầu hệ thống (-15% doanh thu), đòn bẩy hoạt động kéo giảm 45% biên EBIT, bội số về vùng phòng thủ (-30%).", 0.85, 0.55, 0.70),
    ]
    for title, assump, r_mul, e_mul, p_mul in specs:
        r_v = rev_b * r_mul
        e_v = ebit_margin * e_mul if ebit_margin > 0 else ebit_margin - 4.0
        pe_v = max(6.0, target_pe * p_mul)
        nopat = r_v * (e_v / 100.0) * (1.0 - tax_rate / 100.0)
        eq_val = max(0.0, nopat * pe_v + net_cash_b * (0.2 if nopat > 0 else 0.0))
        fv = ((eq_val * 1000.0) / sh) * fx
        dd = ((fv / price) - 1.0) * 100.0 if price else 0.0
        layers.append({
            "layer": title,
            "assumptions": assump,
            "implied_ebit_margin": f"{fmt_vi(e_v, 1)}%",
            "fair_value": fmt_price(fv, cur),
            "downside_pct": fmt_signed_pct(dd, 1),
            "survival_verdict": "Đạt chuẩn an toàn bảng CĐKT: " + surv_note if cash >= debt * 0.5 else "Cần theo dõi kỳ hạn nợ: " + surv_note,
        })
    return layers


def build_risk_matrix_rows(res):
    rm = res.get("risk_matrix") or []
    if rm:
        return rm
    out = []
    for idx, txt in enumerate((res.get("reasons_not_to_buy") or [])[:4]):
        p = 4 if idx == 0 else 3
        imp = 4 if idx < 2 else 3
        out.append({
            "title": txt[:76] + ("..." if len(txt) > 76 else ""),
            "category": "Phản đề Munger",
            "prob": p,
            "impact": imp,
            "exposure": txt,
            "mitigation": "Theo dõi qua BCTC quý và ngưỡng phá vỡ trong mục Phản đề.",
        })
    for idx, txt in enumerate((res.get("falsification_triggers") or [])[:2]):
        out.append({
            "title": txt[:76] + ("..." if len(txt) > 76 else ""),
            "category": "Ngưỡng Bác bỏ",
            "prob": 3,
            "impact": 4,
            "exposure": txt,
            "mitigation": "Kích hoạt hạ tỷ trọng hoặc tái đánh giá nếu xảy ra 2 quý liên tiếp.",
        })
    return out


def render_one(slug, live_prices=None, peer_catalog=None):
    if slug in PROTECTED_SLUGS:
        print(f"[SKIP] {slug} is protected.")
        return
    raw_path = RAW_DIR / f"{slug}.json"
    res_path = RES_DIR / f"{slug}.json"
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing raw_yf JSON: {raw_path}")
    if not res_path.exists():
        raise FileNotFoundError(f"Missing research JSON: {res_path}")

    raw = sanitize_obj(json.loads(raw_path.read_text(encoding="utf-8")))
    res = sanitize_obj(json.loads(res_path.read_text(encoding="utf-8")))
    if live_prices is None:
        live_prices = load_live_prices()
    if peer_catalog is None:
        peer_catalog = load_peer_catalog()

    live_q = (live_prices.get("quotes") or {}).get(slug)
    q = raw["quote"]
    mult = raw["multiples"]
    pb = raw["profitability_and_balance"]
    tgt = raw.get("analyst_targets", {})
    prof = raw.get("profile", {})
    inst_holders = raw.get("institutional_holders", [])
    mf_holders = raw.get("mutualfund_holders", [])
    officers = raw.get("officers", [])
    q_fin = list(reversed((raw.get("quarterly_financials") or [])[:6]))
    a_fin = list(reversed((raw.get("annual_financials") or [])[:4]))
    news = raw.get("news", [])

    cur = (live_q or {}).get("currency") or q.get("currency") or "USD"
    fin_cur = q.get("financial_currency") or cur
    price = float((live_q or {}).get("price") or q.get("price") or 0.0)
    prev_close = float((live_q or {}).get("prevClose") or q.get("prev_close") or price)
    chg_abs = (live_q or {}).get("changeAbs") if (live_q or {}).get("changeAbs") is not None else (q.get("change_abs") if q.get("change_abs") is not None else (price - prev_close))
    chg_pct = (live_q or {}).get("changePct") if (live_q or {}).get("changePct") is not None else (q.get("change_pct") if q.get("change_pct") is not None else ((price - prev_close) / prev_close * 100.0 if prev_close else 0.0))
    fetched_cet = (live_q or {}).get("quoteTimeCET") or live_prices.get("fetchedAtCET") or raw.get("fetched_at_cet") or "04/12/2026 17:01 CET"
    base_date = (live_q or {}).get("baseDate") or (raw.get("fetched_at_cet") or "03/12/2026").split(" ")[0]

    symbol = raw["symbol"]
    name = raw["name"]
    category = res.get("category") or raw.get("category") or "Cổ phiếu"
    sub_sector = res.get("sub_sector") or prof.get("industry_yf") or category
    lynch_type = res.get("lynch_type") or "Stalwart"

    scen = res["scenarios"]
    bear = scen["bear"]
    base = scen["base"]
    bull = scen["bull"]
    p_bear = float(bear["price"])
    p_base = float(base["price"])
    p_bull = float(bull["price"])
    w_bear = float(bear["prob"]) / 100.0
    w_base = float(base["prob"]) / 100.0
    w_bull = float(bull["prob"]) / 100.0
    ev_price = round(w_bear * p_bear + w_base * p_base + w_bull * p_bull, 2)
    ev_upside = ((ev_price / price) - 1.0) * 100.0 if price else 0.0
    bear_delta = ((p_bear / price) - 1.0) * 100.0 if price else 0.0
    base_delta = ((p_base / price) - 1.0) * 100.0 if price else 0.0
    bull_delta = ((p_bull / price) - 1.0) * 100.0 if price else 0.0
    rr_ratio = abs((p_base - price) / (price - p_bear)) if (price > p_bear and p_base > price) else (abs(ev_upside / bear_delta) if bear_delta < 0 else 2.0)

    legends = res["legends"]
    avg_score = round(sum(float(legends[k]["score"]) for k, _, _ in LEGEND_ORDER) / 8.0, 1)

    f13 = res["institutional_13f"]
    acct = res["accounting_audit"]
    moat = res["moat_and_macro"]
    vmod = res.get("valuation_model") or {}

    sim_price = round(price, 2)
    shares_m = float(vmod.get("shares_m") or ((q.get("implied_shares_outstanding") or q.get("shares_outstanding") or 1e9) / 1e6))
    rev_b = float(vmod.get("base_rev_b") or ((pb.get("total_revenue") or 10e9) / 1e9))
    rev_growth = float(vmod.get("rev_growth_pct") or ((pb.get("revenue_growth") or 0.08) * 100.0))
    ebit_margin = float(vmod.get("ebit_margin_pct") or ((pb.get("operating_margins") or 0.15) * 100.0))
    tax_rate = float(vmod.get("tax_rate_pct") or 18.0)
    target_pe = float(vmod.get("target_pe") or (mult.get("forward_pe") or mult.get("trailing_pe") or 18.0))
    wacc_pct = float(vmod.get("wacc_pct") or 9.5)
    term_g = float(vmod.get("term_growth_pct") or 2.8)
    is_bank = (category == "Tài chính & Ngân hàng") or ("Financial" in (prof.get("sector_yf") or "")) or (slug == "ntrs")
    if is_bank:
        net_cash_b = 0.0
    else:
        net_cash_b = float(vmod.get("net_cash_b") if vmod.get("net_cash_b") is not None else (((pb.get("total_cash") or 0) - (pb.get("total_debt") or 0)) / 1e9))
    fx_ratio = fx_fin_to_trade(fin_cur, cur)

    # Hero KPI chips
    chips_html = [
        f'<span class="chip">Cập nhật: {esc(fetched_cet.split(" ")[0])}</span>',
        f'<span class="chip">{esc(symbol)}: {esc(fmt_price(price, cur))} · Vốn hóa {esc(fmt_scale_money(q.get("market_cap"), cur))}</span>',
        f'<span class="chip">Nhóm Lynch: {esc(lynch_type)}</span>',
        f'<span class="chip">Sub-sector: {esc(sub_sector)}</span>',
        f'<span class="chip">8 Huyền thoại: {esc(fmt_vi(avg_score, 1))}/10</span>',
        f'<span class="chip">EV Trọng số: {esc(fmt_price(ev_price, cur))} ({esc(fmt_signed_pct(ev_upside, 1))})</span>',
    ]
    for k in (res.get("kpis") or [])[:4]:
        chips_html.append(f'<span class="chip">{esc(k["label"])}: {esc(k["value"])}</span>')

    exec_paras = "\n".join(f"<p>{esc(p)}</p>" for p in (res.get("executive_summary") or []))

    # Subsector KPIs table
    sub_rows = []
    for r in (res.get("subsector_kpis") or []):
        st = r.get("status", "pos")
        cls = "text-pos" if st == "pos" else ("text-neg" if st == "neg" else "text-warn")
        sub_rows.append(
            f"<tr><td><strong>{esc(r['metric'])}</strong></td>"
            f"<td>{esc(r['current'])}</td>"
            f"<td>{esc(r['benchmark'])}</td>"
            f"<td class=\"{cls}\">{esc(r['assessment'])}</td></tr>"
        )

    # Section 2: Segment P&L + NVDA Income Statement Sankey + Geographies
    segments = res.get("segments") or []
    geographies = res.get("geographies") or []
    rev_ttm = pb.get("total_revenue") or (rev_b * 1e9)
    gm_r = pb.get("gross_margins")
    om_r = pb.get("operating_margins")
    pm_r = pb.get("profit_margins")
    fcf_ttm = pb.get("free_cashflow")
    ocf_ttm = pb.get("operating_cashflow")
    gp_est = (rev_ttm * gm_r) if (rev_ttm and gm_r is not None) else None
    oi_est = (rev_ttm * om_r) if (rev_ttm and om_r is not None) else None
    ni_est = (rev_ttm * pm_r) if (rev_ttm and pm_r is not None) else None

    sankey_payload = compute_sankey_payload(
        symbol=symbol,
        fin_cur=fin_cur,
        rev_ttm=rev_ttm,
        gross_profit=gp_est,
        ebit=oi_est,
        net_income=ni_est,
        fcf=fcf_ttm,
        segments=segments,
        is_bank=is_bank,
    )
    pnl_bullets_html = build_pnl_bullets_html(sankey_payload)

    w52_low_v = (live_q or {}).get("week52Low") if (live_q or {}).get("week52Low") is not None else q.get("week52_low")
    future_model = compute_future_model_2026_2030(
        rev_b=rev_b,
        rev_growth=rev_growth,
        ebit_margin=ebit_margin,
        tax_rate=tax_rate,
        target_pe=target_pe,
        term_g=term_g,
        shares_m=shares_m,
        net_cash_b=net_cash_b,
        fx_ratio=fx_ratio,
        price=price,
        cur=cur,
        fin_cur=fin_cur,
        p_bear=p_bear,
        p_base=p_base,
        p_bull=p_bull,
        w_bear=w_bear,
        w_base=w_base,
        w_bull=w_bull,
        fcf_ttm=fcf_ttm,
        week52_low=w52_low_v,
    )
    future_model["svg_payload"]["symbol"] = symbol
    future_val_html = build_future_val_html(future_model, symbol, fin_cur, cur, slug)

    seg_rows_html = []
    if segments:
        for sg in segments:
            yg = sanitize(sg.get("yoy_growth") or "N/A")
            y_cls = "text-pos" if yg.startswith("+") else ("text-neg" if yg.startswith("-") else "")
            sh_pct = sg.get("share_pct")
            sh_s = f"{fmt_vi(sh_pct, 1)}%" if sh_pct is not None else "N/A"
            seg_rows_html.append(
                f"<tr><td><strong>{esc(sg.get('name'))}</strong></td>"
                f"<td>{esc(sg.get('revenue'))}</td>"
                f"<td><strong>{esc(sh_s)}</strong></td>"
                f"<td class=\"{y_cls}\">{esc(yg)}</td>"
                f"<td>{esc(sg.get('margin_or_ebit') or 'N/A')}</td>"
                f"<td>{esc(sg.get('note'))}</td></tr>"
            )
    else:
        bridge_items = [
            ("Tổng Doanh thu (TTM)", fmt_scale_money(rev_ttm, fin_cur), "100,0%", fmt_pct_ratio(pb.get("revenue_growth"), 1), "Doanh thu hợp nhất toàn tập đoàn"),
            ("Lợi nhuận Gộp (Gross Profit)", fmt_scale_money(gp_est, fin_cur), fmt_pct_ratio(gm_r, 1), "Đo lường biên gộp", "Sức mạnh định giá trước chi phí OpEx/R&D"),
            ("Lợi nhuận Hoạt động (EBIT)", fmt_scale_money(oi_est, fin_cur), fmt_pct_ratio(om_r, 1), "Đòn bẩy vận hành", "Hiệu suất cốt lõi sau SG&A và R&D"),
            ("Lợi nhuận Ròng (Net Income)", fmt_scale_money(ni_est, fin_cur), fmt_pct_ratio(pm_r, 1), fmt_pct_ratio(pb.get("earnings_growth"), 1), "Lợi nhuận thuộc về cổ đông sau thuế/lãi vay"),
            ("Dòng tiền Hoạt động / FCF", f"{fmt_scale_money(ocf_ttm, fin_cur)} / {fmt_scale_money(fcf_ttm, fin_cur)}", f"{fmt_vi((fcf_ttm / rev_ttm) * 100.0, 1)}%" if (fcf_ttm and rev_ttm) else "N/A", "Chuyển hóa tiền", "Tiền mặt thực tế tạo ra sau CapEx"),
        ]
        for b_name, b_val, b_pct, b_yoy, b_note in bridge_items:
            seg_rows_html.append(
                f"<tr><td><strong>{esc(b_name)}</strong></td>"
                f"<td>{esc(b_val)}</td>"
                f"<td><strong>{esc(b_pct)}</strong></td>"
                f"<td>{esc(b_yoy)}</td>"
                f"<td>Biên lợi nhuận hợp nhất</td>"
                f"<td>{esc(b_note)}</td></tr>"
            )

    geo_chips = []
    for g_it in geographies:
        sh_g = f"{fmt_vi(g_it.get('share_pct'), 1)}%" if g_it.get("share_pct") is not None else ""
        geo_chips.append(
            f'<div class="geo-card"><div class="geo-reg">{esc(g_it.get("region"))} <strong>{esc(sh_g)}</strong></div>'
            f'<div class="geo-val">{esc(g_it.get("revenue_or_note"))}</div>'
            f'<div class="geo-trend">{esc(g_it.get("trend"))}</div></div>'
        )
    geo_block_html = (
        f'<h3>Phân bổ Địa lý &amp; Động lực Khu vực</h3><div class="geo-grid">{"".join(geo_chips)}</div>'
        if geo_chips else ""
    )

    # Working capital & cash conversion audit from raw_yf quarterly/annual
    latest_q = q_fin[-1] if q_fin else {}
    latest_a = a_fin[-1] if a_fin else {}
    wc_rev = latest_q.get("revenue") or latest_a.get("revenue")
    wc_rec = latest_q.get("receivables") or latest_a.get("receivables")
    wc_inv = latest_q.get("inventory") or latest_a.get("inventory")
    wc_ocf = latest_q.get("operating_cashflow") or pb.get("operating_cashflow")
    wc_capex = latest_q.get("capex")
    wc_ni = latest_q.get("net_income")
    rec_pct_s = f"{fmt_vi((wc_rec / wc_rev) * 100.0, 1)}%" if (wc_rec is not None and wc_rev) else "N/A"
    inv_pct_s = f"{fmt_vi((wc_inv / wc_rev) * 100.0, 1)}%" if (wc_inv is not None and wc_rev) else "N/A (mô hình dịch vụ/tài sản nhẹ)"
    capex_ocf_s = f"{fmt_vi((abs(wc_capex) / wc_ocf) * 100.0, 1)}%" if (wc_capex is not None and wc_ocf and wc_ocf > 0) else "N/A"
    cash_conv_s = f"{fmt_vi((wc_ocf / wc_ni) * 100.0, 0)}%" if (wc_ocf is not None and wc_ni and wc_ni > 0) else "N/A"
    wc_audit_html = (
        f'<div class="callout">'
        f'<strong>Kiểm toán Vốn lưu động &amp; Tái đầu tư CapEx (Kỳ gần nhất):</strong> '
        f'Phải thu / Doanh thu quý: <strong>{esc(rec_pct_s)}</strong> · '
        f'Hàng tồn kho / Doanh thu: <strong>{esc(inv_pct_s)}</strong> · '
        f'Cường độ CapEx / OCF: <strong>{esc(capex_ocf_s)}</strong> · '
        f'Tỷ lệ chuyển hóa OCF / Lợi nhuận ròng: <strong>{esc(cash_conv_s)}</strong>.'
        f'</div>'
    )

    # Quarterly table + CapEx
    q_rows_html = []
    for row in q_fin:
        rev_v = row.get("revenue")
        gp_v = row.get("gross_profit")
        oi_v = row.get("operating_income")
        ni_v = row.get("net_income")
        fcf_v = row.get("free_cashflow")
        capex_v = row.get("capex")
        gm_s = f"{fmt_vi((gp_v / rev_v) * 100.0, 1)}%" if (gp_v is not None and rev_v) else "N/A"
        om_s = f"{fmt_vi((oi_v / rev_v) * 100.0, 1)}%" if (oi_v is not None and rev_v) else "N/A"
        ni_cls = "text-pos" if (ni_v or 0) > 0 else ("text-neg" if (ni_v or 0) < 0 else "")
        q_rows_html.append(
            f"<tr><td><strong>{esc(short_period(row.get('period')))}</strong></td>"
            f"<td>{esc(fmt_scale_money(rev_v, fin_cur))}</td>"
            f"<td>{esc(gm_s)}</td>"
            f"<td>{esc(fmt_scale_money(oi_v, fin_cur))} ({esc(om_s)})</td>"
            f"<td class=\"{ni_cls}\">{esc(fmt_scale_money(ni_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(row.get('operating_cashflow'), fin_cur))} / {esc(fmt_scale_money(capex_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(fcf_v, fin_cur))}</td></tr>"
        )

    a_rows_html = []
    for row in a_fin:
        rev_v = row.get("revenue")
        ni_v = row.get("net_income")
        cash_v = row.get("total_cash")
        debt_v = row.get("total_debt")
        eq_v = row.get("equity")
        fcf_v = row.get("free_cashflow")
        a_rows_html.append(
            f"<tr><td><strong>FY {esc((row.get('period') or '')[:4])}</strong></td>"
            f"<td>{esc(fmt_scale_money(rev_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(row.get('operating_income'), fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(ni_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(fcf_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(cash_v, fin_cur))} / {esc(fmt_scale_money(debt_v, fin_cur))}</td>"
            f"<td>{esc(fmt_scale_money(eq_v, fin_cur))}</td></tr>"
        )

    pe_t = fmt_num_plain(mult.get("trailing_pe"), 1) + "x" if mult.get("trailing_pe") else "N/A"
    pe_f = fmt_num_plain(mult.get("forward_pe"), 1) + "x" if mult.get("forward_pe") else "N/A"
    pb_v = fmt_num_plain(mult.get("price_to_book"), 2) + "x" if mult.get("price_to_book") else "N/A"
    ev_eb = fmt_num_plain(mult.get("ev_to_ebitda"), 1) + "x" if mult.get("ev_to_ebitda") else "N/A"
    roe_s = fmt_pct_ratio(pb.get("roe"), 1) if pb.get("roe") is not None else "N/A"
    de_s = fmt_num_plain(pb.get("debt_to_equity"), 1) + "%" if pb.get("debt_to_equity") is not None else "N/A"

    # Section 4: Strategic Events & Earnings Call Highlights
    strat_events = res.get("strategic_events") or []
    event_cards_html = []
    if strat_events:
        for ev in strat_events:
            imp = ev.get("impact", "pos")
            ev_cls = "event-pos" if imp == "pos" else ("event-neg" if imp == "neg" else "event-warn")
            bdg_cls = "pos" if imp == "pos" else ("neg" if imp == "neg" else "warn")
            bdg_lbl = "Thuận lợi" if imp == "pos" else ("Rủi ro" if imp == "neg" else "Theo dõi")
            event_cards_html.append(
                f'<div class="event-card {ev_cls}">'
                f'<div class="event-meta"><span class="event-date">{esc(ev.get("date"))}</span>'
                f'<span class="f13-badge {bdg_cls}">{bdg_lbl}</span></div>'
                f'<h4>{esc(ev.get("title"))}</h4>'
                f'<p>{esc(ev.get("detail"))}</p>'
                f'<div class="event-takeaway"><strong>Hàm ý đầu tư:</strong> {esc(ev.get("takeaway"))}</div>'
                f'</div>'
            )
    else:
        for idx, (lbl, txt, cat_lbl) in enumerate([
            ("Chất xúc tác Tăng giá (Bull Catalyst)", bull.get("catalyst"), "pos"),
            ("Kịch bản Cơ sở (Base Catalyst)", base.get("catalyst"), "warn"),
            ("Chất xúc tác Giảm giá (Bear Catalyst)", bear.get("catalyst"), "neg"),
        ]):
            bdg_lbl = "Tích cực" if cat_lbl == "pos" else ("Bi quan" if cat_lbl == "neg" else "Trung tính")
            event_cards_html.append(
                f'<div class="event-card event-{cat_lbl}">'
                f'<div class="event-meta"><span class="event-date">2026-2027</span>'
                f'<span class="f13-badge {cat_lbl}">{bdg_lbl}</span></div>'
                f'<h4>{esc(lbl)}</h4><p>{esc(txt)}</p></div>'
            )

    ec = res.get("earnings_call_highlights") or {}
    if ec:
        debates_li = "".join(f"<li>{esc(x)}</li>" for x in (ec.get("key_debates") or []))
        ec_html = (
            f'<div class="f13-grid">'
            f'<div class="f13-card"><h4>Hướng dẫn &amp; Giọng điệu Ban Lãnh đạo ({esc(ec.get("quarter_label") or "Q3/2026")})</h4>'
            f'<p><strong>Guidance:</strong> {esc(ec.get("guidance"))}</p>'
            f'<p><strong>Thái độ điều hành:</strong> {esc(ec.get("management_tone"))}</p></div>'
            f'<div class="f13-card f13-warn"><h4>Trọng tâm Tranh luận với Giới Phân tích Phố Wall</h4>'
            f'<ul>{debates_li}</ul></div></div>'
        )
    else:
        ec_html = ""

    news_items_html = []
    for n in news[:5]:
        news_items_html.append(f"<li><strong>{esc(n.get('published') or '')}</strong> ({esc(n.get('publisher') or 'News')}): {esc(n.get('title'))}</li>")

    # Section 5: Peer Comparison Table & Chart
    peers = select_peers(slug, category, res, peer_catalog)
    peer_rows_html = []
    peer_chart_data = []
    for idx, p_it in enumerate(peers):
        is_t = (idx == 0)
        rc = ' class="row-highlight"' if is_t else ""
        pe_s = fmt_num_plain(p_it.get("pe_fwd"), 1) + "x" if p_it.get("pe_fwd") else "N/A"
        ev_s = fmt_num_plain(p_it.get("ev_ebitda"), 1) + "x" if p_it.get("ev_ebitda") else "N/A"
        gm_s = fmt_pct_ratio(p_it.get("gross_margin"), 1) if p_it.get("gross_margin") is not None else "N/A"
        em_s = fmt_pct_ratio(p_it.get("ebit_margin"), 1) if p_it.get("ebit_margin") is not None else "N/A"
        rg_s = fmt_pct_ratio(p_it.get("rev_growth"), 1) if p_it.get("rev_growth") is not None else "N/A"
        ro_s = fmt_pct_ratio(p_it.get("roe"), 1) if p_it.get("roe") is not None else "N/A"
        sc_s = fmt_num_plain(p_it.get("score_avg"), 1) + "/10" if p_it.get("score_avg") is not None else "N/A"
        mcap_disp = fmt_scale_money(p_it.get("mcap_usd"), "USD") if p_it.get("mcap_usd") else "N/A"
        tag = " (Mục tiêu)" if is_t else ""
        peer_rows_html.append(
            f"<tr{rc}><td><strong>{esc(p_it['symbol'])}{tag}</strong><br/><span style='font-size:11.5px;color:var(--muted);'>{esc(p_it['name'][:30])}</span></td>"
            f"<td>{esc(mcap_disp)}</td><td>{esc(pe_s)}</td><td>{esc(ev_s)}</td>"
            f"<td>{esc(gm_s)}</td><td>{esc(em_s)}</td><td>{esc(rg_s)}</td><td>{esc(ro_s)}</td><td><strong>{esc(sc_s)}</strong></td></tr>"
        )
        peer_chart_data.append({
            "symbol": p_it["symbol"],
            "isTarget": is_t,
            "pe": round(float(p_it["pe_fwd"]), 1) if (p_it.get("pe_fwd") is not None and float(p_it["pe_fwd"]) > 0 and float(p_it["pe_fwd"]) < 150) else None,
            "ebitMargin": round(float(p_it["ebit_margin"]) * 100.0, 1) if p_it.get("ebit_margin") is not None else None,
            "roe": round(float(p_it["roe"]) * 100.0, 1) if p_it.get("roe") is not None else None,
        })

    # Section 6: Officers & Insider / Capital Allocation
    off_rows = []
    for o in officers[:6]:
        pay_s = fmt_scale_money(o.get("total_pay"), fin_cur) if o.get("total_pay") else "N/A"
        age_s = str(o.get("age")) if o.get("age") else "N/A"
        off_rows.append(
            f"<tr><td><strong>{esc(o.get('name'))}</strong></td>"
            f"<td>{esc(o.get('title'))}</td>"
            f"<td>{esc(age_s)}</td>"
            f"<td>{esc(pay_s)}</td></tr>"
        )
    if not off_rows:
        off_rows.append('<tr><td colspan="4">Dữ liệu lương thưởng điều hành được công bố trong báo cáo thường niên / AGM của doanh nghiệp.</td></tr>')

    ic = res.get("insider_and_capital") or {}
    div_y_s = fmt_pct_ratio(mult.get("dividend_yield"), 2) if mult.get("dividend_yield") else "0,00% (chưa trả hoặc giữ lại tái đầu tư)"
    pay_r_s = fmt_pct_ratio(mult.get("payout_ratio"), 1) if mult.get("payout_ratio") is not None else "N/A"
    buyback_txt = ic.get("buyback_dividend") or f"Tỷ suất cổ tức hiện tại: {div_y_s}; Tỷ lệ chi trả lợi nhuận (Payout Ratio): {pay_r_s}."
    sbc_txt = ic.get("sbc_dilution") or f"Tổng cổ phiếu pha loãng tham chiếu: {fmt_int_shares(shares_m * 1e6)}; cần đối chiếu tốc độ phát hành cổ phiếu thưởng SBC hàng năm trên 10-Q/20-F."
    insider_txt = ic.get("insider_activity") or f"Tỷ lệ nắm giữ nội bộ & cổ đông sáng lập: {f13.get('insider_pct', 'N/A')}."
    voting_txt = ic.get("voting_structure") or "Cần kiểm tra cơ cấu cổ phiếu phổ thông / quyền biểu quyết kép (Dual-class) trong tài liệu ủy quyền Proxy Statement."

    # Section 7: Risk Matrix Table + Quadrant Data
    risk_rows = build_risk_matrix_rows(res)
    risk_rows_html = []
    risk_chart_data = []
    for idx, rk in enumerate(risk_rows[:6], 1):
        p_sc = int(rk.get("prob") or 3)
        i_sc = int(rk.get("impact") or 3)
        sev = p_sc * i_sc
        sev_cls = "text-neg" if sev >= 15 else ("text-warn" if sev >= 9 else "text-pos")
        risk_rows_html.append(
            f"<tr><td><strong>#{idx} {esc(rk.get('title'))}</strong></td>"
            f"<td>{esc(rk.get('category'))}</td>"
            f"<td class=\"{sev_cls}\"><strong>{p_sc}/5 · {i_sc}/5</strong> (Điểm {sev})</td>"
            f"<td>{esc(rk.get('exposure'))}</td>"
            f"<td>{esc(rk.get('mitigation'))}</td></tr>"
        )
        risk_chart_data.append({
            "idx": idx,
            "title": rk.get("title") or "",
            "category": rk.get("category") or "",
            "prob": max(1, min(5, p_sc)),
            "impact": max(1, min(5, i_sc)),
        })

    # Section 8: Form 13F
    effective_holders = inst_holders if inst_holders else (f13.get("custom_holders") or [])
    inst_rows = []
    for idx, h in enumerate(effective_holders[:8]):
        pct_s = fmt_pct_ratio(h.get("pct_held"), 2) if h.get("pct_held") is not None else "N/A"
        sh_s = fmt_int_shares(h.get("shares"))
        val_s = fmt_scale_money(h.get("value"), cur)
        if h.get("note"):
            pc_cls = ""
            chg_cell = esc(h.get("note"))
        else:
            pc = h.get("pct_change")
            pc_cls = "text-pos" if (pc or 0) > 0 else ("text-neg" if (pc or 0) < 0 else "")
            pc_s = fmt_signed_pct((pc or 0) * 100.0, 2) if pc is not None else "0,00%"
            dt_s = h.get("date_reported") or "Q3/2026"
            chg_cell = f"{esc(pc_s)} ({esc(dt_s)})"
        row_cls = ' class="row-highlight"' if idx == 0 else ""
        inst_rows.append(
            f"<tr{row_cls}><td><strong>{esc(h.get('holder'))}</strong></td>"
            f"<td><strong>{esc(pct_s)}</strong></td>"
            f"<td>{esc(sh_s)}</td>"
            f"<td>{esc(val_s)}</td>"
            f"<td class=\"{pc_cls}\">{chg_cell}</td></tr>"
        )
    if not inst_rows:
        inst_rows.append(
            f"<tr><td colspan=\"5\">Chưa phát sinh kỳ Form 13F sau IPO hoặc sở hữu qua sổ cổ đông địa phương / Euroclear "
            f"(Tổng định chế: {esc(f13.get('inst_pct', 'N/A'))}; Nội bộ: {esc(f13.get('insider_pct', 'N/A'))}).</td></tr>"
        )

    mf_list_items = []
    for m in mf_holders[:5]:
        pct_s = fmt_pct_ratio(m.get("pct_held"), 2) if m.get("pct_held") is not None else "N/A"
        mf_list_items.append(f"<li><strong>{esc(m.get('holder'))}:</strong> {esc(pct_s)} ({esc(fmt_int_shares(m.get('shares')))})</li>")
    for note in (f13.get("qoq_notes") or []):
        mf_list_items.append(f"<li>{esc(note)}</li>")

    # Section 9: 3-Layer Stress Test
    stress_rows = res.get("stress_test") or compute_stress_fallback(
        rev_b, ebit_margin, tax_rate, target_pe, shares_m, net_cash_b, fx_ratio, cur, price, pb
    )
    stress_rows_html = []
    for st in stress_rows:
        dd_s = sanitize(st.get("downside_pct") or "")
        dd_cls = "text-pos" if dd_s.startswith("+") else ("text-neg" if dd_s.startswith("-") else "")
        stress_rows_html.append(
            f"<tr><td><strong>{esc(st.get('layer'))}</strong></td>"
            f"<td>{esc(st.get('assumptions'))}</td>"
            f"<td><strong>{esc(st.get('implied_ebit_margin'))}</strong></td>"
            f"<td><strong>{esc(st.get('fair_value'))}</strong></td>"
            f"<td class=\"{dd_cls}\">{esc(dd_s)}</td>"
            f"<td>{esc(st.get('survival_verdict'))}</td></tr>"
        )

    # Section 10: Independent Commentary + 8 Legends + 3 Layers
    ind_comm = res.get("independent_commentary") or [
        {"title": "Luận điểm Cốt lõi Khác biệt với Đồng thuận", "angle": "info", "body": res.get("verdict_summary")},
        {"title": "Kiểm tra Phản đề & Kỷ luật Biên an toàn", "angle": "warn", "body": (res.get("reasons_not_to_buy") or [""])[0]},
    ]
    ind_cards_html = []
    for ic_item in ind_comm:
        ang = ic_item.get("angle", "info")
        border_c = "var(--success)" if ang == "pos" else ("var(--error)" if ang == "neg" else ("var(--warning)" if ang == "warn" else "var(--primary)"))
        ind_cards_html.append(
            f'<div class="commentary-card" style="border-top-color:{border_c};">'
            f'<h4>{esc(ic_item.get("title"))}</h4>'
            f'<p>{esc(ic_item.get("body"))}</p></div>'
        )

    legend_cards_html = []
    for idx, (k, lname, lsub) in enumerate(LEGEND_ORDER):
        sc = float(legends[k]["score"])
        color_var = f"var(--c{(idx % 6) + 1})"
        badge_cls = "pos" if sc >= 7.5 else ("warn" if sc >= 6.0 else "neg")
        legend_cards_html.append(
            f'<div class="commentary-card" style="border-top-color:{color_var};">'
            f'<h4>{esc(lname)} - {esc(lsub)} <span class="f13-badge {badge_cls}" style="float:right;">{esc(fmt_vi(sc, 1))}/10</span></h4>'
            f'<p>{esc(legends[k]["verdict"])}</p></div>'
        )

    facts_li = "\n".join(f"<li>{esc(x)}</li>" for x in (res.get("facts_list") or []))
    assump_li = "\n".join(f"<li>{esc(x)}</li>" for x in (res.get("assumptions_list") or []))
    not_buy_li = "\n".join(f"<li>{esc(x)}</li>" for x in (res.get("reasons_not_to_buy") or []))
    falsify_li = "\n".join(f"<li>{esc(x)}</li>" for x in (res.get("falsification_triggers") or []))
    scuttle_li = "\n".join(f"<li>{esc(x)}</li>" for x in (res.get("scuttlebutt_questions") or []))

    # Waterfall bridge fallback payload for SVG 01
    rev_ttm_v = pb.get("total_revenue") or (rev_b * 1e9)
    gp_v_fb = rev_ttm_v * pb["gross_margins"] if pb.get("gross_margins") is not None else None
    oi_v_fb = rev_ttm_v * pb["operating_margins"] if pb.get("operating_margins") is not None else None
    ni_v_fb = rev_ttm_v * pb["profit_margins"] if pb.get("profit_margins") is not None else None
    fcf_v_fb = pb.get("free_cashflow")

    chart_payload = {
        "slug": slug,
        "symbol": symbol,
        "currency": cur,
        "finCurrency": fin_cur,
        "price": price,
        "sankey": sankey_payload,
        "futureVal": future_model["svg_payload"],
        "segments": [
            {
                "name": (sg.get("name") or "")[:28],
                "share": float(sg.get("share_pct") or 0),
                "rev": sg.get("revenue") or "",
                "yoy": sg.get("yoy_growth") or "",
                "margin": sg.get("margin_or_ebit") or "",
            }
            for sg in segments[:6]
        ],
        "bridge": [
            {"label": "Doanh thu TTM", "val": rev_ttm_v},
            {"label": "Lợi nhuận Gộp", "val": gp_v_fb},
            {"label": "EBIT Hoạt động", "val": oi_v_fb},
            {"label": "Lợi nhuận Ròng", "val": ni_v_fb},
            {"label": "Dòng tiền FCF", "val": fcf_v_fb},
        ],
        "quarters": [
            {
                "label": short_period(r.get("period")),
                "rev": r.get("revenue"),
                "gp": r.get("gross_profit"),
                "oi": r.get("operating_income"),
                "ni": r.get("net_income"),
                "ocf": r.get("operating_cashflow"),
                "fcf": r.get("free_cashflow"),
            }
            for r in q_fin
        ],
        "annuals": [
            {
                "label": "FY" + (r.get("period") or "")[2:4] if r.get("period") else "FY",
                "rev": r.get("revenue"),
                "fcf": r.get("free_cashflow"),
                "cash": r.get("total_cash"),
                "debt": r.get("total_debt"),
            }
            for r in a_fin
        ],
        "peers": peer_chart_data,
        "risks": risk_chart_data,
        "holders": [
            {
                "name": (h.get("holder") or "")[:24],
                "pct": round((h.get("pct_held") or 0) * 100.0, 2),
                "chg": round((h.get("pct_change") or 0) * 100.0, 2),
            }
            for h in effective_holders[:6]
        ],
        "instPctStr": f13.get("inst_pct", "N/A"),
        "insiderPctStr": f13.get("insider_pct", "N/A"),
        "scenarios": {
            "price": price,
            "bear": {"price": p_bear, "prob": bear["prob"]},
            "base": {"price": p_base, "prob": base["prob"]},
            "bull": {"price": p_bull, "prob": bull["prob"]},
            "ev": ev_price,
            "upside": round(ev_upside, 1),
        },
        "legends": [
            {"name": lname.split(" ")[-1], "full": lname, "score": float(legends[k]["score"])}
            for k, lname, _ in LEGEND_ORDER
        ],
        "avgScore": avg_score,
        "simDefaults": {
            "price": sim_price,
            "shares": round(shares_m, 2),
            "rev": round(rev_b, 2),
            "growth": round(rev_growth, 1),
            "ebit": round(ebit_margin, 1),
            "tax": round(tax_rate, 1),
            "pe": round(target_pe, 1),
            "wacc": round(wacc_pct, 1),
            "termG": round(term_g, 1),
            "netCash": round(net_cash_b, 2),
            "fxToTrade": fx_ratio,
            "bearPrice": p_bear,
            "basePrice": p_base,
            "bullPrice": p_bull,
        },
    }

    fallback_price = live_q if live_q else {
        "key": slug,
        "ticker": raw["yf_ticker"],
        "symbol": symbol,
        "exchange": q.get("exchange") or "Market",
        "currency": cur,
        "price": price,
        "prevClose": prev_close,
        "changeAbs": round(chg_abs, 4),
        "changePct": round(chg_pct, 2),
        "quoteEpoch": raw.get("fetched_at_epoch") or 1796400115,
        "quoteTimeCET": fetched_cet,
        "quoteTimeLocal": fetched_cet,
        "quoteHourLocal": fetched_cet.split(" ")[1] if " " in fetched_cet else "17:01 CET",
        "sessionCode": "REGULAR",
        "sessionStatus": "Chốt phiên gần nhất",
        "week52Low": q.get("week52_low"),
        "week52High": q.get("week52_high"),
        "basePrice": price,
        "baseDate": base_date,
        "baseLabel": base_date[:5],
        "vsBasePct": 0.0,
    }
    fallback_bundle = {
        "key": slug,
        "fetchedAtCET": live_prices.get("fetchedAtCET") or fetched_cet,
        "source": live_prices.get("source") or "Yahoo Finance (v8/finance/chart)",
        "quote": fallback_price,
        "googl": None,
        "abbn": None,
    }

    page_title = f"{name} ({symbol}): Báo cáo Tài chính, Quản trị & Định giá Doanh nghiệp (Q3/2026)"
    mpb_html = build_market_price_bar_html(slug, raw, base_date, live_q=live_q, live_meta=live_prices)
    ev_cls = "text-pos" if ev_upside >= 10 else ("text-neg" if ev_upside < 0 else "text-warn")
    rr_s = fmt_vi(rr_ratio, 2) + "x"
    seg_diagram_title = f"Dòng chảy Sankey Báo cáo Thu nhập Hợp nhất {symbol}: Doanh thu -> Lợi nhuận -> FCF ({fin_cur})"

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(page_title)}</title>
  <style>
    :root {{
      --bg-page: #f8fafc;
      --bg-card: #ffffff;
      --bg-subtle: #f1f5f9;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --fg: #0f172a;
      --muted: #475569;
      --primary: #0284c7;
      --primary-soft: #e0f2fe;
      --success: #059669;
      --success-soft: rgba(5, 150, 105, 0.12);
      --warning: #b45309;
      --warning-soft: rgba(180, 83, 9, 0.12);
      --error: #dc2626;
      --error-soft: rgba(220, 38, 38, 0.12);
      --c1: #0284c7;
      --c2: #059669;
      --c3: #d97706;
      --c4: #7c3aed;
      --c5: #db2777;
      --c6: #0d9488;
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
      --primary: #38bdf8;
      --primary-soft: rgba(56, 189, 248, 0.14);
      --success: #10b981;
      --success-soft: rgba(16, 185, 129, 0.14);
      --warning: #f59e0b;
      --warning-soft: rgba(245, 158, 11, 0.14);
      --error: #ef4444;
      --error-soft: rgba(239, 68, 68, 0.14);
      --c1: #38bdf8;
      --c2: #10b981;
      --c3: #f59e0b;
      --c4: #a78bfa;
      --c5: #f472b6;
      --c6: #2dd4bf;
      --shadow: 0 1px 4px rgba(0, 0, 0, 0.45);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg-page);
      color: var(--fg);
      line-height: 1.65;
      font-size: 15px;
    }}
    a {{ color: var(--primary); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}

    .topbar {{
      position: sticky; top: 0; z-index: 40;
      background: var(--bg-card); border-bottom: 1px solid var(--border); box-shadow: var(--shadow);
    }}
    .topbar-inner {{
      max-width: 1340px; margin: 0 auto; padding: 12px 20px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .badge {{
      display: inline-block; padding: 3px 9px; border-radius: 6px; font-size: 12px; font-weight: 700;
      background: linear-gradient(135deg, #0284c7, #059669); color: #ffffff;
    }}
    .brand-title {{ font-weight: 700; font-size: 15px; color: var(--fg); }}
    .actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .btn {{
      border: 1px solid var(--border-strong); background: var(--bg-card); color: var(--fg);
      padding: 6px 12px; border-radius: 7px; font-size: 12.5px; font-weight: 600; cursor: pointer;
    }}
    .btn:hover {{ background: var(--bg-subtle); }}
    .btn-primary {{ background: var(--primary); border-color: var(--primary); color: #ffffff; }}
    html.dark .btn-primary {{ color: #020617; }}
    .btn-primary:hover {{ opacity: 0.92; background: var(--primary); }}

    .layout {{
      max-width: 1340px; margin: 0 auto; padding: 24px 20px 64px;
      display: grid; grid-template-columns: 262px minmax(0, 1fr); gap: 28px; align-items: start;
    }}
    @media (max-width: 1040px) {{
      .layout {{ grid-template-columns: 1fr; }}
      .sidebar {{ display: none; }}
    }}
    .sidebar {{
      position: sticky; top: 76px; background: var(--bg-card); border: 1px solid var(--border);
      border-radius: 12px; padding: 16px; box-shadow: var(--shadow); font-size: 12.8px;
    }}
    .sidebar h3 {{
      margin: 0 0 10px; font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted);
    }}
    .toc-list {{ list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 4px; }}
    .toc-list a {{ display: block; padding: 5px 8px; border-radius: 6px; color: var(--muted); font-weight: 500; line-height: 1.35; }}
    .toc-list a:hover {{ background: var(--bg-subtle); color: var(--fg); text-decoration: none; }}

    .article {{ min-width: 0; display: flex; flex-direction: column; gap: 24px; }}
    .hero, .section-card {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px;
      padding: 26px; box-shadow: var(--shadow);
    }}
    .hero h1 {{ margin: 0 0 10px; font-size: clamp(22px, 2.5vw, 30px); line-height: 1.25; letter-spacing: -0.02em; }}
    .hero-sub {{ margin: 0 0 16px; font-size: 15px; font-style: italic; color: var(--muted); }}
    .kpi-chips {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .chip {{ background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 999px; padding: 4px 11px; font-size: 12.2px; font-weight: 600; }}

    .section-card h2 {{ margin: 0 0 14px; font-size: 20px; color: var(--primary); border-bottom: 1px solid var(--border); padding-bottom: 10px; }}
    .section-card h3 {{ margin: 22px 0 10px; font-size: 16.5px; color: var(--fg); }}
    .section-card p {{ margin: 0 0 12px; }}
    .section-card ul, .section-card ol {{ margin: 0 0 14px; padding-left: 22px; }}
    .section-card li {{ margin-bottom: 6px; }}

    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; margin: 14px 0 18px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; text-align: left; }}
    thead {{ background: var(--bg-subtle); border-bottom: 1px solid var(--border-strong); }}
    th, td {{ padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }}
    tbody tr:last-child td {{ border-bottom: none; }}
    tbody tr:hover {{ background: var(--bg-subtle); }}
    .row-highlight {{ background: var(--primary-soft); font-weight: 600; }}
    .text-pos {{ color: var(--success); font-weight: 600; }}
    .text-neg {{ color: var(--error); font-weight: 600; }}
    .text-warn {{ color: var(--warning); font-weight: 600; }}

    .diagram-box {{ margin: 18px 0; border: 1px solid var(--border-strong); border-radius: 12px; padding: 16px; background: var(--bg-subtle); }}
    .diagram-head {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 12px; }}
    .diagram-tag {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--primary); }}
    .diagram-title {{ margin: 2px 0 0; font-size: 15px; font-weight: 700; }}
    .svg-container svg {{ width: 100%; height: auto; display: block; border-radius: 8px; }}
    .interactive-node {{ cursor: pointer; transition: opacity 0.15s ease; }}
    .interactive-node:hover {{ opacity: 0.85; }}

    .callout {{ border-left: 4px solid var(--primary); background: var(--primary-soft); border-radius: 8px; padding: 16px 18px; margin: 12px 0 16px; }}
    .callout-ok {{ border-left-color: var(--success); background: var(--success-soft); }}
    .callout-warn {{ border-left-color: var(--warning); background: var(--warning-soft); }}

    .commentary-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 16px 0 20px; }}
    @media (max-width: 820px) {{ .commentary-grid {{ grid-template-columns: 1fr; }} }}
    .commentary-card {{
      background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 12px;
      padding: 18px; border-top: 4px solid var(--primary);
    }}
    .commentary-card h4 {{ margin: 0 0 8px; font-size: 15px; color: var(--fg); }}
    .commentary-card p {{ margin: 0 0 8px; font-size: 13.5px; }}
    .commentary-card p:last-child {{ margin-bottom: 0; }}

    .geo-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin: 12px 0 18px; }}
    .geo-card {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 10px; padding: 12px 14px; }}
    .geo-reg {{ font-size: 13px; color: var(--fg); display: flex; justify-content: space-between; margin-bottom: 4px; }}
    .geo-reg strong {{ color: var(--primary); }}
    .geo-val {{ font-size: 12.5px; color: var(--fg); font-weight: 600; }}
    .geo-trend {{ font-size: 11.5px; color: var(--muted); margin-top: 3px; }}

    .event-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin: 14px 0 18px; }}
    @media (max-width: 820px) {{ .event-grid {{ grid-template-columns: 1fr; }} }}
    .event-card {{
      background: var(--bg-subtle); border: 1px solid var(--border-strong); border-left: 4px solid var(--primary);
      border-radius: 10px; padding: 15px 16px; display: flex; flex-direction: column; gap: 6px;
    }}
    .event-card.event-pos {{ border-left-color: var(--success); }}
    .event-card.event-warn {{ border-left-color: var(--warning); }}
    .event-card.event-neg {{ border-left-color: var(--error); }}
    .event-meta {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
    .event-date {{ font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
    .event-card h4 {{ margin: 2px 0; font-size: 14.5px; color: var(--fg); }}
    .event-card p {{ margin: 0; font-size: 13px; }}
    .event-takeaway {{ font-size: 12.5px; color: var(--primary); margin-top: 4px; }}

    .pmpm-strip {{ display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; margin: 14px 0 18px; }}
    @media (max-width: 960px) {{ .pmpm-strip {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
    @media (max-width: 560px) {{ .pmpm-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .pmpm-item {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 10px; padding: 11px 13px; }}
    .pmpm-item small {{ display: block; font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
    .pmpm-item strong {{ display: block; font-size: 18px; margin: 3px 0; }}
    .pmpm-item span {{ font-size: 11.5px; color: var(--muted); }}

    .sim-box {{ margin: 22px 0 8px; border: 1px solid var(--border-strong); border-radius: 14px; padding: 20px; background: var(--bg-subtle); }}
    .sim-header {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }}
    .sim-tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; border-bottom: 1px solid var(--border-strong); padding-bottom: 12px; }}
    .sim-tab-btn {{
      padding: 8px 14px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-card); color: var(--fg); font-size: 13px; font-weight: 700; cursor: pointer;
    }}
    .sim-tab-btn.active {{ background: var(--primary); border-color: var(--primary); color: #ffffff; }}
    html.dark .sim-tab-btn.active {{ color: #020617; }}
    .tab-pane {{ display: none; }}
    .tab-pane.active {{ display: block; }}
    .sim-presets {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
    .sim-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-bottom: 18px; }}
    @media (max-width: 760px) {{ .sim-grid {{ grid-template-columns: 1fr; }} }}
    .sim-field {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }}
    .sim-field label {{ display: flex; justify-content: space-between; align-items: center; font-size: 12.5px; font-weight: 600; color: var(--fg); margin-bottom: 8px; gap: 8px; }}
    .sim-row {{ display: flex; align-items: center; gap: 10px; }}
    .sim-row input[type="range"] {{ flex: 1; accent-color: var(--primary); cursor: pointer; }}
    .sim-num {{ width: 92px; padding: 5px 8px; border: 1px solid var(--border-strong); border-radius: 6px; background: var(--bg-page); color: var(--fg); font-size: 13px; font-weight: 700; text-align: right; }}
    .sim-kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
    @media (max-width: 900px) {{ .sim-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    @media (max-width: 520px) {{ .sim-kpis {{ grid-template-columns: 1fr; }} }}
    .sim-kpi {{ background: var(--bg-card); border: 1px solid var(--border-strong); border-radius: 10px; padding: 14px; }}
    .sim-kpi-label {{ font-size: 11.5px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
    .sim-kpi-val {{ font-size: 20px; font-weight: 800; margin: 4px 0 2px; color: var(--fg); }}
    .sim-kpi-sub {{ font-size: 11.5px; color: var(--muted); }}

    .heatmap-box {{ margin-top: 16px; background: var(--bg-card); border: 1px solid var(--border-strong); border-radius: 12px; padding: 14px; }}
    .heatmap-title {{ font-size: 13.5px; font-weight: 700; margin: 0 0 8px; color: var(--fg); }}
    .heatmap-table td, .heatmap-table th {{ text-align: center; font-size: 12px; padding: 7px 6px; font-variant-numeric: tabular-nums; }}
    .heatmap-table td.cell-pos {{ background: var(--success-soft); color: var(--success); font-weight: 700; }}
    .heatmap-table td.cell-warn {{ background: var(--warning-soft); color: var(--warning); font-weight: 600; }}
    .heatmap-table td.cell-neg {{ background: var(--error-soft); color: var(--error); font-weight: 600; }}
    .heatmap-table td.cell-base {{ background: var(--primary-soft); color: var(--primary); font-weight: 800; outline: 2px solid var(--primary); outline-offset: -2px; }}

    .f13-kpis {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 14px 0 18px; }}
    @media (max-width: 860px) {{ .f13-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    @media (max-width: 520px) {{ .f13-kpis {{ grid-template-columns: 1fr; }} }}
    .f13-kpi {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 10px; padding: 12px 14px; }}
    .f13-kpi-label {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }}
    .f13-kpi-val {{ font-size: 20px; font-weight: 800; margin: 4px 0 2px; color: var(--fg); font-variant-numeric: tabular-nums; }}
    .f13-kpi-sub {{ font-size: 11.5px; color: var(--muted); line-height: 1.4; }}
    .f13-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin: 16px 0 18px; }}
    @media (max-width: 860px) {{ .f13-grid {{ grid-template-columns: 1fr; }} }}
    .f13-card {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-left: 4px solid var(--primary); border-radius: 10px; padding: 15px 16px; }}
    .f13-card.f13-warn {{ border-left-color: var(--warning); background: var(--warning-soft); }}
    .f13-card h4 {{ margin: 0 0 8px; font-size: 14.5px; color: var(--fg); }}
    .f13-card p, .f13-card li {{ font-size: 13px; line-height: 1.55; }}
    .f13-card ul {{ margin: 0; padding-left: 18px; }}
    .f13-badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; background: var(--primary-soft); color: var(--primary); }}
    .f13-badge.pos {{ background: var(--success-soft); color: var(--success); }}
    .f13-badge.neg {{ background: var(--error-soft); color: var(--error); }}
    .f13-badge.warn {{ background: var(--warning-soft); color: var(--warning); }}

    .scen-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 16px 0 18px; }}
    @media (max-width: 860px) {{ .scen-grid {{ grid-template-columns: 1fr; }} }}
    .scen-card {{
      background: var(--bg-subtle); border: 1px solid var(--border-strong); border-top: 4px solid var(--primary);
      border-radius: 12px; padding: 16px; display: flex; flex-direction: column; gap: 10px;
    }}
    .scen-card.scen-bear {{ border-top-color: var(--error); }}
    .scen-card.scen-base {{ border-top-color: var(--primary); }}
    .scen-card.scen-bull {{ border-top-color: var(--success); }}
    .scen-head {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
    .scen-title {{ font-size: 15px; font-weight: 800; color: var(--fg); margin: 0; }}
    .scen-prob {{ font-size: 11.5px; font-weight: 800; padding: 3px 9px; border-radius: 999px; background: var(--primary-soft); color: var(--primary); }}
    .scen-bear .scen-prob {{ background: var(--error-soft); color: var(--error); }}
    .scen-bull .scen-prob {{ background: var(--success-soft); color: var(--success); }}
    .scen-price-row {{ display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
    .scen-price {{ font-size: 24px; font-weight: 800; color: var(--fg); font-variant-numeric: tabular-nums; }}
    .scen-delta {{ font-size: 13px; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .scen-bear .scen-delta {{ color: var(--error); }}
    .scen-base .scen-delta {{ color: var(--primary); }}
    .scen-bull .scen-delta {{ color: var(--success); }}
    .scen-block {{ font-size: 12.8px; line-height: 1.5; color: var(--fg); }}
    .scen-block strong {{ display: block; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); margin-bottom: 2px; }}

    .scen-ev-box {{
      background: var(--bg-subtle); border: 1px solid var(--border-strong); border-left: 4px solid var(--primary);
      border-radius: 12px; padding: 16px 18px; margin: 14px 0 18px;
    }}
    .scen-ev-top {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px; }}
    @media (max-width: 760px) {{ .scen-ev-top {{ grid-template-columns: 1fr; }} }}
    .scen-ev-metric {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 9px; padding: 11px 13px; }}
    .scen-ev-metric small {{ display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); }}
    .scen-ev-metric strong {{ display: block; font-size: 20px; font-weight: 800; color: var(--fg); margin: 3px 0 2px; font-variant-numeric: tabular-nums; }}
    .scen-ev-metric span {{ font-size: 12px; color: var(--muted); }}
    .scen-zones {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }}
    @media (max-width: 760px) {{ .scen-zones {{ grid-template-columns: 1fr; }} }}
    .scen-zone {{ background: var(--bg-card); border: 1px solid var(--border); border-top: 3px solid var(--primary); border-radius: 9px; padding: 10px 12px; font-size: 12.5px; }}
    .scen-zone.zone-buy {{ border-top-color: var(--success); }}
    .scen-zone.zone-hold {{ border-top-color: var(--primary); }}
    .scen-zone.zone-trim {{ border-top-color: var(--warning); }}
    .scen-zone strong {{ display: block; font-size: 12px; margin-bottom: 3px; }}

    #tooltip {{
      position: fixed; z-index: 60; pointer-events: none; display: none; max-width: 340px;
      padding: 8px 11px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-card); color: var(--fg); box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
      font-size: 12px; line-height: 1.45;
    }}
    @media print {{
      .topbar, .sidebar, .actions, .diagram-head .actions, .sim-presets, .sim-tabs, #hub-back-link {{ display: none !important; }}
      .tab-pane {{ display: block !important; margin-bottom: 18px; }}
      .layout {{ display: block; padding: 0; }}
      .section-card, .hero {{ box-shadow: none; border: none; padding: 12px 0; }}
    }}
<!-- MARKET_PRICE_CSS_START -->
    .market-price-bar {{ margin: 14px 0 12px; padding: 12px 14px; background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 12px; }}
    .mpb-grid {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }}
    @media (max-width: 900px) {{ .mpb-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    @media (max-width: 560px) {{ .mpb-grid {{ grid-template-columns: 1fr; }} }}
    .mpb-cell {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 9px; padding: 10px 12px; }}
    .mpb-k {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; color: var(--muted); }}
    .mpb-v {{ font-size: 16.5px; font-weight: 800; color: var(--fg); margin: 4px 0 2px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; font-variant-numeric: tabular-nums; }}
    .mpb-sub {{ font-size: 12px; color: var(--muted); line-height: 1.45; }}
    .mpb-pill {{ display: inline-flex; align-items: center; gap: 4px; padding: 2px 7px; border-radius: 999px; font-size: 11.5px; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .mpb-pill.pos {{ background: var(--success-soft, rgba(5, 150, 105, 0.12)); color: var(--success, #059669); }}
    .mpb-pill.neg {{ background: var(--error-soft, rgba(220, 38, 38, 0.12)); color: var(--error, #dc2626); }}
    .mpb-dot {{ display: inline-block; width: 7px; height: 7px; border-radius: 999px; background: var(--muted); flex-shrink: 0; }}
    .mpb-dot.live {{ background: var(--success, #10b981); box-shadow: 0 0 0 3px var(--success-soft, rgba(16, 185, 129, 0.18)); }}
<!-- MARKET_PRICE_CSS_END -->
  </style>
</head>
<body>
  <div id="tooltip"></div>

  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <span class="badge">DEEP-DIVE Q3/2026</span>
        <span class="brand-title">{esc(name)} ({esc(symbol)}) · {esc(category)}</span>
      </div>
      <div class="actions">
        <button class="btn" id="btn-theme" type="button">Chế độ Tối / Sáng</button>
        <button class="btn btn-primary" onclick="window.print()" type="button">In / Xuất PDF</button>
      </div>
    </div>
  </header>

  <div class="layout">
    <aside class="sidebar">
      <h3>Mục lục Chuyên sâu (10 Phần)</h3>
      <ul class="toc-list">
        <li><a href="#sec-overview">1. Tóm tắt &amp; Sub-Sector (Sec. 9)</a></li>
        <li><a href="#sec-segments">2. Bức tranh TC Sankey &amp; Mảng KD</a></li>
        <li><a href="#sec-accounting">3. Kiểm toán Graham &amp; Biên LN</a></li>
        <li><a href="#sec-catalysts">4. Sự kiện &amp; Earnings Call 2026</a></li>
        <li><a href="#sec-moat">5. Con hào &amp; So sánh Đối thủ</a></li>
        <li><a href="#sec-governance">6. Điều hành, Form 4 &amp; Vốn</a></li>
        <li><a href="#sec-risks">7. Ma trận 6 Rủi ro Trọng yếu</a></li>
        <li><a href="#sec-13f">8. Sở hữu Tổ chức &amp; Form 13F</a></li>
        <li><a href="#sec-scenarios">9. Định giá 2026-2030 &amp; DCF</a></li>
        <li><a href="#sec-legend-audit">10. Bình luận Độc lập &amp; 8 HT</a></li>
      </ul>
    </aside>

    <main class="article">
      <section class="hero">
        <h1>{esc(name.upper())} ({esc(q.get('exchange') or 'Market')}: {esc(symbol)}): BÁO CÁO TÀI CHÍNH, QUẢN TRỊ &amp; ĐỊNH GIÁ DOANH NGHIỆP</h1>
        <p class="hero-sub">{esc(res.get('hero_sub'))}</p>
        {mpb_html}
        <div class="kpi-chips">
          {' '.join(chips_html)}
        </div>
      </section>

      <section id="sec-overview" class="section-card">
        <h2>1. Tóm tắt Điều hành &amp; Chỉ số Đặc thù Ngành (Section 9)</h2>
        {exec_paras}
        <div class="callout">
          <strong>Định vị Chuỗi giá trị &amp; Ngành:</strong> Ngành: <strong>{esc(category)}</strong> · Sub-sector: <strong>{esc(sub_sector)}</strong> · Phân loại Peter Lynch: <strong>{esc(lynch_type)}</strong> · Đánh giá đồng thuận Phố Wall: <strong>{esc((tgt.get('recommendation_key') or 'N/A').upper())}</strong> (Target Mean: {esc(fmt_price(tgt.get('target_mean'), cur))}, High: {esc(fmt_price(tgt.get('target_high'), cur))}, Low: {esc(fmt_price(tgt.get('target_low'), cur))}).
        </div>
        <h3>Bảng Chỉ số Đặc thù Quyết định của Sub-Sector</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Chỉ số Đặc thù Ngành</th><th>Mức Hiện tại</th><th>Ngưỡng Chuẩn / Ngành</th><th>Đánh giá Tác động</th></tr>
            </thead>
            <tbody>{''.join(sub_rows)}</tbody>
          </table>
        </div>
        <p>{esc(res.get('subsector_analysis'))}</p>
      </section>

      <section id="sec-segments" class="section-card">
        <h2>2. Bức tranh Tài chính Q3/2026, Dòng chảy Sankey &amp; Bóc tách Mảng Kinh doanh</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Mảng Kinh doanh / Dòng Thu</th><th>Quy mô Doanh thu</th><th>Tỷ trọng / Biên</th><th>Tăng trưởng YoY</th><th>Biên LN / Đóng góp</th><th>Vai trò Chiến lược &amp; Kinh tế Đơn vị</th></tr>
            </thead>
            <tbody>{''.join(seg_rows_html)}</tbody>
          </table>
        </div>
        {pnl_bullets_html}
        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Sơ đồ Dòng chảy Tài chính 01 (Chuẩn NVDA Sankey)</div>
              <h4 class="diagram-title">{esc(seg_diagram_title)}</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-sankey','{esc(slug)}-sankey.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-sankey','{esc(slug)}-sankey.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-sankey"></div>
        </div>
        {geo_block_html}
      </section>

      <section id="sec-accounting" class="section-card">
        <h2>3. Kiểm toán Kế toán, Biên Lợi nhuận &amp; Vốn Lưu động (Graham &amp; I. Fisher)</h2>
        <div class="pmpm-strip">
          <div class="pmpm-item"><small>P/E Trailing / Fwd</small><strong>{esc(pe_t)} / {esc(pe_f)}</strong><span>Định giá lợi nhuận</span></div>
          <div class="pmpm-item"><small>EV / EBITDA</small><strong>{esc(ev_eb)}</strong><span>Bội số doanh nghiệp</span></div>
          <div class="pmpm-item"><small>P / B</small><strong>{esc(pb_v)}</strong><span>Giá / Giá trị sổ sách</span></div>
          <div class="pmpm-item"><small>ROE / ROA</small><strong>{esc(roe_s)}</strong><span>ROA: {esc(fmt_pct_ratio(pb.get('roa'), 1))}</span></div>
          <div class="pmpm-item"><small>Tiền mặt / Nợ</small><strong>{esc(fmt_scale_money(pb.get('total_cash'), fin_cur))}</strong><span>Nợ: {esc(fmt_scale_money(pb.get('total_debt'), fin_cur))}</span></div>
          <div class="pmpm-item"><small>D/E &amp; Current</small><strong>{esc(de_s)}</strong><span>Current Ratio: {esc(fmt_num_plain(pb.get('current_ratio'), 2))}x</span></div>
        </div>

        <div class="commentary-grid">
          <div class="commentary-card" style="border-top-color:var(--c1);">
            <h4>Bộ xương Bảng cân đối (Graham)</h4>
            <p>{esc(acct.get('graham_skeleton'))}</p>
          </div>
          <div class="commentary-card" style="border-top-color:var(--c2);">
            <h4>Dòng máu Lợi nhuận &amp; Dòng tiền</h4>
            <p>{esc(acct.get('graham_bloodflow'))}</p>
          </div>
        </div>
        {wc_audit_html}
        <div class="callout callout-warn">
          <strong>Khiêm tốn trước Bảng tính (Irving Fisher):</strong> {esc(acct.get('irving_fisher_sensitivity'))}
        </div>

        <h3>Kết quả Kinh doanh &amp; Dòng tiền các Quý gần nhất ({esc(fin_cur)})</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Kỳ BCTC</th><th>Doanh thu</th><th>Biên Gộp</th><th>EBIT (Biên EBIT)</th><th>Lợi nhuận ròng</th><th>OCF / CapEx</th><th>FCF</th></tr>
            </thead>
            <tbody>{''.join(q_rows_html) if q_rows_html else '<tr><td colspan="7">Dữ liệu quý đang đồng bộ theo kỳ báo cáo bán niên/năm.</td></tr>'}</tbody>
          </table>
        </div>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Tài chính 02</div>
              <h4 class="diagram-title">Xu hướng Doanh thu &amp; Lợi nhuận ròng / Dòng tiền theo Quý ({esc(fin_cur)})</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-quarterly','{esc(slug)}-quarterly.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-quarterly','{esc(slug)}-quarterly.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-quarterly"></div>
        </div>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Chất lượng Lợi nhuận 03</div>
              <h4 class="diagram-title">Quỹ đạo Biên Lợi nhuận Gộp, Biên EBIT &amp; Biên FCF qua các Quý (%)</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-margins','{esc(slug)}-margins.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-margins','{esc(slug)}-margins.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-margins"></div>
        </div>

        <h3>Bảng Cân đối &amp; Lợi nhuận Thường niên gần nhất ({esc(fin_cur)})</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Năm TC</th><th>Doanh thu</th><th>EBIT</th><th>LN Ròng</th><th>FCF</th><th>Tiền mặt / Tổng Nợ</th><th>Vốn Chủ sở hữu</th></tr>
            </thead>
            <tbody>{''.join(a_rows_html) if a_rows_html else '<tr><td colspan="7">Dữ liệu năm đang cập nhật.</td></tr>'}</tbody>
          </table>
        </div>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Tài chính 04</div>
              <h4 class="diagram-title">Cân đối Tiền mặt vs. Tổng Nợ &amp; Dòng tiền Tự do (FCF) Thường niên</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-cash','{esc(slug)}-cash-debt.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-cash','{esc(slug)}-cash-debt.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-cash"></div>
        </div>
      </section>

      <section id="sec-catalysts" class="section-card">
        <h2>4. Sự kiện Chiến lược 2026, Chất xúc tác &amp; Biên bản Earnings Call</h2>
        <div class="event-grid">
          {''.join(event_cards_html)}
        </div>
        {ec_html}
        {('<h3>Tiêu điểm Tin tức Thị trường Gần nhất</h3><ul>' + ''.join(news_items_html) + '</ul>') if news_items_html else ''}
      </section>

      <section id="sec-moat" class="section-card">
        <h2>5. Con hào Kinh tế, So sánh Đối thủ Ngang ngành &amp; Chu kỳ Vĩ mô</h2>
        <div class="commentary-grid">
          <div class="commentary-card" style="border-top-color:var(--c1);">
            <h4>Bộ lọc kép, Con hào &amp; Phân bổ vốn (Warren Buffett)</h4>
            <p>{esc(moat.get('buffett_moat'))}</p>
          </div>
          <div class="commentary-card" style="border-top-color:var(--c2);">
            <h4>Vòng đời Doanh nghiệp &amp; PEG (Peter Lynch)</h4>
            <p>{esc(moat.get('peter_lynch_lifecycle'))}</p>
          </div>
          <div class="commentary-card" style="border-top-color:var(--c3);">
            <h4>Tái đầu tư R&amp;D &amp; Sức mạnh 5-10 năm (Philip Fisher)</h4>
            <p>{esc(moat.get('philip_fisher_rd_and_leadership'))}</p>
          </div>
          <div class="commentary-card" style="border-top-color:var(--c4);">
            <h4>Chu kỳ Vĩ mô, Lãi suất &amp; Chính sách (Ray Dalio)</h4>
            <p>{esc(moat.get('ray_dalio_macro'))}</p>
          </div>
        </div>
        <div class="callout callout-ok">
          <strong>Khả năng Trụ vững &amp; Khoảng trống Sai số (Morgan Housel):</strong> {esc(moat.get('morgan_housel_resilience'))}
        </div>

        <h3>Bảng So sánh Định giá &amp; Chất lượng Ngang ngành ({esc(category)})</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Doanh nghiệp</th><th>Vốn hóa (USD)</th><th>Fwd P/E</th><th>EV/EBITDA</th><th>Biên Gộp</th><th>Biên EBIT</th><th>Tăng trưởng DT</th><th>ROE</th><th>Điểm 8 HT</th></tr>
            </thead>
            <tbody>{''.join(peer_rows_html)}</tbody>
          </table>
        </div>
        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Ngang ngành 05</div>
              <h4 class="diagram-title">Đối chiếu Định giá (Fwd P/E) vs. Biên Lợi nhuận EBIT cùng Đối thủ Trực tiếp</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-peers','{esc(slug)}-peer-comparison.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-peers','{esc(slug)}-peer-comparison.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-peers"></div>
        </div>
      </section>

      <section id="sec-governance" class="section-card">
        <h2>6. Bộ máy Điều hành, Giao dịch Nội bộ (SEC Form 4) &amp; Phân bổ Vốn</h2>
        <p>{esc(res.get('governance_note'))}</p>
        <h3>Ban Lãnh đạo Cấp cao (Dữ liệu Hồ sơ Thị trường)</h3>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Họ và Tên</th><th>Chức danh</th><th>Tuổi</th><th>Tổng Thù lao Ghi nhận</th></tr></thead>
            <tbody>{''.join(off_rows)}</tbody>
          </table>
        </div>
        <div class="f13-grid">
          <div class="f13-card">
            <h4>Phân bổ Vốn: Cổ tức, Buyback &amp; Pha loãng SBC</h4>
            <ul>
              <li><strong>Mua lại CP &amp; Cổ tức:</strong> {esc(buyback_txt)}</li>
              <li><strong>Cổ phiếu Thưởng (SBC) &amp; Pha loãng:</strong> {esc(sbc_txt)}</li>
            </ul>
          </div>
          <div class="f13-card f13-warn">
            <h4>Giao dịch Nội bộ (SEC Form 4) &amp; Quyền Biểu quyết</h4>
            <ul>
              <li><strong>Giao dịch Lãnh đạo gần nhất:</strong> {esc(insider_txt)}</li>
              <li><strong>Cấu trúc Quyền biểu quyết:</strong> {esc(voting_txt)}</li>
            </ul>
          </div>
        </div>
      </section>

      <section id="sec-risks" class="section-card">
        <h2>7. Ma trận 6 Rủi ro Trọng yếu &amp; Vấn đề Tồn đọng (Key Overhangs)</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Rủi ro Trọng yếu</th><th>Nhóm</th><th>Xác suất · Tác động</th><th>Phơi nhiễm Định lượng / Cơ chế</th><th>Chỉ báo Giám sát &amp; Phòng thủ</th></tr>
            </thead>
            <tbody>{''.join(risk_rows_html)}</tbody>
          </table>
        </div>
        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Rủi ro 06</div>
              <h4 class="diagram-title">Bản đồ Phân vùng Rủi ro 2x2 (Xác suất x Mức Tác động Định giá)</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-risks','{esc(slug)}-risk-matrix.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-risks','{esc(slug)}-risk-matrix.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-risks"></div>
        </div>
      </section>

      <section id="sec-13f" class="section-card">
        <h2>8. Sở hữu Tổ chức, Quỹ lớn &amp; Hồ sơ Form 13F Q3/2026</h2>
        <p>{esc(f13.get('headline'))}</p>
        <div class="f13-kpis">
          <div class="f13-kpi">
            <div class="f13-kpi-label">Sở hữu Tổ chức</div>
            <div class="f13-kpi-val">{esc(f13.get('inst_pct', 'N/A'))}</div>
            <div class="f13-kpi-sub">Tỷ lệ tổ chức nắm giữ trên tổng cp lưu hành</div>
          </div>
          <div class="f13-kpi">
            <div class="f13-kpi-label">Nội bộ / Cổ đông Lớn</div>
            <div class="f13-kpi-val">{esc(f13.get('insider_pct', 'N/A'))}</div>
            <div class="f13-kpi-sub">Sở hữu lãnh đạo, gia đình sáng lập &amp; chiến lược</div>
          </div>
          <div class="f13-kpi">
            <div class="f13-kpi-label">Cổ đông Tổ chức Hàng đầu</div>
            <div class="f13-kpi-val" style="font-size:15px;line-height:1.35;">{esc(f13.get('top2_summary', 'N/A'))}</div>
            <div class="f13-kpi-sub">Các định chế nắm vị thế lõi lớn nhất</div>
          </div>
          <div class="f13-kpi">
            <div class="f13-kpi-label">Tín hiệu Dòng tiền Tổ chức</div>
            <div class="f13-kpi-val"><span class="f13-badge {esc(f13.get('hf_signal_class', 'pos'))}">{esc(f13.get('hf_signal', 'Trung tính'))}</span></div>
            <div class="f13-kpi-sub">Xu hướng Form 13F / Quỹ ETF &amp; Chủ động</div>
          </div>
        </div>

        <div class="table-wrap">
          <table>
            <thead><tr><th>Định chế / Quỹ (Form 13F / Hồ sơ)</th><th>Tỷ lệ</th><th>Số Cổ phiếu</th><th>Giá trị Vị thế</th><th>Biến động QoQ &amp; Kỳ chốt</th></tr></thead>
            <tbody>{''.join(inst_rows)}</tbody>
          </table>
        </div>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Sở hữu 07</div>
              <h4 class="diagram-title">Cơ cấu Cổ đông Tổ chức hàng đầu &amp; Trọng số Nắm giữ</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-13f','{esc(slug)}-institutional-13f.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-13f','{esc(slug)}-institutional-13f.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-13f"></div>
        </div>

        <div class="f13-grid">
          <div class="f13-card">
            <h4>Diễn biến Quỹ Tương hỗ &amp; Tín hiệu Giao dịch Định chế</h4>
            <ul>{''.join(mf_list_items)}</ul>
          </div>
          <div class="f13-card f13-warn">
            <h4>Hàm ý Cung Cầu &amp; Thanh khoản Tổ chức</h4>
            <p>{esc(f13.get('smart_money_takeaway'))}</p>
          </div>
        </div>
      </section>

      <section id="sec-scenarios" class="section-card">
        <h2>9. Định giá Tương lai 2026-2030, Định giá Ngược, Stress Test 3 Lớp &amp; Mô phỏng DCF</h2>
        <p>{esc(scen.get('methodology'))}</p>
        {future_val_html}
        <div class="sim-box">
          <div class="sim-header">
            <div>
              <strong style="font-size:16px;">Bộ Mô phỏng Định giá P/E &amp; DCF Độ nhạy</strong>
              <div style="font-size:12.5px;color:var(--muted);">Thử nghiệm tác động của Tăng trưởng, Biên EBIT, WACC và Bội số thoát lên Giá trị nội tại</div>
            </div>
            <button class="btn" id="btn-sim-reset" type="button">Khôi phục Base Case</button>
          </div>
          <div class="sim-tabs">
            <button class="sim-tab-btn active" data-tab="pane-multiples" type="button">Tab 1: Định giá Theo Bội số (P/E / FCF)</button>
            <button class="sim-tab-btn" data-tab="pane-dcf" type="button">Tab 2: Chiết khấu Dòng tiền 5Y (DCF) &amp; Heatmap 5x5</button>
          </div>
          <div class="sim-presets">
            <button class="btn" onclick="applySimPreset('bear')" type="button">Kịch bản Bear</button>
            <button class="btn btn-primary" onclick="applySimPreset('base')" type="button">Kịch bản Base</button>
            <button class="btn" onclick="applySimPreset('bull')" type="button">Kịch bản Bull</button>
          </div>
          <div id="pane-multiples" class="tab-pane active">
            <div class="sim-grid">
              <div class="sim-field">
                <label>Doanh thu Nền (tỷ {esc(fin_cur)}) <span id="lbl-rev"></span></label>
                <div class="sim-row"><input type="range" id="rng-rev" min="0.2" max="{round(max(rev_b * 3, 20), 1)}" step="0.1" value="{round(rev_b, 2)}" /><input type="number" class="sim-num" id="num-rev" step="0.1" value="{round(rev_b, 2)}" /></div>
              </div>
              <div class="sim-field">
                <label>Biên EBIT Mục tiêu (%) <span id="lbl-ebit"></span></label>
                <div class="sim-row"><input type="range" id="rng-ebit" min="-15" max="65" step="0.5" value="{round(ebit_margin, 1)}" /><input type="number" class="sim-num" id="num-ebit" step="0.5" value="{round(ebit_margin, 1)}" /></div>
              </div>
              <div class="sim-field">
                <label>Thuế suất Hữu hiệu (%) <span id="lbl-tax"></span></label>
                <div class="sim-row"><input type="range" id="rng-tax" min="0" max="40" step="0.5" value="{round(tax_rate, 1)}" /><input type="number" class="sim-num" id="num-tax" step="0.5" value="{round(tax_rate, 1)}" /></div>
              </div>
              <div class="sim-field">
                <label>Bội số P/E Mục tiêu (x) <span id="lbl-pe"></span></label>
                <div class="sim-row"><input type="range" id="rng-pe" min="5" max="60" step="0.5" value="{round(target_pe, 1)}" /><input type="number" class="sim-num" id="num-pe" step="0.5" value="{round(target_pe, 1)}" /></div>
              </div>
            </div>
          </div>
          <div id="pane-dcf" class="tab-pane">
            <div class="sim-grid">
              <div class="sim-field">
                <label>Tăng trưởng Doanh thu 5Y CAGR (%) <span id="lbl-growth"></span></label>
                <div class="sim-row"><input type="range" id="rng-growth" min="-10" max="45" step="0.5" value="{round(rev_growth, 1)}" /><input type="number" class="sim-num" id="num-growth" step="0.5" value="{round(rev_growth, 1)}" /></div>
              </div>
              <div class="sim-field">
                <label>Chi phí Vốn WACC (%) <span id="lbl-wacc"></span></label>
                <div class="sim-row"><input type="range" id="rng-wacc" min="6" max="18" step="0.25" value="{round(wacc_pct, 2)}" /><input type="number" class="sim-num" id="num-wacc" step="0.25" value="{round(wacc_pct, 2)}" /></div>
              </div>
              <div class="sim-field">
                <label>Tăng trưởng Vĩnh viễn g (%) <span id="lbl-term"></span></label>
                <div class="sim-row"><input type="range" id="rng-term" min="1" max="4.5" step="0.1" value="{round(term_g, 1)}" /><input type="number" class="sim-num" id="num-term" step="0.1" value="{round(term_g, 1)}" /></div>
              </div>
              <div class="sim-field">
                <label>Số Cổ phiếu Lưu hành (Triệu cp) <span id="lbl-sh"></span></label>
                <div class="sim-row"><input type="range" id="rng-sh" min="{round(max(shares_m * 0.5, 1), 1)}" max="{round(max(shares_m * 1.5, 50), 1)}" step="1" value="{round(shares_m, 1)}" /><input type="number" class="sim-num" id="num-sh" step="1" value="{round(shares_m, 1)}" /></div>
              </div>
            </div>
          </div>
          <div class="sim-kpis">
            <div class="sim-kpi"><div class="sim-kpi-label">NOPAT Dự phóng (tỷ {esc(fin_cur)})</div><div class="sim-kpi-val" id="out-nopat">-</div><div class="sim-kpi-sub">EBIT x (1 - Thuế suất)</div></div>
            <div class="sim-kpi"><div class="sim-kpi-label">Giá Hợp lý P/E Model</div><div class="sim-kpi-val" id="out-pe-price">-</div><div class="sim-kpi-sub" id="out-pe-vs">So với thị giá hiện tại</div></div>
            <div class="sim-kpi"><div class="sim-kpi-label">Giá Hợp lý DCF 5Y</div><div class="sim-kpi-val" id="out-dcf-price">-</div><div class="sim-kpi-sub" id="out-dcf-vs">Bao gồm Tiền ròng {esc(fmt_vi(net_cash_b, 2))}B</div></div>
            <div class="sim-kpi"><div class="sim-kpi-label">Giá trị Trung bình Cộng (Blend)</div><div class="sim-kpi-val" id="out-blend-price">-</div><div class="sim-kpi-sub" id="out-blend-vs">Biên an toàn thực tế</div></div>
          </div>
          <div class="heatmap-box">
            <div class="heatmap-title">Ma trận Nhạy cảm DCF 5x5 (Chi phí Vốn WACC vs. Biên EBIT Mục tiêu)</div>
            <div class="table-wrap" style="margin:6px 0 0;">
              <table class="heatmap-table" id="dcf-heatmap"></table>
            </div>
          </div>
        </div>

        <h3 style="margin-top:24px;">Kiểm tra Sức chịu đựng Định lượng 3 Lớp (3-Layer Stress Test)</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Tầng Kịch bản Sốc</th><th>Giả định Vận hành &amp; Vĩ mô</th><th>Biên EBIT Hàm ý</th><th>Giá Hợp lý</th><th>vs. Thị giá</th><th>Khả năng Sinh tồn Bảng CĐKT</th></tr>
            </thead>
            <tbody>{''.join(stress_rows_html)}</tbody>
          </table>
        </div>

        <h3 style="margin-top:24px;">Khung 3 Kịch bản 12 Tháng &amp; Giá trị Kỳ vọng (EV)</h3>
        <div class="scen-grid">
          <div class="scen-card scen-bear">
            <div class="scen-head"><h4 class="scen-title">Bear Case (Bi quan)</h4><span class="scen-prob">Xác suất {esc(bear['prob'])}%</span></div>
            <div class="scen-price-row"><span class="scen-price">{esc(fmt_price(p_bear, cur))}</span><span class="scen-delta">{esc(fmt_signed_pct(bear_delta, 1))} vs. {esc(fmt_price(price, cur))}</span></div>
            <div class="scen-block"><strong>Giả định cốt lõi</strong>{esc(bear['assumption'])}</div>
            <div class="scen-block"><strong>Chất xúc tác</strong>{esc(bear['catalyst'])}</div>
            <div class="scen-block"><strong>Ngưỡng phá vỡ (Break Trigger)</strong>{esc(bear['trigger'])}</div>
          </div>
          <div class="scen-card scen-base">
            <div class="scen-head"><h4 class="scen-title">Base Case (Cơ sở)</h4><span class="scen-prob">Xác suất {esc(base['prob'])}%</span></div>
            <div class="scen-price-row"><span class="scen-price">{esc(fmt_price(p_base, cur))}</span><span class="scen-delta">{esc(fmt_signed_pct(base_delta, 1))} vs. {esc(fmt_price(price, cur))}</span></div>
            <div class="scen-block"><strong>Giả định cốt lõi</strong>{esc(base['assumption'])}</div>
            <div class="scen-block"><strong>Chất xúc tác</strong>{esc(base['catalyst'])}</div>
            <div class="scen-block"><strong>Ngưỡng phá vỡ (Break Trigger)</strong>{esc(base['trigger'])}</div>
          </div>
          <div class="scen-card scen-bull">
            <div class="scen-head"><h4 class="scen-title">Bull Case (Tích cực)</h4><span class="scen-prob">Xác suất {esc(bull['prob'])}%</span></div>
            <div class="scen-price-row"><span class="scen-price">{esc(fmt_price(p_bull, cur))}</span><span class="scen-delta">{esc(fmt_signed_pct(bull_delta, 1))} vs. {esc(fmt_price(price, cur))}</span></div>
            <div class="scen-block"><strong>Giả định cốt lõi</strong>{esc(bull['assumption'])}</div>
            <div class="scen-block"><strong>Chất xúc tác</strong>{esc(bull['catalyst'])}</div>
            <div class="scen-block"><strong>Ngưỡng phá vỡ (Break Trigger)</strong>{esc(bull['trigger'])}</div>
          </div>
        </div>

        <div class="scen-ev-box">
          <div class="scen-ev-top">
            <div class="scen-ev-metric">
              <small>Giá trị Kỳ vọng Có trọng số (Weighted EV)</small>
              <strong class="{ev_cls}">{esc(fmt_price(ev_price, cur))}</strong>
              <span>{esc(bear['prob'])}% × {esc(fmt_price(p_bear, cur))} + {esc(base['prob'])}% × {esc(fmt_price(p_base, cur))} + {esc(bull['prob'])}% × {esc(fmt_price(p_bull, cur))}</span>
            </div>
            <div class="scen-ev-metric">
              <small>Biên Sinh lời Kỳ vọng vs. {esc(fmt_price(price, cur))}</small>
              <strong class="{ev_cls}">{esc(fmt_signed_pct(ev_upside, 1))}</strong>
              <span>Base Upside: {esc(fmt_signed_pct(base_delta, 1))} | Bear Downside: {esc(fmt_signed_pct(bear_delta, 1))}</span>
            </div>
            <div class="scen-ev-metric">
              <small>Tỷ lệ Lợi nhuận / Rủi ro (R:R Ratio)</small>
              <strong>{esc(rr_s)}</strong>
              <span>Chuẩn phòng thủ biên an toàn Graham</span>
            </div>
          </div>
          <div class="scen-zones">
            <div class="scen-zone zone-buy"><strong>Vùng Giải ngân Giá trị (Tích lũy)</strong>{esc(scen['buy_zone'])}</div>
            <div class="scen-zone zone-hold"><strong>Vùng Nắm giữ (Theo dõi BCTC)</strong>{esc(scen['hold_zone'])}</div>
            <div class="scen-zone zone-trim"><strong>Vùng Chốt lời / Tái cân bằng</strong>{esc(scen['trim_zone'])}</div>
          </div>
        </div>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Kịch bản 08</div>
              <h4 class="diagram-title">Football Field 3 Kịch bản Bear / Base / Bull &amp; Giá trị Kỳ vọng EV</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-scenarios','{esc(slug)}-scenarios.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-scenarios','{esc(slug)}-scenarios.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-scenarios"></div>
        </div>
      </section>

      <section id="sec-legend-audit" class="section-card">
        <h2>10. Bình luận Độc lập, Tổng hợp 8 Huyền thoại, Phản đề (Munger) &amp; Scuttlebutt</h2>
        <h3>Bình luận Độc lập &amp; Góc nhìn Khác biệt với Đồng thuận Phố Wall</h3>
        <div class="commentary-grid">
          {''.join(ind_cards_html)}
        </div>
        <p>{esc(res.get('verdict_summary'))}</p>

        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Tổng kết 09</div>
              <h4 class="diagram-title">Bảng điểm Hệ sinh thái 8 Huyền thoại (Điểm Trung bình: {esc(fmt_vi(avg_score, 1))}/10)</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-legend','{esc(slug)}-8-legends-audit.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-legend','{esc(slug)}-8-legends-audit.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-legend"></div>
        </div>

        <div class="commentary-grid">
          {''.join(legend_cards_html)}
        </div>

        <div class="f13-grid">
          <div class="f13-card">
            <h4>Lớp 1: Sự kiện &amp; Số liệu đã Kiểm chứng (Facts)</h4>
            <ul>{facts_li}</ul>
          </div>
          <div class="f13-card">
            <h4>Lớp 2: Giả định &amp; Dự phóng Định giá (Assumptions)</h4>
            <ul>{assump_li}</ul>
          </div>
          <div class="f13-card f13-warn">
            <h4>Lớp 3A: Phản đề - Lý do KHÔNG NÊN MUA (Munger Inversion)</h4>
            <ul>{not_buy_li}</ul>
          </div>
          <div class="f13-card f13-warn">
            <h4>Lớp 3B: Điều kiện Bác bỏ Luận điểm (Falsification Triggers)</h4>
            <ul>{falsify_li}</ul>
          </div>
        </div>

        <div class="callout">
          <strong>Câu hỏi Điều tra Thực địa (Philip Fisher Scuttlebutt Hợp pháp):</strong>
          <ul style="margin-top:8px;margin-bottom:0;">{scuttle_li}</ul>
        </div>
      </section>
    </main>
  </div>

  <script>
    const D = {safe_json_for_script(chart_payload)};

    function theme() {{
      const dark = document.documentElement.classList.contains("dark");
      return {{
        dark,
        bg: dark ? "#0f172a" : "#ffffff",
        subtle: dark ? "#1e293b" : "#f1f5f9",
        border: dark ? "#334155" : "#cbd5e1",
        fg: dark ? "#f8fafc" : "#0f172a",
        muted: dark ? "#94a3b8" : "#475569",
        c1: dark ? "#38bdf8" : "#0284c7",
        c2: dark ? "#10b981" : "#059669",
        c3: dark ? "#f59e0b" : "#d97706",
        c4: dark ? "#a78bfa" : "#7c3aed",
        c5: dark ? "#f472b6" : "#db2777",
        neg: dark ? "#ef4444" : "#dc2626"
      }};
    }}

    function svgEsc(s) {{
      return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
    }}

    function svgWrap(id, w, h, inner, T) {{
      return `<svg id="${{id}}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${{w}} ${{h}}" width="${{w}}" height="${{h}}" style="background:${{T.bg}};font-family:system-ui,-apple-system,sans-serif;">${{inner}}</svg>`;
    }}

    function fmtNum(v, d) {{
      return Number(v).toLocaleString("vi-VN", {{ minimumFractionDigits: d, maximumFractionDigits: d }});
    }}

    function fmtShortScale(v) {{
      if (v === null || v === undefined) return "N/A";
      const av = Math.abs(v);
      const sg = v < 0 ? "-" : "";
      if (av >= 1e12) return sg + fmtNum(av / 1e12, 1) + "T";
      if (av >= 1e9) return sg + fmtNum(av / 1e9, 1) + "B";
      if (av >= 1e6) return sg + fmtNum(av / 1e6, 0) + "M";
      return sg + fmtNum(av, 1);
    }}

    function fmtCurVal(v, cur) {{
      const sg = v < 0 ? "-" : "";
      const av = Math.abs(v);
      const dec = (cur === "KRW" || cur === "JPY") ? 0 : (cur === "GBp" ? (av >= 100 ? 1 : 2) : (av >= 1 ? 2 : 3));
      const abs = fmtNum(av, dec);
      return cur === "USD" ? (sg + "$" + abs) : (sg + abs + " " + cur);
    }}

    function drawSegmentsChart() {{
      renderNvdaSankey("wrap-sankey", "svg-sankey", D.sankey, theme());
    }}

    function drawFutureValChart() {{
      renderNvdaFuture("wrap-future-val", "svg-future-val", D.futureVal, theme());
    }}

    function drawQuarterlyChart() {{
      const T = theme();
      const W = 980, H = 330;
      const rows = D.quarters.length ? D.quarters : [{{ label: "N/A", rev: 0, ni: 0, fcf: 0 }}];
      const vals = [];
      rows.forEach(r => {{ [r.rev, r.ni, r.fcf].forEach(x => {{ if (x !== null && x !== undefined) vals.push(x); }}); }});
      const maxV = Math.max(1, ...vals.map(Math.abs));
      const pL = 70, pR = 30, pT = 46, pB = 50, cW = W - pL - pR, cH = H - pT - pB;
      let out = `<text x="${{pL}}" y="26" fill="${{T.fg}}" font-size="13.5" font-weight="700">Doanh thu (Cột xanh) vs. Lợi nhuận Ròng (Cột lục) theo Quý (${{svgEsc(D.finCurrency)}})</text>`;
      out += `<line x1="${{pL}}" y1="${{pT + cH}}" x2="${{W - pR}}" y2="${{pT + cH}}" stroke="${{T.border}}" stroke-width="1.5"/>`;
      const step = cW / rows.length;
      const bw = Math.min(34, step * 0.32);
      rows.forEach((r, i) => {{
        const cx = pL + step * i + step * 0.5;
        const rv = r.rev || 0;
        const nv = r.ni || 0;
        const rh = Math.max(3, (Math.abs(rv) / maxV) * (cH - 18));
        const nh = Math.max(3, (Math.abs(nv) / maxV) * (cH - 18));
        out += `<rect class="interactive-node" data-tip="${{svgEsc(r.label)}}: Doanh thu ${{svgEsc(fmtShortScale(rv))}} · FCF ${{svgEsc(fmtShortScale(r.fcf))}}" x="${{cx - bw - 3}}" y="${{pT + cH - rh}}" width="${{bw}}" height="${{rh}}" rx="4" fill="${{T.c1}}"/>`;
        out += `<text x="${{cx - bw * 0.5 - 3}}" y="${{pT + cH - rh - 6}}" text-anchor="middle" fill="${{T.c1}}" font-size="10.5" font-weight="700">${{svgEsc(fmtShortScale(rv))}}</text>`;
        const nCol = nv >= 0 ? T.c2 : T.neg;
        out += `<rect class="interactive-node" data-tip="${{svgEsc(r.label)}}: LN ròng ${{svgEsc(fmtShortScale(nv))}} · OCF ${{svgEsc(fmtShortScale(r.ocf))}}" x="${{cx + 3}}" y="${{pT + cH - nh}}" width="${{bw}}" height="${{nh}}" rx="4" fill="${{nCol}}"/>`;
        out += `<text x="${{cx + bw * 0.5 + 3}}" y="${{pT + cH - nh - 6}}" text-anchor="middle" fill="${{nCol}}" font-size="10.5" font-weight="700">${{svgEsc(fmtShortScale(nv))}}</text>`;
        out += `<text x="${{cx}}" y="${{pT + cH + 22}}" text-anchor="middle" fill="${{T.fg}}" font-size="11.5" font-weight="600">${{svgEsc(r.label)}}</text>`;
      }});
      document.getElementById("wrap-quarterly").innerHTML = svgWrap("svg-quarterly", W, H, out, T);
    }}

    function drawMarginsChart() {{
      const T = theme();
      const W = 980, H = 290;
      const rows = (D.quarters || []).filter(r => r.rev && r.rev !== 0);
      if (!rows.length) {{
        document.getElementById("wrap-margins").innerHTML = svgWrap("svg-margins", W, 140, `<text x="24" y="70" fill="${{T.muted}}" font-size="13">Chưa có chuỗi biên lợi nhuận quý chi tiết.</text>`, T);
        return;
      }}
      const series = [
        {{ key: "gm", label: "Biên Gộp (%)", col: T.c1 }},
        {{ key: "om", label: "Biên EBIT (%)", col: T.c2 }},
        {{ key: "fm", label: "Biên FCF (%)", col: T.c3 }}
      ];
      const pts = rows.map(r => ({{
        label: r.label,
        gm: (r.gp !== null && r.gp !== undefined) ? (r.gp / r.rev) * 100 : null,
        om: (r.oi !== null && r.oi !== undefined) ? (r.oi / r.rev) * 100 : null,
        fm: (r.fcf !== null && r.fcf !== undefined) ? (r.fcf / r.rev) * 100 : null
      }}));
      const allV = [];
      pts.forEach(p => {{ [p.gm, p.om, p.fm].forEach(v => {{ if (v !== null && isFinite(v)) allV.push(Math.max(-60, Math.min(95, v))); }}); }});
      const minY = Math.min(0, ...(allV.length ? allV : [0])) - 5;
      const maxY = Math.max(20, ...(allV.length ? allV : [30])) + 8;
      const pL = 64, pR = 30, pT = 50, pB = 46, cW = W - pL - pR, cH = H - pT - pB;
      const yPos = v => pT + ((maxY - Math.max(minY, Math.min(maxY, v))) / Math.max(1, maxY - minY)) * cH;
      let out = `<text x="24" y="24" fill="${{T.fg}}" font-size="13.5" font-weight="700">Quỹ đạo Chất lượng Lợi nhuận theo Quý (% Doanh thu)</text>`;
      series.forEach((s, idx) => {{
        const lx = 580 + idx * 125;
        out += `<circle cx="${{lx}}" cy="20" r="5" fill="${{s.col}}"/><text x="${{lx + 10}}" y="24" fill="${{T.fg}}" font-size="11.5" font-weight="600">${{svgEsc(s.label)}}</text>`;
      }});
      const yZero = yPos(0);
      out += `<line x1="${{pL}}" y1="${{yZero}}" x2="${{W - pR}}" y2="${{yZero}}" stroke="${{T.border}}" stroke-dasharray="4 4" stroke-width="1.2"/>`;
      out += `<text x="${{pL - 8}}" y="${{yZero + 4}}" text-anchor="end" fill="${{T.muted}}" font-size="10.5">0%</text>`;
      const step = rows.length > 1 ? cW / (rows.length - 1) : 0;
      const xPos = i => rows.length > 1 ? (pL + step * i) : (pL + cW * 0.5);
      series.forEach(s => {{
        const valid = [];
        pts.forEach((p, i) => {{ if (p[s.key] !== null) valid.push({{ x: xPos(i), y: yPos(p[s.key]), v: p[s.key], lbl: p.label }}); }});
        if (valid.length >= 2) {{
          const dStr = valid.map((pt, idx) => (idx === 0 ? "M" : "L") + pt.x.toFixed(1) + " " + pt.y.toFixed(1)).join(" ");
          out += `<path d="${{dStr}}" fill="none" stroke="${{s.col}}" stroke-width="2.6" stroke-linecap="round"/>`;
        }}
        valid.forEach(pt => {{
          out += `<circle class="interactive-node" data-tip="${{svgEsc(pt.lbl)}} · ${{svgEsc(s.label)}}: ${{fmtNum(pt.v, 1)}}%" cx="${{pt.x}}" cy="${{pt.y}}" r="5" fill="${{s.col}}" stroke="${{T.bg}}" stroke-width="2"/>`;
          out += `<text x="${{pt.x}}" y="${{pt.y - 9}}" text-anchor="middle" fill="${{s.col}}" font-size="10" font-weight="700">${{fmtNum(pt.v, 1)}}%</text>`;
        }});
      }});
      pts.forEach((p, i) => {{
        out += `<text x="${{xPos(i)}}" y="${{H - 16}}" text-anchor="middle" fill="${{T.fg}}" font-size="11.5" font-weight="600">${{svgEsc(p.label)}}</text>`;
      }});
      document.getElementById("wrap-margins").innerHTML = svgWrap("svg-margins", W, H, out, T);
    }}

    function drawCashChart() {{
      const T = theme();
      const W = 980, H = 310;
      const rows = D.annuals.length ? D.annuals : [{{ label: "N/A", cash: 0, debt: 0, fcf: 0 }}];
      const vals = [];
      rows.forEach(r => {{ [r.cash, r.debt, r.fcf].forEach(x => {{ if (x !== null && x !== undefined) vals.push(Math.abs(x)); }}); }});
      const maxV = Math.max(1, ...vals);
      const pL = 60, pR = 30, pT = 46, pB = 48, cW = W - pL - pR, cH = H - pT - pB;
      let out = `<text x="${{pL}}" y="26" fill="${{T.fg}}" font-size="13.5" font-weight="700">Tiền mặt (Xanh lục) vs. Tổng Nợ (Cam/Đỏ) vs. FCF (Xanh dương) (${{svgEsc(D.finCurrency)}})</text>`;
      out += `<line x1="${{pL}}" y1="${{pT + cH}}" x2="${{W - pR}}" y2="${{pT + cH}}" stroke="${{T.border}}" stroke-width="1.5"/>`;
      const step = cW / rows.length;
      const bw = Math.min(30, step * 0.22);
      rows.forEach((r, i) => {{
        const cx = pL + step * i + step * 0.5;
        const items = [
          {{ k: "Tiền mặt", v: r.cash || 0, c: T.c2, dx: -bw * 1.5 - 4 }},
          {{ k: "Tổng Nợ", v: r.debt || 0, c: T.c3, dx: -bw * 0.5 }},
          {{ k: "FCF", v: r.fcf || 0, c: (r.fcf || 0) >= 0 ? T.c1 : T.neg, dx: bw * 0.5 + 4 }}
        ];
        items.forEach(it => {{
          const bh = Math.max(3, (Math.abs(it.v) / maxV) * (cH - 18));
          out += `<rect class="interactive-node" data-tip="${{svgEsc(r.label)}} · ${{it.k}}: ${{svgEsc(fmtShortScale(it.v))}}" x="${{cx + it.dx}}" y="${{pT + cH - bh}}" width="${{bw}}" height="${{bh}}" rx="4" fill="${{it.c}}"/>`;
          out += `<text x="${{cx + it.dx + bw * 0.5}}" y="${{pT + cH - bh - 5}}" text-anchor="middle" fill="${{it.c}}" font-size="10" font-weight="700">${{svgEsc(fmtShortScale(it.v))}}</text>`;
        }});
        out += `<text x="${{cx}}" y="${{pT + cH + 22}}" text-anchor="middle" fill="${{T.fg}}" font-size="11.5" font-weight="600">${{svgEsc(r.label)}}</text>`;
      }});
      document.getElementById("wrap-cash").innerHTML = svgWrap("svg-cash", W, H, out, T);
    }}

    function drawPeersChart() {{
      const T = theme();
      const list = D.peers || [];
      const W = 980, H = Math.max(240, 66 + list.length * 42);
      if (!list.length) return;
      const maxPe = Math.max(15, ...list.map(p => p.pe || 0));
      const maxEb = Math.max(15, ...list.map(p => Math.abs(p.ebitMargin || 0)));
      let out = `<text x="24" y="26" fill="${{T.fg}}" font-size="13.5" font-weight="700">So sánh Ngang ngành (${{svgEsc(D.symbol)}} nổi bật màu Vàng hổ phách): Forward P/E (Trái) vs. Biên EBIT % (Phải)</text>`;
      out += `<text x="210" y="46" fill="${{T.muted}}" font-size="11" font-weight="700">FORWARD P/E (x)</text>`;
      out += `<text x="615" y="46" fill="${{T.muted}}" font-size="11" font-weight="700">BIÊN EBIT (%)</text>`;
      list.forEach((p, i) => {{
        const y = 60 + i * 40;
        const peCol = p.isTarget ? T.c3 : T.c1;
        const ebCol = p.isTarget ? T.c3 : ((p.ebitMargin || 0) >= 0 ? T.c2 : T.neg);
        out += `<text x="24" y="${{y + 18}}" fill="${{p.isTarget ? T.c3 : T.fg}}" font-size="12.5" font-weight="${{p.isTarget ? "800" : "600"}}">${{svgEsc(p.symbol)}}${{p.isTarget ? " *" : ""}}</text>`;
        out += `<rect x="210" y="${{y + 4}}" width="290" height="19" rx="5" fill="${{T.subtle}}"/>`;
        if (p.pe !== null) {{
          const pw = Math.max(8, (p.pe / maxPe) * 290);
          out += `<rect class="interactive-node" data-tip="${{svgEsc(p.symbol)}} · Fwd P/E: ${{fmtNum(p.pe, 1)}}x" x="210" y="${{y + 4}}" width="${{pw}}" height="19" rx="5" fill="${{peCol}}"/>`;
          out += `<text x="${{218 + pw}}" y="${{y + 18}}" fill="${{peCol}}" font-size="11.5" font-weight="700">${{fmtNum(p.pe, 1)}}x</text>`;
        }} else {{
          out += `<text x="218" y="${{y + 18}}" fill="${{T.muted}}" font-size="11">N/A</text>`;
        }}
        out += `<rect x="615" y="${{y + 4}}" width="290" height="19" rx="5" fill="${{T.subtle}}"/>`;
        if (p.ebitMargin !== null) {{
          const ew = Math.max(8, (Math.abs(p.ebitMargin) / maxEb) * 290);
          out += `<rect class="interactive-node" data-tip="${{svgEsc(p.symbol)}} · Biên EBIT: ${{fmtNum(p.ebitMargin, 1)}}%" x="615" y="${{y + 4}}" width="${{ew}}" height="19" rx="5" fill="${{ebCol}}"/>`;
          out += `<text x="${{623 + ew}}" y="${{y + 18}}" fill="${{ebCol}}" font-size="11.5" font-weight="700">${{fmtNum(p.ebitMargin, 1)}}%</text>`;
        }} else {{
          out += `<text x="623" y="${{y + 18}}" fill="${{T.muted}}" font-size="11">N/A</text>`;
        }}
      }});
      document.getElementById("wrap-peers").innerHTML = svgWrap("svg-peers", W, H, out, T);
    }}

    function drawRisksChart() {{
      const T = theme();
      const W = 980, H = 340;
      const list = D.risks || [];
      const x0 = 70, y0 = 46, qW = 420, qH = 250;
      let out = `<text x="24" y="25" fill="${{T.fg}}" font-size="13.5" font-weight="700">Ma trận Phân vùng Rủi ro 2x2: Xác suất (1-5) vs. Mức Tác động Định giá (1-5)</text>`;
      // 4 Quadrant backgrounds
      out += `<rect x="${{x0}}" y="${{y0}}" width="${{qW / 2}}" height="${{qH / 2}}" fill="${{T.c3}}" fill-opacity="0.10" stroke="${{T.border}}"/>`;
      out += `<rect x="${{x0 + qW / 2}}" y="${{y0}}" width="${{qW / 2}}" height="${{qH / 2}}" fill="${{T.neg}}" fill-opacity="0.14" stroke="${{T.border}}"/>`;
      out += `<rect x="${{x0}}" y="${{y0 + qH / 2}}" width="${{qW / 2}}" height="${{qH / 2}}" fill="${{T.c2}}" fill-opacity="0.10" stroke="${{T.border}}"/>`;
      out += `<rect x="${{x0 + qW / 2}}" y="${{y0 + qH / 2}}" width="${{qW / 2}}" height="${{qH / 2}}" fill="${{T.c1}}" fill-opacity="0.10" stroke="${{T.border}}"/>`;
      out += `<text x="${{x0 + qW * 0.75}}" y="${{y0 + 18}}" text-anchor="middle" fill="${{T.neg}}" font-size="10.5" font-weight="700">VÙNG NGUY HIỂM (CAO x CAO)</text>`;
      out += `<text x="${{x0 + qW * 0.25}}" y="${{y0 + 18}}" text-anchor="middle" fill="${{T.c3}}" font-size="10.5" font-weight="700">RỦI RO ĐUÔI (ÍT XẢY RA / NẶNG)</text>`;
      out += `<text x="${{x0 + qW / 2}}" y="${{y0 + qH + 22}}" text-anchor="middle" fill="${{T.muted}}" font-size="11" font-weight="700">Xác suất Xảy ra (1 -> 5)</text>`;
      out += `<text x="22" y="${{y0 + qH / 2}}" text-anchor="middle" fill="${{T.muted}}" font-size="11" font-weight="700" transform="rotate(-90 22 ${{y0 + qH / 2}})">Mức Tác động (1 -> 5)</text>`;
      const seen = {{}};
      list.forEach((rk, i) => {{
        const key = rk.prob + "_" + rk.impact;
        const cnt = seen[key] || 0;
        seen[key] = cnt + 1;
        const dx = (cnt % 3 - 1) * 18 + (cnt >= 3 ? 9 : 0);
        const dy = Math.floor(cnt / 3) * 16;
        const cx = x0 + ((rk.prob - 0.5) / 5) * qW + dx;
        const cy = y0 + ((5.5 - rk.impact) / 5) * qH + dy;
        const sev = rk.prob * rk.impact;
        const col = sev >= 15 ? T.neg : (sev >= 9 ? T.c3 : T.c1);
        out += `<circle class="interactive-node" data-tip="#${{rk.idx}} ${{svgEsc(rk.title)}} (P=${{rk.prob}}/5, I=${{rk.impact}}/5)" cx="${{cx}}" cy="${{cy}}" r="13" fill="${{col}}" stroke="${{T.bg}}" stroke-width="2"/>`;
        out += `<text x="${{cx}}" y="${{cy + 4}}" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="800">${{rk.idx}}</text>`;
        const ly = 64 + i * 44;
        out += `<circle cx="535" cy="${{ly}}" r="10" fill="${{col}}"/><text x="535" y="${{ly + 4}}" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="800">${{rk.idx}}</text>`;
        const shortT = rk.title.length > 52 ? rk.title.slice(0, 50) + "..." : rk.title;
        out += `<text x="554" y="${{ly + 4}}" fill="${{T.fg}}" font-size="12" font-weight="600">${{svgEsc(shortT)}}</text>`;
        out += `<text x="554" y="${{ly + 19}}" fill="${{T.muted}}" font-size="10.5">${{svgEsc(rk.category)}} · P:${{rk.prob}}/5 · I:${{rk.impact}}/5 (Điểm ${{sev}})</text>`;
      }});
      document.getElementById("wrap-risks").innerHTML = svgWrap("svg-risks", W, H, out, T);
    }}

    function draw13fChart() {{
      const T = theme();
      const W = 980, H = 310;
      const list = D.holders.length ? D.holders : [{{ name: "Tổng Tổ chức", pct: parseFloat(String(D.instPctStr).replace(",", ".")) || 50, chg: 0 }}];
      const maxP = Math.max(10, ...list.map(h => h.pct));
      let out = `<text x="24" y="26" fill="${{T.fg}}" font-size="13.5" font-weight="700">Top Cổ đông Tổ chức / Form 13F (${{svgEsc(D.symbol)}} · Tổng Tổ chức: ${{svgEsc(D.instPctStr)}} · Nội bộ: ${{svgEsc(D.insiderPctStr)}})</text>`;
      list.forEach((h, i) => {{
        const y = 48 + i * 40;
        const barW = Math.max(8, (h.pct / maxP) * 520);
        const col = i === 0 ? T.c1 : (i === 1 ? T.c2 : T.c4);
        out += `<text x="24" y="${{y + 18}}" fill="${{T.fg}}" font-size="12" font-weight="600">${{svgEsc(h.name)}}</text>`;
        out += `<rect x="240" y="${{y + 4}}" width="520" height="20" rx="5" fill="${{T.subtle}}"/>`;
        out += `<rect class="interactive-node" data-tip="${{svgEsc(h.name)}}: ${{fmtNum(h.pct, 2)}}% (QoQ: ${{fmtNum(h.chg, 2)}}%)" x="240" y="${{y + 4}}" width="${{barW}}" height="20" rx="5" fill="${{col}}"/>`;
        out += `<text x="${{248 + barW}}" y="${{y + 18}}" fill="${{col}}" font-size="11.5" font-weight="700">${{fmtNum(h.pct, 2)}}%</text>`;
        const chgCol = h.chg >= 0 ? T.c2 : T.neg;
        out += `<text x="955" y="${{y + 18}}" text-anchor="end" fill="${{chgCol}}" font-size="11.5" font-weight="700">QoQ: ${{(h.chg > 0 ? "+" : "") + fmtNum(h.chg, 2)}}%</text>`;
      }});
      document.getElementById("wrap-13f").innerHTML = svgWrap("svg-13f", W, H, out, T);
    }}

    function drawScenariosChart() {{
      const T = theme();
      const W = 980, H = 260;
      const sc = D.scenarios;
      const minV = Math.min(sc.bear.price, sc.price) * 0.78;
      const maxV = Math.max(sc.bull.price, sc.price) * 1.12;
      const span = Math.max(1, maxV - minV);
      const px = v => 70 + ((v - minV) / span) * (W - 140);
      let out = `<text x="24" y="28" fill="${{T.fg}}" font-size="13.5" font-weight="700">Phân phối Giá Mục tiêu 3 Kịch bản &amp; Giá trị Kỳ vọng EV (${{svgEsc(D.currency)}})</text>`;
      out += `<line x1="70" y1="138" x2="${{W - 70}}" y2="138" stroke="${{T.border}}" stroke-width="6" stroke-linecap="round"/>`;
      out += `<line x1="${{px(sc.bear.price)}}" y1="138" x2="${{px(sc.bull.price)}}" y2="138" stroke="${{T.c1}}" stroke-width="6" stroke-linecap="round"/>`;
      const pts = [
        {{ lbl: "Bear (" + sc.bear.prob + "%)", v: sc.bear.price, c: T.neg, yTxt: 95 }},
        {{ lbl: "Thị giá", v: sc.price, c: T.muted, yTxt: 192 }},
        {{ lbl: "EV Trọng số", v: sc.ev, c: T.c3, yTxt: 70 }},
        {{ lbl: "Base (" + sc.base.prob + "%)", v: sc.base.price, c: T.c1, yTxt: 192 }},
        {{ lbl: "Bull (" + sc.bull.prob + "%)", v: sc.bull.price, c: T.c2, yTxt: 95 }}
      ];
      pts.forEach(pt => {{
        const x = px(pt.v);
        out += `<circle class="interactive-node" data-tip="${{svgEsc(pt.lbl)}}: ${{svgEsc(fmtCurVal(pt.v, D.currency))}}" cx="${{x}}" cy="138" r="8" fill="${{pt.c}}" stroke="${{T.bg}}" stroke-width="2.5"/>`;
        out += `<line x1="${{x}}" y1="${{pt.yTxt < 138 ? pt.yTxt + 18 : 146}}" x2="${{x}}" y2="${{pt.yTxt < 138 ? 130 : pt.yTxt - 16}}" stroke="${{pt.c}}" stroke-dasharray="3 3" stroke-width="1.2"/>`;
        out += `<text x="${{x}}" y="${{pt.yTxt}}" text-anchor="middle" fill="${{pt.c}}" font-size="11.5" font-weight="700">${{svgEsc(pt.lbl)}}</text>`;
        out += `<text x="${{x}}" y="${{pt.yTxt + 15}}" text-anchor="middle" fill="${{T.fg}}" font-size="12.5" font-weight="800">${{svgEsc(fmtCurVal(pt.v, D.currency))}}</text>`;
      }});
      document.getElementById("wrap-scenarios").innerHTML = svgWrap("svg-scenarios", W, H, out, T);
    }}

    function drawLegendChart() {{
      const T = theme();
      const W = 980, H = 330;
      let out = `<text x="24" y="26" fill="${{T.fg}}" font-size="13.5" font-weight="700">Bảng điểm Độc lập 8 Huyền thoại Đầu tư (Thang 10) · Trung bình: ${{fmtNum(D.avgScore, 1)}}/10</text>`;
      D.legends.forEach((lg, i) => {{
        const y = 46 + i * 33;
        const barW = Math.max(10, (lg.score / 10) * 560);
        const col = lg.score >= 7.5 ? T.c2 : (lg.score >= 6.0 ? T.c1 : T.c3);
        out += `<text x="24" y="${{y + 16}}" fill="${{T.fg}}" font-size="12" font-weight="600">${{svgEsc(lg.full)}}</text>`;
        out += `<rect x="210" y="${{y + 3}}" width="560" height="17" rx="5" fill="${{T.subtle}}"/>`;
        out += `<rect class="interactive-node" data-tip="${{svgEsc(lg.full)}}: ${{fmtNum(lg.score, 1)}}/10" x="210" y="${{y + 3}}" width="${{barW}}" height="17" rx="5" fill="${{col}}"/>`;
        out += `<text x="${{220 + barW}}" y="${{y + 16}}" fill="${{col}}" font-size="12" font-weight="800">${{fmtNum(lg.score, 1)}} / 10</text>`;
      }});
      document.getElementById("wrap-legend").innerHTML = svgWrap("svg-legend", W, H, out, T);
    }}

    function bindTooltips() {{
      const tip = document.getElementById("tooltip");
      document.querySelectorAll(".interactive-node").forEach(el => {{
        el.addEventListener("mousemove", e => {{
          const msg = el.getAttribute("data-tip");
          if (!msg) return;
          tip.textContent = msg;
          tip.style.display = "block";
          tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 355) + "px";
          tip.style.top = Math.min(e.clientY + 14, window.innerHeight - 95) + "px";
        }});
        el.addEventListener("mouseleave", () => {{ tip.style.display = "none"; }});
      }});
    }}

    function renderAllCharts() {{
      drawSegmentsChart();
      drawQuarterlyChart();
      drawMarginsChart();
      drawCashChart();
      drawPeersChart();
      drawRisksChart();
      draw13fChart();
      drawFutureValChart();
      drawScenariosChart();
      drawLegendChart();
      bindTooltips();
    }}

{NVDA_JS_HELPERS}

    function exportSVG(svgId, filename) {{
      const svg = document.getElementById(svgId);
      if (!svg) return;
      const xml = new XMLSerializer().serializeToString(svg);
      const blob = new Blob(['<?xml version="1.0" encoding="UTF-8"?>\\n' + xml], {{ type: "image/svg+xml;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }}

    function exportPNG(svgId, filename) {{
      const svg = document.getElementById(svgId);
      if (!svg) return;
      const w = Number(svg.getAttribute("width")) || 980;
      const h = Number(svg.getAttribute("height")) || 320;
      const scale = 2;
      const xml = new XMLSerializer().serializeToString(svg);
      const blob = new Blob([xml], {{ type: "image/svg+xml;charset=utf-8" }});
      const url = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = () => {{
        const canvas = document.createElement("canvas");
        canvas.width = w * scale; canvas.height = h * scale;
        const ctx = canvas.getContext("2d");
        ctx.scale(scale, scale);
        ctx.drawImage(img, 0, 0, w, h);
        URL.revokeObjectURL(url);
        canvas.toBlob(pngBlob => {{
          const pUrl = URL.createObjectURL(pngBlob);
          const a = document.createElement("a");
          a.href = pUrl; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
          setTimeout(() => URL.revokeObjectURL(pUrl), 1000);
        }}, "image/png");
      }};
      img.src = url;
    }}

    function valOf(id) {{ return parseFloat(document.getElementById(id).value) || 0; }}
    function setPair(rngId, numId, v) {{
      const r = document.getElementById(rngId), n = document.getElementById(numId);
      if (r) r.value = v;
      if (n) n.value = v;
    }}

    function calcDcfPrice(rev, ebitDec, taxDec, g, wacc, tg, shM) {{
      const safeWacc = Math.max(tg + 0.01, wacc);
      const nopat = rev * ebitDec * (1 - taxDec);
      let pv = 0, currNopat = nopat;
      for (let yr = 1; yr <= 5; yr++) {{
        currNopat *= (1 + g);
        const fcf = currNopat * 0.90;
        pv += fcf / Math.pow(1 + safeWacc, yr);
      }}
      const tv = (currNopat * 0.90 * (1 + tg)) / (safeWacc - tg);
      const pvTv = tv / Math.pow(1 + safeWacc, 5);
      const dcfEquity = Math.max(0, pv + pvTv + D.simDefaults.netCash);
      return ((dcfEquity * 1000) / shM) * (D.simDefaults.fxToTrade || 1);
    }}

    function renderHeatmap(rev, baseEbitPct, taxDec, g, baseWaccPct, tgPct, shM, curPrice) {{
      const tbl = document.getElementById("dcf-heatmap");
      if (!tbl) return;
      const wOffs = [-1.5, -0.75, 0, 0.75, 1.5];
      const eOffs = [-4, -2, 0, 2, 4];
      const cols = eOffs.map(d => +(baseEbitPct + d).toFixed(1));
      let htmlStr = "<thead><tr><th>WACC \\\\ Biên EBIT</th>" + cols.map(c => `<th>${{fmtNum(c, 1)}}%</th>`).join("") + "</tr></thead><tbody>";
      wOffs.forEach((wd, ri) => {{
        const w = Math.max(4.5, +(baseWaccPct + wd).toFixed(2));
        htmlStr += `<tr><th>WACC ${{fmtNum(w, 2)}}%</th>`;
        cols.forEach((eb, ci) => {{
          const p = calcDcfPrice(rev, eb / 100, taxDec, g, w / 100, Math.min((w - 1) / 100, tgPct / 100), shM);
          const up = ((p / curPrice) - 1) * 100;
          const cls = (ri === 2 && ci === 2) ? "cell-base" : (up >= 15 ? "cell-pos" : (up >= -10 ? "cell-warn" : "cell-neg"));
          htmlStr += `<td class="${{cls}}">${{svgEsc(fmtCurVal(p, D.currency))}}<br/><span style="font-size:10.5px;">(${{(up >= 0 ? "+" : "") + fmtNum(up, 0)}}%)</span></td>`;
        }});
        htmlStr += "</tr>";
      }});
      htmlStr += "</tbody>";
      tbl.innerHTML = htmlStr;
    }}

    function updateSim() {{
      const rev = valOf("num-rev");
      const ebitPct = valOf("num-ebit");
      const taxPct = valOf("num-tax");
      const pe = valOf("num-pe");
      const g = valOf("num-growth") / 100;
      const waccPct = Math.max(4.0, valOf("num-wacc"));
      const tgPct = Math.min(waccPct - 1.0, valOf("num-term"));
      const shM = Math.max(1, valOf("num-sh"));

      const fx = D.simDefaults.fxToTrade || 1;
      const nopat = rev * (ebitPct / 100) * (1 - taxPct / 100);
      const peEquity = Math.max(0, nopat * pe);
      const pePrice = ((peEquity * 1000) / shM) * fx;
      const dcfPrice = calcDcfPrice(rev, ebitPct / 100, taxPct / 100, g, waccPct / 100, tgPct / 100, shM);
      const blend = (pePrice + dcfPrice) / 2;

      const curPrice = D.price || 1;
      const peUpside = ((pePrice / curPrice) - 1) * 100;
      const dcfUpside = ((dcfPrice / curPrice) - 1) * 100;
      const blendUpside = ((blend / curPrice) - 1) * 100;

      document.getElementById("out-nopat").textContent = fmtShortScale(nopat * 1e9);
      document.getElementById("out-pe-price").textContent = fmtCurVal(pePrice, D.currency);
      document.getElementById("out-pe-vs").textContent = (peUpside >= 0 ? "+" : "") + fmtNum(peUpside, 1) + "% vs. thị giá";
      document.getElementById("out-dcf-price").textContent = fmtCurVal(dcfPrice, D.currency);
      document.getElementById("out-dcf-vs").textContent = (dcfUpside >= 0 ? "+" : "") + fmtNum(dcfUpside, 1) + "% vs. thị giá";
      document.getElementById("out-blend-price").textContent = fmtCurVal(blend, D.currency);
      document.getElementById("out-blend-vs").textContent = (blendUpside >= 0 ? "+" : "") + fmtNum(blendUpside, 1) + "% biên an toàn";

      renderHeatmap(rev, ebitPct, taxPct / 100, g, waccPct, tgPct, shM, curPrice);
    }}

    function applySimPreset(mode) {{
      const s = D.simDefaults;
      if (mode === "bear") {{
        setPair("rng-rev", "num-rev", +(s.rev * 0.92).toFixed(2));
        setPair("rng-ebit", "num-ebit", +(s.ebit * 0.78).toFixed(1));
        setPair("rng-pe", "num-pe", +(Math.max(6, s.pe * 0.75)).toFixed(1));
        setPair("rng-growth", "num-growth", +(s.growth - 4).toFixed(1));
        setPair("rng-wacc", "num-wacc", +(s.wacc + 1.5).toFixed(2));
      }} else if (mode === "bull") {{
        setPair("rng-rev", "num-rev", +(s.rev * 1.10).toFixed(2));
        setPair("rng-ebit", "num-ebit", +(s.ebit * 1.15).toFixed(1));
        setPair("rng-pe", "num-pe", +(s.pe * 1.18).toFixed(1));
        setPair("rng-growth", "num-growth", +(s.growth + 4).toFixed(1));
        setPair("rng-wacc", "num-wacc", +(Math.max(6.5, s.wacc - 1.0)).toFixed(2));
      }} else {{
        setPair("rng-rev", "num-rev", s.rev);
        setPair("rng-ebit", "num-ebit", s.ebit);
        setPair("rng-tax", "num-tax", s.tax);
        setPair("rng-pe", "num-pe", s.pe);
        setPair("rng-growth", "num-growth", s.growth);
        setPair("rng-wacc", "num-wacc", s.wacc);
        setPair("rng-term", "num-term", s.termG);
        setPair("rng-sh", "num-sh", s.shares);
      }}
      updateSim();
    }}

    document.querySelectorAll(".sim-tab-btn").forEach(btn => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".sim-tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById(btn.getAttribute("data-tab")).classList.add("active");
      }});
    }});

    [["rng-rev","num-rev"],["rng-ebit","num-ebit"],["rng-tax","num-tax"],["rng-pe","num-pe"],
     ["rng-growth","num-growth"],["rng-wacc","num-wacc"],["rng-term","num-term"],["rng-sh","num-sh"]].forEach(pair => {{
      const r = document.getElementById(pair[0]), n = document.getElementById(pair[1]);
      if (r && n) {{
        r.addEventListener("input", () => {{ n.value = r.value; updateSim(); }});
        n.addEventListener("input", () => {{ r.value = n.value; updateSim(); }});
      }}
    }});
    try {{
      if (localStorage.getItem("tvcp_theme") === "light") {{
        document.documentElement.classList.remove("dark");
      }}
    }} catch (e) {{}}
    document.getElementById("btn-sim-reset").addEventListener("click", () => applySimPreset("base"));
    document.getElementById("btn-theme").addEventListener("click", () => {{
      const isDark = document.documentElement.classList.toggle("dark");
      try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
      renderAllCharts();
    }});

    renderAllCharts();
    updateSim();
  </script>

<!-- MARKET_PRICE_JS_START -->
<script>
(function () {{
  var fallback = {safe_json_for_script(fallback_bundle)};
  function fmtVi(num, dec) {{
    return Number(num).toLocaleString('vi-VN', {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
  }}
  function fmtMoney(val, cur, signed) {{
    var n = Number(val);
    var absStr = fmtVi(Math.abs(n), Math.abs(n) >= 1 ? 2 : 3);
    var sign = '';
    if (signed) {{ sign = n > 0 ? '+' : (n < 0 ? '-' : ''); }} else if (n < 0) {{ sign = '-'; }}
    return cur === 'USD' ? (sign + '$' + absStr) : (sign + absStr + ' ' + cur);
  }}
  function fmtPct(val, dec) {{
    var n = Number(val);
    var absStr = fmtVi(Math.abs(n), dec);
    return (n > 0 ? '+' : (n < 0 ? '-' : '')) + absStr + '%';
  }}
  function applyQuote(q, fetchedAt, source) {{
    if (!q) return;
    var elPrice = document.getElementById('mpb-price');
    var elChg = document.getElementById('mpb-chg');
    var elPrev = document.getElementById('mpb-prev');
    var elDot = document.getElementById('mpb-dot');
    var elTime = document.getElementById('mpb-time-cet');
    var elSess = document.getElementById('mpb-session');
    var el52w = document.getElementById('mpb-52w');
    var elSync = document.getElementById('mpb-sync');
    var elBase = document.getElementById('mpb-base');
    var elVsBase = document.getElementById('mpb-vs-base');
    if (elPrice) elPrice.textContent = fmtMoney(q.price, q.currency, false);
    if (elChg) {{
      elChg.textContent = fmtMoney(q.changeAbs, q.currency, true) + ' / ' + fmtPct(q.changePct, 2);
      elChg.className = 'mpb-pill ' + (Number(q.changePct) >= 0 ? 'pos' : 'neg');
    }}
    if (elPrev) elPrev.textContent = 'Đóng cửa phiên trước: ' + fmtMoney(q.prevClose, q.currency, false);
    if (elDot) elDot.className = 'mpb-dot' + (q.sessionCode === 'REGULAR' ? ' live' : '');
    if (elTime) elTime.textContent = q.quoteTimeCET;
    if (elSess) elSess.textContent = (q.quoteHourLocal || '') + ' · ' + (q.sessionStatus || 'Chốt phiên') + ' ' + (q.exchange || '');
    if (el52w && q.week52Low != null && q.week52High != null) el52w.textContent = fmtMoney(q.week52Low, q.currency, false) + ' - ' + fmtMoney(q.week52High, q.currency, false);
    if (elSync) elSync.textContent = 'Đồng bộ: ' + fetchedAt + ' · ' + (source || 'Yahoo Finance');
    if (elBase) elBase.textContent = fmtMoney(q.basePrice, q.currency, false) + ' (' + q.baseDate + ')';
    if (elVsBase) elVsBase.textContent = 'Biến động từ ngày lập: ' + fmtPct(q.vsBasePct, 1) + ' (bảng định giá neo giá nền)';
  }}
  applyQuote(fallback.quote, fallback.fetchedAtCET, fallback.source);
  if (window.location.protocol === 'http:' || window.location.protocol === 'https:') {{
    fetch('../data/prices.json?t=' + Date.now(), {{ cache: 'no-store' }})
      .then(function (res) {{ return res.ok ? res.json() : null; }})
      .then(function (data) {{
        if (data && data.quotes && data.quotes[fallback.key]) {{
          applyQuote(data.quotes[fallback.key], data.fetchedAtCET, data.source);
        }}
      }})
      .catch(function () {{}});
  }}
}})();
</script>
<!-- MARKET_PRICE_JS_END -->

<style>@media print{{#hub-back-link{{display:none!important;}}}}</style>
<a id="hub-back-link" href="../index.html" style="position:fixed;bottom:16px;left:16px;z-index:999;padding:8px 14px;border-radius:999px;background:#0f172a;color:#f8fafc;border:1px solid #334155;font:600 12.5px/1 system-ui,sans-serif;text-decoration:none;box-shadow:0 4px 12px rgba(0,0,0,0.22);">&lt;- Thu vien Co phieu</a>
__SANKEY_8Q_BLOCK____GUIDANCE_AUDIT_BLOCK__<!-- CHATBOT_WIDGET_START -->
<link rel="stylesheet" href="../assets/chatbot.css?v=1" />
<script src="../assets/chatbot.js?v=1" data-root=".." data-slug="{esc(slug)}" defer></script>
<!-- CHATBOT_WIDGET_END -->
</body>
</html>"""

    s8q_path = ROOT / "data" / "sankey_8q" / f"{slug}.json"
    if s8q_path.exists():
        s8q_payload = s8q_path.read_text(encoding="utf-8").replace("</", "<\\/")
        s8q_block = (
            "<!-- SANKEY_8Q_START -->\n"
            '<link rel="stylesheet" href="../assets/sankey_8q.css?v=1" />\n'
            f'<script type="application/json" id="sankey-8q-data">{s8q_payload}</script>\n'
            f'<script src="../assets/sankey_8q.js?v=1" data-slug="{esc(slug)}" defer></script>\n'
            "<!-- SANKEY_8Q_END -->\n"
        )
    else:
        s8q_block = ""
    html_doc = html_doc.replace("__SANKEY_8Q_BLOCK__", s8q_block)

    ga_path = ROOT / "data" / "guidance_audit" / f"{slug}.json"
    if ga_path.exists():
        ga_payload = ga_path.read_text(encoding="utf-8").replace("</", "<\\/")
        ga_block = (
            "<!-- GUIDANCE_AUDIT_START -->\n"
            '<link rel="stylesheet" href="../assets/guidance_audit.css?v=1" />\n'
            f'<script type="application/json" id="guidance-audit-data">{ga_payload}</script>\n'
            f'<script src="../assets/guidance_audit.js?v=1" data-slug="{esc(slug)}" defer></script>\n'
            "<!-- GUIDANCE_AUDIT_END -->\n"
        )
    else:
        ga_block = ""
    html_doc = html_doc.replace("__GUIDANCE_AUDIT_BLOCK__", ga_block)

    out_dir = ROOT / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(sanitize(html_doc), encoding="utf-8")

    # Build clean Markdown report with escaped literal $
    md_lines = [
        f"# {name} ({symbol}) - Báo cáo Phân tích Doanh nghiệp & Định giá Q3/2026",
        "",
        f"> **Thị giá tham chiếu:** {fmt_price(price, cur)} ({fetched_cet}) | **Vốn hóa:** {fmt_scale_money(q.get('market_cap'), cur)} | **Ngành:** {category} | **Sub-sector:** {sub_sector} | **Lynch:** {lynch_type}",
        "",
        f"*{res.get('hero_sub')}*",
        "",
        "## 1. Tóm tắt Điều hành & Đặc thù Sub-Sector",
        "",
    ]
    for p in (res.get("executive_summary") or []):
        md_lines.append(p)
        md_lines.append("")
    md_lines.append(res.get("subsector_analysis") or "")

    md_lines.extend(["", "## 2. Bóc tách Mảng Kinh doanh & Địa lý", ""])
    if segments:
        for sg in segments:
            md_lines.append(f"- **{sg.get('name')} ({fmt_vi(sg.get('share_pct'), 1)}%):** {sg.get('revenue')} | YoY: {sg.get('yoy_growth')} | Biên: {sg.get('margin_or_ebit')} - {sg.get('note')}")
    else:
        md_lines.append(f"- Doanh thu hợp nhất TTM {fmt_scale_money(pb.get('total_revenue'), fin_cur)} | Biên gộp {fmt_pct_ratio(pb.get('gross_margins'), 1)} | Biên EBIT {fmt_pct_ratio(pb.get('operating_margins'), 1)} | FCF {fmt_scale_money(pb.get('free_cashflow'), fin_cur)}.")
    for g_it in geographies:
        md_lines.append(f"- *Khu vực {g_it.get('region')}:* {fmt_vi(g_it.get('share_pct'), 1)}% - {g_it.get('revenue_or_note')} ({g_it.get('trend')})")

    md_lines.extend(["", "## 3. Kiểm toán Kế toán & Độ nhạy Dòng tiền (Graham & Irving Fisher)", ""])
    md_lines.append(f"- **Bộ xương Bảng CĐKT (Graham):** {acct.get('graham_skeleton')}")
    md_lines.append(f"- **Dòng máu Lợi nhuận & Dòng tiền:** {acct.get('graham_bloodflow')}")
    md_lines.append(f"- **Độ nhạy Mô hình (Irving Fisher):** {acct.get('irving_fisher_sensitivity')}")

    if strat_events or ec:
        md_lines.extend(["", "## 4. Sự kiện Chiến lược 2026 & Earnings Call", ""])
        for ev in strat_events:
            md_lines.append(f"- **[{ev.get('date')}] {ev.get('title')}:** {ev.get('detail')} *Hàm ý:* {ev.get('takeaway')}")
        if ec:
            md_lines.append(f"- **Guidance ({ec.get('quarter_label')}):** {ec.get('guidance')} | *Thái độ:* {ec.get('management_tone')}")

    md_lines.extend(["", "## 5. Con hào Kinh tế, So sánh Đối thủ & Vĩ mô", ""])
    md_lines.append(f"- **Buffett (Con hào & ROIC):** {moat.get('buffett_moat')}")
    md_lines.append(f"- **Peter Lynch ({lynch_type}):** {moat.get('peter_lynch_lifecycle')}")
    md_lines.append(f"- **Philip Fisher (R&D & Lãnh đạo):** {moat.get('philip_fisher_rd_and_leadership')}")
    md_lines.append(f"- **Ray Dalio (Chu kỳ Vĩ mô):** {moat.get('ray_dalio_macro')}")
    md_lines.append(f"- **Morgan Housel (Trụ vững & Sai số):** {moat.get('morgan_housel_resilience')}")
    for p_it in peers[:5]:
        md_lines.append(f"- *Peer {p_it['symbol']}:* Fwd P/E {fmt_num_plain(p_it.get('pe_fwd'), 1)}x | Biên EBIT {fmt_pct_ratio(p_it.get('ebit_margin'), 1)} | ROE {fmt_pct_ratio(p_it.get('roe'), 1)} | 8HT {fmt_num_plain(p_it.get('score_avg'), 1)}/10")

    md_lines.extend(["", "## 6. Ban Lãnh đạo, SEC Form 4 & Sở hữu Tổ chức Form 13F Q3/2026", ""])
    md_lines.append(res.get("governance_note") or "")
    md_lines.append(f"- **Buyback & Cổ tức:** {buyback_txt}")
    md_lines.append(f"- **SBC & Pha loãng:** {sbc_txt}")
    md_lines.append(f"- **Giao dịch nội bộ:** {insider_txt}")
    md_lines.append(f"- **Tổng Tổ chức:** {f13.get('inst_pct')} | **Nội bộ:** {f13.get('insider_pct')} | **Tín hiệu:** {f13.get('hf_signal')}")
    md_lines.append(f"- **Cổ đông Top 2:** {f13.get('top2_summary')}")
    for note in (f13.get("qoq_notes") or []):
        md_lines.append(f"- {note}")

    md_lines.extend(["", "## 7. Ma trận Rủi ro Trọng yếu (Key Overhangs)", ""])
    for idx, rk in enumerate(risk_rows[:6], 1):
        md_lines.append(f"- **#{idx} {rk.get('title')} ({rk.get('category')}, P:{rk.get('prob')}/5, I:{rk.get('impact')}/5):** {rk.get('exposure')} *Giám sát:* {rk.get('mitigation')}")

    md_lines.extend(["", "## 8. Định giá Tương lai 2026-2030, Stress Test 3 Lớp & Weighted EV", ""])
    for y in future_model["years"]:
        md_lines.append(f"- **{y['year']} (Base):** Doanh thu {y['rev_s']} ({y['growth_s']}) | Biên EBIT {y['margin_s']} | LN ròng {y['ni_s']} | EPS {y['eps_s']} | FCF/cp {y['fcf_ps_s']}")
    rv = future_model["reverse_val"]
    md_lines.append(f"- **Định giá Ngược 2030 tại {rv['price_s']}:** Cần giá 2030 đạt {rv['req_price_30_s']} (P/E {rv['exit_pe_s']}, EPS {rv['req_eps_30_s']}, LN {rv['req_ni_30_s']} vs Base {rv['base_ni_30_s']}). {rv['verdict']}")
    for st in stress_rows:
        md_lines.append(f"- **{st.get('layer')} (EBIT {st.get('implied_ebit_margin')}):** Giá hợp lý {st.get('fair_value')} ({st.get('downside_pct')}) - {st.get('assumptions')}")
    md_lines.append(f"- **Bear Case ({bear['prob']}%):** {fmt_price(p_bear, cur)} ({fmt_signed_pct(bear_delta, 1)}) - {bear['assumption']}")
    md_lines.append(f"- **Base Case ({base['prob']}%):** {fmt_price(p_base, cur)} ({fmt_signed_pct(base_delta, 1)}) - {base['assumption']}")
    md_lines.append(f"- **Bull Case ({bull['prob']}%):** {fmt_price(p_bull, cur)} ({fmt_signed_pct(bull_delta, 1)}) - {bull['assumption']}")
    md_lines.append(f"- **Weighted EV:** {fmt_price(ev_price, cur)} ({fmt_signed_pct(ev_upside, 1)}) | **R:R:** {rr_s}")

    md_lines.extend(["", f"## 9. Bình luận Độc lập, 8 Huyền thoại ({fmt_vi(avg_score, 1)}/10) & Phản đề Munger", ""])
    for ic_item in ind_comm:
        md_lines.append(f"- **{ic_item.get('title')}:** {ic_item.get('body')}")
    md_lines.append("")
    for k, lname, _ in LEGEND_ORDER:
        md_lines.append(f"- **{lname} ({fmt_vi(legends[k]['score'], 1)}/10):** {legends[k]['verdict']}")
    md_lines.extend(["", "### Lý do KHÔNG NÊN MUA", ""])
    for x in (res.get("reasons_not_to_buy") or []):
        md_lines.append(f"- {x}")
    md_lines.extend(["", "### Điều kiện Bác bỏ Luận điểm (Falsification Triggers)", ""])
    for x in (res.get("falsification_triggers") or []):
        md_lines.append(f"- {x}")
    md_lines.extend(["", "### Câu hỏi Điều tra Thực địa (Scuttlebutt)", ""])
    for x in (res.get("scuttlebutt_questions") or []):
        md_lines.append(f"- {x}")

    md_text = md_escape_dollars("\n".join(md_lines) + "\n")
    (REPORTS_DIR / f"{slug}.md").write_text(md_text, encoding="utf-8")


def main():
    targets = sys.argv[1:]
    if not targets:
        targets = sorted(p.stem for p in RES_DIR.glob("*.json"))
    live_prices = load_live_prices()
    peer_catalog = load_peer_catalog()
    count = 0
    for slug in targets:
        if slug in PROTECTED_SLUGS:
            continue
        render_one(slug, live_prices=live_prices, peer_catalog=peer_catalog)
        count += 1
    print(f"RENDERED={count}")


if __name__ == "__main__":
    main()
