import csv
import html
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ROT_DIR = ROOT / "rotation"
ROT_DIR.mkdir(parents=True, exist_ok=True)
CHAT_INDEX_PATH = DATA_DIR / "chat_index.json"
OUT_JSON = DATA_DIR / "rrg_latest.json"
OUT_CSV = DATA_DIR / "latest_rrg_scan.csv"
OUT_HTML = ROT_DIR / "index.html"

CET_TZ = ZoneInfo("Europe/Berlin")

US_UNIVERSE = [
    {"ticker": "XLK", "name": "Technology Select Sector", "group": "Sector", "lib_cats": ["Công nghệ & AI"], "defensive": False},
    {"ticker": "XLF", "name": "Financial Select Sector", "group": "Sector", "lib_cats": ["Tài chính & Ngân hàng", "Các Công ty Đầu tư"], "defensive": False},
    {"ticker": "XLE", "name": "Energy Select Sector", "group": "Sector", "lib_cats": ["Năng lượng & Dầu khí"], "defensive": False},
    {"ticker": "XLI", "name": "Industrial Select Sector", "group": "Sector", "lib_cats": ["Công nghiệp & Ô tô", "Hàng không"], "defensive": False},
    {"ticker": "XLV", "name": "Health Care Select Sector", "group": "Sector", "lib_cats": ["Y tế & Dược phẩm"], "defensive": True},
    {"ticker": "XLP", "name": "Consumer Staples Sector", "group": "Sector", "lib_cats": ["Tiêu dùng & Bán lẻ"], "defensive": True},
    {"ticker": "XLY", "name": "Consumer Discretionary", "group": "Sector", "lib_cats": ["Tiêu dùng & Bán lẻ"], "defensive": False},
    {"ticker": "XLB", "name": "Materials Select Sector", "group": "Sector", "lib_cats": ["Khai khoáng & Kim loại"], "defensive": False},
    {"ticker": "XLU", "name": "Utilities Select Sector", "group": "Sector", "lib_cats": [], "defensive": True},
    {"ticker": "XLRE", "name": "Real Estate Select Sector", "group": "Sector", "lib_cats": [], "defensive": False},
    {"ticker": "XLC", "name": "Communication Services", "group": "Sector", "lib_cats": ["Công nghệ & AI", "Viễn thông"], "defensive": False},
    {"ticker": "SMH", "name": "VanEck Semiconductor ETF", "group": "Thematic", "lib_cats": ["Bán dẫn & Phần cứng"], "defensive": False},
    {"ticker": "CIBR", "name": "First Trust Cybersecurity ETF", "group": "Thematic", "lib_cats": ["An ninh mạng"], "defensive": False},
    {"ticker": "IGV", "name": "iShares Tech-Software ETF", "group": "Thematic", "lib_cats": ["Phần mềm & Nền tảng"], "defensive": False},
    {"ticker": "ITA", "name": "iShares U.S. Aerospace & Defense", "group": "Thematic", "lib_cats": ["Quốc phòng & An ninh"], "defensive": False},
    {"ticker": "COPX", "name": "Global X Copper Miners ETF", "group": "Thematic", "lib_cats": ["Khai khoáng & Kim loại"], "defensive": False},
    {"ticker": "GDX", "name": "VanEck Gold Miners ETF", "group": "Thematic", "lib_cats": ["Khai khoáng & Kim loại"], "defensive": False},
    {"ticker": "GLD", "name": "SPDR Gold Shares", "group": "Hedge", "lib_cats": ["Khai khoáng & Kim loại"], "defensive": True},
]

NORDIC_UNIVERSE = [
    {"ticker": "VOLV-B.ST", "name": "Volvo AB (Class B)", "group": "Industrials", "slug": "volvb", "currency": "SEK", "defensive": False},
    {"ticker": "ATCO-A.ST", "name": "Atlas Copco AB", "group": "Industrials", "slug": "atcob", "currency": "SEK", "defensive": False},
    {"ticker": "SAND.ST", "name": "Sandvik AB", "group": "Industrials", "slug": "sand", "currency": "SEK", "defensive": False},
    {"ticker": "ABB.ST", "name": "ABB Ltd (Stockholm)", "group": "Industrials", "slug": "abb", "currency": "SEK", "defensive": False},
    {"ticker": "SAAB-B.ST", "name": "Saab AB", "group": "Defense", "slug": "saab", "currency": "SEK", "defensive": False},
    {"ticker": "SEB-A.ST", "name": "SEB Bank", "group": "Banks", "slug": "seba", "currency": "SEK", "defensive": False},
    {"ticker": "SHB-A.ST", "name": "Handelsbanken", "group": "Banks", "slug": "shba", "currency": "SEK", "defensive": True},
    {"ticker": "SWED-A.ST", "name": "Swedbank AB", "group": "Banks", "slug": "sweda", "currency": "SEK", "defensive": False},
    {"ticker": "NDA-SE.ST", "name": "Nordea Bank Abp", "group": "Banks", "slug": "ndase", "currency": "SEK", "defensive": False},
    {"ticker": "NOVO-B.CO", "name": "Novo Nordisk B", "group": "Pharma", "slug": "nvo", "currency": "DKK", "defensive": True},
    {"ticker": "BOL.ST", "name": "Boliden AB", "group": "Metals", "slug": "bol", "currency": "SEK", "defensive": False},
    {"ticker": "LUG.ST", "name": "Lundin Gold Inc.", "group": "Gold", "slug": "lug", "currency": "SEK", "defensive": True},
    {"ticker": "EVO.ST", "name": "Evolution AB", "group": "Gaming", "slug": "evos", "currency": "SEK", "defensive": False},
    {"ticker": "EQNR.OL", "name": "Equinor ASA", "group": "Energy", "slug": "eqnr", "currency": "NOK", "defensive": True},
    {"ticker": "ERIC-B.ST", "name": "Telefonaktiebolaget LM Ericsson", "group": "Telecom", "slug": "ericb", "currency": "SEK", "defensive": False},
    {"ticker": "TEL.OL", "name": "Telenor ASA", "group": "Telecom", "slug": "tel", "currency": "NOK", "defensive": True},
    {"ticker": "TEL2-B.ST", "name": "Tele2 AB (Class B)", "group": "Telecom", "slug": "tel2b", "currency": "SEK", "defensive": True},
    {"ticker": "INVE-B.ST", "name": "Investor AB (Class B)", "group": "Investment", "slug": "inveb", "currency": "SEK", "defensive": False},
]


