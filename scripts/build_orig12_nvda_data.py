import json
from pathlib import Path

import yfinance as yf

from render_deep_dive import sanitize_obj

ROOT = Path(__file__).resolve().parent.parent
PRICES_PATH = ROOT / "data" / "prices.json"
CHAT_INDEX_PATH = ROOT / "data" / "chat_index.json"
OUT_PATH = ROOT / "data" / "orig_12_nvda_metrics.json"

ORIG_12 = [
    ("oscr", "OSCR", "USD", False),
    ("goog", "GOOG", "USD", False),
    ("amzn", "AMZN", "USD", False),
    ("mu", "MU", "USD", False),
    ("saab", "SAAB-B.ST", "SEK", False),
    ("lug", "LUG.ST", "SEK", False),
    ("mtrs", "MTRS.ST", "SEK", False),
    ("lumi", "LUMI.ST", "SEK", False),
    ("unh", "UNH", "USD", False),
    ("jpm", "JPM", "USD", True),
    ("sand", "SAND.ST", "SEK", False),
    ("abb", "ABB.ST", "SEK", False),
]

# Exact verified Q3/2026 segment mixes documented inside each page's own sec-3 table
CUSTOM_SEGMENTS = {
    "unh": [
        {"name": "UnitedHealthcare (Bảo hiểm)", "share_pct": 56.3, "yoy_growth": "Q3 $86,33B", "margin_or_ebit": "MLR ~85-86%"},
        {"name": "Optum (Rx, Health & Insight)", "share_pct": 43.7, "yoy_growth": "Q3 ~$66,9B gộp", "margin_or_ebit": "Biên HĐ cao hơn UHC"},
    ],
    "jpm": [
        {"name": "Commercial & Inv. Bank (CIB)", "share_pct": 44.7, "yoy_growth": "+14% YoY", "margin_or_ebit": "Q3 $22,7B | Eq. +49%"},
        {"name": "Consumer & Community (CCB)", "share_pct": 41.7, "yoy_growth": "+9% YoY", "margin_or_ebit": "Q3 $21,2B | CASA $655B"},
        {"name": "Asset & Wealth Mgmt (AWM)", "share_pct": 13.6, "yoy_growth": "+14% YoY", "margin_or_ebit": "Q3 $6,9B | AUM $5,2T"},
    ],
    "sand": [
        {"name": "Mining & Rock (SMRS)", "share_pct": 51.8, "yoy_growth": "+28% YoY", "margin_or_ebit": "Q3 19.525M SEK"},
        {"name": "Machining & Mfg (SMS)", "share_pct": 35.9, "yoy_growth": "+35% hữu cơ", "margin_or_ebit": "Biên EBITA 25,7%"},
        {"name": "Rock Processing & Corp (SRP)", "share_pct": 12.3, "yoy_growth": "Ổn định", "margin_or_ebit": "2.340M SRP + Điều chỉnh"},
    ],
    "abb": [
        {"name": "Electrification (Crown Jewel)", "share_pct": 54.5, "yoy_growth": "+21% YoY", "margin_or_ebit": "Biên Op EBITA 25,6%"},
        {"name": "Motion", "share_pct": 23.3, "yoy_growth": "+11% YoY", "margin_or_ebit": "Biên Op EBITA 19,1%"},
        {"name": "Process Automation", "share_pct": 21.3, "yoy_growth": "+1% đơn hàng", "margin_or_ebit": "Q3 ~$2,11B đơn"},
        {"name": "Khác / Corporate", "share_pct": 0.9, "yoy_growth": "Hợp nhất", "margin_or_ebit": "Loại trừ Robotics tách bán"},
    ],
}

FX_TO_USD = {
    "USD": 1.0,
    "EUR": 1.055,
    "GBP": 1.27,
    "GBp": 0.0127,
    "SEK": 0.0915,
    "CAD": 0.71,
    "CHF": 1.13,
}


def safe_float(v):
    if v is None:
        return None
    try:
        f = float(v)
        if f != f:
            return None
        return f
    except Exception:
        return None