def sanitize(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def classify_quadrant(ratio: float, mom: float):
    if ratio >= 100.0 and mom >= 100.0:
        return "Leading", "Giữ chủ lực / Gia tăng tại hỗ trợ"
    if ratio < 100.0 and mom >= 100.0:
        return "Improving", "Watchlist / Giải ngân thăm dò 10%-15%"
    if ratio >= 100.0 and mom < 100.0:
        return "Weakening", "Ngừng mua mới / Hạ 1/2 tỷ trọng"
    return "Lagging", "Đứng ngoài 100% / Chờ tạo đáy RS"


def compute_smoothed_jdk_rrg(asset_close: pd.Series, bench_close: pd.Series, window: int = 10, smooth: int = 3):
    aligned = pd.concat([asset_close, bench_close], axis=1, keys=["a", "b"]).dropna()
    if len(aligned) < 40:
        return None
    a = aligned["a"].astype(float)
    b = aligned["b"].astype(float)

    rs_raw = 100.0 * (a / b)
    rs_smooth = rs_raw.ewm(span=window, adjust=False).mean()
    rs_mean = rs_smooth.rolling(window=window, min_periods=window).mean()
    rs_std = rs_smooth.rolling(window=window, min_periods=window).std(ddof=0).clip(lower=1e-6)
    rs_ratio_raw = 100.0 + ((rs_smooth - rs_mean) / rs_std)
    rs_ratio = rs_ratio_raw.ewm(span=smooth, adjust=False).mean()

    roc = rs_ratio.pct_change(periods=1) * 100.0
    roc_mean = roc.rolling(window=window, min_periods=window).mean()
    roc_std = roc.rolling(window=window, min_periods=window).std(ddof=0).clip(lower=1e-6)
    rs_mom_raw = 100.0 + ((roc - roc_mean) / roc_std)
    rs_momentum = rs_mom_raw.ewm(span=smooth, adjust=False).mean()

    df_out = pd.DataFrame({
        "price": a,
        "bench": b,
        "rs_ratio": rs_ratio,
        "rs_momentum": rs_momentum,
    }).dropna()
    return df_out


def pct_ret(series: pd.Series, bars: int):
    if len(series) <= bars:
        return None
    p_now = float(series.iloc[-1])
    p_prev = float(series.iloc[-1 - bars])
    if p_prev == 0:
        return None
    return round(((p_now / p_prev) - 1.0) * 100.0, 2)


def compute_weekly_atr_pct(high_s: pd.Series, low_s: pd.Series, close_s: pd.Series, period: int = 14):
    df = pd.concat([high_s, low_s, close_s], axis=1, keys=["h", "l", "c"]).dropna()
    if len(df) < period + 2:
        # Fallback to stdev of weekly abs returns * 1.4
        rets = close_s.pct_change().abs().dropna()
        if len(rets) < 10:
            return 3.0
        return round(float(rets.tail(14).mean()) * 140.0, 2)
    prev_c = df["c"].shift(1)
    tr = pd.concat([
        df["h"] - df["l"],
        (df["h"] - prev_c).abs(),
        (df["l"] - prev_c).abs(),
    ], axis=1).max(axis=1)
    atr = float(tr.rolling(window=period).mean().iloc[-1])
    last_c = float(df["c"].iloc[-1])
    if last_c <= 0 or math.isnan(atr):
        return 3.0
    return round((atr / last_c) * 100.0, 2)


def analyze_universe(items, benchmark_ticker, market_label, close_df, high_df, low_df, scan_date_iso):
    bench = close_df[benchmark_ticker].dropna()
    rows = []
    for meta in items:
        t = meta["ticker"]
        if t not in close_df.columns:
            continue
        s = close_df[t].dropna()
        rrg_df = compute_smoothed_jdk_rrg(s, bench, window=10, smooth=3)
        if rrg_df is None or len(rrg_df) < 15:
            continue

        price_s = rrg_df["price"]
        bench_s = rrg_df["bench"]
        price = float(price_s.iloc[-1])
        ema20 = float(price_s.ewm(span=20, adjust=False).mean().iloc[-1])
        sma50 = float(price_s.rolling(50).mean().iloc[-1]) if len(price_s) >= 50 else float(price_s.mean())
        ratio_now = round(float(rrg_df["rs_ratio"].iloc[-1]), 2)
        mom_now = round(float(rrg_df["rs_momentum"].iloc[-1]), 2)

        quad_now, action = classify_quadrant(ratio_now, mom_now)
        idx_2w = max(0, len(rrg_df) - 3)
        quad_2w, _ = classify_quadrant(float(rrg_df["rs_ratio"].iloc[idx_2w]), float(rrg_df["rs_momentum"].iloc[idx_2w]))
        if quad_2w != quad_now:
            signal = f"{quad_2w} -> {quad_now}"
        else:
            signal = f"Giữ {quad_now}"

        dr = float(rrg_df["rs_ratio"].iloc[-1] - rrg_df["rs_ratio"].iloc[-2])
        dm = float(rrg_df["rs_momentum"].iloc[-1] - rrg_df["rs_momentum"].iloc[-2])
        heading_deg = round(math.degrees(math.atan2(dm, dr)), 1)
        velocity = round(math.hypot(dm, dr), 2)

        r1w = pct_ret(price_s, 1)
        r4w = pct_ret(price_s, 4)
        r12w = pct_ret(price_s, 12)
        r52w = pct_ret(price_s, 52) if len(price_s) > 52 else pct_ret(price_s, len(price_s) - 1)
        b4w = pct_ret(bench_s, 4) or 0.0
        b12w = pct_ret(bench_s, 12) or 0.0
        alpha_4w = round((r4w or 0.0) - b4w, 2)
        alpha_12w = round((r12w or 0.0) - b12w, 2)

        h_s = high_df[t] if (high_df is not None and t in high_df.columns) else price_s
        l_s = low_df[t] if (low_df is not None and t in low_df.columns) else price_s
        atr_pct = compute_weekly_atr_pct(h_s, l_s, price_s, period=14)

        trail = []
        tail_df = rrg_df.tail(26)
        for dt_idx, r in tail_df.iterrows():
            trail.append({
                "date": dt_idx.strftime("%Y-%m-%d"),
                "rs_ratio": round(float(r["rs_ratio"]), 2),
                "rs_momentum": round(float(r["rs_momentum"]), 2),
                "price": round(float(r["price"]), 2),
            })

        cur = meta.get("currency", "USD")
        rows.append({
            "scan_date": scan_date_iso,
            "market": market_label,
            "ticker": t,
            "name": meta["name"],
            "group": meta.get("group", "Sector"),
            "benchmark": benchmark_ticker,
            "currency": cur,
            "defensive": bool(meta.get("defensive", False)),
            "slug": meta.get("slug"),
            "lib_cats": meta.get("lib_cats", []),
            "price": round(price, 2),
            "ema20": round(ema20, 2),
            "sma50": round(sma50, 2),
            "above_ema20": bool(price > ema20),
            "above_sma50": bool(price > sma50),
            "dist_ema20_pct": round(((price / ema20) - 1.0) * 100.0, 2),
            "dist_sma50_pct": round(((price / sma50) - 1.0) * 100.0, 2),
            "ret_1w": r1w,
            "ret_4w": r4w,
            "ret_12w": r12w,
            "ret_52w": r52w,
            "alpha_4w": alpha_4w,
            "alpha_12w": alpha_12w,
            "rs_ratio": ratio_now,
            "rs_momentum": mom_now,
            "quadrant": quad_now,
            "signal": signal,
            "heading_deg": heading_deg,
            "velocity": velocity,
            "atr14_pct": atr_pct,
            "stop_5pct": round(price * 0.95, 2),
            "stop_75pct": round(price * 0.925, 2),
            "stop_atr15": round(price * max(0.75, 1.0 - (atr_pct * 1.5 / 100.0)), 2),
            "action": action,
            "trail": trail,
        })

    # Benchmark summary
    bench_ema20 = float(bench.ewm(span=20, adjust=False).mean().iloc[-1])
    bench_sma50 = float(bench.rolling(50).mean().iloc[-1])
    bench_meta = {
        "ticker": benchmark_ticker,
        "price": round(float(bench.iloc[-1]), 2),
        "ema20": round(bench_ema20, 2),
        "sma50": round(bench_sma50, 2),
        "above_ema20": bool(float(bench.iloc[-1]) > bench_ema20),
        "above_sma50": bool(float(bench.iloc[-1]) > bench_sma50),
        "ret_1w": pct_ret(bench, 1),
        "ret_4w": pct_ret(bench, 4),
        "ret_12w": pct_ret(bench, 12),
        "ret_52w": pct_ret(bench, 52) if len(bench) > 52 else None,
    }
    return rows, bench_meta


def load_tier2_library_leaders(us_rows, nordic_rows):
    if not CHAT_INDEX_PATH.exists():
        return {}
    ci = json.loads(CHAT_INDEX_PATH.read_text(encoding="utf-8"))
    stocks = ci.get("stocks", [])
    by_slug = {s["slug"]: s for s in stocks}

    def score_stock(s):
        sc = float(s.get("score_avg") or 6.0)
        ev_up = max(-25.0, min(60.0, float(s.get("ev_upside") or 0.0)))
        rev_g = max(-20.0, min(50.0, float(s.get("rev_growth") or 0.0) * 100.0)) if s.get("rev_growth") is not None else 8.0
        fcf_bonus = 4.0 if (s.get("fcf") or 0) > 0 else (-4.0 if (s.get("fcf") is not None and s.get("fcf") < 0) else 0.0)
        return sc * 10.0 + ev_up * 0.25 + rev_g * 0.15 + fcf_bonus

    # Enrich Nordic rows with library audit data
    for nr in nordic_rows:
        sl = nr.get("slug")
        if sl and sl in by_slug:
            st = by_slug[sl]
            nr["lib_score"] = st.get("score_avg")
            nr["lib_ev_upside"] = st.get("ev_upside")
            nr["lib_ev"] = st.get("ev")
            nr["lib_lynch"] = st.get("lynch_type")
            nr["lib_flags"] = st.get("audit_flags", [])

    # Map US ETFs -> Top 4 audited stocks per ETF
    tier2_map = {}
    us_non_etf = [s for s in stocks if s.get("currency") == "USD"]
    for ur in us_rows:
        cats = ur.get("lib_cats") or []
        if not cats:
            tier2_map[ur["ticker"]] = []
            continue
        candidates = [s for s in us_non_etf if s.get("category") in cats]
        # Special exclusions to avoid duplicate SMH/CIBR in XLK/XLC if pure hardware vs broad tech
        if ur["ticker"] == "XLC":
            candidates = [s for s in candidates if s["slug"] in ("goog", "meta", "zm")]
        elif ur["ticker"] == "XLK":
            candidates = [s for s in candidates if s["slug"] in ("aapl", "msft", "orcl", "pltr", "dell")]
        elif ur["ticker"] == "XLI":
            candidates = [s for s in candidates if s["category"] in ("Công nghiệp & Ô tô", "Hàng không")]
        elif ur["ticker"] == "GDX":
            candidates = [s for s in stocks if s["slug"] in ("nem", "b", "lug", "msa")]
        elif ur["ticker"] == "COPX":
            candidates = [s for s in stocks if s["slug"] in ("fcx", "lumi", "bol")]

        candidates.sort(key=score_stock, reverse=True)
        top_list = []
        for s in candidates[:4]:
            px = float(s.get("price") or 0.0)
            top_list.append({
                "symbol": s["symbol"],
                "slug": s["slug"],
                "name": s["name"],
                "category": s["category"],
                "currency": s.get("currency", "USD"),
                "price": round(px, 2),
                "score_avg": s.get("score_avg"),
                "ev_upside": s.get("ev_upside"),
                "ev_price": s.get("ev"),
                "lynch_type": s.get("lynch_type"),
                "pe_fwd": s.get("pe_fwd"),
                "stop_75pct": round(px * 0.925, 2) if px else None,
                "audit_flags": s.get("audit_flags", []),
            })
        tier2_map[ur["ticker"]] = top_list
    return tier2_map


def detect_market_regime(us_rows, spy_meta):
    leading = [r for r in us_rows if r["quadrant"] == "Leading"]
    improving = [r for r in us_rows if r["quadrant"] == "Improving"]
    leading_off = [r for r in leading if not r["defensive"]]
    leading_def = [r for r in leading if r["defensive"]]

    def_only_leading = (len(leading) > 0 and len(leading_off) == 0)
    spy_up_sma50 = spy_meta["above_sma50"]
    spy_up_ema20 = spy_meta["above_ema20"]

    if (not spy_up_sma50) or def_only_leading:
        mode = "DEFENSIVE"
        label = "PHÒNG THỦ (Defensive Circuit Breaker)"
        t1, t2, t3 = 20, 10, 70
        reason = (
            "Kích hoạt quy tắc phòng thủ theo STRATEGY_SPEC: "
            + ("chỉ nhóm phòng thủ (XLP/XLU/XLV/GLD) dẫn dắt góc Leading. " if def_only_leading else "")
            + ("SPY đang nằm dưới SMA50 tuần. " if not spy_up_sma50 else "")
            + "Ưu tiên nâng tỷ trọng Tiền mặt/SGOV/Vàng lên 70% để bảo toàn vốn."
        )
    elif len(leading_off) >= 3 and spy_up_ema20 and spy_up_sma50:
        mode = "RISK_ON"
        label = "TẤN CÔNG CÓ KỶ LUẬT (Risk-On Expansion)"
        t1, t2, t3 = 55, 30, 15
        reason = (
            f"SPY giữ vững trên cả EMA20 (${spy_meta['ema20']}) và SMA50 (${spy_meta['sma50']}); "
            f"có {len(leading_off)} ngành tấn công tại góc Leading ({', '.join(r['ticker'] for r in leading_off[:5])}). "
            "Phù hợp giải ngân chủ lực Tầng 1 ETF & Tầng 2 Cổ phiếu dẫn dắt có nền tảng 8HT."
        )
    else:
        mode = "SELECTIVE"
        label = "CHỌN LỌC PHÂN HÓA (Selective Rotation)"
        t1, t2, t3 = 45, 20, 35
        reason = (
            f"Thị trường phân hóa ({len(leading)} Leading / {len(improving)} Improving; SPY {'>' if spy_up_sma50 else '<'} SMA50). "
            "Tập trung chọn lọc các ETF có cấu trúc giá trên EMA20 và nâng đệm tiền mặt SGOV/GLD lên 35%."
        )

    return {
        "mode": mode,
        "label": label,
        "tier_weights": {"tier1_pct": t1, "tier2_pct": t2, "tier3_pct": t3},
        "defensive_alert": mode == "DEFENSIVE",
        "leading_count": len(leading),
        "leading_offensive_count": len(leading_off),
        "leading_defensive_count": len(leading_def),
        "improving_count": len(improving),
        "reason": reason,
    }


def write_csv(all_rows):
    fieldnames = [
        "Scan_Date", "Market", "Ticker", "Name", "Benchmark", "Price", "Currency",
        "Ret_1W_Pct", "Ret_4W_Pct", "Ret_12W_Pct", "Ret_52W_Pct", "Alpha_4W_Pct",
        "Above_EMA20", "Above_SMA50", "RS_Ratio", "RS_Momentum", "Quadrant",
        "Signal", "Stop_Loss_5Pct", "Action",
    ]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in all_rows:
            w.writerow({
                "Scan_Date": r["scan_date"],
                "Market": r["market"],
                "Ticker": r["ticker"],
                "Name": r["name"],
                "Benchmark": r["benchmark"],
                "Price": r["price"],
                "Currency": r["currency"],
                "Ret_1W_Pct": r["ret_1w"],
                "Ret_4W_Pct": r["ret_4w"],
                "Ret_12W_Pct": r["ret_12w"],
                "Ret_52W_Pct": r["ret_52w"],
                "Alpha_4W_Pct": r["alpha_4w"],
                "Above_EMA20": r["above_ema20"],
                "Above_SMA50": r["above_sma50"],
                "RS_Ratio": r["rs_ratio"],
                "RS_Momentum": r["rs_momentum"],
                "Quadrant": r["quadrant"],
                "Signal": r["signal"],
                "Stop_Loss_5Pct": r["stop_5pct"],
                "Action": r["action"],
            })


def send_discord_summary(payload):
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook_url:
        return "skipped (DISCORD_WEBHOOK_URL not set)"

    reg = payload["regime"]
    us = payload["us"]
    nd = payload["nordic"]

    def fmt_sub(rows, quad, limit=6):
        sub = [r for r in rows if r["quadrant"] == quad]
        sub.sort(key=lambda x: x["rs_ratio"] + x["rs_momentum"], reverse=True)
        if not sub:
            return "- Khong co"
        return "\n".join(
            f"- **{r['ticker']}** ({r['market']}): {r['price']} {r['currency']} | R:{r['rs_ratio']} M:{r['rs_momentum']} | 4W:{r['ret_4w']:+.1f}% | SL:{r['stop_5pct']}"
            for r in sub[:limit]
        )

    all_rows = us + nd
    content = (
        f"📊 **WEEKLY SECTOR ROTATION & RRG SCAN ({payload['scan_date_cet']})**\n"
        f"**Regime:** {reg['label']} | **Allocation:** T1 {reg['tier_weights']['tier1_pct']}% / T2 {reg['tier_weights']['tier2_pct']}% / T3 {reg['tier_weights']['tier3_pct']}%\n"
        f"**SPY:** ${payload['benchmarks']['SPY']['price']} ({payload['benchmarks']['SPY']['ret_4w']:+.1f}% 4W) | **^OMX:** {payload['benchmarks']['^OMX']['price']} ({payload['benchmarks']['^OMX']['ret_4w']:+.1f}% 4W)\n\n"
        f"🟢 **LEADING (US & Nordic):**\n{fmt_sub(all_rows, 'Leading', 8)}\n\n"
        f"🔵 **IMPROVING (Watchlist/Tham do):**\n{fmt_sub(all_rows, 'Improving', 6)}\n\n"
        f"🟡 **WEAKENING (Ha ty trong):**\n{fmt_sub(all_rows, 'Weakening', 5)}\n\n"
        f"🔗 Dashboard: https://harryvu93.github.io/thu-vien-co-phieu/rotation/index.html"
    )
    resp = requests.post(webhook_url, json={"content": content[:1950]}, timeout=15)
    return f"HTTP {resp.status_code}"


def sync_google_sheets(payload):
    sa_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()
    sheet_id = os.getenv("GOOGLE_SHEET_ID", "").strip()
    if not sa_json or not sheet_id:
        return "skipped (GOOGLE_SERVICE_ACCOUNT_JSON or GOOGLE_SHEET_ID not set)"
    try:
        import gspread
        from google.oauth2.service_account import Credentials

        creds_dict = json.loads(sa_json)
        scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        gc = gspread.authorize(creds)
        sh = gc.open_by_key(sheet_id)
        try:
            ws = sh.worksheet("sector_rotation")
        except Exception:
            ws = sh.add_worksheet(title="sector_rotation", rows=60, cols=18)

        headers = [
            "Scan_Date", "Market", "Ticker", "Name", "Benchmark", "Price", "Currency",
            "Ret_1W%", "Ret_4W%", "Ret_12W%", "Alpha_4W%", "Above_EMA20", "Above_SMA50",
            "RS_Ratio", "RS_Momentum", "Quadrant", "Signal", "Stop_5%",
        ]
        table = [headers]
        for r in payload["us"] + payload["nordic"]:
            table.append([
                r["scan_date"], r["market"], r["ticker"], r["name"], r["benchmark"],
                r["price"], r["currency"], r["ret_1w"], r["ret_4w"], r["ret_12w"], r["alpha_4w"],
                r["above_ema20"], r["above_sma50"], r["rs_ratio"], r["rs_momentum"],
                r["quadrant"], r["signal"], r["stop_5pct"],
            ])
        ws.clear()
        ws.update("A1", table)
        return f"updated {len(table)-1} rows"
    except Exception as e:
        return f"error: {e}"


def render_html(payload):
    payload_str = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    reg = payload["regime"]
    reg_cls = "pos" if reg["mode"] == "RISK_ON" else ("neg" if reg["mode"] == "DEFENSIVE" else "warn")
    spy = payload["benchmarks"]["SPY"]
    omx = payload["benchmarks"]["^OMX"]
    sgov = payload["cash_benchmark"]

    all_rows = payload["us"] + payload["nordic"]
    n_lead = sum(1 for r in all_rows if r["quadrant"] == "Leading")
    n_imp = sum(1 for r in all_rows if r["quadrant"] == "Improving")
    n_weak = sum(1 for r in all_rows if r["quadrant"] == "Weakening")
    n_lag = sum(1 for r in all_rows if r["quadrant"] == "Lagging")
    breakouts = [r for r in all_rows if "-> Leading" in r["signal"] or "-> Improving" in r["signal"]]

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Sector Rotation &amp; RRG Scanner (US 18 ETFs + Nordic 15 Leaders · 145 Mã)</title>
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
      --primary-soft: rgba(2, 132, 199, 0.14);
      --success: #059669;
      --success-soft: rgba(5, 150, 105, 0.14);
      --warning: #b45309;
      --warning-soft: rgba(180, 83, 9, 0.14);
      --error: #dc2626;
      --error-soft: rgba(220, 38, 38, 0.14);
      --c4: #7c3aed;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
      --font-sans: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    html.dark {{
      color-scheme: dark;
      --bg-page: #0b1120;
      --bg-card: #111827;
      --bg-subtle: #1e293b;
      --border: #1f2937;
      --border-strong: #334155;
      --fg: #f1f5f9;
      --muted: #94a3b8;
      --primary: #38bdf8;
      --primary-soft: rgba(56, 189, 248, 0.16);
      --success: #34d399;
      --success-soft: rgba(52, 211, 153, 0.16);
      --warning: #fbbf24;
      --warning-soft: rgba(251, 191, 36, 0.16);
      --error: #f87171;
      --error-soft: rgba(248, 113, 113, 0.16);
      --c4: #c4b5fd;
      --shadow: 0 2px 10px rgba(0, 0, 0, 0.38);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: var(--font-sans); background: var(--bg-page);
      color: var(--fg); line-height: 1.55; -webkit-font-smoothing: antialiased;
    }}
    .topbar {{
      position: sticky; top: 0; z-index: 40;
      background: var(--bg-card); border-bottom: 1px solid var(--border);
      box-shadow: var(--shadow);
    }}
    .topbar-inner {{
      max-width: 1360px; margin: 0 auto; padding: 12px 20px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .badge {{
      padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 800;
      background: linear-gradient(135deg, #0ea5e9, #10b981); color: #ffffff; letter-spacing: 0.04em;
    }}
    .brand-title {{ font-weight: 800; font-size: 15px; }}
    .actions {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .btn {{
      padding: 7px 12px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); font-size: 12.5px; font-weight: 700;
      cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
    }}
    .btn:hover {{ border-color: var(--primary); color: var(--primary); }}
    .btn-primary {{ background: var(--primary); color: #0b1120; border-color: var(--primary); }}
    .btn-primary:hover {{ opacity: 0.92; color: #0b1120; }}
    .wrap {{ max-width: 1360px; margin: 0 auto; padding: 20px; display: flex; flex-direction: column; gap: 18px; }}
    .card {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px;
      padding: 18px 20px; box-shadow: var(--shadow);
    }}
    .hero h1 {{ margin: 0 0 8px; font-size: 24px; line-height: 1.25; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 14px; }}
    .regime-banner {{
      margin-top: 14px; padding: 14px 16px; border-radius: 12px;
      border-left: 4px solid var(--primary); background: var(--bg-subtle);
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .regime-banner.pos {{ border-left-color: var(--success); background: var(--success-soft); }}
    .regime-banner.warn {{ border-left-color: var(--warning); background: var(--warning-soft); }}
    .regime-banner.neg {{ border-left-color: var(--error); background: var(--error-soft); }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin-top: 14px;
    }}
    .kpi-box {{
      background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px;
    }}
    .kpi-k {{ font-size: 11.5px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; font-weight: 700; }}
    .kpi-v {{ font-size: 18px; font-weight: 800; font-family: var(--font-mono); margin-top: 3px; }}
    .kpi-s {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
    .pos {{ color: var(--success); }}
    .neg {{ color: var(--error); }}
    .warn {{ color: var(--warning); }}
    .info {{ color: var(--primary); }}
    .controls {{
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
      margin-bottom: 12px;
    }}
    .seg-group {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
    .seg-btn {{
      padding: 7px 12px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); font-size: 12.5px; font-weight: 700; cursor: pointer;
    }}
    .seg-btn.active {{ background: var(--primary); color: #0b1120; border-color: var(--primary); }}
    .sel, .inp {{
      padding: 7px 10px; border-radius: 8px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); font-size: 12.5px; font-weight: 600;
    }}
    .rrg-layout {{
      display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(290px, 1fr); gap: 16px; align-items: start;
    }}
    @media (max-width: 980px) {{ .rrg-layout {{ grid-template-columns: 1fr; }} }}
    .svg-box {{
      background: var(--bg-page); border: 1px solid var(--border); border-radius: 12px; padding: 12px;
    }}
    .svg-head {{
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 8px;
    }}
    .rrg-live-bar {{
      margin-bottom: 8px; padding: 7px 11px; border-radius: 8px; font-size: 12px;
      background: var(--bg-subtle); border: 1px solid var(--border); color: var(--fg);
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px;
      min-height: 34px;
    }}
    .chip-grid {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
    .tk-chip {{
      padding: 4px 8px; border-radius: 6px; font-size: 11.5px; font-weight: 700; font-family: var(--font-mono);
      border: 1px solid var(--border-strong); background: var(--bg-subtle); color: var(--fg); cursor: pointer;
    }}
    .tk-chip.active {{ border-color: var(--primary); box-shadow: 0 0 0 1px var(--primary); }}
    .q-pill {{
      display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 800;
    }}
    .q-Leading {{ background: var(--success-soft); color: var(--success); }}
    .q-Improving {{ background: var(--primary-soft); color: var(--primary); }}
    .q-Weakening {{ background: var(--warning-soft); color: var(--warning); }}
    .q-Lagging {{ background: var(--error-soft); color: var(--error); }}
    .side-cards {{ display: flex; flex-direction: column; gap: 10px; }}
    .quad-summary {{
      background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px;
    }}
    .quad-summary h4 {{ margin: 0 0 6px; font-size: 13px; display: flex; justify-content: space-between; align-items: center; }}
    .mini-list {{ display: flex; flex-wrap: wrap; gap: 5px; }}
    .mini-item {{
      font-size: 11.5px; font-family: var(--font-mono); padding: 3px 7px; border-radius: 6px;
      background: var(--bg-card); border: 1px solid var(--border); color: var(--fg); cursor: pointer;
    }}
    .mini-item:hover {{ border-color: var(--primary); color: var(--primary); }}
    .alloc-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-top: 12px;
    }}
    .tier-card {{
      background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 12px; padding: 14px;
    }}
    .tier-card h3 {{ margin: 0 0 6px; font-size: 15px; display: flex; justify-content: space-between; align-items: center; }}
    .tier-row {{
      padding: 8px 0; border-top: 1px dashed var(--border-strong); font-size: 12.5px;
      display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;
    }}
    .tier-row a {{ color: var(--primary); font-weight: 700; text-decoration: none; }}
    .tier-row a:hover {{ text-decoration: underline; }}
    .table-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 10px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th, td {{ padding: 9px 10px; text-align: left; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    th {{
      background: var(--bg-subtle); font-weight: 800; color: var(--muted); font-size: 11.5px;
      text-transform: uppercase; cursor: pointer; user-select: none;
    }}
    th:hover {{ color: var(--primary); }}
    tr:hover td {{ background: var(--bg-subtle); }}
    .mono {{ font-family: var(--font-mono); }}
    .spec-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-top: 10px;
    }}
    .spec-card {{
      background: var(--bg-subtle); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; font-size: 13px;
    }}
    .spec-card h4 {{ margin: 0 0 6px; font-size: 13.5px; }}
    #tooltip {{
      position: fixed; z-index: 99; pointer-events: none; display: none; max-width: 340px;
      background: #0f172a; color: #f8fafc; border: 1px solid #334155; border-radius: 10px;
      padding: 10px 12px; font-size: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }}
    .interactive-node {{ cursor: pointer; }}
  </style>
  <link rel="stylesheet" href="../assets/chatbot.css" />
</head>
<body>
  <div id="tooltip"></div>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <span class="badge">SECTOR ROTATION · JdK RRG</span>
        <span class="brand-title">Hệ thống Luân chuyển Dòng tiền Ngành (Mỹ SPY &amp; Bắc Âu ^OMX)</span>
      </div>
      <div class="actions">
        <a id="hub-back-link" class="btn" href="../index.html">&lt;- Thư viện Cổ phiếu</a>
        <a class="btn" href="../macro/index.html">Dashboard Vĩ mô</a>
        <a class="btn" href="../rates/index.html">Lãi suất &amp; M2</a>
        <a class="btn" href="../data/latest_rrg_scan.csv" download="latest_rrg_scan.csv">Tải CSV Tuần</a>
        <span class="badge" id="auto-sync-badge" style="font-size:11px;font-weight:700">Cập nhật tuần: T7 08:00 CET</span>
        <button class="btn" id="btn-manual-refresh" type="button">Làm mới</button>
        <button class="btn" id="btn-theme" type="button">Đổi Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="card hero">
      <h1>Radar Luân Chuyển Ngành (Smoothed JdK RRG) &amp; Phân Bổ Vốn 3 Tầng</h1>
      <p>
        Quét sức mạnh tương đối chuẩn hóa (<strong>RS-Ratio</strong> &amp; <strong>RS-Momentum</strong> trên dữ liệu tuần 2 năm có làm mượt EMA nhằm loại nhiễu đảo chiều 1 phiên), kết hợp bộ lọc xu hướng <strong>EMA20 / SMA50</strong>, cảnh báo đổi góc phần tư và cầu nối trực tiếp sang <strong>Top Cổ phiếu Đầu ngành (Tầng 2)</strong> đã kiểm toán 8 Huyền thoại trong Thư viện 145 mã. Cập nhật: <strong>{html.escape(payload['scan_date_cet'])}</strong>.
      </p>

      <div class="regime-banner {reg_cls}">
        <div>
          <strong style="font-size:15px;">Trạng thái Thị trường (Auto Regime): {html.escape(reg['label'])}</strong>
          <div style="font-size:13px;margin-top:3px;">{html.escape(reg['reason'])}</div>
        </div>
        <div class="mono" style="font-size:13px;font-weight:800;">
          Phân bổ chuẩn: T1 {reg['tier_weights']['tier1_pct']}% · T2 {reg['tier_weights']['tier2_pct']}% · T3 {reg['tier_weights']['tier3_pct']}%
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-box">
          <div class="kpi-k">Benchmark Mỹ (SPY)</div>
          <div class="kpi-v">${spy['price']:.2f}</div>
          <div class="kpi-s">4W: <span class="{'pos' if (spy['ret_4w'] or 0) >= 0 else 'neg'}">{spy['ret_4w']:+.2f}%</span> · EMA20 {'Trên' if spy['above_ema20'] else 'Dưới'} · SMA50 {'Trên' if spy['above_sma50'] else 'Dưới'}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-k">Benchmark Bắc Âu (^OMX)</div>
          <div class="kpi-v">{omx['price']:.2f}</div>
          <div class="kpi-s">4W: <span class="{'pos' if (omx['ret_4w'] or 0) >= 0 else 'neg'}">{omx['ret_4w']:+.2f}%</span> · EMA20 {'Trên' if omx['above_ema20'] else 'Dưới'} · SMA50 {'Trên' if omx['above_sma50'] else 'Dưới'}</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-k">Phân bổ 4 Góc RRG ({len(all_rows)} mã)</div>
          <div class="kpi-v"><span class="pos">{n_lead}L</span> / <span class="info">{n_imp}I</span> / <span class="warn">{n_weak}W</span> / <span class="neg">{n_lag}Lag</span></div>
          <div class="kpi-s">Breakout 2T qua: {len(breakouts)} mã chuyển sang Leading/Improving</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-k">Trú ẩn T-Bills (SGOV) &amp; Vàng (GLD)</div>
          <div class="kpi-v">${sgov['price']:.2f} / ${next((r['price'] for r in payload['us'] if r['ticker'] == 'GLD'), 0):.2f}</div>
          <div class="kpi-s">Tầng 3 Tiền mặt + Vàng chống sốc khi Defensive kích hoạt</div>
        </div>
      </div>
    </section>

    <section class="card">
      <div class="controls">
        <div class="seg-group">
          <button class="seg-btn active" data-mkt="us" type="button">US Sectors vs. SPY</button>
          <button class="seg-btn" data-mkt="nordic" type="button">Nordic Leaders vs. ^OMX</button>
          <select id="sel-preset" class="sel" title="Nhóm hiển thị giúp biểu đồ thoáng rõ">
            <option value="sectors11" selected>11 Ngành S&amp;P Gốc (Gọn nhất)</option>
            <option value="thematic">7 ETF Chủ đề &amp; Vàng</option>
            <option value="actionable">Chỉ Leading &amp; Improving</option>
            <option value="all">Tất cả ETF / Mã</option>
          </select>
        </div>
        <div class="seg-group">
          <label style="font-size:12px;color:var(--muted);font-weight:700;">Đuôi lịch sử:</label>
          <select id="sel-trail" class="sel">
            <option value="0">Chỉ mũi tên hướng (Siêu gọn)</option>
            <option value="4" selected>4 tuần (Khuyên dùng)</option>
            <option value="6">6 tuần</option>
            <option value="8">8 tuần</option>
            <option value="12">12 tuần</option>
          </select>
          <label style="font-size:12px;color:var(--muted);font-weight:700;">Lọc góc:</label>
          <select id="sel-quad" class="sel">
            <option value="all">Tất cả 4 Góc</option>
            <option value="Leading">Leading (Dẫn dắt)</option>
            <option value="Improving">Improving (Cải thiện)</option>
            <option value="Weakening">Weakening (Suy yếu)</option>
            <option value="Lagging">Lagging (Tụt hậu)</option>
          </select>
          <button id="btn-reset-hl" class="btn" type="button">Bỏ ghim / Đặt lại</button>
        </div>
      </div>

      <div class="controls" style="margin-top:-4px;padding-top:8px;border-top:1px dashed var(--border);">
        <div class="seg-group" style="flex:1;min-width:260px;">
          <label for="rng-week" style="font-size:12px;color:var(--muted);font-weight:700;white-space:nowrap;">Chỉnh mốc tuần:</label>
          <input id="rng-week" type="range" min="0" max="25" value="25" style="flex:1;min-width:140px;accent-color:var(--primary);cursor:pointer;" />
          <span id="lbl-week-date" class="badge mono" style="font-size:11.5px;white-space:nowrap;">Mới nhất</span>
        </div>
        <div class="seg-group">
          <button id="btn-week-prev" class="btn" type="button">&lt; Tuần trước</button>
          <button id="btn-week-next" class="btn" type="button">Tuần sau &gt;</button>
          <button id="btn-week-play" class="btn" type="button">Phát xoay</button>
          <button id="btn-week-latest" class="btn" type="button">Mới nhất</button>
        </div>
      </div>

      <div class="rrg-layout">
        <div>
          <div class="svg-box">
            <div class="svg-head">
              <div>
                <strong id="rrg-chart-title" style="font-size:14.5px;">Biểu đồ Luân chuyển Sức mạnh Tương đối RRG - 11 Ngành S&amp;P Mỹ (vs. SPY)</strong>
                <div style="font-size:12px;color:var(--muted);">Di chuột lên nhãn hoặc chip bên dưới để cô lập 1 đường duy nhất. Nhấp để ghim cố định.</div>
              </div>
              <div class="actions">
                <button class="btn" onclick="exportSVG('svg-rrg','sector-rotation-rrg.svg')" type="button">Tải SVG</button>
                <button class="btn btn-primary" onclick="exportPNG('svg-rrg','sector-rotation-rrg.png')" type="button">Tải PNG (2× HD)</button>
              </div>
            </div>
            <div class="rrg-live-bar" id="rrg-live-bar">
              <span>Di chuột vào bất kỳ mã nào trên đồ thị hoặc bảng để soi quỹ đạo riêng biệt.</span>
              <span class="mono" style="color:var(--muted);">Auto-Zoom · Chống đè nhãn 2D</span>
            </div>
            <div id="wrap-rrg"></div>
          </div>
          <div class="chip-grid" id="ticker-chips"></div>
        </div>

        <div class="side-cards" id="quad-side-cards"></div>
      </div>
    </section>

    <section class="card" id="sec-allocator">
      <div class="controls" style="margin-bottom:8px;">
        <div>
          <h2 style="margin:0;font-size:19px;">Bộ Mô Phỏng Phân Bổ Vốn 3 Tầng &amp; Chọn Cổ Phiếu Đầu Ngành (8 Huyền Thoại)</h2>
          <div style="font-size:13px;color:var(--muted);">Tự động nối ETF Leading/Improving (Tầng 1) sang Top Cổ phiếu Đã Kiểm toán trong Thư viện 145 mã (Tầng 2) và Đệm SGOV/GLD (Tầng 3) kèm ngưỡng Stop-Loss cứng.</div>
        </div>
        <div class="seg-group">
          <label style="font-size:12px;font-weight:700;">NAV:</label>
          <input id="alloc-nav-input" class="inp mono" type="number" min="1000" step="1000" value="100000" style="width:120px;" />
          <select id="alloc-cur" class="sel">
            <option value="USD" selected>USD</option>
            <option value="SEK">SEK (Nordic)</option>
          </select>
          <select id="alloc-mode" class="sel">
            <option value="auto" selected>Tự động theo Regime</option>
            <option value="conservative">Thận trọng (25/15/60)</option>
            <option value="balanced">Cân bằng (50/25/25)</option>
            <option value="aggressive">Tấn công (55/30/15)</option>
          </select>
        </div>
      </div>
      <div class="alloc-grid" id="alloc-cards"></div>
    </section>

    <section class="card">
      <div class="controls" style="margin-bottom:10px;">
        <div>
          <h2 style="margin:0;font-size:19px;">Bảng Xếp Hạng Sức Mạnh Tương Đối, Xu Hướng &amp; Ngưỡng Cắt Lỗ</h2>
          <div style="font-size:12.5px;color:var(--muted);">Nhấp vào tiêu đề cột để sắp xếp. Stop T1 (-5,0% cho ETF), Stop ATR (1,5× ATR 14 tuần).</div>
        </div>
        <input id="tbl-search" class="inp" type="search" placeholder="Tìm mã hoặc tên ngành..." style="min-width:220px;" />
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th data-sort="ticker">Mã</th>
              <th data-sort="name">Ngành / Doanh nghiệp</th>
              <th data-sort="price">Giá</th>
              <th data-sort="ret_1w">1W %</th>
              <th data-sort="ret_4w">4W %</th>
              <th data-sort="ret_12w">12W %</th>
              <th data-sort="alpha_4w">Alpha 4W</th>
              <th data-sort="rs_ratio">RS-Ratio</th>
              <th data-sort="rs_momentum">RS-Mom</th>
              <th data-sort="above_ema20">EMA20 / SMA50</th>
              <th data-sort="stop_5pct">Stop -5% / ATR</th>
              <th data-sort="quadrant">Góc RRG &amp; Tín hiệu</th>
              <th>Hành động</th>
            </tr>
          </thead>
          <tbody id="rrg-table-body"></tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2 style="margin:0 0 6px;font-size:18px;">Quy Chuẩn Phương Pháp &amp; Kỷ Luật Vận Hành (Nâng Cấp Từ STRATEGY_SPEC)</h2>
      <div class="spec-grid">
        <div class="spec-card">
          <h4>1. JdK Smoothed RRG (2 Năm Dữ Liệu Tuần)</h4>
          Khác với phiên bản 1 năm thô dễ nhiễu 1 phiên và thiếu SMA50, hệ thống mới tải 2 năm nến tuần (104-105 tuần), làm mượt RS qua EMA10 trước khi chuẩn hóa Z-score quanh trục 100 và tính động lượng ROC có làm mượt EMA3.
        </div>
        <div class="spec-card">
          <h4>2. Quy Tắc 4 Góc Phần Tư</h4>
          <strong>Leading (&gt;=100, &gt;=100):</strong> Giữ chủ lực &amp; gia tăng.<br />
          <strong>Improving (&lt;100, &gt;=100):</strong> Giải ngân thăm dò 10%-15%.<br />
          <strong>Weakening (&gt;=100, &lt;100):</strong> Ngừng mua mới / Hạ 1/2 tỷ trọng.<br />
          <strong>Lagging (&lt;100, &lt;100):</strong> Đứng ngoài 100%.
        </div>
        <div class="spec-card">
          <h4>3. Cầu Nối Tầng 2 Về Thư Viện 145 Mã</h4>
          Thay vì chọn cổ phiếu cảm tính, từng ETF dẫn dắt tự động gợi ý tối đa 4 mã dẫn đầu cùng ngành dựa trên Điểm 8 Huyền thoại, EV Upside (%) và FCF thực, kèm link mở thẳng báo cáo kiểm toán chi tiết.
        </div>
        <div class="spec-card">
          <h4>4. Tự Động Hóa &amp; Cầu Dao Phòng Thủ</h4>
          Nếu chỉ nhóm phòng thủ (<code>XLP</code>, <code>XLU</code>, <code>XLV</code>, <code>GLD</code>) ở góc Leading hoặc <code>SPY &lt; SMA50</code>, hệ thống tự kích hoạt chế độ Phòng thủ (nâng Tiền mặt/<code>SGOV</code>/Vàng lên 70%). Lịch quét tự động chạy mỗi tối Thứ Sáu 22:30 UTC qua GitHub Actions.
        </div>
      </div>
    </section>
  </main>

  <script id="rrg-payload-json" type="application/json">{payload_str}</script>
  <script>
    (function () {{
      var RRG = JSON.parse(document.getElementById("rrg-payload-json").textContent);
      try {{
        if (localStorage.getItem("tvcp_theme") === "light") document.documentElement.classList.remove("dark");
      }} catch (e) {{}}
      document.getElementById("btn-theme").addEventListener("click", function () {{
        var isDark = document.documentElement.classList.toggle("dark");
        try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        renderRRG();
      }});

      var state = {{
        market: "us",
        preset: "sectors11",
        trailLen: 4,
        quadFilter: "all",
        focusedTicker: null,
        hoveredTicker: null,
        sortKey: "rs_ratio",
        sortAsc: false,
        search: "",
        weekBack: 0,
        playTimer: null
      }};

      var Q_COL = {{
        Leading: "#10b981",
        Improving: "#38bdf8",
        Weakening: "#f59e0b",
        Lagging: "#ef4444"
      }};
      var LINE_PALETTE = [
        "#38bdf8", "#10b981", "#f59e0b", "#f472b6", "#a78bfa", "#fb7185",
        "#2dd4bf", "#facc15", "#60a5fa", "#4ade80", "#fb923c", "#e879f9"
      ];
      var US_SECTORS_11 = {{"XLK":1,"XLF":1,"XLE":1,"XLI":1,"XLV":1,"XLP":1,"XLY":1,"XLB":1,"XLU":1,"XLRE":1,"XLC":1}};
      var US_THEMATIC = {{"SMH":1,"CIBR":1,"IGV":1,"ITA":1,"COPX":1,"GDX":1,"GLD":1}};

      function getTheme() {{
        var dark = document.documentElement.classList.contains("dark");
        return dark ? {{
          bg: "#0b1120", bgSubtle: "#111827", fg: "#f1f5f9", muted: "#94a3b8",
          grid: "#1e293b", axis: "#475569",
          qLead: "rgba(16,185,129,0.09)", qImp: "rgba(56,189,248,0.09)",
          qWeak: "rgba(245,158,11,0.09)", qLag: "rgba(239,68,68,0.09)"
        }} : {{
          bg: "#ffffff", bgSubtle: "#f8fafc", fg: "#0f172a", muted: "#475569",
          grid: "#e2e8f0", axis: "#94a3b8",
          qLead: "rgba(5,150,105,0.08)", qImp: "rgba(2,132,199,0.08)",
          qWeak: "rgba(180,83,9,0.08)", qLag: "rgba(220,38,38,0.08)"
        }};
      }}

      function esc(s) {{
        return String(s == null ? "" : s)
          .replace(/&/g, "&amp;").replace(/</g, "&lt;")
          .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
      }}

      function fmtNum(n, dec) {{
        if (n == null || isNaN(n)) return "N/A";
        return Number(n).toLocaleString("vi-VN", {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
      }}

      function fmtSigned(n) {{
        if (n == null || isNaN(n)) return "N/A";
        var v = Number(n);
        return (v > 0 ? "+" : "") + fmtNum(v, 2) + "%";
      }}

      function classifyQuadJS(r, m) {{
        if (r >= 100 && m >= 100) return {{ q: "Leading", action: "Giữ / Mua đầu ngành" }};
        if (r >= 100 && m < 100) return {{ q: "Weakening", action: "Hạ 1/2 / Chốt lời dần" }};
        if (r < 100 && m < 100) return {{ q: "Lagging", action: "Đứng ngoài / Phòng thủ" }};
        return {{ q: "Improving", action: "Thăm dò / Gom dần" }};
      }}

      function getWeekDates() {{
        var base = state.market === "us" ? RRG.us : RRG.nordic;
        var longest = [];
        base.forEach(function (r) {{
          if (r.trail && r.trail.length > longest.length) longest = r.trail;
        }});
        return longest.map(function (pt) {{ return pt.date; }});
      }}

      function syncWeekControls() {{
        var dates = getWeekDates();
        var maxIdx = Math.max(0, dates.length - 1);
        if (state.weekBack > maxIdx) state.weekBack = maxIdx;
        if (state.weekBack < 0) state.weekBack = 0;
        var curIdx = Math.max(0, maxIdx - state.weekBack);
        var rng = document.getElementById("rng-week");
        var lbl = document.getElementById("lbl-week-date");
        var btnPrev = document.getElementById("btn-week-prev");
        var btnNext = document.getElementById("btn-week-next");
        var btnLat = document.getElementById("btn-week-latest");
        if (rng) {{
          rng.min = "0";
          rng.max = String(maxIdx);
          rng.value = String(curIdx);
        }}
        if (lbl) {{
          var dtStr = dates[curIdx] || RRG.scan_date_iso || "";
          lbl.textContent = "Tuần: " + dtStr + (state.weekBack === 0 ? " (Mới nhất)" : " (-" + state.weekBack + " tuần)");
        }}
        if (btnPrev) btnPrev.disabled = (state.weekBack >= maxIdx);
        if (btnNext) btnNext.disabled = (state.weekBack <= 0);
        if (btnLat) btnLat.disabled = (state.weekBack <= 0);
      }}

      function currentRows() {{
        var base = state.market === "us" ? RRG.us : RRG.nordic;
        if (!state.weekBack) return base;
        return base.map(function (r) {{
          var tr = r.trail || [];
          if (tr.length <= 1) return r;
          var endIdx = Math.max(1, tr.length - state.weekBack);
          var sub = tr.slice(0, endIdx);
          var lastPt = sub[sub.length - 1];
          var prevPt = sub[Math.max(0, sub.length - 3)];
          var nowCl = classifyQuadJS(lastPt.rs_ratio, lastPt.rs_momentum);
          var prevCl = classifyQuadJS(prevPt.rs_ratio, prevPt.rs_momentum);
          var sig = prevCl.q !== nowCl.q ? (prevCl.q + " -> " + nowCl.q) : ("Giữ " + nowCl.q);
          var pNow = lastPt.price;
          var p1 = sub.length >= 2 ? sub[sub.length - 2].price : null;
          var p4 = sub.length >= 5 ? sub[sub.length - 5].price : null;
          var r1w = (p1 && pNow) ? Math.round(((pNow / p1) - 1) * 10000) / 100 : r.ret_1w;
          var r4w = (p4 && pNow) ? Math.round(((pNow / p4) - 1) * 10000) / 100 : r.ret_4w;
          var out = {{}};
          Object.keys(r).forEach(function (k) {{ out[k] = r[k]; }});
          out.rs_ratio = lastPt.rs_ratio;
          out.rs_momentum = lastPt.rs_momentum;
          out.price = lastPt.price;
          out.quadrant = nowCl.q;
          out.action = nowCl.action;
          out.signal = sig;
          out.ret_1w = r1w;
          out.ret_4w = r4w;
          out.trail = sub;
          return out;
        }});
      }}

      function visibleRows() {{
        var rows = currentRows();
        return rows.filter(function (r) {{
          if (state.quadFilter !== "all" && r.quadrant !== state.quadFilter) return false;
          if (state.preset === "actionable" && r.quadrant !== "Leading" && r.quadrant !== "Improving") return false;
          if (state.market === "us") {{
            if (state.preset === "sectors11" && !US_SECTORS_11[r.ticker]) return false;
            if (state.preset === "thematic" && !US_THEMATIC[r.ticker]) return false;
          }}
          return true;
        }});
      }}

      function tickerColor(r, idx) {{
        return LINE_PALETTE[idx % LINE_PALETTE.length];
      }}

      function smoothQuadPath(coords) {{
        if (!coords || coords.length < 2) return "";
        if (coords.length === 2) {{
          return "M" + coords[0][0].toFixed(1) + " " + coords[0][1].toFixed(1)
            + " L" + coords[1][0].toFixed(1) + " " + coords[1][1].toFixed(1);
        }}
        var d = "M" + coords[0][0].toFixed(1) + " " + coords[0][1].toFixed(1);
        for (var i = 1; i < coords.length - 1; i++) {{
          var mx = (coords[i][0] + coords[i + 1][0]) / 2.0;
          var my = (coords[i][1] + coords[i + 1][1]) / 2.0;
          d += " Q" + coords[i][0].toFixed(1) + " " + coords[i][1].toFixed(1) + " " + mx.toFixed(1) + " " + my.toFixed(1);
        }}
        var last = coords[coords.length - 1];
        d += " L" + last[0].toFixed(1) + " " + last[1].toFixed(1);
        return d;
      }}

      function resolveLabelCollisions(boxes, minX, maxX, minY, maxY) {{
        var n = boxes.length;
        for (var iter = 0; iter < 65; iter++) {{
          for (var i = 0; i < n; i++) {{
            var a = boxes[i];
            // Soft spring back toward ideal anchor
            a.x += (a.ax - a.x) * 0.04;
            a.y += (a.ay - a.y) * 0.04;
            for (var j = i + 1; j < n; j++) {{
              var b = boxes[j];
              var acx = a.x + a.w / 2, acy = a.y + a.h / 2;
              var bcx = b.x + b.w / 2, bcy = b.y + b.h / 2;
              var ox = (a.w + b.w) / 2 + 6 - Math.abs(acx - bcx);
              var oy = (a.h + b.h) / 2 + 5 - Math.abs(acy - bcy);
              if (ox > 0 && oy > 0) {{
                if (ox < oy) {{
                  var dx = (acx >= bcx ? 1 : -1) * (ox * 0.55);
                  a.x += dx; b.x -= dx;
                }} else {{
                  var dy = (acy >= bcy ? 1 : -1) * (oy * 0.55);
                  a.y += dy; b.y -= dy;
                }}
              }}
            }}
            // Push away from head circles of any other point
            for (var k = 0; k < n; k++) {{
              var hc = boxes[k];
              var lcx = a.x + a.w / 2, lcy = a.y + a.h / 2;
              var oxh = (a.w / 2 + 9) - Math.abs(lcx - hc.hx);
              var oyh = (a.h / 2 + 9) - Math.abs(lcy - hc.hy);
              if (oxh > 0 && oyh > 0) {{
                if (oyh <= oxh) {{
                  a.y += (lcy >= hc.hy ? 1 : -1) * Math.min(4, oyh * 0.7);
                }} else {{
                  a.x += (lcx >= hc.hx ? 1 : -1) * Math.min(4, oxh * 0.7);
                }}
              }}
            }}
            a.x = Math.max(minX, Math.min(maxX - a.w, a.x));
            a.y = Math.max(minY, Math.min(maxY - a.h, a.y));
          }}
        }}
      }}

      function updateLiveBanner(tk) {{
        var bar = document.getElementById("rrg-live-bar");
        if (!bar) return;
        if (!tk) {{
          var cnt = visibleRows().length;
          bar.innerHTML = '<span>Đang hiển thị <strong>' + cnt + ' mã</strong> (cô lập 1 mã khi di chuột hoặc nhấp để ghim).</span><span class="mono" style="color:var(--muted);">Auto-Zoom · Chống đè nhãn</span>';
          return;
        }}
        var r = currentRows().find(function (x) {{ return x.ticker === tk; }});
        if (!r) return;
        bar.innerHTML = '<span><strong style="color:' + Q_COL[r.quadrant] + ';">' + esc(r.ticker) + '</strong> - ' + esc(r.name) + ' · <span class="q-pill q-' + r.quadrant + '">' + esc(r.quadrant) + '</span> (' + esc(r.signal) + ')</span>'
          + '<span class="mono">Giá: ' + fmtNum(r.price, 2) + ' ' + esc(r.currency) + ' | 4W: <strong class="' + ((r.ret_4w || 0) >= 0 ? 'pos' : 'neg') + '">' + fmtSigned(r.ret_4w) + '</strong> | R:' + r.rs_ratio + ' M:' + r.rs_momentum + '</span>';
      }}

      function applySpotlight(hoverTk) {{
        var activeTk = hoverTk || state.focusedTicker;
        updateLiveBanner(activeTk);
        document.querySelectorAll("#svg-rrg .rrg-series").forEach(function (g) {{
          var tk = g.getAttribute("data-tk");
          if (!activeTk) {{
            g.setAttribute("opacity", "1");
          }} else if (tk === activeTk) {{
            g.setAttribute("opacity", "1");
            if (g.parentNode) g.parentNode.appendChild(g);
          }} else {{
            g.setAttribute("opacity", "0.10");
          }}
        }});
        document.querySelectorAll("#ticker-chips .tk-chip").forEach(function (c) {{
          var tk = c.getAttribute("data-tk");
          c.style.opacity = (!activeTk || tk === activeTk) ? "1" : "0.35";
        }});
      }}

      function renderRRG() {{
        var T = getTheme();
        var rows = currentRows();
        var filtered = visibleRows();
        var selPreset = document.getElementById("sel-preset");
        if (selPreset) {{
          selPreset.querySelector('option[value="sectors11"]').style.display = (state.market === "us") ? "" : "none";
          selPreset.querySelector('option[value="thematic"]').style.display = (state.market === "us") ? "" : "none";
        }}

        var titleText = state.market === "nordic"
          ? "Biểu đồ Luân chuyển RRG - Cổ phiếu Đầu ngành Bắc Âu (vs. ^OMX)"
          : (state.preset === "sectors11"
            ? "Biểu đồ Luân chuyển RRG - 11 Ngành S&P Gốc (vs. SPY)"
            : (state.preset === "thematic"
              ? "Biểu đồ Luân chuyển RRG - 7 ETF Chủ đề & Vàng (vs. SPY)"
              : "Biểu đồ Luân chuyển RRG - Toàn bộ ETF Mỹ (vs. SPY)"));
        document.getElementById("rrg-chart-title").textContent = titleText;

        // Tight asymmetric auto-zoom around visible trails + center (100, 100)
        var minR = 99.1, maxR = 100.9, minM = 99.1, maxM = 100.9;
        var spanLook = Math.max(2, state.trailLen);
        filtered.forEach(function (r) {{
          var pts = (r.trail || []).slice(-spanLook);
          pts.forEach(function (pt) {{
            if (pt.rs_ratio < minR) minR = pt.rs_ratio;
            if (pt.rs_ratio > maxR) maxR = pt.rs_ratio;
            if (pt.rs_momentum < minM) minM = pt.rs_momentum;
            if (pt.rs_momentum > maxM) maxM = pt.rs_momentum;
          }});
        }});
        var padR = 0.48, padM = 0.48;
        var xMin = Math.min(98.8, minR - padR);
        var xMax = Math.max(101.2, maxR + padR);
        var yMin = Math.min(98.8, minM - padM);
        var yMax = Math.max(101.2, maxM + padM);
        if (xMax - xMin < 3.4) {{ var mx = (xMax + xMin) / 2; xMin = mx - 1.7; xMax = mx + 1.7; }}
        if (yMax - yMin < 3.4) {{ var my = (yMax + yMin) / 2; yMin = my - 1.7; yMax = my + 1.7; }}

        var W = 880, H = 590;
        var ml = 54, mr = 22, mt = 24, mb = 42;
        var pw = W - ml - mr, ph = H - mt - mb;
        function sx(v) {{ return ml + ((v - xMin) / (xMax - xMin)) * pw; }}
        function sy(v) {{ return mt + ph - ((v - yMin) / (yMax - yMin)) * ph; }}
        var cx100 = sx(100), cy100 = sy(100);

        var out = [];
        out.push('<svg id="svg-rrg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-sans);">');
        out.push('<rect id="rrg-bg-rect" x="0" y="0" width="' + W + '" height="' + H + '" rx="10" fill="' + T.bg + '"/>');
        // 4 quadrant fills
        out.push('<rect x="' + ml + '" y="' + mt + '" width="' + (cx100 - ml) + '" height="' + (cy100 - mt) + '" fill="' + T.qImp + '"/>');
        out.push('<rect x="' + cx100 + '" y="' + mt + '" width="' + (ml + pw - cx100) + '" height="' + (cy100 - mt) + '" fill="' + T.qLead + '"/>');
        out.push('<rect x="' + ml + '" y="' + cy100 + '" width="' + (cx100 - ml) + '" height="' + (mt + ph - cy100) + '" fill="' + T.qLag + '"/>');
        out.push('<rect x="' + cx100 + '" y="' + cy100 + '" width="' + (ml + pw - cx100) + '" height="' + (mt + ph - cy100) + '" fill="' + T.qWeak + '"/>');

        // Crisp 0.5 or 1.0 grid ticks
        var stepX = (xMax - xMin <= 6.2) ? 0.5 : 1.0;
        var stepY = (yMax - yMin <= 6.2) ? 0.5 : 1.0;
        var gxStart = Math.ceil(xMin / stepX) * stepX;
        for (var gx = gxStart; gx <= xMax + 1e-6; gx += stepX) {{
          var gxR = Math.round(gx * 10) / 10;
          var xp = sx(gxR);
          var isAxis = Math.abs(gxR - 100) < 1e-6;
          out.push('<line x1="' + xp.toFixed(1) + '" y1="' + mt + '" x2="' + xp.toFixed(1) + '" y2="' + (mt + ph) + '" stroke="' + (isAxis ? T.axis : T.grid) + '" stroke-width="' + (isAxis ? 1.8 : 0.8) + '"' + (isAxis ? '' : ' stroke-dasharray="3,3"') + '/>');
          out.push('<text x="' + xp.toFixed(1) + '" y="' + (mt + ph + 17) + '" text-anchor="middle" fill="' + (isAxis ? T.fg : T.muted) + '" font-size="' + (isAxis ? '11.5' : '10.5') + '" font-weight="' + (isAxis ? '800' : '600') + '">' + String(gxR).replace(".", ",") + '</text>');
        }}
        var gyStart = Math.ceil(yMin / stepY) * stepY;
        for (var gy = gyStart; gy <= yMax + 1e-6; gy += stepY) {{
          var gyR = Math.round(gy * 10) / 10;
          var yp = sy(gyR);
          var isAxisY = Math.abs(gyR - 100) < 1e-6;
          out.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + (isAxisY ? T.axis : T.grid) + '" stroke-width="' + (isAxisY ? 1.8 : 0.8) + '"' + (isAxisY ? '' : ' stroke-dasharray="3,3"') + '/>');
          out.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + (isAxisY ? T.fg : T.muted) + '" font-size="' + (isAxisY ? '11.5' : '10.5') + '" font-weight="' + (isAxisY ? '800' : '600') + '">' + String(gyR).replace(".", ",") + '</text>');
        }}

        // Center (100,100) crosshair dot
        out.push('<circle cx="' + cx100.toFixed(1) + '" cy="' + cy100.toFixed(1) + '" r="3.5" fill="' + T.axis + '"/>');

        // Quadrant titles
        out.push('<text x="' + (ml + 12) + '" y="' + (mt + 19) + '" fill="' + Q_COL.Improving + '" font-size="11.5" font-weight="800">IMPROVING (Cải thiện · Thăm dò)</text>');
        out.push('<text x="' + (ml + pw - 12) + '" y="' + (mt + 19) + '" text-anchor="end" fill="' + Q_COL.Leading + '" font-size="11.5" font-weight="800">LEADING (Dẫn dắt · Giữ chủ lực)</text>');
        out.push('<text x="' + (ml + 12) + '" y="' + (mt + ph - 10) + '" fill="' + Q_COL.Lagging + '" font-size="11.5" font-weight="800">LAGGING (Tụt hậu · Đứng ngoài)</text>');
        out.push('<text x="' + (ml + pw - 12) + '" y="' + (mt + ph - 10) + '" text-anchor="end" fill="' + Q_COL.Weakening + '" font-size="11.5" font-weight="800">WEAKENING (Suy yếu · Hạ 1/2)</text>');

        // Axis titles
        out.push('<text x="' + (ml + pw / 2) + '" y="' + (H - 8) + '" text-anchor="middle" fill="' + T.muted + '" font-size="11.5" font-weight="700">JdK RS-Ratio (Sức mạnh Tương đối chuẩn hóa quanh 100)</text>');
        out.push('<text x="15" y="' + (mt + ph / 2) + '" text-anchor="middle" transform="rotate(-90 15 ' + (mt + ph / 2) + ')" fill="' + T.muted + '" font-size="11.5" font-weight="700">JdK RS-Momentum (Động lượng quanh 100)</text>');

        // Precompute non-overlapping label pill boxes
        var boxes = filtered.map(function (r, idx) {{
          var hx = sx(r.rs_ratio), hy = sy(r.rs_momentum);
          var w = Math.max(46, r.ticker.length * 7.8 + 24);
          var h = 21;
          var vx = hx - cx100, vy = hy - cy100;
          var dist = Math.hypot(vx, vy) || 1;
          var ux = vx / dist, uy = vy / dist;
          var ax = hx + ux * 16 - w / 2;
          var ay = hy + uy * 16 - h / 2;
          return {{
            idx: idx, r: r, col: tickerColor(r, idx), qcol: Q_COL[r.quadrant] || "#38bdf8",
            hx: hx, hy: hy, ax: ax, ay: ay, x: ax, y: ay, w: w, h: h
          }};
        }});
        resolveLabelCollisions(boxes, ml + 8, ml + pw - 8, mt + 26, mt + ph - 24);

        // Render each series as a spotlightable <g class="rrg-series">
        boxes.forEach(function (b) {{
          var r = b.r;
          var lineCol = b.col;
          var qCol = b.qcol;
          var hx = b.hx, hy = b.hy;
          var activeTk = state.hoveredTicker || state.focusedTicker;
          var isSpot = activeTk === r.ticker;
          var gOp = !activeTk ? 1 : (isSpot ? 1 : 0.10);
          var baseTrailOp = isSpot ? 0.96 : 0.44;
          var tip = r.ticker + " - " + r.name + " | Giá: " + r.price + " " + r.currency + " | 4W: " + fmtSigned(r.ret_4w) + " (Alpha: " + fmtSigned(r.alpha_4w) + ") | R:" + r.rs_ratio + " M:" + r.rs_momentum + " | " + r.quadrant + " (" + r.signal + ")";

          out.push('<g class="rrg-series interactive-node" data-tk="' + esc(r.ticker) + '" data-tip="' + esc(tip) + '" opacity="' + gOp + '">');

          if (state.trailLen === 0) {{
            // Vector-only directional arrow from T-2 to head
            var pts0 = r.trail || [];
            if (pts0.length >= 2) {{
              var prev0 = pts0[Math.max(0, pts0.length - 3)];
              var px0 = sx(prev0.rs_ratio), py0 = sy(prev0.rs_momentum);
              var adx = hx - px0, ady = hy - py0;
              var adist = Math.hypot(adx, ady);
              if (adist > 3) {{
                var tailLen = Math.min(34, Math.max(18, adist));
                var tx = hx - (adx / adist) * tailLen;
                var ty = hy - (ady / adist) * tailLen;
                var ang = Math.atan2(ady, adx);
                var ah1x = hx - 8 * Math.cos(ang - 0.45), ah1y = hy - 8 * Math.sin(ang - 0.45);
                var ah2x = hx - 8 * Math.cos(ang + 0.45), ah2y = hy - 8 * Math.sin(ang + 0.45);
                out.push('<line x1="' + tx.toFixed(1) + '" y1="' + ty.toFixed(1) + '" x2="' + hx.toFixed(1) + '" y2="' + hy.toFixed(1) + '" stroke="' + lineCol + '" stroke-width="2.2" stroke-opacity="0.75" stroke-linecap="round"/>');
                out.push('<polygon points="' + hx.toFixed(1) + ',' + hy.toFixed(1) + ' ' + ah1x.toFixed(1) + ',' + ah1y.toFixed(1) + ' ' + ah2x.toFixed(1) + ',' + ah2y.toFixed(1) + '" fill="' + lineCol + '" fill-opacity="0.9"/>');
              }}
            }}
          }} else {{
            var pts = (r.trail || []).slice(-state.trailLen);
            if (pts.length >= 2) {{
              var coords = pts.map(function (p) {{ return [sx(p.rs_ratio), sy(p.rs_momentum)]; }});
              var dPath = smoothQuadPath(coords);
              out.push('<path d="' + dPath + '" fill="none" stroke="' + lineCol + '" stroke-width="' + (isSpot ? 3.2 : 2.0) + '" stroke-opacity="' + baseTrailOp + '" stroke-linecap="round" stroke-linejoin="round"/>');
              // Tail start marker & subtle intermediate dots
              out.push('<circle cx="' + coords[0][0].toFixed(1) + '" cy="' + coords[0][1].toFixed(1) + '" r="2.8" fill="none" stroke="' + lineCol + '" stroke-width="1.5" stroke-opacity="' + baseTrailOp + '"/>');
              coords.slice(1, -1).forEach(function (c, ci) {{
                out.push('<circle cx="' + c[0].toFixed(1) + '" cy="' + c[1].toFixed(1) + '" r="2.0" fill="' + lineCol + '" fill-opacity="' + Math.min(0.9, baseTrailOp + 0.1 * (ci / coords.length)).toFixed(2) + '"/>');
              }});
              // Directional arrowhead near head
              var prevC = coords[coords.length - 2];
              var adx2 = hx - prevC[0], ady2 = hy - prevC[1];
              if (Math.hypot(adx2, ady2) > 4) {{
                var ang2 = Math.atan2(ady2, adx2);
                var p1x = hx - 10 * Math.cos(ang2 - 0.42), p1y = hy - 10 * Math.sin(ang2 - 0.42);
                var p2x = hx - 10 * Math.cos(ang2 + 0.42), p2y = hy - 10 * Math.sin(ang2 + 0.42);
                out.push('<polygon points="' + hx.toFixed(1) + ',' + hy.toFixed(1) + ' ' + p1x.toFixed(1) + ',' + p1y.toFixed(1) + ' ' + p2x.toFixed(1) + ',' + p2y.toFixed(1) + '" fill="' + lineCol + '" fill-opacity="' + Math.min(1, baseTrailOp + 0.3) + '"/>');
              }}
            }}
          }}

          // Head point (quadrant fill + crisp ring)
          out.push('<circle cx="' + hx.toFixed(1) + '" cy="' + hy.toFixed(1) + '" r="' + (isSpot ? 7.2 : 5.5) + '" fill="' + qCol + '" stroke="' + T.bg + '" stroke-width="2"/>');

          // Leader line if pill was pushed away from head
          var pcx = b.x + b.w / 2, pcy = b.y + b.h / 2;
          var ldx = pcx - hx, ldy = pcy - hy;
          var ldist = Math.hypot(ldx, ldy);
          if (ldist > 18) {{
            var nx = Math.max(b.x, Math.min(b.x + b.w, hx));
            var ny = Math.max(b.y, Math.min(b.y + b.h, hy));
            out.push('<line x1="' + hx.toFixed(1) + '" y1="' + hy.toFixed(1) + '" x2="' + nx.toFixed(1) + '" y2="' + ny.toFixed(1) + '" stroke="' + lineCol + '" stroke-width="1.1" stroke-opacity="0.7" stroke-dasharray="2.5,2.5"/>');
          }}

          // High-contrast non-overlapping Pill Label + Quadrant Dot
          out.push('<rect x="' + b.x.toFixed(1) + '" y="' + b.y.toFixed(1) + '" width="' + b.w.toFixed(1) + '" height="' + b.h + '" rx="5" fill="' + T.bg + '" fill-opacity="0.93" stroke="' + lineCol + '" stroke-width="' + (isSpot ? 2.0 : 1.3) + '"/>');
          out.push('<circle cx="' + (b.x + 8.5).toFixed(1) + '" cy="' + (b.y + b.h / 2).toFixed(1) + '" r="3.4" fill="' + qCol + '"/>');
          out.push('<text x="' + (b.x + 15.5).toFixed(1) + '" y="' + (b.y + 14.3).toFixed(1) + '" fill="' + T.fg + '" font-size="11" font-weight="800">' + esc(r.ticker) + '</text>');
          out.push('</g>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-rrg").innerHTML = out.join("");

        // Chips aligned with active preset filter + distinct color border
        var chipHtml = filtered.map(function (r, idx) {{
          var act = state.focusedTicker === r.ticker ? " active" : "";
          var c = tickerColor(r, idx);
          return '<button type="button" class="tk-chip' + act + '" data-tk="' + esc(r.ticker) + '" style="border-left:4px solid ' + c + '"><span style="display:inline-block;width:7px;height:7px;border-radius:50%;background:' + Q_COL[r.quadrant] + ';margin-right:4px;"></span>' + esc(r.ticker) + ' <span style="opacity:0.75">' + r.rs_ratio + '</span></button>';
        }}).join("");
        document.getElementById("ticker-chips").innerHTML = chipHtml;

        // Side quadrant summary cards (always show full market quadrant breakdown)
        var qOrder = ["Leading", "Improving", "Weakening", "Lagging"];
        var qDesc = {{
          Leading: "Dẫn dắt · Giữ chủ lực",
          Improving: "Cải thiện · Thăm dò",
          Weakening: "Suy yếu · Hạ 1/2",
          Lagging: "Tụt hậu · Đứng ngoài"
        }};
        document.getElementById("quad-side-cards").innerHTML = qOrder.map(function (q) {{
          var items = rows.filter(function (x) {{ return x.quadrant === q; }}).sort(function (a, b) {{ return (b.rs_ratio + b.rs_momentum) - (a.rs_ratio + a.rs_momentum); }});
          var pills = items.length ? items.map(function (x) {{
            return '<span class="mini-item" data-tk="' + esc(x.ticker) + '">' + esc(x.ticker) + ' (' + (x.ret_4w >= 0 ? "+" : "") + fmtNum(x.ret_4w, 1) + '%)</span>';
          }}).join("") : '<span style="font-size:12px;color:var(--muted);">Không có mã nào</span>';
          return '<div class="quad-summary" style="border-left:3px solid ' + Q_COL[q] + '"><h4><span>' + qDesc[q] + '</span><span class="q-pill q-' + q + '">' + items.length + '</span></h4><div class="mini-list">' + pills + '</div></div>';
        }}).join("");

        updateLiveBanner(state.focusedTicker);
        bindSVGInteractions();
      }}

      function bindSVGInteractions() {{
        var tipEl = document.getElementById("tooltip");
        var bgRect = document.getElementById("rrg-bg-rect");
        if (bgRect) {{
          bgRect.addEventListener("click", function () {{
            if (state.focusedTicker) {{
              state.focusedTicker = null;
              renderRRG();
            }}
          }});
        }}
        document.querySelectorAll(".interactive-node").forEach(function (el) {{
          el.addEventListener("mouseenter", function () {{
            var tk = el.getAttribute("data-tk");
            applySpotlight(tk);
          }});
          el.addEventListener("mousemove", function (ev) {{
            tipEl.style.display = "block";
            tipEl.textContent = el.getAttribute("data-tip") || "";
            tipEl.style.left = Math.min(window.innerWidth - 360, ev.clientX + 14) + "px";
            tipEl.style.top = Math.min(window.innerHeight - 120, ev.clientY + 14) + "px";
          }});
          el.addEventListener("mouseleave", function () {{
            tipEl.style.display = "none";
            applySpotlight(null);
          }});
          el.addEventListener("click", function (ev) {{
            ev.stopPropagation();
            var tk = el.getAttribute("data-tk");
            state.focusedTicker = (state.focusedTicker === tk) ? null : tk;
            renderRRG();
          }});
        }});
        document.querySelectorAll("#ticker-chips .tk-chip, #quad-side-cards .mini-item").forEach(function (el) {{
          el.addEventListener("mouseenter", function () {{
            applySpotlight(el.getAttribute("data-tk"));
          }});
          el.addEventListener("mouseleave", function () {{
            applySpotlight(null);
          }});
          el.addEventListener("click", function () {{
            var tk = el.getAttribute("data-tk");
            state.focusedTicker = (state.focusedTicker === tk) ? null : tk;
            renderRRG();
          }});
        }});
      }}

      function renderAllocator() {{
        var nav = Math.max(1000, parseFloat(document.getElementById("alloc-nav-input").value) || 100000);
        var cur = document.getElementById("alloc-cur").value || "USD";
        var mode = document.getElementById("alloc-mode").value || "auto";

        var w = RRG.regime.tier_weights;
        var t1Pct = w.tier1_pct, t2Pct = w.tier2_pct, t3Pct = w.tier3_pct;
        if (mode === "conservative") {{ t1Pct = 25; t2Pct = 15; t3Pct = 60; }}
        else if (mode === "balanced") {{ t1Pct = 50; t2Pct = 25; t3Pct = 25; }}
        else if (mode === "aggressive") {{ t1Pct = 55; t2Pct = 30; t3Pct = 15; }}

        var rows = currentRows();
        var candidatesT1 = rows.filter(function (r) {{ return (r.quadrant === "Leading" || r.quadrant === "Improving") && r.ticker !== "GLD"; }});
        candidatesT1.sort(function (a, b) {{
          var qa = a.quadrant === "Leading" ? 1 : 0;
          var qb = b.quadrant === "Leading" ? 1 : 0;
          if (qa !== qb) return qb - qa;
          return (b.rs_ratio + b.rs_momentum) - (a.rs_ratio + a.rs_momentum);
        }});
        var topT1 = candidatesT1.slice(0, 4);

        var t1Money = nav * (t1Pct / 100.0);
        var t2Money = nav * (t2Pct / 100.0);
        var t3Money = nav * (t3Pct / 100.0);

        // Tier 1 HTML
        var t1Html = topT1.length ? topT1.map(function (r) {{
          var slotMoney = t1Money / topT1.length;
          var linkHtml = r.slug ? ' <a href="../' + esc(r.slug) + '/index.html">(BCTC)</a>' : "";
          return '<div class="tier-row"><div><strong>' + esc(r.ticker) + '</strong>' + linkHtml + ' <span class="q-pill q-' + r.quadrant + '">' + r.quadrant + '</span><div style="color:var(--muted);font-size:11.5px;">' + esc(r.name) + ' · SL -5%: ' + r.stop_5pct + ' ' + r.currency + '</div></div><div class="mono" style="text-align:right;"><strong>' + fmtNum(slotMoney, 0) + ' ' + esc(cur) + '</strong><div style="font-size:11px;color:var(--muted);">' + fmtNum(t1Pct / topT1.length, 1) + '% NAV</div></div></div>';
        }}).join("") : '<div style="font-size:12.5px;color:var(--muted);padding-top:8px;">Không có ETF/Mã Leading hoặc Improving tấn công; khuyến nghị giữ tiền mặt ở Tầng 3.</div>';

        // Tier 2 Leaders HTML
        var t2Items = [];
        if (state.market === "us") {{
          var seenSym = {{}};
          topT1.forEach(function (etf) {{
            var picks = RRG.tier2_leaders[etf.ticker] || [];
            picks.slice(0, 2).forEach(function (st) {{
              if (!seenSym[st.symbol] && t2Items.length < 4) {{
                seenSym[st.symbol] = true;
                t2Items.push({{ stock: st, parent: etf.ticker }});
              }}
            }});
          }});
        }} else {{
          topT1.forEach(function (nr) {{
            if (nr.slug && t2Items.length < 4) {{
              t2Items.push({{
                stock: {{
                  symbol: nr.ticker, slug: nr.slug, name: nr.name,
                  score_avg: nr.lib_score || "N/A", ev_upside: nr.lib_ev_upside || 0,
                  price: nr.price, currency: nr.currency, stop_75pct: nr.stop_75pct
                }},
                parent: "^OMX"
              }});
            }}
          }});
        }}

        var t2Html = t2Items.length ? t2Items.map(function (it) {{
          var st = it.stock;
          var slotMoney = t2Money / t2Items.length;
          return '<div class="tier-row"><div><a href="../' + esc(st.slug) + '/index.html">' + esc(st.symbol) + '</a> <span style="font-size:11px;color:var(--muted);">(' + esc(it.parent) + ')</span><div style="font-size:11.5px;color:var(--muted);">8HT: <strong>' + esc(st.score_avg) + '/10</strong> · EV: ' + fmtSigned(st.ev_upside) + ' · SL -7,5%: ' + st.stop_75pct + ' ' + st.currency + '</div></div><div class="mono" style="text-align:right;"><strong>' + fmtNum(slotMoney, 0) + ' ' + esc(cur) + '</strong><div style="font-size:11px;color:var(--muted);">' + fmtNum(t2Pct / t2Items.length, 1) + '% NAV</div></div></div>';
        }}).join("") : '<div style="font-size:12.5px;color:var(--muted);padding-top:8px;">Chưa có mã Tầng 2 phù hợp trong nhóm dẫn dắt hiện tại.</div>';

        // Tier 3 Cash/Gold HTML
        var gldRow = RRG.us.find(function (x) {{ return x.ticker === "GLD"; }});
        var gldShare = (gldRow && gldRow.quadrant === "Leading") ? 0.35 : 0.20;
        var sgovMoney = t3Money * (1 - gldShare);
        var gldMoney = t3Money * gldShare;
        var t3Html = '<div class="tier-row"><div><strong>SGOV</strong> (T-Bills Tiền mặt Mỹ)<div style="font-size:11.5px;color:var(--muted);">Thanh khoản chờ giải ngân / Đệm phòng thủ</div></div><div class="mono" style="text-align:right;"><strong>' + fmtNum(sgovMoney, 0) + ' ' + esc(cur) + '</strong><div style="font-size:11px;color:var(--muted);">' + fmtNum(t3Pct * (1 - gldShare), 1) + '% NAV</div></div></div>'
          + '<div class="tier-row"><div><strong>GLD</strong> (Vàng phòng hộ)<div style="font-size:11.5px;color:var(--muted);">Góc hiện tại: ' + (gldRow ? gldRow.quadrant : "N/A") + ' · Stop -5%: ' + (gldRow ? gldRow.stop_5pct : "N/A") + ' USD</div></div><div class="mono" style="text-align:right;"><strong>' + fmtNum(gldMoney, 0) + ' ' + esc(cur) + '</strong><div style="font-size:11px;color:var(--muted);">' + fmtNum(t3Pct * gldShare, 1) + '% NAV</div></div></div>';

        document.getElementById("alloc-cards").innerHTML =
          '<div class="tier-card" style="border-top:3px solid #10b981;"><h3><span>Tầng 1: Core Sector ETFs</span><span class="pos mono">' + t1Pct + '% (' + fmtNum(t1Money, 0) + ' ' + esc(cur) + ')</span></h3>' + t1Html + '</div>'
          + '<div class="tier-card" style="border-top:3px solid #38bdf8;"><h3><span>Tầng 2: Cổ phiếu Dẫn dắt 8HT</span><span class="info mono">' + t2Pct + '% (' + fmtNum(t2Money, 0) + ' ' + esc(cur) + ')</span></h3>' + t2Html + '</div>'
          + '<div class="tier-card" style="border-top:3px solid #f59e0b;"><h3><span>Tầng 3: Tiền mặt &amp; Vàng</span><span class="warn mono">' + t3Pct + '% (' + fmtNum(t3Money, 0) + ' ' + esc(cur) + ')</span></h3>' + t3Html + '</div>';
      }}

      function renderTable() {{
        var q = state.search.trim().toLowerCase();
        var rows = currentRows().filter(function (r) {{
          if (state.quadFilter !== "all" && r.quadrant !== state.quadFilter) return false;
          if (q && (r.ticker + " " + r.name + " " + r.quadrant + " " + r.signal).toLowerCase().indexOf(q) === -1) return false;
          return true;
        }});
        rows.sort(function (a, b) {{
          var k = state.sortKey;
          var va = a[k], vb = b[k];
          if (typeof va === "string") return state.sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
          va = (va == null ? -9999 : Number(va));
          vb = (vb == null ? -9999 : Number(vb));
          return state.sortAsc ? (va - vb) : (vb - va);
        }});

        document.getElementById("rrg-table-body").innerHTML = rows.map(function (r) {{
          var tkHtml = r.slug ? '<a href="../' + esc(r.slug) + '/index.html" style="color:var(--primary);font-weight:800;text-decoration:none;">' + esc(r.ticker) + '</a>' : '<strong>' + esc(r.ticker) + '</strong>';
          var trendHtml = '<span class="' + (r.above_ema20 ? "pos" : "neg") + '">' + (r.above_ema20 ? "Trên" : "Dưới") + ' E20</span> / <span class="' + (r.above_sma50 ? "pos" : "neg") + '">' + (r.above_sma50 ? "Trên" : "Dưới") + ' S50</span>';
          return '<tr>'
            + '<td class="mono">' + tkHtml + '</td>'
            + '<td>' + esc(r.name) + '</td>'
            + '<td class="mono">' + fmtNum(r.price, 2) + ' ' + esc(r.currency) + '</td>'
            + '<td class="mono ' + ((r.ret_1w || 0) >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.ret_1w) + '</td>'
            + '<td class="mono ' + ((r.ret_4w || 0) >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.ret_4w) + '</td>'
            + '<td class="mono ' + ((r.ret_12w || 0) >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.ret_12w) + '</td>'
            + '<td class="mono ' + ((r.alpha_4w || 0) >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.alpha_4w) + '</td>'
            + '<td class="mono"><strong>' + fmtNum(r.rs_ratio, 2) + '</strong></td>'
            + '<td class="mono"><strong>' + fmtNum(r.rs_momentum, 2) + '</strong></td>'
            + '<td style="font-size:12px;">' + trendHtml + '</td>'
            + '<td class="mono" style="font-size:12px;">' + fmtNum(r.stop_5pct, 2) + ' / ' + fmtNum(r.stop_atr15, 2) + '</td>'
            + '<td><span class="q-pill q-' + r.quadrant + '">' + esc(r.quadrant) + '</span> <span style="font-size:11.5px;color:var(--muted);">' + esc(r.signal) + '</span></td>'
            + '<td style="font-size:12px;">' + esc(r.action) + '</td>'
            + '</tr>';
        }}).join("");
      }}

      function stopWeekPlay() {{
        if (state.playTimer) {{
          clearInterval(state.playTimer);
          state.playTimer = null;
        }}
        var pb = document.getElementById("btn-week-play");
        if (pb) pb.textContent = "Phát xoay";
      }}

      function applyWeekBack(wb) {{
        var maxIdx = Math.max(0, getWeekDates().length - 1);
        state.weekBack = Math.max(0, Math.min(maxIdx, wb));
        syncWeekControls();
        renderRRG();
        renderAllocator();
        renderTable();
      }}

      // Controls bindings
      document.querySelectorAll(".seg-btn[data-mkt]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          stopWeekPlay();
          document.querySelectorAll(".seg-btn[data-mkt]").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.market = b.getAttribute("data-mkt");
          state.focusedTicker = null;
          state.weekBack = 0;
          if (state.market === "nordic" && (state.preset === "sectors11" || state.preset === "thematic")) {{
            state.preset = "all";
            document.getElementById("sel-preset").value = "all";
          }} else if (state.market === "us" && state.preset === "all") {{
            state.preset = "sectors11";
            document.getElementById("sel-preset").value = "sectors11";
          }}
          syncWeekControls();
          renderRRG();
          renderAllocator();
          renderTable();
        }});
      }});
      document.getElementById("sel-preset").addEventListener("change", function (e) {{
        state.preset = e.target.value || "sectors11";
        state.focusedTicker = null;
        renderRRG();
      }});
      document.getElementById("sel-trail").addEventListener("change", function (e) {{
        var tv = parseInt(e.target.value, 10);
        state.trailLen = isNaN(tv) ? 4 : tv;
        renderRRG();
      }});
      document.getElementById("sel-quad").addEventListener("change", function (e) {{
        state.quadFilter = e.target.value || "all";
        renderRRG();
        renderTable();
      }});
      document.getElementById("btn-reset-hl").addEventListener("click", function () {{
        stopWeekPlay();
        state.focusedTicker = null;
        state.hoveredTicker = null;
        state.quadFilter = "all";
        state.weekBack = 0;
        document.getElementById("sel-quad").value = "all";
        syncWeekControls();
        renderRRG();
        renderAllocator();
        renderTable();
      }});
      document.getElementById("rng-week").addEventListener("input", function (e) {{
        stopWeekPlay();
        var maxIdx = Math.max(0, getWeekDates().length - 1);
        var val = parseInt(e.target.value, 10);
        applyWeekBack(isNaN(val) ? 0 : (maxIdx - val));
      }});
      document.getElementById("btn-week-prev").addEventListener("click", function () {{
        stopWeekPlay();
        applyWeekBack(state.weekBack + 1);
      }});
      document.getElementById("btn-week-next").addEventListener("click", function () {{
        stopWeekPlay();
        applyWeekBack(state.weekBack - 1);
      }});
      document.getElementById("btn-week-latest").addEventListener("click", function () {{
        stopWeekPlay();
        applyWeekBack(0);
      }});
      document.getElementById("btn-week-play").addEventListener("click", function () {{
        if (state.playTimer) {{
          stopWeekPlay();
          return;
        }}
        var dates = getWeekDates();
        var maxIdx = Math.max(0, dates.length - 1);
        if (maxIdx <= 0) return;
        if (state.weekBack === 0) {{
          applyWeekBack(Math.min(12, maxIdx));
        }}
        var pb = document.getElementById("btn-week-play");
        if (pb) pb.textContent = "Tạm dừng";
        state.playTimer = setInterval(function () {{
          if (state.weekBack <= 0) {{
            stopWeekPlay();
            return;
          }}
          applyWeekBack(state.weekBack - 1);
        }}, 650);
      }});
      document.getElementById("alloc-nav-input").addEventListener("input", renderAllocator);
      document.getElementById("alloc-cur").addEventListener("change", renderAllocator);
      document.getElementById("alloc-mode").addEventListener("change", renderAllocator);
      document.getElementById("tbl-search").addEventListener("input", function (e) {{
        state.search = e.target.value || "";
        renderTable();
      }});
      document.querySelectorAll("th[data-sort]").forEach(function (th) {{
        th.addEventListener("click", function () {{
          var k = th.getAttribute("data-sort");
          if (state.sortKey === k) state.sortAsc = !state.sortAsc;
          else {{ state.sortKey = k; state.sortAsc = false; }}
          renderTable();
        }});
      }});

      window.exportSVG = function (svgId, filename) {{
        var svg = document.getElementById(svgId);
        if (!svg) return;
        var xml = new XMLSerializer().serializeToString(svg);
        var blob = new Blob([xml], {{ type: "image/svg+xml;charset=utf-8" }});
        var a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        a.click();
      }};
      window.exportPNG = function (svgId, filename) {{
        var svg = document.getElementById(svgId);
        if (!svg) return;
        var vb = svg.viewBox.baseVal;
        var w = (vb && vb.width ? vb.width : 880) * 2;
        var h = (vb && vb.height ? vb.height : 590) * 2;
        var xml = new XMLSerializer().serializeToString(svg);
        var img = new Image();
        img.onload = function () {{
          var canvas = document.createElement("canvas");
          canvas.width = w; canvas.height = h;
          var ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, w, h);
          var a = document.createElement("a");
          a.href = canvas.toDataURL("image/png");
          a.download = filename;
          a.click();
        }};
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(xml);
      }};

      syncWeekControls();
      renderRRG();
      renderAllocator();
      renderTable();

      (function initWeeklySync() {{
        var badge = document.getElementById("auto-sync-badge");
        var btn = document.getElementById("btn-manual-refresh");
        var isHttp = window.location.protocol === "http:" || window.location.protocol === "https:";
        var lastStamp = (RRG && (RRG.generated_utc || RRG.scan_date_cet)) || "";

        function reloadFresh() {{
          var u = new URL(window.location.href);
          u.searchParams.set("t", String(Date.now()));
          window.location.replace(u.toString());
        }}

        if (!isHttp && badge) {{
          badge.textContent = "Cập nhật tuần (Local)";
        }} else if (badge) {{
          badge.textContent = "Cập nhật tuần: T7 08:00 CET";
        }}

        if (btn) {{
          btn.addEventListener("click", function () {{
            if (!isHttp) {{
              window.location.reload();
              return;
            }}
            btn.disabled = true;
            btn.textContent = "Đang tải...";
            fetch("../data/rrg_latest.json?t=" + Date.now(), {{ cache: "no-store" }})
              .then(function (r) {{ return r.ok ? r.json() : null; }})
              .then(function (d) {{
                var remoteStamp = d ? (d.generated_utc || d.scan_date_cet || "") : "";
                if (remoteStamp && lastStamp && remoteStamp !== lastStamp) {{
                  reloadFresh();
                  return;
                }}
                reloadFresh();
              }})
              .catch(function () {{
                reloadFresh();
              }});
          }});
        }}
      }})();
    }})();
  </script>
  <!-- CHATBOT_WIDGET_START -->
  <div id="tvcp-chat-root" data-root=".."></div>
  <script src="../assets/chatbot.js"></script>
  <!-- CHATBOT_WIDGET_END -->
</body>
</html>
"""
    html_clean = sanitize(html_doc)
    OUT_HTML.write_text(html_clean, encoding="utf-8")


def main():
    all_yf_tickers = sorted({
        *(x["ticker"] for x in US_UNIVERSE),
        *(x["ticker"] for x in NORDIC_UNIVERSE),
        "SPY", "^OMX", "SGOV",
    })
    raw_df = yf.download(all_yf_tickers, period="2y", interval="1wk", progress=False, auto_adjust=True)
    close_df = raw_df["Close"]
    high_df = raw_df["High"] if "High" in raw_df else None
    low_df = raw_df["Low"] if "Low" in raw_df else None

    now_cet = datetime.now(CET_TZ)
    scan_date_iso = now_cet.strftime("%Y-%m-%d")
    scan_date_cet = now_cet.strftime("%d/%m/%Y %H:%M CET")

    us_rows, spy_meta = analyze_universe(US_UNIVERSE, "SPY", "US", close_df, high_df, low_df, scan_date_iso)
    nordic_rows, omx_meta = analyze_universe(NORDIC_UNIVERSE, "^OMX", "Nordic", close_df, high_df, low_df, scan_date_iso)

    sgov_s = close_df["SGOV"].dropna() if "SGOV" in close_df.columns else pd.Series(dtype=float)
    if sgov_s.empty:
        try:
            sgov_hist = yf.Ticker("SGOV").history(period="2y", interval="1wk", auto_adjust=True)
            if not sgov_hist.empty and "Close" in sgov_hist:
                sgov_s = sgov_hist["Close"].dropna()
        except Exception:
            pass
    cash_bench = {
        "ticker": "SGOV",
        "price": round(float(sgov_s.iloc[-1]), 2) if not sgov_s.empty else 100.40,
        "ret_12w": pct_ret(sgov_s, 12) if len(sgov_s) > 12 else 0.0,
    }

    tier2_map = load_tier2_library_leaders(us_rows, nordic_rows)
    regime = detect_market_regime(us_rows, spy_meta)

    payload = sanitize({
        "scan_date_iso": scan_date_iso,
        "scan_date_cet": scan_date_cet,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "benchmarks": {"SPY": spy_meta, "^OMX": omx_meta},
        "cash_benchmark": cash_bench,
        "regime": regime,
        "us": us_rows,
        "nordic": nordic_rows,
        "tier2_leaders": tier2_map,
    })

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_csv(us_rows + nordic_rows)
    render_html(payload)

    disc_res = send_discord_summary(payload)
    gs_res = sync_google_sheets(payload)
    print(f"RRG_BUILT us={len(us_rows)} nordic={len(nordic_rows)} regime={regime['mode']} discord='{disc_res}' gsheets='{gs_res}'")


if __name__ == "__main__":
    main()