def main():
    prices = sanitize_obj(json.loads(PRICES_PATH.read_text(encoding="utf-8"))).get("quotes", {})
    ci_map = {
        x["slug"]: x
        for x in sanitize_obj(json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8"))).get("stocks", [])
    }

    out = {}
    for slug, yf_sym, cur, is_bank in ORIG_12:
        tkr = yf.Ticker(yf_sym)
        info = tkr.info or {}
        q = prices.get(slug) or {}
        ci = ci_map.get(slug) or {}

        fin_cur = info.get("financialCurrency") or cur
        if slug == "lug" and fin_cur == "SEK":
            # Lundin Gold reports financials in USD while trading in SEK
            fin_cur = "USD"
        fx_ratio = round(FX_TO_USD.get(fin_cur, 1.0) / FX_TO_USD.get(cur, 1.0), 6)

        price = float(q.get("price") or ci.get("price") or info.get("currentPrice") or 0.0)
        w52_low = safe_float(q.get("week52Low")) or safe_float(info.get("fiftyTwoWeekLow")) or round(price * 0.7, 2)
        shares = safe_float(info.get("impliedSharesOutstanding")) or safe_float(info.get("sharesOutstanding"))
        if slug == "abb":
            shares_m = (shares / 1e6) if shares else 1835.0
        else:
            shares_m = (shares / 1e6) if shares else 500.0

        rev = safe_float(info.get("totalRevenue"))
        ebitda = safe_float(info.get("ebitda"))
        gm = safe_float(info.get("grossMargins"))
        om = safe_float(info.get("operatingMargins"))
        pm = safe_float(info.get("profitMargins"))
        rev_g = safe_float(info.get("revenueGrowth"))
        fcf = safe_float(info.get("freeCashflow"))
        cash = safe_float(info.get("totalCash")) or 0.0
        debt = safe_float(info.get("totalDebt")) or 0.0
        fpe = safe_float(info.get("forwardPE")) or safe_float(info.get("trailingPE")) or 18.0

        # Fallbacks from annual/quarterly income statement if info omits totals
        inc_q = None
        try:
            inc_a = tkr.income_stmt
            if inc_a is not None and not inc_a.empty:
                col0 = inc_a.columns[0]
                if not rev and "Total Revenue" in inc_a.index:
                    rev = safe_float(inc_a.loc["Total Revenue", col0])
                gp_val = safe_float(inc_a.loc["Gross Profit", col0]) if "Gross Profit" in inc_a.index else None
                oi_val = safe_float(inc_a.loc["Operating Income", col0]) if "Operating Income" in inc_a.index else None
                ni_val = safe_float(inc_a.loc["Net Income", col0]) if "Net Income" in inc_a.index else None
                if gp_val is not None and gm is None and rev:
                    gm = gp_val / rev
                if oi_val is not None and om is None and rev:
                    om = oi_val / rev
                if ni_val is not None and pm is None and rev:
                    pm = ni_val / rev
        except Exception:
            pass

        rev_b = (rev / 1e9) if rev else 10.0
        ebit_margin_pct = round((om or 0.15) * 100.0, 2)
        rev_growth_pct = round((rev_g or 0.08) * 100.0, 2)
        net_cash_b = 0.0 if is_bank else round((cash - debt) / 1e9, 2)

        bear_p = float(ci.get("bear") or round(price * 0.78, 2))
        base_p = float(ci.get("base") or round(price * 1.18, 2))
        bull_p = float(ci.get("bull") or round(price * 1.45, 2))
        w_bear = float(ci.get("bear_prob") or 25) / 100.0
        w_base = float(ci.get("base_prob") or 50) / 100.0
        w_bull = float(ci.get("bull_prob") or 25) / 100.0

        out[slug] = {
            "slug": slug,
            "symbol": ci.get("symbol") or yf_sym.split(".")[0],
            "cur": cur,
            "fin_cur": fin_cur,
            "fx_ratio": fx_ratio,
            "is_bank": is_bank,
            "price": price,
            "w52_low": w52_low,
            "shares_m": round(shares_m, 2),
            "rev_b": round(rev_b, 3),
            "rev_ttm": rev,
            "gross_profit": (rev * gm) if (rev and gm is not None and not is_bank) else None,
            "ebit": (rev * om) if (rev and om is not None) else None,
            "net_income": (rev * pm) if (rev and pm is not None) else None,
            "fcf_ttm": fcf,
            "rev_growth_pct": rev_growth_pct,
            "ebit_margin_pct": ebit_margin_pct,
            "tax_rate_pct": 18.0,
            "target_pe": round(max(8.0, min(40.0, fpe)), 1),
            "term_growth_pct": 2.8,
            "net_cash_b": net_cash_b,
            "p_bear": bear_p,
            "p_base": base_p,
            "p_bull": bull_p,
            "w_bear": w_bear,
            "w_base": w_base,
            "w_bull": w_bull,
            "segments": CUSTOM_SEGMENTS.get(slug),
        }
        print(f"FETCHED {slug:5s} | cur={cur}/{fin_cur} fx={fx_ratio} price={price} revB={rev_b:.2f} ebitM={ebit_margin_pct}% shM={shares_m:.1f}")

    OUT_PATH.write_text(json.dumps(sanitize_obj(out), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SAVED {OUT_PATH} ({len(out)} records)")


if __name__ == "__main__":
    main()
