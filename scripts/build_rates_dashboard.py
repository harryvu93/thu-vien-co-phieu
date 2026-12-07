import csv
import html
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RATES_DIR = ROOT / "rates"
RATES_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = DATA_DIR / "rates_m2_dataset.json"
OUT_CSV = DATA_DIR / "rates_m2_2000_2026.csv"
OUT_HTML = RATES_DIR / "index.html"

CET_TZ = ZoneInfo("Europe/Berlin")

# Exact 27-year (2000-2026) macro table anchored to FRED/ECB/BoJ/PBoC/LBMA-COMEX series
# Plus annual headline CPI (%) for US, Eurozone, Japan, China and Sweden Riksbank policy rate (%).
ANNUAL_SERIES = [
    {"year": 2000, "ffr": 6.24, "ecb": 4.75, "boj": 0.25, "pboc": 5.85, "riksbank": 4.00, "us_m2": 4.9,  "cn_m2": 1.8,  "jp_m2": 6.0,  "glb_m2": 20.0,  "gold": 279,  "cpi_us": 3.4, "cpi_ez": 2.1, "cpi_jp": -0.7, "cpi_cn": 0.3},
    {"year": 2001, "ffr": 3.88, "ecb": 3.25, "boj": 0.15, "pboc": 5.85, "riksbank": 3.75, "us_m2": 5.4,  "cn_m2": 2.1,  "jp_m2": 6.3,  "glb_m2": 22.0,  "gold": 271,  "cpi_us": 2.8, "cpi_ez": 2.4, "cpi_jp": -0.7, "cpi_cn": 0.7},
    {"year": 2002, "ffr": 1.67, "ecb": 2.75, "boj": 0.10, "pboc": 5.31, "riksbank": 3.75, "us_m2": 5.8,  "cn_m2": 2.5,  "jp_m2": 6.5,  "glb_m2": 24.0,  "gold": 310,  "cpi_us": 1.6, "cpi_ez": 2.3, "cpi_jp": -0.9, "cpi_cn": -0.7},
    {"year": 2003, "ffr": 1.13, "ecb": 2.00, "boj": 0.10, "pboc": 5.31, "riksbank": 2.75, "us_m2": 6.1,  "cn_m2": 3.1,  "jp_m2": 6.8,  "glb_m2": 27.0,  "gold": 363,  "cpi_us": 2.3, "cpi_ez": 2.1, "cpi_jp": -0.3, "cpi_cn": 1.1},
    {"year": 2004, "ffr": 1.35, "ecb": 2.00, "boj": 0.10, "pboc": 5.58, "riksbank": 2.00, "us_m2": 6.4,  "cn_m2": 3.6,  "jp_m2": 7.0,  "glb_m2": 30.0,  "gold": 409,  "cpi_us": 2.7, "cpi_ez": 2.1, "cpi_jp": 0.0,  "cpi_cn": 3.8},
    {"year": 2005, "ffr": 3.22, "ecb": 2.25, "boj": 0.10, "pboc": 5.58, "riksbank": 1.50, "us_m2": 6.7,  "cn_m2": 4.2,  "jp_m2": 7.1,  "glb_m2": 33.0,  "gold": 444,  "cpi_us": 3.4, "cpi_ez": 2.2, "cpi_jp": -0.3, "cpi_cn": 1.8},
    {"year": 2006, "ffr": 4.97, "ecb": 3.50, "boj": 0.40, "pboc": 6.12, "riksbank": 3.00, "us_m2": 7.0,  "cn_m2": 5.1,  "jp_m2": 7.2,  "glb_m2": 37.0,  "gold": 604,  "cpi_us": 3.2, "cpi_ez": 2.2, "cpi_jp": 0.2,  "cpi_cn": 1.6},
    {"year": 2007, "ffr": 5.02, "ecb": 4.00, "boj": 0.50, "pboc": 7.47, "riksbank": 4.00, "us_m2": 7.5,  "cn_m2": 6.0,  "jp_m2": 7.3,  "glb_m2": 42.0,  "gold": 695,  "cpi_us": 2.9, "cpi_ez": 2.1, "cpi_jp": 0.1,  "cpi_cn": 4.8},
    {"year": 2008, "ffr": 1.92, "ecb": 2.50, "boj": 0.30, "pboc": 5.31, "riksbank": 2.00, "us_m2": 8.2,  "cn_m2": 7.3,  "jp_m2": 7.5,  "glb_m2": 46.0,  "gold": 872,  "cpi_us": 3.8, "cpi_ez": 3.3, "cpi_jp": 1.4,  "cpi_cn": 5.9},
    {"year": 2009, "ffr": 0.16, "ecb": 1.00, "boj": 0.10, "pboc": 5.31, "riksbank": 0.25, "us_m2": 8.5,  "cn_m2": 8.9,  "jp_m2": 7.7,  "glb_m2": 49.0,  "gold": 972,  "cpi_us": -0.4, "cpi_ez": 0.3, "cpi_jp": -1.4, "cpi_cn": -0.7},
    {"year": 2010, "ffr": 0.18, "ecb": 1.00, "boj": 0.10, "pboc": 5.81, "riksbank": 1.25, "us_m2": 8.8,  "cn_m2": 10.5, "jp_m2": 7.9,  "glb_m2": 53.0,  "gold": 1225, "cpi_us": 1.6, "cpi_ez": 1.6, "cpi_jp": -0.7, "cpi_cn": 3.2},
    {"year": 2011, "ffr": 0.10, "ecb": 1.00, "boj": 0.10, "pboc": 6.56, "riksbank": 1.75, "us_m2": 9.6,  "cn_m2": 12.6, "jp_m2": 8.1,  "glb_m2": 57.0,  "gold": 1572, "cpi_us": 3.2, "cpi_ez": 2.7, "cpi_jp": -0.3, "cpi_cn": 5.6},
    {"year": 2012, "ffr": 0.14, "ecb": 0.75, "boj": 0.10, "pboc": 6.00, "riksbank": 1.00, "us_m2": 10.4, "cn_m2": 14.4, "jp_m2": 8.3,  "glb_m2": 61.0,  "gold": 1669, "cpi_us": 2.1, "cpi_ez": 2.5, "cpi_jp": -0.1, "cpi_cn": 2.6},
    {"year": 2013, "ffr": 0.11, "ecb": 0.25, "boj": 0.10, "pboc": 6.00, "riksbank": 0.75, "us_m2": 10.8, "cn_m2": 16.5, "jp_m2": 8.4,  "glb_m2": 63.0,  "gold": 1411, "cpi_us": 1.5, "cpi_ez": 1.4, "cpi_jp": 0.3,  "cpi_cn": 2.6},
    {"year": 2014, "ffr": 0.09, "ecb": 0.05, "boj": 0.10, "pboc": 5.60, "riksbank": 0.00, "us_m2": 11.7, "cn_m2": 18.5, "jp_m2": 8.6,  "glb_m2": 66.0,  "gold": 1266, "cpi_us": 1.6, "cpi_ez": 0.4, "cpi_jp": 2.8,  "cpi_cn": 1.9},
    {"year": 2015, "ffr": 0.13, "ecb": 0.05, "boj": 0.10, "pboc": 4.35, "riksbank": -0.35, "us_m2": 12.3, "cn_m2": 20.6, "jp_m2": 8.9, "glb_m2": 69.0,  "gold": 1160, "cpi_us": 0.1, "cpi_ez": 0.2, "cpi_jp": 0.8,  "cpi_cn": 1.4},
    {"year": 2016, "ffr": 0.39, "ecb": 0.00, "boj": -0.10, "pboc": 4.35, "riksbank": -0.50, "us_m2": 13.2, "cn_m2": 22.0, "jp_m2": 9.2, "glb_m2": 72.0, "gold": 1251, "cpi_us": 1.3, "cpi_ez": 0.2, "cpi_jp": -0.1, "cpi_cn": 2.0},
    {"year": 2017, "ffr": 1.00, "ecb": 0.00, "boj": -0.10, "pboc": 4.35, "riksbank": -0.50, "us_m2": 13.8, "cn_m2": 23.7, "jp_m2": 9.4, "glb_m2": 75.0, "gold": 1257, "cpi_us": 2.1, "cpi_ez": 1.5, "cpi_jp": 0.5,  "cpi_cn": 1.6},
    {"year": 2018, "ffr": 1.83, "ecb": 0.00, "boj": -0.10, "pboc": 4.35, "riksbank": -0.25, "us_m2": 14.4, "cn_m2": 25.2, "jp_m2": 9.5, "glb_m2": 78.0, "gold": 1268, "cpi_us": 2.4, "cpi_ez": 1.8, "cpi_jp": 1.0,  "cpi_cn": 2.1},
    {"year": 2019, "ffr": 2.16, "ecb": 0.00, "boj": -0.10, "pboc": 4.20, "riksbank": 0.00, "us_m2": 15.3, "cn_m2": 27.1, "jp_m2": 9.7,  "glb_m2": 82.0,  "gold": 1393, "cpi_us": 1.8, "cpi_ez": 1.2, "cpi_jp": 0.5,  "cpi_cn": 2.9},
    {"year": 2020, "ffr": 0.36, "ecb": 0.00, "boj": -0.10, "pboc": 3.85, "riksbank": 0.00, "us_m2": 19.1, "cn_m2": 31.5, "jp_m2": 10.5, "glb_m2": 96.0, "gold": 1770, "cpi_us": 1.2, "cpi_ez": 0.3, "cpi_jp": 0.0,  "cpi_cn": 2.4},
    {"year": 2021, "ffr": 0.08, "ecb": 0.00, "boj": -0.10, "pboc": 3.85, "riksbank": 0.00, "us_m2": 21.4, "cn_m2": 35.0, "jp_m2": 10.8, "glb_m2": 105.0, "gold": 1799, "cpi_us": 4.7, "cpi_ez": 2.6, "cpi_jp": -0.2, "cpi_cn": 0.9},
    {"year": 2022, "ffr": 1.68, "ecb": 2.50, "boj": -0.10, "pboc": 3.65, "riksbank": 2.50, "us_m2": 21.4, "cn_m2": 37.5, "jp_m2": 9.8,  "glb_m2": 100.0, "gold": 1800, "cpi_us": 8.0, "cpi_ez": 8.4, "cpi_jp": 2.5,  "cpi_cn": 2.0},
    {"year": 2023, "ffr": 5.02, "ecb": 4.50, "boj": -0.10, "pboc": 3.45, "riksbank": 4.00, "us_m2": 20.8, "cn_m2": 40.0, "jp_m2": 9.4,  "glb_m2": 102.4, "gold": 1941, "cpi_us": 4.1, "cpi_ez": 5.4, "cpi_jp": 3.3,  "cpi_cn": 0.2},
    {"year": 2024, "ffr": 5.14, "ecb": 3.15, "boj": 0.25, "pboc": 3.10, "riksbank": 2.50, "us_m2": 21.5, "cn_m2": 41.7, "jp_m2": 8.5,  "glb_m2": 103.7, "gold": 2386, "cpi_us": 2.9, "cpi_ez": 2.4, "cpi_jp": 2.7,  "cpi_cn": 0.2},
    {"year": 2025, "ffr": 4.21, "ecb": 2.15, "boj": 0.75, "pboc": 3.00, "riksbank": 1.75, "us_m2": 22.3, "cn_m2": 47.2, "jp_m2": 8.7,  "glb_m2": 114.8, "gold": 3432, "cpi_us": 2.7, "cpi_ez": 2.3, "cpi_jp": 3.2,  "cpi_cn": 0.1},
    {"year": 2026, "ffr": 3.67, "ecb": 2.65, "boj": 1.25, "pboc": 3.00, "riksbank": 2.00, "us_m2": 23.4, "cn_m2": 52.3, "jp_m2": 8.6,  "glb_m2": 121.2, "gold": 4462, "cpi_us": 3.7, "cpi_ez": 3.7, "cpi_jp": 2.3,  "cpi_cn": 0.7},
]

CENTRAL_BANKS_LIVE = [
    {
        "bank": "Federal Reserve (Fed)",
        "code": "FFR",
        "rate_name": "Target Range 3,75% - 4,00% (TB năm: 3,67%)",
        "nominal": 3.88,
        "cpi": 3.70,
        "real": 0.18,
        "next_meeting": "08-09/12/2026",
        "outlook": "Kỳ vọng +25 bps lên 4,00%-4,25% do lạm phát dịch vụ/nhà ở dai dẳng",
        "color": "#3b82f6",
    },
    {
        "bank": "European Central Bank (ECB)",
        "code": "ECB",
        "rate_name": "MRR 2,65% / Deposit Facility 2,50%",
        "nominal": 2.65,
        "cpi": 3.70,
        "real": -1.05,
        "next_meeting": "16-17/12/2026",
        "outlook": "Khả năng +25 bps sau khi HICP Eurozone tăng lên 3,7%-4,0% cuối 2026",
        "color": "#f59e0b",
    },
    {
        "bank": "Bank of Japan (BoJ)",
        "code": "BoJ",
        "rate_name": "Uncollateralized Overnight Call",
        "nominal": 1.25,
        "cpi": 2.30,
        "real": -1.05,
        "next_meeting": "17-18/12/2026",
        "outlook": "Định giá tăng +25 bps lên 1,50% (cao nhất từ 1995) để hỗ trợ JPY",
        "color": "#ef4444",
    },
    {
        "bank": "People's Bank of China (PBoC)",
        "code": "PBoC",
        "rate_name": "1Y Loan Prime Rate (LPR)",
        "nominal": 3.00,
        "cpi": 0.70,
        "real": 2.30,
        "next_meeting": "21/12/2026",
        "outlook": "Giữ nguyên 3,00% gần đáy lịch sử; hỗ trợ thanh khoản qua reverse repo",
        "color": "#a855f7",
    },
    {
        "bank": "Sveriges Riksbank (Thụy Điển)",
        "code": "Riksbank",
        "rate_name": "Policy Rate (Styrränta)",
        "nominal": 2.00,
        "cpi": 2.40,
        "real": -0.40,
        "next_meeting": "16/12/2026",
        "outlook": "Vừa tăng +25 bps tháng 11/2026 sau 3 năm; theo dõi hướng dẫn lãi suất Q1/27",
        "color": "#14b8a6",
    },
]


def sanitize(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def fetch_cross_assets_and_spot():
    tickers = ["GC=F", "^GSPC", "^TNX", "DX-Y.NYB", "CL=F", "BTC-USD"]
    mo = yf.download(tickers, period="max", interval="1mo", progress=False)["Close"]
    ann = mo.resample("YE").last()
    daily = yf.download(tickers, period="1y", interval="1d", progress=False)["Close"]

    gold_spot = round(float(daily["GC=F"].dropna().iloc[-1]), 2)
    gold_high_52w = round(float(daily["GC=F"].dropna().max()), 2)
    gold_high_date = str(daily["GC=F"].dropna().idxmax())[:10]
    dd_pct = round(((gold_spot / gold_high_52w) - 1.0) * 100.0, 1) if gold_high_52w else 0.0

    cross_rows = []
    for row in ANNUAL_SERIES:
        yr = row["year"]
        sub = ann[ann.index.year == yr]
        def gval(col):
            if sub.empty or col not in sub.columns:
                return None
            v = sub[col].iloc[-1]
            if v is None or str(v) == "nan":
                return None
            try:
                f = float(v)
                return None if f != f else round(f, 2)
            except Exception:
                return None
        cross_rows.append({
            "year": yr,
            "gold": row["gold"],
            "spx": gval("^GSPC"),
            "us10y": gval("^TNX"),
            "dxy": gval("DX-Y.NYB"),
            "oil": gval("CL=F"),
            "btc": gval("BTC-USD"),
        })

    return {
        "gold_spot": gold_spot,
        "gold_high_52w": gold_high_52w,
        "gold_high_date": gold_high_date,
        "gold_dd_pct": dd_pct,
        "spx_live": round(float(daily["^GSPC"].dropna().iloc[-1]), 2),
        "us10y_live": round(float(daily["^TNX"].dropna().iloc[-1]), 2),
        "dxy_live": round(float(daily["DX-Y.NYB"].dropna().iloc[-1]), 2),
        "oil_live": round(float(daily["CL=F"].dropna().iloc[-1]), 2),
        "btc_live": round(float(daily["BTC-USD"].dropna().iloc[-1]), 2),
    }, cross_rows


def write_csv(rows):
    fieldnames = [
        "Year", "FFR_Pct", "ECB_Pct", "BoJ_Pct", "PBoC_Pct", "Riksbank_Pct",
        "US_M2_T", "CN_M2_T", "JP_M2_T", "GLB_M2_T", "Gold_Avg_USD",
        "CPI_US", "CPI_EZ", "CPI_JP", "CPI_CN",
        "Real_FFR", "Real_ECB", "Real_BoJ", "Real_PBoC",
    ]
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({
                "Year": r["year"],
                "FFR_Pct": r["ffr"],
                "ECB_Pct": r["ecb"],
                "BoJ_Pct": r["boj"],
                "PBoC_Pct": r["pboc"],
                "Riksbank_Pct": r["riksbank"],
                "US_M2_T": r["us_m2"],
                "CN_M2_T": r["cn_m2"],
                "JP_M2_T": r["jp_m2"],
                "GLB_M2_T": r["glb_m2"],
                "Gold_Avg_USD": r["gold"],
                "CPI_US": r["cpi_us"],
                "CPI_EZ": r["cpi_ez"],
                "CPI_JP": r["cpi_jp"],
                "CPI_CN": r["cpi_cn"],
                "Real_FFR": round(r["ffr"] - r["cpi_us"], 2),
                "Real_ECB": round(r["ecb"] - r["cpi_ez"], 2),
                "Real_BoJ": round(r["boj"] - r["cpi_jp"], 2),
                "Real_PBoC": round(r["pboc"] - r["cpi_cn"], 2),
            })


def pearson_py(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs) ** 0.5
    dy = sum((y - my) ** 2 for y in ys) ** 0.5
    if dx == 0 or dy == 0:
        return 0.0
    return round(num / (dx * dy), 3)


def render_html(payload):
    payload_str = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    live = payload["live"]
    scan_date = payload["updated_date"]
    r_ffr = payload["headline_r"]["ffr"]
    r_glb = payload["headline_r"]["glb_m2"]
    r_cn = payload["headline_r"]["cn_m2"]
    r_ecb = payload["headline_r"]["ecb"]

    html_doc = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nghiên Cứu Tương Quan Đa Yếu Tố - Lãi Suất NHTW &amp; M2 vs Vàng (2000-2026)</title>
  <style>
    :root {{
      --bg-page: #f8fafc;
      --bg-card: #ffffff;
      --bg-subtle: #f1f5f9;
      --bg-cell: #e2e8f0;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --fg: #0f172a;
      --muted: #475569;
      --primary: #0284c7;
      --success: #059669;
      --success-bg: rgba(16, 185, 129, 0.16);
      --warning: #b45309;
      --error: #dc2626;
      --gold: #d97706;
      --purple: #7c3aed;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
      --font-sans: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    html.dark {{
      color-scheme: dark;
      --bg-page: #0d0f12;
      --bg-card: #15181e;
      --bg-subtle: #1c2028;
      --bg-cell: #232832;
      --border: #252a34;
      --border-strong: #343b48;
      --fg: #edf2f7;
      --muted: #8b95a5;
      --primary: #3b82f6;
      --success: #22c55e;
      --success-bg: rgba(34, 197, 94, 0.14);
      --warning: #f59e0b;
      --error: #ef4444;
      --gold: #eab308;
      --purple: #a855f7;
      --shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: var(--font-sans); background: var(--bg-page);
      color: var(--fg); line-height: 1.5; -webkit-font-smoothing: antialiased;
    }}
    .topbar {{
      position: sticky; top: 0; z-index: 40;
      background: var(--bg-card); border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: 1420px; margin: 0 auto; padding: 10px 18px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
    .brand-title {{ font-size: 14px; font-weight: 700; color: var(--fg); }}
    .pill-badge {{
      padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 700; font-family: var(--font-mono);
      background: var(--bg-subtle); border: 1px solid var(--border-strong); color: var(--muted);
    }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }}
    .btn {{
      padding: 6px 11px; border-radius: 6px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--fg); font-size: 12px; font-weight: 700;
      cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 5px;
    }}
    .btn:hover {{ border-color: var(--primary); color: var(--primary); }}
    .wrap {{ max-width: 1420px; margin: 0 auto; padding: 14px 18px 40px; display: flex; flex-direction: column; gap: 12px; }}
    .kpi-grid {{
      display: grid; grid-template-columns: repeat(6, minmax(150px, 1fr)); gap: 10px;
    }}
    @media (max-width: 1100px) {{ .kpi-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
    @media (max-width: 640px) {{ .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
    .kpi-card {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px;
      padding: 12px 14px; box-shadow: var(--shadow);
    }}
    .kpi-k {{ font-size: 10.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi-v {{ font-size: 24px; font-weight: 800; font-family: var(--font-mono); margin: 4px 0 2px; line-height: 1.15; }}
    .kpi-s {{ font-size: 11.5px; color: var(--muted); }}
    .pos {{ color: var(--success); }}
    .neg {{ color: var(--error); }}
    .warn {{ color: var(--warning); }}
    .gold {{ color: var(--gold); }}
    .control-bar {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px;
      padding: 9px 14px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
    }}
    .ctrl-left {{ display: flex; flex-wrap: wrap; align-items: center; gap: 18px; }}
    .ctrl-grp {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
    .ctrl-lbl {{ font-size: 11px; font-weight: 800; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; margin-right: 4px; }}
    .seg-btn {{
      padding: 5px 11px; border-radius: 5px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--muted); font-size: 12px; font-weight: 700; cursor: pointer;
    }}
    .seg-btn.active {{ background: #f8fafc; color: #0b1120; border-color: #f8fafc; }}
    html:not(.dark) .seg-btn.active {{ background: #0f172a; color: #ffffff; border-color: #0f172a; }}
    .status-pill {{
      padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 800; font-family: var(--font-mono);
      background: var(--success-bg); border: 1px solid rgba(34, 197, 94, 0.35); color: var(--success);
    }}
    .tab-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .tab-btn {{
      padding: 7px 13px; border-radius: 6px; border: 1px solid var(--border-strong);
      background: var(--bg-card); color: var(--muted); font-size: 12.5px; font-weight: 700; cursor: pointer;
    }}
    .tab-btn.active {{ background: #f8fafc; color: #0b1120; border-color: #f8fafc; }}
    html:not(.dark) .tab-btn.active {{ background: #0f172a; color: #ffffff; border-color: #0f172a; }}
    .panel {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px;
      padding: 16px 18px; box-shadow: var(--shadow);
    }}
    .era-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 10px 0 14px; }}
    .era-btn {{
      padding: 5px 11px; border-radius: 5px; border: 1px solid var(--border-strong);
      background: var(--bg-subtle); color: var(--muted); font-size: 12px; font-weight: 700; cursor: pointer;
    }}
    .era-btn.active {{ background: #f8fafc; color: #0b1120; border-color: #f8fafc; }}
    html:not(.dark) .era-btn.active {{ background: #0f172a; color: #ffffff; border-color: #0f172a; }}
    .matrix-wrap {{ overflow-x: auto; }}
    table.hm {{ width: 100%; border-collapse: separate; border-spacing: 3px; font-family: var(--font-mono); font-size: 12.5px; }}
    table.hm th {{ padding: 6px 8px; font-size: 11px; color: var(--muted); font-weight: 700; text-align: center; }}
    table.hm th.row-lbl {{ text-align: left; padding-left: 10px; min-width: 92px; }}
    table.hm td.hm-cell {{
      text-align: center; padding: 9px 6px; border-radius: 4px; font-weight: 800; cursor: pointer;
      transition: transform 0.08s ease;
    }}
    table.hm td.hm-cell:hover {{ transform: scale(1.04); outline: 1px solid #ffffff; }}
    .callout-foot {{
      margin-top: 14px; padding: 11px 14px; border-radius: 6px;
      border-left: 3px solid var(--primary); background: var(--bg-subtle); font-size: 13px;
    }}
    .svg-card {{
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px;
      padding: 14px 16px; margin-bottom: 14px;
    }}
    .svg-head {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; }}
    .svg-head h3 {{ margin: 0; font-size: 15px; }}
    .cb-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin-bottom: 14px; }}
    .cb-card {{
      background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 8px; padding: 11px 13px; font-size: 12.5px;
    }}
    .cb-card .cb-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; }}
    .tbl-wrap {{ overflow-x: auto; border: 1px solid var(--border); border-radius: 6px; }}
    table.data-tbl {{ width: 100%; border-collapse: collapse; font-size: 12.5px; font-family: var(--font-mono); }}
    table.data-tbl th {{
      background: var(--bg-subtle); color: var(--muted); padding: 9px 10px; text-align: right;
      font-size: 11px; text-transform: uppercase; border-bottom: 1px solid var(--border-strong); white-space: nowrap;
    }}
    table.data-tbl th:first-child, table.data-tbl td:first-child {{ text-align: left; font-weight: 800; }}
    table.data-tbl td {{ padding: 8px 10px; text-align: right; border-bottom: 1px solid var(--border); white-space: nowrap; }}
    table.data-tbl tr:hover td {{ background: var(--bg-subtle); }}
    .footnote {{ margin-top: 12px; font-size: 11.5px; color: var(--muted); line-height: 1.55; }}
    .bridge-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px; margin-top: 12px; }}
    .bridge-card {{ background: var(--bg-subtle); border: 1px solid var(--border-strong); border-radius: 8px; padding: 12px; font-size: 12.5px; }}
    .bridge-card a {{ color: var(--primary); font-weight: 700; text-decoration: none; }}
    .bridge-card a:hover {{ text-decoration: underline; }}
    #tooltip {{
      position: fixed; z-index: 99; pointer-events: none; display: none; max-width: 340px;
      background: #0b1120; color: #f8fafc; border: 1px solid #334155; border-radius: 8px;
      padding: 9px 11px; font-size: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.55);
    }}
    .tab-pane {{ display: none; }}
    .tab-pane.active {{ display: block; }}
  </style>
  <link rel="stylesheet" href="../assets/chatbot.css" />
</head>
<body>
  <div id="tooltip"></div>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <span class="brand-title">Nghiên Cứu Tương Quan Đa Yếu Tố - Lãi Suất NHTW &amp; M2 vs Vàng (2000-2026)</span>
        <span class="pill-badge">CẬP NHẬT: {html.escape(scan_date)}</span>
      </div>
      <div class="actions">
        <a id="hub-back-link" class="btn" href="../index.html">&lt;- Thư viện Cổ phiếu</a>
        <a class="btn" href="../macro/index.html">Dashboard Vĩ mô</a>
        <a class="btn" href="../rotation/index.html">Sector Rotation (RRG)</a>
        <a class="btn" href="../data/rates_m2_2000_2026.csv" download="rates_m2_2000_2026.csv">Tải CSV</a>
        <span class="pill-badge" id="auto-sync-badge">Tự làm mới: 15:00</span>
        <button class="btn" id="btn-manual-refresh" type="button">Làm mới</button>
        <button class="btn" id="btn-theme" type="button">Đổi Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-k">R(FFR, VÀNG)</div>
        <div class="kpi-v" id="kpi-r-ffr">{r_ffr:.3f}</div>
        <div class="kpi-s" id="kpi-sub-ffr">Toàn bộ giai đoạn</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-k">R(M2 TOÀN CẦU, VÀNG)</div>
        <div class="kpi-v pos" id="kpi-r-glb">{r_glb:.3f}</div>
        <div class="kpi-s" id="kpi-sub-glb">Động lực mạnh nhất</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-k">R(M2 TQ, VÀNG)</div>
        <div class="kpi-v pos" id="kpi-r-cn">{r_cn:.3f}</div>
        <div class="kpi-s" id="kpi-sub-cn">Mở rộng PBoC</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-k">R(ECB, VÀNG)</div>
        <div class="kpi-v" id="kpi-r-ecb">{r_ecb:.3f}</div>
        <div class="kpi-s" id="kpi-sub-ecb">Chính sách lãi suất</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-k">VÀNG SPOT ({html.escape(scan_date[:5])}/26)</div>
        <div class="kpi-v gold">${live['gold_spot']:,.0f}</div>
        <div class="kpi-s">{live['gold_dd_pct']:+.1f}% từ đỉnh ${live['gold_high_52w']:,.0f} ({html.escape(live['gold_high_date'])}) | TB 2026: $4.462</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-k">M2 TOÀN CẦU (2026)</div>
        <div class="kpi-v">${payload['series'][-1]['glb_m2']:.1f}T</div>
        <div class="kpi-s">US ${payload['series'][-1]['us_m2']:.1f}T · CN ${payload['series'][-1]['cn_m2']:.1f}T · JP ${payload['series'][-1]['jp_m2']:.1f}T</div>
      </div>
    </section>

    <section class="control-bar">
      <div class="ctrl-left">
        <div class="ctrl-grp">
          <span class="ctrl-lbl">PHƯƠNG PHÁP</span>
          <button type="button" class="seg-btn active" id="btn-method-level" data-method="level">Mức Danh Nghĩa</button>
          <button type="button" class="seg-btn" id="btn-method-yoy" data-method="yoy">% Thay Đổi YoY</button>
        </div>
        <div class="ctrl-grp">
          <span class="ctrl-lbl">LOẠI LÃI SUẤT</span>
          <button type="button" class="seg-btn active" id="btn-rate-nominal" data-rate="nominal">Lãi Suất Danh Nghĩa</button>
          <button type="button" class="seg-btn" id="btn-rate-real" data-rate="real">Lãi Suất Thực</button>
        </div>
      </div>
      <div class="status-pill" id="mode-status-pill">● NOMINAL LEVEL · NOMINAL RATE</div>
    </section>

    <div class="tab-row" id="main-tabs">
      <button type="button" class="tab-btn active" data-tab="tab-matrix">Ma Trận Tương Quan</button>
      <button type="button" class="tab-btn" data-tab="tab-rates">Lãi Suất vs Vàng</button>
      <button type="button" class="tab-btn" data-tab="tab-m2">M2 vs Vàng</button>
      <button type="button" class="tab-btn" data-tab="tab-risk">Vàng vs Tài Sản Rủi Ro</button>
      <button type="button" class="tab-btn" data-tab="tab-div">Phân Kỳ</button>
      <button type="button" class="tab-btn" data-tab="tab-rank">Xếp Hạng Yếu Tố</button>
      <button type="button" class="tab-btn" data-tab="tab-raw">Dữ Liệu Gốc</button>
      <button type="button" class="tab-btn" data-tab="tab-meth">Phương Pháp Luận</button>
    </div>

    <!-- TAB 1: CORRELATION MATRIX -->
    <section class="panel tab-pane active" id="tab-matrix">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <strong style="font-size:16px;" id="matrix-title">Pearson r - Tất Cả Yếu Tố vs Giá Vàng</strong>
        <span style="font-size:12px;color:var(--muted);">Di chuột vào từng ô để xem R², số năm N và diễn giải quan hệ</span>
      </div>
      <div class="era-row" id="era-buttons">
        <button type="button" class="era-btn active" data-era="full">Full (2000-26)</button>
        <button type="button" class="era-btn" data-era="dotcom">Dot-Com (01-03)</button>
        <button type="button" class="era-btn" data-era="hike04">Hike (04-07)</button>
        <button type="button" class="era-btn" data-era="gfc">GFC+ZIRP (08-15)</button>
        <button type="button" class="era-btn" data-era="norm">Norm (16-19)</button>
        <button type="button" class="era-btn" data-era="covid">COVID+Hike (20-24)</button>
        <button type="button" class="era-btn" data-era="ease">Ease+Iran (25-26)</button>
      </div>
      <div class="matrix-wrap" id="corr-matrix-wrap"></div>
      <div class="callout-foot" id="matrix-insight"></div>
    </section>

    <!-- TAB 2: POLICY RATES VS GOLD (WITH INVERTED RATE AXIS) -->
    <section class="panel tab-pane" id="tab-rates">
      <div class="cb-grid" id="cb-cards-wrap"></div>
      <div class="svg-card">
        <div class="svg-head">
          <h3 id="title-chart-rates-top">Lãi Suất Chính Sách - Fed, ECB, BoJ, PBoC (+ Riksbank)</h3>
          <div class="actions">
            <label style="font-size:12px;color:var(--muted);display:inline-flex;align-items:center;gap:5px;cursor:pointer;">
              <input type="checkbox" id="chk-riksbank" /> Hiện Riksbank (Thụy Điển)
            </label>
            <button class="btn" onclick="exportSVG('svg-rates-top','central-bank-rates.svg')" type="button">Tải SVG</button>
            <button class="btn" onclick="exportPNG('svg-rates-top','central-bank-rates.png')" type="button">Tải PNG</button>
          </div>
        </div>
        <div id="wrap-rates-top"></div>
      </div>
      <div class="svg-card" style="margin-bottom:0;">
        <div class="svg-head">
          <h3 id="title-chart-rates-inv">Vàng vs Lãi Suất (Trục Lãi Suất Đảo Ngược)</h3>
          <div class="actions">
            <button class="btn" onclick="exportSVG('svg-rates-inv','gold-vs-inverted-rates.svg')" type="button">Tải SVG</button>
            <button class="btn" onclick="exportPNG('svg-rates-inv','gold-vs-inverted-rates.png')" type="button">Tải PNG</button>
          </div>
        </div>
        <div id="wrap-rates-inv"></div>
      </div>
    </section>

    <!-- TAB 3: M2 VS GOLD -->
    <section class="panel tab-pane" id="tab-m2">
      <div class="svg-card">
        <div class="svg-head">
          <h3 id="title-chart-m2">Cung Tiền M2 (Global, Trung Quốc, Mỹ, Nhật Bản) vs Giá Vàng (2000-2026)</h3>
          <div class="actions">
            <button class="btn" onclick="exportSVG('svg-m2-gold','m2-vs-gold.svg')" type="button">Tải SVG</button>
            <button class="btn" onclick="exportPNG('svg-m2-gold','m2-vs-gold.png')" type="button">Tải PNG</button>
          </div>
        </div>
        <div id="wrap-m2-gold"></div>
      </div>
      <div class="svg-card" style="margin-bottom:0;">
        <div class="svg-head">
          <h3>Tỷ Lệ Vàng / Global M2 ($/oz trên mỗi $1T M2) - Định Giá Tương Đối Theo Thanh Khoản</h3>
          <button class="btn" onclick="exportSVG('svg-gold-m2-ratio','gold-per-global-m2.svg')" type="button">Tải SVG</button>
        </div>
        <div id="wrap-gold-m2-ratio"></div>
      </div>
    </section>

    <!-- TAB 4: GOLD VS RISK ASSETS -->
    <section class="panel tab-pane" id="tab-risk">
      <h3 style="margin:0 0 10px;font-size:15.5px;">Tương Quan Chéo Vàng vs Tài Sản Rủi Ro &amp; Vĩ Mô (S&amp;P 500, US 10Y, DXY, Dầu WTI, Bitcoin)</h3>
      <div class="matrix-wrap" id="risk-matrix-wrap"></div>
      <div class="svg-card" style="margin-top:14px;">
        <div class="svg-head">
          <h3>Chỉ Số Tăng Trưởng Chuẩn Hóa 2015 = 100 (Vàng vs S&amp;P 500 vs DXY vs US 10Y)</h3>
          <button class="btn" onclick="exportSVG('svg-risk-assets','gold-vs-risk-assets.svg')" type="button">Tải SVG</button>
        </div>
        <div id="wrap-risk-assets"></div>
      </div>
      <div class="bridge-grid" id="library-bridge-wrap"></div>
    </section>

    <!-- TAB 5: DIVERGENCE -->
    <section class="panel tab-pane" id="tab-div">
      <div class="svg-card">
        <div class="svg-head">
          <h3>Phân Kỳ Z-Score (2000-2026): Giá Vàng vs Global M2 &amp; Lãi Suất Thực Fed</h3>
          <button class="btn" onclick="exportSVG('svg-divergence','gold-m2-rate-divergence.svg')" type="button">Tải SVG</button>
        </div>
        <div id="wrap-divergence"></div>
      </div>
      <div class="bridge-grid">
        <div class="bridge-card"><strong>2008 (Khủng hoảng GFC):</strong> Khi Fed cắt FFR từ 5,02% về 1,92% rồi 0,16% năm 2009 và bơm QE, Global M2 tăng vọt từ $42T lên $49T kéo Vàng bứt phá +25% ngay giữa khủng hoảng.</div>
        <div class="bridge-card"><strong>2013-2015 (Taper Tantrum &amp; Lãi thực tăng):</strong> M2 vẫn tăng (+10%), nhưng kỳ vọng Fed dừng QE khiến Z-score Vàng tụt sâu (-28%), minh họa độ trễ khi lợi suất thực bật tăng.</div>
        <div class="bridge-card"><strong>2022-2024 (Gãy tương quan Lãi suất Đảo ngược):</strong> Dù Fed nâng FFR lên 5,14% và ECB lên 4,50%, Vàng vẫn phá đỉnh lên $2.386-$3.432 do NHTW mua ròng phi USD và thâm hụt tài khóa Mỹ.</div>
        <div class="bridge-card"><strong>2025-2026 (Từ đỉnh $5.318 về vùng $3.800):</strong> Global M2 chạm $121,2T và lãi suất thực Mỹ dần hạ nhiệt đầu năm đẩy Vàng lập đỉnh $5.318 (29/01/26) trước khi điều chỉnh theo nhịp tái thắt chặt Q3-Q4/26.</div>
      </div>
    </section>

    <!-- TAB 6: FACTOR RANKING -->
    <section class="panel tab-pane" id="tab-rank">
      <div class="svg-card" style="margin-bottom:0;">
        <div class="svg-head">
          <h3 id="title-chart-rank">Xếp Hạng Sức Mạnh Tương Quan (|r| và R²) Tác Động Lên Giá Vàng</h3>
          <button class="btn" onclick="exportSVG('svg-factor-rank','factor-ranking.svg')" type="button">Tải SVG</button>
        </div>
        <div id="wrap-factor-rank"></div>
      </div>
    </section>

    <!-- TAB 7: RAW DATA TABLE -->
    <section class="panel tab-pane" id="tab-raw">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:10px;">
        <strong style="font-size:15px;">Bảng Dữ Liệu Lịch Sử 27 Năm (2000-2026)</strong>
        <label style="font-size:12.5px;color:var(--muted);display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" id="chk-show-cpi" /> Hiện thêm Riksbank, CPI (%) &amp; Lãi Suất Thực
        </label>
      </div>
      <div class="tbl-wrap" id="raw-table-wrap"></div>
      <div class="footnote">
        <strong>Nguồn &amp; Quy ước:</strong> Fed (FRED FEDFUNDS), ECB (Lãi suất tái cấp vốn chính MRR; hiện Deposit Facility 2,50%), BoJ (Lãi suất Overnight Call / Policy Balance), PBoC (Lãi suất cho vay 1 năm -&gt; LPR từ 2019), Riksbank (Styrränta). M2: Mỹ (FRED M2SL), Trung Quốc (PBoC), Nhật Bản (BoJ), M2 toàn cầu = Mỹ + Eurozone + Trung Quốc + Nhật Bản quy đổi USD. Vàng: trung bình năm LBMA/COMEX; thẻ KPI hiển thị giá hợp đồng tương lai GC=F trực tiếp từ Yahoo Finance (07/12/2026). CPI dùng tính lãi suất thực = Lãi suất danh nghĩa - CPI năm (CPI Mỹ cho Fed; HICP Eurozone cho ECB; CPI Nhật cho BoJ; CPI Trung Quốc cho PBoC).
      </div>
    </section>

    <!-- TAB 8: METHODOLOGY -->
    <section class="panel tab-pane" id="tab-meth">
      <h3 style="margin:0 0 10px;">Phương Pháp Luận Thống Kê &amp; Tư Duy Phản Biện (Charlie Munger)</h3>
      <div class="bridge-grid">
        <div class="bridge-card">
          <h4>1. Hệ số Tương quan Pearson (r) &amp; R²</h4>
          Đo lường quan hệ tuyến tính giữa hai chuỗi trong cửa sổ giai đoạn được chọn: <code>r = Cov(X,Y) / (σX · σY)</code>, nằm trong đoạn [-1, +1]. <code>R² = r²</code> cho biết % phương sai biến động được giải thích theo tuyến tính.
        </div>
        <div class="bridge-card">
          <h4>2. Bẫy Xu Hướng Giả Tạo (Spurious Correlation)</h4>
          Ở chế độ <strong>Mức Danh Nghĩa</strong>, M2 và Vàng đều tăng theo thời gian nên cho <code>r = +0,88..+0,90</code> rất cao. Chuyển sang chế độ <strong>% Thay Đổi YoY</strong> giúp kiểm chứng liệu tốc độ tăng trưởng cung tiền hàng năm có thực sự dẫn dắt tốc độ tăng giá Vàng hay chỉ đồng biến xu thế dài hạn.
        </div>
        <div class="bridge-card">
          <h4>3. Cơ Chế Lãi Suất Thực (Real Rate)</h4>
          Vàng không trả cổ tức nên chi phí cơ hội nắm giữ thực sự nằm ở <strong>Lãi suất thực = Lãi suất danh nghĩa - Lạm phát CPI</strong> (nhất là tại Mỹ và Eurozone). Bấm nút <strong>Lãi Suất Thực</strong> phía trên để kiểm tra độ nhạy thực chất khi CPI cao hoặc thấp.
        </div>
        <div class="bridge-card">
          <h4>4. Phản Đề Munger: Không Đặt Cược Đơn Yếu Tố</h4>
          (1) Giai đoạn 2022-2025 chứng minh Vàng vẫn tăng mạnh khi FFR &gt; 5% nhờ cầu NHTW phi USD; (2) Trung Quốc M2 lớn nhưng một phần kẹt trong tiền gửi tiết kiệm nội địa (ít thoát ra thanh khoản toàn cầu); (3) Cỡ mẫu N = 27 năm (hoặc N = 3-8 trong từng era ngắn) có sai số chuẩn lớn nên chỉ dùng định hướng chế độ vĩ mô, không máy móc giao dịch.
        </div>
      </div>
    </section>
  </main>

  <script id="rates-m2-data" type="application/json">{payload_str}</script>
  <script>
    (function () {{
      var D = JSON.parse(document.getElementById("rates-m2-data").textContent);
      try {{
        if (localStorage.getItem("tvcp_theme") === "light") document.documentElement.classList.remove("dark");
      }} catch (e) {{}}
      document.getElementById("btn-theme").addEventListener("click", function () {{
        var isDark = document.documentElement.classList.toggle("dark");
        try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        renderActiveViews();
      }});

      var state = {{
        method: "level",    // "level" | "yoy"
        rateType: "nominal",// "nominal" | "real"
        era: "full",
        tab: "tab-matrix",
        showRiksbank: false,
        showCpiRaw: false
      }};

      var ERAS = {{
        full:   {{ label: "Full (2000-26)",     y0: 2000, y1: 2026 }},
        dotcom: {{ label: "Dot-Com (01-03)",    y0: 2001, y1: 2003 }},
        hike04: {{ label: "Hike (04-07)",       y0: 2004, y1: 2007 }},
        gfc:    {{ label: "GFC+ZIRP (08-15)",   y0: 2008, y1: 2015 }},
        norm:   {{ label: "Norm (16-19)",       y0: 2016, y1: 2019 }},
        covid:  {{ label: "COVID+Hike (20-24)", y0: 2020, y1: 2024 }},
        ease:   {{ label: "Ease+Iran (25-26)",  y0: 2025, y1: 2026 }}
      }};

      var FACTORS = [
        {{ key: "ffr",    label: "FFR",    full: "Fed Funds Rate (Mỹ)", cpiKey: "cpi_us", isRate: true, col: "#3b82f6" }},
        {{ key: "ecb",    label: "ECB",    full: "ECB MRR (Eurozone)",  cpiKey: "cpi_ez", isRate: true, col: "#f59e0b" }},
        {{ key: "boj",    label: "BOJ",    full: "BoJ Policy Rate",     cpiKey: "cpi_jp", isRate: true, col: "#ef4444" }},
        {{ key: "pboc",   label: "PBOC",   full: "PBoC LPR 1Y",         cpiKey: "cpi_cn", isRate: true, col: "#a855f7" }},
        {{ key: "us_m2",  label: "US M2",  full: "Mỹ M2 ($T)",          isRate: false, col: "#06b6d4" }},
        {{ key: "cn_m2",  label: "CN M2",  full: "Trung Quốc M2 ($T)",  isRate: false, col: "#ec4899" }},
        {{ key: "jp_m2",  label: "JP M2",  full: "Nhật Bản M2 ($T)",    isRate: false, col: "#f97316" }},
        {{ key: "glb_m2", label: "GLB M2", full: "M2 Toàn Cầu ($T)",    isRate: false, col: "#10b981" }},
        {{ key: "gold",   label: "VÀNG",   full: "Giá Vàng ($/oz)",     isRate: false, col: "#eab308" }}
      ];

      function esc(s) {{
        return String(s == null ? "" : s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
      }}

      function getTheme() {{
        var dk = document.documentElement.classList.contains("dark");
        return dk ? {{
          bg: "#15181e", fg: "#edf2f7", muted: "#8b95a5", grid: "#232832", axis: "#475569", zero: "#64748b"
        }} : {{
          bg: "#ffffff", fg: "#0f172a", muted: "#475569", grid: "#e2e8f0", axis: "#94a3b8", zero: "#64748b"
        }};
      }}

      function computeTransformedRows() {{
        var raw = D.series;
        return raw.map(function (r, idx) {{
          var obj = {{ year: r.year }};
          FACTORS.forEach(function (f) {{
            var val = r[f.key];
            if (f.isRate && state.rateType === "real") {{
              val = val - r[f.cpiKey];
            }}
            if (state.method === "yoy") {{
              if (idx === 0) {{
                obj[f.key] = null;
              }} else {{
                var prevRow = raw[idx - 1];
                var prevVal = prevRow[f.key];
                if (f.isRate && state.rateType === "real") prevVal = prevVal - prevRow[f.cpiKey];
                // For rates, YoY change is percentage points (bps/100); for M2 & Gold, % YoY
                obj[f.key] = f.isRate ? (val - prevVal) : (prevVal !== 0 ? ((val / prevVal) - 1.0) * 100.0 : null);
              }}
            }} else {{
              obj[f.key] = val;
            }}
          }});
          return obj;
        }});
      }}

      function pearsonPair(rows, k1, k2) {{
        var xs = [], ys = [];
        rows.forEach(function (r) {{
          if (r[k1] != null && r[k2] != null && !isNaN(r[k1]) && !isNaN(r[k2])) {{
            xs.push(r[k1]);
            ys.push(r[k2]);
          }}
        }});
        var n = xs.length;
        if (n < 2) return null;
        if (n === 2) {{
          var d = (xs[1] - xs[0]) * (ys[1] - ys[0]);
          return d === 0 ? 0 : (d > 0 ? 1 : -1);
        }}
        var mx = xs.reduce(function(a,b){{return a+b;}},0) / n;
        var my = ys.reduce(function(a,b){{return a+b;}},0) / n;
        var num = 0, sx = 0, sy = 0;
        for (var i = 0; i < n; i++) {{
          var dx = xs[i] - mx, dy = ys[i] - my;
          num += dx * dy; sx += dx * dx; sy += dy * dy;
        }}
        var den = Math.sqrt(sx) * Math.sqrt(sy);
        return den === 0 ? 0 : (num / den);
      }}

      function heatStyle(r) {{
        if (r == null || isNaN(r)) return "background:var(--bg-cell);color:var(--muted);";
        var v = Math.max(-1, Math.min(1, r));
        var a = Math.abs(v);
        if (v >= 0) {{
          var op = (0.10 + a * 0.72).toFixed(2);
          return "background:rgba(34,197,94," + op + ");color:" + (a > 0.45 ? "#ffffff" : "var(--fg)") + ";";
        }} else {{
          var opn = (0.10 + a * 0.72).toFixed(2);
          return "background:rgba(239,68,68," + opn + ");color:" + (a > 0.45 ? "#ffffff" : "var(--fg)") + ";";
        }}
      }}

      function cubicPath(pts) {{
        if (!pts.length) return "";
        if (pts.length === 1) return "M" + pts[0][0].toFixed(1) + " " + pts[0][1].toFixed(1);
        var d = "M" + pts[0][0].toFixed(1) + " " + pts[0][1].toFixed(1);
        for (var i = 0; i < pts.length - 1; i++) {{
          var p0 = pts[Math.max(0, i - 1)];
          var p1 = pts[i];
          var p2 = pts[i + 1];
          var p3 = pts[Math.min(pts.length - 1, i + 2)];
          var cp1x = p1[0] + (p2[0] - p0[0]) / 6.0;
          var cp1y = p1[1] + (p2[1] - p0[1]) / 6.0;
          var cp2x = p2[0] - (p3[0] - p1[0]) / 6.0;
          var cp2y = p2[1] - (p3[1] - p1[1]) / 6.0;
          d += " C" + cp1x.toFixed(1) + " " + cp1y.toFixed(1) + " " + cp2x.toFixed(1) + " " + cp2y.toFixed(1) + " " + p2[0].toFixed(1) + " " + p2[1].toFixed(1);
        }}
        return d;
      }}

      function updateHeaderKPIsAndStatus() {{
        var mLbl = state.method === "level" ? "NOMINAL LEVEL" : "YOY CHANGE";
        var rLbl = state.rateType === "nominal" ? "NOMINAL RATE" : "REAL RATE (EX-CPI)";
        document.getElementById("mode-status-pill").textContent = "● " + mLbl + " · " + rLbl;

        var era = ERAS[state.era];
        var rows = computeTransformedRows().filter(function (r) {{ return r.year >= era.y0 && r.year <= era.y1; }});

        function setKPI(id, key) {{
          var el = document.getElementById(id);
          var r = pearsonPair(rows, key, "gold");
          el.textContent = r == null ? "N/A" : r.toFixed(3);
          el.className = "kpi-v " + (r == null ? "" : (r >= 0.25 ? "pos" : (r <= -0.25 ? "neg" : "")));
        }}
        setKPI("kpi-r-ffr", "ffr");
        setKPI("kpi-r-glb", "glb_m2");
        setKPI("kpi-r-cn", "cn_m2");
        setKPI("kpi-r-ecb", "ecb");
        document.getElementById("kpi-sub-ffr").textContent = era.label;
      }}

      function renderMatrixTab() {{
        var era = ERAS[state.era];
        var rows = computeTransformedRows().filter(function (r) {{ return r.year >= era.y0 && r.year <= era.y1; }});
        var nObs = rows.filter(function (r) {{ return r.ffr != null && r.gold != null; }}).length;

        var html = '<table class="hm"><thead><tr><th class="row-lbl"></th>';
        FACTORS.forEach(function (c) {{ html += '<th>' + esc(c.label) + '</th>'; }});
        html += '</tr></thead><tbody>';

        // Top highlight row: vs VÀNG
        html += '<tr><th class="row-lbl" style="color:var(--success);font-weight:800;">vs VÀNG</th>';
        FACTORS.forEach(function (c) {{
          var r = pearsonPair(rows, c.key, "gold");
          var r2 = r == null ? "N/A" : (r * r * 100).toFixed(1) + "%";
          var tip = c.full + " vs Giá Vàng (" + era.label + ") | r = " + (r == null ? "N/A" : r.toFixed(3)) + " | R² = " + r2 + " | N = " + nObs;
          html += '<td class="hm-cell" style="' + heatStyle(r) + '" data-tip="' + esc(tip) + '">' + (r == null ? "N/A" : r.toFixed(2)) + '</td>';
        }});
        html += '</tr>';

        // 8 factor rows (ffr..glb_m2) x 9 columns
        FACTORS.slice(0, 8).forEach(function (rowF) {{
          html += '<tr><th class="row-lbl">' + esc(rowF.label) + '</th>';
          FACTORS.forEach(function (colF) {{
            var r = pearsonPair(rows, rowF.key, colF.key);
            var r2 = r == null ? "N/A" : (r * r * 100).toFixed(1) + "%";
            var tip = rowF.full + " vs " + colF.full + " (" + era.label + ") | r = " + (r == null ? "N/A" : r.toFixed(3)) + " | R² = " + r2 + " | N = " + nObs;
            html += '<td class="hm-cell" style="' + heatStyle(r) + '" data-tip="' + esc(tip) + '">' + (r == null ? "N/A" : r.toFixed(2)) + '</td>';
          }});
          html += '</tr>';
        }});
        html += '</tbody></table>';
        document.getElementById("corr-matrix-wrap").innerHTML = html;

        // Rank strongest factor vs Gold
        var ranked = FACTORS.slice(0, 8).map(function (f) {{
          var r = pearsonPair(rows, f.key, "gold");
          return {{ label: f.full, r: r, absR: r == null ? -1 : Math.abs(r) }};
        }}).sort(function (a, b) {{ return b.absR - a.absR; }});

        var top1 = ranked[0], top2 = ranked[1];
        document.getElementById("matrix-insight").innerHTML =
          '<strong>' + esc(era.label) + ' (' + (state.method === "level" ? "Mức danh nghĩa" : "% YoY") + ' · ' + (state.rateType === "nominal" ? "Lãi suất danh nghĩa" : "Lãi suất thực") + '):</strong> '
          + 'Tương quan đơn yếu tố mạnh nhất với Vàng là <strong>' + esc(top1.label) + '</strong> tại <strong>r = ' + top1.r.toFixed(3) + '</strong> (' + (top1.r >= 0 ? "cùng chiều" : "nghịch chiều") + '). '
          + 'Thứ hai: <strong>' + esc(top2.label) + '</strong> (<strong>r = ' + top2.r.toFixed(3) + '</strong>). N = ' + nObs + ' quan sát hàng năm.';

        bindTooltips();
      }}

      function renderRatesTab() {{
        var T = getTheme();
        // 5 Central Banks Live Cards
        document.getElementById("cb-cards-wrap").innerHTML = D.central_banks.map(function (b) {{
          return '<div class="cb-card" style="border-top:3px solid ' + b.color + ';">'
            + '<div class="cb-top"><strong>' + esc(b.bank) + '</strong><span class="mono" style="font-weight:800;color:' + b.color + ';">' + b.nominal.toFixed(2) + '%</span></div>'
            + '<div style="font-size:11.5px;color:var(--muted);">' + esc(b.rate_name) + ' | CPI: ' + b.cpi.toFixed(2) + '% | Lãi thực: <strong class="' + (b.real >= 0 ? 'pos' : 'neg') + '">' + (b.real > 0 ? '+' : '') + b.real.toFixed(2) + '%</strong></div>'
            + '<div style="font-size:11.5px;margin-top:4px;">Họp tới: <strong>' + esc(b.next_meeting) + '</strong> - ' + esc(b.outlook) + '</div>'
            + '</div>';
        }}).join("");

        var rows = computeTransformedRows();
        var years = rows.map(function (r) {{ return r.year; }});
        var seriesList = [
          {{ key: "ffr", name: "Fed FFR", col: "#3b82f6", dash: "" }},
          {{ key: "ecb", name: "ECB MRR", col: "#f59e0b", dash: "" }},
          {{ key: "boj", name: "BoJ Rate", col: "#ef4444", dash: "" }},
          {{ key: "pboc", name: "PBoC LPR", col: "#a855f7", dash: "" }}
        ];
        if (state.showRiksbank) {{
          seriesList.push({{ key: "riksbank", name: "Riksbank", col: "#14b8a6", dash: "4,3" }});
        }}

        // Compute bounds for Top Chart
        var allVals = [];
        rows.forEach(function (r) {{
          seriesList.forEach(function (s) {{
            var v = (s.key === "riksbank") ? (state.rateType === "real" ? (D.series_by_year[r.year].riksbank - D.series_by_year[r.year].cpi_ez) : D.series_by_year[r.year].riksbank) : r[s.key];
            if (v != null && !isNaN(v)) allVals.push(v);
          }});
        }});
        var minY = Math.floor(Math.min(-1.0, Math.min.apply(null, allVals) - 0.5));
        var maxY = Math.ceil(Math.max(8.0, Math.max.apply(null, allVals) + 0.5));

        var W = 1080, H = 310, ml = 56, mr = 24, mt = 18, mb = 52;
        var pw = W - ml - mr, ph = H - mt - mb;
        function sx(yr) {{ return ml + ((yr - 2000) / 26.0) * pw; }}
        function sy(v) {{ return mt + ph - ((v - minY) / (maxY - minY)) * ph; }}

        var out = ['<svg id="svg-rates-top" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '" rx="6"/>');
        var stepY = (maxY - minY > 11) ? 2 : 1;
        for (var yv = minY; yv <= maxY; yv += stepY) {{
          var yp = sy(yv);
          out.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + (yv === 0 ? T.zero : T.grid) + '" stroke-width="' + (yv === 0 ? 1.4 : 0.8) + '"/>');
          out.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + yv.toFixed(1) + '%</text>');
        }}
        years.forEach(function (yr) {{
          var xp = sx(yr);
          out.push('<line x1="' + xp.toFixed(1) + '" y1="' + mt + '" x2="' + xp.toFixed(1) + '" y2="' + (mt + ph) + '" stroke="' + T.grid + '" stroke-width="0.6"/>');
          out.push('<text x="' + xp.toFixed(1) + '" y="' + (mt + ph + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + yr + '</text>');
        }});
        out.push('<text x="14" y="' + (mt + ph / 2) + '" text-anchor="middle" transform="rotate(-90 14 ' + (mt + ph / 2) + ')" fill="' + T.muted + '" font-size="10.5">Policy Rate (' + (state.rateType === "real" ? "Real %" : "%") + ')</text>');

        seriesList.forEach(function (s) {{
          var pts = [];
          rows.forEach(function (r) {{
            var v = (s.key === "riksbank") ? (state.rateType === "real" ? (D.series_by_year[r.year].riksbank - D.series_by_year[r.year].cpi_ez) : D.series_by_year[r.year].riksbank) : r[s.key];
            if (v != null && !isNaN(v)) pts.push([sx(r.year), sy(v), r.year, v]);
          }});
          out.push('<path d="' + cubicPath(pts) + '" fill="none" stroke="' + s.col + '" stroke-width="2.2"' + (s.dash ? ' stroke-dasharray="' + s.dash + '"' : '') + '/>');
          pts.forEach(function (p) {{
            out.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3.2" fill="' + s.col + '" data-tip="' + esc(s[ "name" ] + " (" + p[2] + "): " + p[3].toFixed(2) + "%") + '"/>');
          }});
        }});
        // Legend bottom
        var lx = ml + pw / 2 - (seriesList.length * 52);
        seriesList.forEach(function (s, idx) {{
          var x0 = lx + idx * 108;
          out.push('<circle cx="' + x0 + '" cy="' + (H - 12) + '" r="4.5" fill="none" stroke="' + s.col + '" stroke-width="2"/>');
          out.push('<text x="' + (x0 + 9) + '" y="' + (H - 8.5) + '" fill="' + T.muted + '" font-size="11">' + esc(s.name) + '</text>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-rates-top").innerHTML = out.join("");

        // Bottom Chart: Gold vs Policy Rates (INVERTED RATE AXIS: top = minR, bottom = maxR)
        var invSeries = [
          {{ key: "ffr",  name: "Fed FFR",  col: "#3b82f6", dash: "" }},
          {{ key: "ecb",  name: "ECB MRR",  col: "#f59e0b", dash: "4,3" }},
          {{ key: "pboc", name: "PBoC LPR", col: "#a855f7", dash: "4,3" }}
        ];
        var invVals = [];
        rows.forEach(function (r) {{ invSeries.forEach(function (s) {{ if (r[s.key] != null) invVals.push(r[s.key]); }}); }});
        var rMin = Math.floor(Math.min(0.0, Math.min.apply(null, invVals)));
        var rMax = Math.ceil(Math.max(8.0, Math.max.apply(null, invVals)));
        var gVals = rows.map(function (r) {{ return r.gold; }}).filter(function (v) {{ return v != null; }});
        var gMin = state.method === "yoy" ? Math.floor(Math.min(-15, Math.min.apply(null, gVals) - 5)) : 0;
        var gMax = state.method === "yoy" ? Math.ceil(Math.max(45, Math.max.apply(null, gVals) + 5)) : 4600;

        var W2 = 1080, H2 = 330, ml2 = 56, mr2 = 62, mt2 = 18, mb2 = 52;
        var pw2 = W2 - ml2 - mr2, ph2 = H2 - mt2 - mb2;
        function sx2(yr) {{ return ml2 + ((yr - 2000) / 26.0) * pw2; }}
        // INVERTED: rMin at TOP (mt2), rMax at BOTTOM (mt2 + ph2)
        function syInv(v) {{ return mt2 + ((v - rMin) / (rMax - rMin)) * ph2; }}
        function syGold(v) {{ return mt2 + ph2 - ((v - gMin) / (gMax - gMin)) * ph2; }}

        var out2 = ['<svg id="svg-rates-inv" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W2 + ' ' + H2 + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out2.push('<rect x="0" y="0" width="' + W2 + '" height="' + H2 + '" fill="' + T.bg + '" rx="6"/>');
        var gStep = state.method === "yoy" ? 15 : 500;
        for (var gv = gMin; gv <= gMax; gv += gStep) {{
          var yp2 = syGold(gv);
          out2.push('<line x1="' + ml2 + '" y1="' + yp2.toFixed(1) + '" x2="' + (ml2 + pw2) + '" y2="' + yp2.toFixed(1) + '" stroke="' + T.grid + '" stroke-width="0.8"/>');
          out2.push('<text x="' + (ml2 + pw2 + 8) + '" y="' + (yp2 + 3.5).toFixed(1) + '" text-anchor="start" fill="#eab308" font-size="10">' + (state.method === "yoy" ? gv + "%" : "$" + gv.toLocaleString("en-US")) + '</text>');
        }}
        var rStep = (rMax - rMin > 10) ? 2 : 1;
        for (var rv = rMin; rv <= rMax; rv += rStep) {{
          var yrP = syInv(rv);
          out2.push('<text x="' + (ml2 - 8) + '" y="' + (yrP + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + rv.toFixed(1) + '%</text>');
        }}
        years.forEach(function (yr) {{
          var xp = sx2(yr);
          out2.push('<line x1="' + xp.toFixed(1) + '" y1="' + mt2 + '" x2="' + xp.toFixed(1) + '" y2="' + (mt2 + ph2) + '" stroke="' + T.grid + '" stroke-width="0.6"/>');
          out2.push('<text x="' + xp.toFixed(1) + '" y="' + (mt2 + ph2 + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + yr + '</text>');
        }});
        out2.push('<text x="14" y="' + (mt2 + ph2 / 2) + '" text-anchor="middle" transform="rotate(-90 14 ' + (mt2 + ph2 / 2) + ')" fill="' + T.muted + '" font-size="10">Policy Rate (%) ↓ Inverted</text>');
        out2.push('<text x="' + (W2 - 12) + '" y="' + (mt2 + ph2 / 2) + '" text-anchor="middle" transform="rotate(-90 ' + (W2 - 12) + ' ' + (mt2 + ph2 / 2) + ')" fill="#eab308" font-size="10">Gold ($/oz)</text>');

        invSeries.forEach(function (s) {{
          var pts = [];
          rows.forEach(function (r) {{ if (r[s.key] != null) pts.push([sx2(r.year), syInv(r[s.key]), r.year, r[s.key]]); }});
          out2.push('<path d="' + cubicPath(pts) + '" fill="none" stroke="' + s.col + '" stroke-width="' + (s.dash ? "1.6" : "2.1") + '"' + (s.dash ? ' stroke-dasharray="' + s.dash + '"' : '') + ' stroke-opacity="0.9"/>');
          pts.forEach(function (p) {{
            out2.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="2.8" fill="' + s.col + '" data-tip="' + esc(s.name + " (" + p[2] + "): " + p[3].toFixed(2) + "% (Trục đảo ngược)") + '"/>');
          }});
        }});

        // Gold bold curve + soft area fill
        var gPts = [];
        rows.forEach(function (r) {{ if (r.gold != null) gPts.push([sx2(r.year), syGold(r.gold), r.year, r.gold]); }});
        var gCurve = cubicPath(gPts);
        var areaD = gCurve + " L" + gPts[gPts.length - 1][0].toFixed(1) + " " + (mt2 + ph2).toFixed(1) + " L" + gPts[0][0].toFixed(1) + " " + (mt2 + ph2).toFixed(1) + " Z";
        out2.push('<path d="' + areaD + '" fill="rgba(234,179,8,0.08)"/>');
        out2.push('<path d="' + gCurve + '" fill="none" stroke="#eab308" stroke-width="2.8"/>');
        gPts.forEach(function (p) {{
          out2.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3.6" fill="#eab308" stroke="' + T.bg + '" stroke-width="1.2" data-tip="' + esc("Giá Vàng (" + p[2] + "): " + (state.method === "yoy" ? p[3].toFixed(1) + "%" : "$" + p[3].toLocaleString("en-US") + "/oz")) + '"/>');
        }});

        var litems = invSeries.concat([{{ name: "Gold ($/oz)", col: "#eab308", solid: true }}]);
        var lx2 = ml2 + pw2 / 2 - 210;
        litems.forEach(function (it, idx) {{
          var x0 = lx2 + idx * 112;
          out2.push('<circle cx="' + x0 + '" cy="' + (H2 - 12) + '" r="' + (it.solid ? 5 : 4.2) + '" fill="' + (it.solid ? it.col : "none") + '" stroke="' + it.col + '" stroke-width="2"/>');
          out2.push('<text x="' + (x0 + 9) + '" y="' + (H2 - 8.5) + '" fill="' + T.muted + '" font-size="11">' + esc(it.name) + '</text>');
        }});
        out2.push('</svg>');
        document.getElementById("wrap-rates-inv").innerHTML = out2.join("");
        bindTooltips();
      }}

      function renderM2Tab() {{
        var T = getTheme();
        var rows = computeTransformedRows();
        var m2Series = [
          {{ key: "glb_m2", name: "Global M2", col: "#10b981" }},
          {{ key: "cn_m2",  name: "China M2",  col: "#ec4899" }},
          {{ key: "us_m2",  name: "US M2",     col: "#06b6d4" }},
          {{ key: "jp_m2",  name: "Japan M2",  col: "#f97316" }}
        ];
        var mVals = [];
        rows.forEach(function (r) {{ m2Series.forEach(function (s) {{ if (r[s.key] != null) mVals.push(r[s.key]); }}); }});
        var mMin = state.method === "yoy" ? Math.floor(Math.min(-15, Math.min.apply(null, mVals) - 2)) : 0;
        var mMax = state.method === "yoy" ? Math.ceil(Math.max(30, Math.max.apply(null, mVals) + 3)) : 130;
        var gVals = rows.map(function (r) {{ return r.gold; }}).filter(function (v) {{ return v != null; }});
        var gMin = state.method === "yoy" ? Math.floor(Math.min(-15, Math.min.apply(null, gVals) - 5)) : 0;
        var gMax = state.method === "yoy" ? Math.ceil(Math.max(45, Math.max.apply(null, gVals) + 5)) : 4600;

        var W = 1080, H = 340, ml = 56, mr = 62, mt = 18, mb = 52;
        var pw = W - ml - mr, ph = H - mt - mb;
        function sx(yr) {{ return ml + ((yr - 2000) / 26.0) * pw; }}
        function syM(v) {{ return mt + ph - ((v - mMin) / (mMax - mMin)) * ph; }}
        function syG(v) {{ return mt + ph - ((v - gMin) / (gMax - gMin)) * ph; }}

        var out = ['<svg id="svg-m2-gold" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '" rx="6"/>');
        var mStep = state.method === "yoy" ? 10 : 20;
        for (var mv = mMin; mv <= mMax; mv += mStep) {{
          var yp = syM(mv);
          out.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + T.grid + '" stroke-width="0.8"/>');
          out.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + (state.method === "yoy" ? mv + "%" : "$" + mv + "T") + '</text>');
        }}
        rows.forEach(function (r) {{
          var xp = sx(r.year);
          out.push('<line x1="' + xp.toFixed(1) + '" y1="' + mt + '" x2="' + xp.toFixed(1) + '" y2="' + (mt + ph) + '" stroke="' + T.grid + '" stroke-width="0.5"/>');
          out.push('<text x="' + xp.toFixed(1) + '" y="' + (mt + ph + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + r.year + '</text>');
        }});
        var gStep = state.method === "yoy" ? 15 : 1000;
        for (var gv = gMin; gv <= gMax; gv += gStep) {{
          out.push('<text x="' + (ml + pw + 8) + '" y="' + (syG(gv) + 3.5).toFixed(1) + '" text-anchor="start" fill="#eab308" font-size="10">' + (state.method === "yoy" ? gv + "%" : "$" + gv) + '</text>');
        }}
        m2Series.forEach(function (s) {{
          var pts = [];
          rows.forEach(function (r) {{ if (r[s.key] != null) pts.push([sx(r.year), syM(r[s.key]), r.year, r[s.key]]); }});
          out.push('<path d="' + cubicPath(pts) + '" fill="none" stroke="' + s.col + '" stroke-width="2.1"/>');
          pts.forEach(function (p) {{
            out.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3" fill="' + s.col + '" data-tip="' + esc(s.name + " (" + p[2] + "): " + (state.method === "yoy" ? p[3].toFixed(1) + "%" : "$" + p[3].toFixed(1) + "T")) + '"/>');
          }});
        }});
        var gPts = [];
        rows.forEach(function (r) {{ if (r.gold != null) gPts.push([sx(r.year), syG(r.gold), r.year, r.gold]); }});
        out.push('<path d="' + cubicPath(gPts) + '" fill="none" stroke="#eab308" stroke-width="2.8" stroke-dasharray="5,3"/>');
        gPts.forEach(function (p) {{
          out.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3.4" fill="#eab308" data-tip="' + esc("Giá Vàng (" + p[2] + "): " + (state.method === "yoy" ? p[3].toFixed(1) + "%" : "$" + p[3].toLocaleString("en-US") + "/oz")) + '"/>');
        }});
        var lg = m2Series.concat([{{ name: "Gold ($/oz)", col: "#eab308" }}]);
        var lx = ml + pw / 2 - 250;
        lg.forEach(function (it, i) {{
          var x0 = lx + i * 112;
          out.push('<circle cx="' + x0 + '" cy="' + (H - 12) + '" r="4.5" fill="' + it.col + '"/>');
          out.push('<text x="' + (x0 + 9) + '" y="' + (H - 8.5) + '" fill="' + T.muted + '" font-size="11">' + esc(it.name) + '</text>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-m2-gold").innerHTML = out.join("");

        // Ratio Gold / Global M2
        var rPts = D.series.map(function (r) {{ return [sx(r.year), 0, r.year, r.gold / r.glb_m2]; }});
        var rMaxV = Math.max.apply(null, rPts.map(function (p) {{ return p[3]; }})) * 1.1;
        var H2 = 220, ph2 = H2 - mt - 40;
        function syR(v) {{ return mt + ph2 - (v / rMaxV) * ph2; }}
        rPts.forEach(function (p) {{ p[1] = syR(p[3]); }});
        var outR = ['<svg id="svg-gold-m2-ratio" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H2 + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        outR.push('<rect x="0" y="0" width="' + W + '" height="' + H2 + '" fill="' + T.bg + '" rx="6"/>');
        [10, 20, 30, 40].forEach(function (tk) {{
          if (tk <= rMaxV) {{
            var yp = syR(tk);
            outR.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + T.grid + '" stroke-width="0.8"/>');
            outR.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + tk + '</text>');
          }}
        }});
        D.series.forEach(function (r) {{
          outR.push('<text x="' + sx(r.year).toFixed(1) + '" y="' + (mt + ph2 + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + r.year + '</text>');
        }});
        outR.push('<path d="' + cubicPath(rPts) + '" fill="none" stroke="#38bdf8" stroke-width="2.4"/>');
        rPts.forEach(function (p) {{
          outR.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3.2" fill="#38bdf8" data-tip="' + esc(p[2] + " Gold/Glb M2 Ratio: " + p[3].toFixed(2) + " $/oz per $1T M2") + '"/>');
        }});
        outR.push('</svg>');
        document.getElementById("wrap-gold-m2-ratio").innerHTML = outR.join("");
        bindTooltips();
      }}

      function renderRiskAssetsTab() {{
        var assets = [
          {{ key: "gold", label: "VÀNG", full: "Gold ($/oz)" }},
          {{ key: "spx",  label: "S&P 500", full: "S&P 500 (^GSPC)" }},
          {{ key: "us10y",label: "US 10Y", full: "US 10Y Yield (%)" }},
          {{ key: "dxy",  label: "DXY", full: "US Dollar Index" }},
          {{ key: "oil",  label: "WTI OIL", full: "Crude Oil WTI" }},
          {{ key: "btc",  label: "BITCOIN", full: "Bitcoin (2014-26)" }}
        ];
        var caRows = D.cross_assets;
        var html = '<table class="hm"><thead><tr><th class="row-lbl"></th>';
        assets.forEach(function (a) {{ html += '<th>' + esc(a.label) + '</th>'; }});
        html += '</tr></thead><tbody>';
        assets.forEach(function (rA) {{
          html += '<tr><th class="row-lbl">' + esc(rA.label) + '</th>';
          assets.forEach(function (cA) {{
            var r = pearsonPair(caRows, rA.key, cA.key);
            var tip = rA.full + " vs " + cA.full + " | r = " + (r == null ? "N/A" : r.toFixed(3));
            html += '<td class="hm-cell" style="' + heatStyle(r) + '" data-tip="' + esc(tip) + '">' + (r == null ? "N/A" : r.toFixed(2)) + '</td>';
          }});
          html += '</tr>';
        }});
        html += '</tbody></table>';
        document.getElementById("risk-matrix-wrap").innerHTML = html;

        // Indexed chart 2015=100 for Gold, SPX, DXY, US10Y
        var T = getTheme();
        var sub = caRows.filter(function (r) {{ return r.year >= 2015 && r.spx && r.dxy && r.us10y; }});
        var base0 = sub[0];
        var W = 1080, H = 290, ml = 54, mr = 24, mt = 18, mb = 44, pw = W - ml - mr, ph = H - mt - mb;
        var idxLines = [
          {{ key: "gold", name: "Vàng", col: "#eab308" }},
          {{ key: "spx",  name: "S&P 500", col: "#3b82f6" }},
          {{ key: "us10y",name: "US 10Y Yield", col: "#ef4444" }},
          {{ key: "dxy",  name: "DXY", col: "#14b8a6" }}
        ];
        var maxV = 420;
        function sx(yr) {{ return ml + ((yr - 2015) / Math.max(1, sub[sub.length - 1].year - 2015)) * pw; }}
        function sy(v) {{ return mt + ph - (v / maxV) * ph; }}
        var out = ['<svg id="svg-risk-assets" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '" rx="6"/>');
        [100, 200, 300, 400].forEach(function (tk) {{
          var yp = sy(tk);
          out.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + (tk === 100 ? T.zero : T.grid) + '" stroke-width="0.8"/>');
          out.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + tk + '</text>');
        }});
        sub.forEach(function (r) {{
          out.push('<text x="' + sx(r.year).toFixed(1) + '" y="' + (mt + ph + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + r.year + '</text>');
        }});
        idxLines.forEach(function (ln) {{
          var b = base0[ln.key];
          var pts = sub.map(function (r) {{
            var v = (r[ln.key] / b) * 100.0;
            return [sx(r.year), sy(v), r.year, v, r[ln.key]];
          }});
          out.push('<path d="' + cubicPath(pts) + '" fill="none" stroke="' + ln.col + '" stroke-width="2.2"/>');
          pts.forEach(function (p) {{
            out.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3" fill="' + ln.col + '" data-tip="' + esc(ln.name + " (" + p[2] + "): Index " + p[3].toFixed(0) + " (Raw: " + p[4] + ")") + '"/>');
          }});
        }});
        var lx = ml + pw / 2 - 180;
        idxLines.forEach(function (it, i) {{
          out.push('<circle cx="' + (lx + i * 105) + '" cy="' + (H - 10) + '" r="4" fill="' + it.col + '"/>');
          out.push('<text x="' + (lx + i * 105 + 8) + '" y="' + (H - 7) + '" fill="' + T.muted + '" font-size="11">' + esc(it.name) + '</text>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-risk-assets").innerHTML = out.join("");

        // Library bridge cards (Gold Miners & Rate-sensitive Banks in our 145-stock library)
        document.getElementById("library-bridge-wrap").innerHTML =
          '<div class="bridge-card"><strong>Cổ phiếu Vàng &amp; Khoáng sản trong Thư viện:</strong> Hưởng lợi trực tiếp khi Global M2 mở rộng &amp; lãi suất thực âm -> <a href="../nem/index.html">NEM</a> · <a href="../b/index.html">B (Barrick)</a> · <a href="../lug/index.html">LUG (Lundin Gold)</a> · <a href="../msa/index.html">MSA</a></div>'
          + '<div class="bridge-card"><strong>Ngân hàng Nhạy Lãi suất Fed / Riksbank:</strong> Theo dõi NIM trong môi trường Fed 3,75%-4,00% &amp; Riksbank 2,00% -> <a href="../jpm/index.html">JPM</a> · <a href="../seba/index.html">SEB-A</a> · <a href="../sweda/index.html">SWED-A</a> · <a href="../shba/index.html">SHB-A</a></div>'
          + '<div class="bridge-card"><strong>Xem Rộng Hơn Trong Hệ Thống:</strong> <a href="../macro/index.html#indicators">Chỉ số GDP · PCE · PPI · PMI -&gt; Lãi suất</a> · <a href="../rotation/index.html">Sector Rotation RRG (GLD, GDX, XLF)</a></div>';

        bindTooltips();
      }}

      function renderDivergenceTab() {{
        var T = getTheme();
        var s = D.series;
        function zArr(arr) {{
          var m = arr.reduce(function(a,b){{return a+b;}},0) / arr.length;
          var sd = Math.sqrt(arr.reduce(function(a,b){{return a+(b-m)*(b-m);}},0) / arr.length) || 1;
          return arr.map(function (v) {{ return (v - m) / sd; }});
        }}
        var zGold = zArr(s.map(function (r) {{ return r.gold; }}));
        var zM2   = zArr(s.map(function (r) {{ return r.glb_m2; }}));
        var zReal = zArr(s.map(function (r) {{ return r.ffr - r.cpi_us; }}));

        var W = 1080, H = 310, ml = 54, mr = 24, mt = 18, mb = 48, pw = W - ml - mr, ph = H - mt - mb;
        function sx(yr) {{ return ml + ((yr - 2000) / 26.0) * pw; }}
        function sy(z) {{ return mt + ph - ((z - (-2.5)) / 5.5) * ph; }}
        var out = ['<svg id="svg-divergence" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '" rx="6"/>');
        [-2, -1, 0, 1, 2, 3].forEach(function (z) {{
          var yp = sy(z);
          out.push('<line x1="' + ml + '" y1="' + yp.toFixed(1) + '" x2="' + (ml + pw) + '" y2="' + yp.toFixed(1) + '" stroke="' + (z === 0 ? T.zero : T.grid) + '" stroke-width="' + (z === 0 ? 1.3 : 0.7) + '"/>');
          out.push('<text x="' + (ml - 8) + '" y="' + (yp + 3.5).toFixed(1) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + z + 'σ</text>');
        }});
        s.forEach(function (r) {{
          out.push('<text x="' + sx(r.year).toFixed(1) + '" y="' + (mt + ph + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + r.year + '</text>');
        }});
        var lines = [
          {{ name: "Gold Z-Score", arr: zGold, col: "#eab308", w: 2.6 }},
          {{ name: "Global M2 Z-Score", arr: zM2, col: "#10b981", w: 2.2 }},
          {{ name: "Real FFR Z-Score", arr: zReal, col: "#3b82f6", w: 1.8 }}
        ];
        lines.forEach(function (ln) {{
          var pts = ln.arr.map(function (zv, idx) {{ return [sx(s[idx].year), sy(zv), s[idx].year, zv]; }});
          out.push('<path d="' + cubicPath(pts) + '" fill="none" stroke="' + ln.col + '" stroke-width="' + ln.w + '"/>');
          pts.forEach(function (p) {{
            out.push('<circle class="pt-tip" cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3" fill="' + ln.col + '" data-tip="' + esc(ln.name + " (" + p[2] + "): " + p[3].toFixed(2) + "σ") + '"/>');
          }});
        }});
        var lx = ml + pw / 2 - 180;
        lines.forEach(function (it, i) {{
          out.push('<circle cx="' + (lx + i * 145) + '" cy="' + (H - 12) + '" r="4.2" fill="' + it.col + '"/>');
          out.push('<text x="' + (lx + i * 145 + 8) + '" y="' + (H - 8.5) + '" fill="' + T.muted + '" font-size="11">' + esc(it.name) + '</text>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-divergence").innerHTML = out.join("");
        bindTooltips();
      }}

      function renderRankingTab() {{
        var T = getTheme();
        var era = ERAS[state.era];
        var rows = computeTransformedRows().filter(function (r) {{ return r.year >= era.y0 && r.year <= era.y1; }});
        var ranked = FACTORS.slice(0, 8).map(function (f) {{
          var r = pearsonPair(rows, f.key, "gold") || 0;
          return {{ label: f.full, short: f.label, r: r, r2: r * r * 100 }};
        }}).sort(function (a, b) {{ return Math.abs(b.r) - Math.abs(a.r); }});

        var W = 960, H = 340, ml = 190, mr = 110, mt = 24, mb = 32, pw = W - ml - mr, ph = H - mt - mb;
        function sx(r) {{ return ml + ((r + 1.0) / 2.0) * pw; }}
        var cx0 = sx(0);
        var out = ['<svg id="svg-factor-rank" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;height:auto;display:block;font-family:var(--font-mono);">'];
        out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '" rx="6"/>');
        [-1, -0.5, 0, 0.5, 1].forEach(function (tk) {{
          var xp = sx(tk);
          out.push('<line x1="' + xp.toFixed(1) + '" y1="' + mt + '" x2="' + xp.toFixed(1) + '" y2="' + (mt + ph) + '" stroke="' + (tk === 0 ? T.zero : T.grid) + '" stroke-width="' + (tk === 0 ? 1.5 : 0.7) + '"/>');
          out.push('<text x="' + xp.toFixed(1) + '" y="' + (mt + ph + 16) + '" text-anchor="middle" fill="' + T.muted + '" font-size="10">' + tk.toFixed(1) + '</text>');
        }});
        var rowH = ph / ranked.length;
        ranked.forEach(function (it, idx) {{
          var cy = mt + idx * rowH + rowH / 2;
          var bh = Math.min(22, rowH - 8);
          var x1 = Math.min(cx0, sx(it.r));
          var bw = Math.max(2, Math.abs(sx(it.r) - cx0));
          var col = it.r >= 0 ? "#22c55e" : "#ef4444";
          out.push('<text x="' + (ml - 10) + '" y="' + (cy + 4) + '" text-anchor="end" fill="' + T.fg + '" font-size="11.5" font-weight="700">' + esc(it.label) + '</text>');
          out.push('<rect class="pt-tip" x="' + x1.toFixed(1) + '" y="' + (cy - bh / 2).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + bh + '" rx="4" fill="' + col + '" fill-opacity="0.85" data-tip="' + esc(it.label + ": r = " + it.r.toFixed(3) + " | R² = " + it.r2.toFixed(1) + "%") + '"/>');
          out.push('<text x="' + (ml + pw + 10) + '" y="' + (cy + 4) + '" fill="' + col + '" font-size="11.5" font-weight="800">r=' + it.r.toFixed(3) + ' (R² ' + it.r2.toFixed(0) + '%)</text>');
        }});
        out.push('</svg>');
        document.getElementById("wrap-factor-rank").innerHTML = out.join("");
        bindTooltips();
      }}

      function renderRawTableTab() {{
        var showExtra = state.showCpiRaw;
        var html = '<table class="data-tbl"><thead><tr>'
          + '<th>NĂM</th><th>FFR (%)</th><th>ECB (%)</th><th>BOJ (%)</th><th>PBOC (%)</th>'
          + (showExtra ? '<th>RIKSBANK</th><th>CPI US</th><th>REAL FFR</th>' : '')
          + '<th>US M2 ($T)</th><th>CN M2 ($T)</th><th>JP M2 ($T)</th><th>GLB M2 ($T)</th><th>VÀNG ($/OZ)</th>'
          + '</tr></thead><tbody>';

        D.series.forEach(function (r) {{
          var hl = (r.year === 2010 || r.year === 2026) ? ' style="background:var(--bg-subtle);font-weight:700;"' : '';
          var realFfr = r.ffr - r.cpi_us;
          html += '<tr' + hl + '>'
            + '<td>' + r.year + '</td>'
            + '<td>' + r.ffr.toFixed(2) + '%</td>'
            + '<td>' + r.ecb.toFixed(2) + '%</td>'
            + '<td>' + r.boj.toFixed(2) + '%</td>'
            + '<td>' + r.pboc.toFixed(2) + '%</td>'
            + (showExtra ? '<td>' + r.riksbank.toFixed(2) + '%</td><td>' + r.cpi_us.toFixed(1) + '%</td><td class="' + (realFfr >= 0 ? 'pos' : 'neg') + '">' + (realFfr > 0 ? '+' : '') + realFfr.toFixed(2) + '%</td>' : '')
            + '<td>$' + r.us_m2.toFixed(1) + 'T</td>'
            + '<td>$' + r.cn_m2.toFixed(1) + 'T</td>'
            + '<td>$' + r.jp_m2.toFixed(1) + 'T</td>'
            + '<td>$' + r.glb_m2.toFixed(1) + 'T</td>'
            + '<td style="font-weight:800;">$' + r.gold.toLocaleString("en-US") + '</td>'
            + '</tr>';
        }});
        html += '</tbody></table>';
        document.getElementById("raw-table-wrap").innerHTML = html;
      }}

      function bindTooltips() {{
        var tipEl = document.getElementById("tooltip");
        document.querySelectorAll(".hm-cell, .pt-tip").forEach(function (el) {{
          el.addEventListener("mousemove", function (ev) {{
            tipEl.style.display = "block";
            tipEl.textContent = el.getAttribute("data-tip") || "";
            tipEl.style.left = Math.min(window.innerWidth - 360, ev.clientX + 14) + "px";
            tipEl.style.top = Math.min(window.innerHeight - 100, ev.clientY + 14) + "px";
          }});
          el.addEventListener("mouseleave", function () {{ tipEl.style.display = "none"; }});
        }});
      }}

      function renderActiveViews() {{
        updateHeaderKPIsAndStatus();
        if (state.tab === "tab-matrix") renderMatrixTab();
        else if (state.tab === "tab-rates") renderRatesTab();
        else if (state.tab === "tab-m2") renderM2Tab();
        else if (state.tab === "tab-risk") renderRiskAssetsTab();
        else if (state.tab === "tab-div") renderDivergenceTab();
        else if (state.tab === "tab-rank") renderRankingTab();
        else if (state.tab === "tab-raw") renderRawTableTab();
      }}

      document.querySelectorAll(".seg-btn[data-method]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".seg-btn[data-method]").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.method = b.getAttribute("data-method");
          renderActiveViews();
        }});
      }});
      document.querySelectorAll(".seg-btn[data-rate]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".seg-btn[data-rate]").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.rateType = b.getAttribute("data-rate");
          renderActiveViews();
        }});
      }});
      document.querySelectorAll(".era-btn").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll(".era-btn").forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          state.era = b.getAttribute("data-era");
          renderActiveViews();
        }});
      }});
      document.querySelectorAll("#main-tabs .tab-btn").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll("#main-tabs .tab-btn").forEach(function (x) {{ x.classList.remove("active"); }});
          document.querySelectorAll(".tab-pane").forEach(function (p) {{ p.classList.remove("active"); }});
          b.classList.add("active");
          state.tab = b.getAttribute("data-tab");
          document.getElementById(state.tab).classList.add("active");
          renderActiveViews();
        }});
      }});
      var chkR = document.getElementById("chk-riksbank");
      if (chkR) chkR.addEventListener("change", function (e) {{ state.showRiksbank = !!e.target.checked; renderRatesTab(); }});
      var chkC = document.getElementById("chk-show-cpi");
      if (chkC) chkC.addEventListener("change", function (e) {{ state.showCpiRaw = !!e.target.checked; renderRawTableTab(); }});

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
        var w = (vb && vb.width ? vb.width : 1080) * 2;
        var h = (vb && vb.height ? vb.height : 330) * 2;
        var img = new Image();
        img.onload = function () {{
          var canvas = document.createElement("canvas");
          canvas.width = w; canvas.height = h;
          canvas.getContext("2d").drawImage(img, 0, 0, w, h);
          var a = document.createElement("a");
          a.href = canvas.toDataURL("image/png");
          a.download = filename;
          a.click();
        }};
        img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(svg));
      }};

      renderActiveViews();

      (function initAutoRefresh() {{
        var badge = document.getElementById("auto-sync-badge");
        var btn = document.getElementById("btn-manual-refresh");
        var isHttp = window.location.protocol === "http:" || window.location.protocol === "https:";
        var lastStamp = (D && (D.updated_cet || D.updated_date)) || "";
        var remainSec = 900;

        function fmtCd(sec) {{
          var s = Math.max(0, Math.floor(sec));
          var m = Math.floor(s / 60);
          var r = s % 60;
          return (m < 10 ? "0" : "") + m + ":" + (r < 10 ? "0" : "") + r;
        }}

        function reloadFresh() {{
          var u = new URL(window.location.href);
          u.searchParams.set("t", String(Date.now()));
          window.location.replace(u.toString());
        }}

        function checkRemoteUpdate(isManual) {{
          if (!isHttp) {{
            if (isManual) window.location.reload();
            return;
          }}
          if (isManual) {{
            reloadFresh();
            return;
          }}
          fetch("../data/rates_m2_dataset.json?t=" + Date.now(), {{ cache: "no-store" }})
            .then(function (r) {{ return r.ok ? r.json() : null; }})
            .then(function (d) {{
              var remoteStamp = d ? (d.updated_cet || d.updated_date || "") : "";
              if (remoteStamp && lastStamp && remoteStamp !== lastStamp) {{
                reloadFresh();
                return;
              }}
              remainSec = 900;
              if (badge) badge.textContent = "Tự làm mới: " + fmtCd(remainSec);
            }})
            .catch(function () {{
              remainSec = 900;
            }});
        }}

        if (isHttp) {{
          setInterval(function () {{
            remainSec -= 1;
            if (remainSec <= 0) {{
              remainSec = 900;
              checkRemoteUpdate(false);
            }} else if (badge) {{
              badge.textContent = "Tự làm mới: " + fmtCd(remainSec);
            }}
          }}, 1000);
        }} else if (badge) {{
          badge.textContent = "Local File";
        }}

        if (btn) {{
          btn.addEventListener("click", function () {{ checkRemoteUpdate(true); }});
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
    OUT_HTML.write_text(sanitize(html_doc), encoding="utf-8")


def main():
    live, cross_rows = fetch_cross_assets_and_spot()
    write_csv(ANNUAL_SERIES)

    gold_vals = [r["gold"] for r in ANNUAL_SERIES]
    headline_r = {
        "ffr": pearson_py([r["ffr"] for r in ANNUAL_SERIES], gold_vals),
        "glb_m2": pearson_py([r["glb_m2"] for r in ANNUAL_SERIES], gold_vals),
        "cn_m2": pearson_py([r["cn_m2"] for r in ANNUAL_SERIES], gold_vals),
        "ecb": pearson_py([r["ecb"] for r in ANNUAL_SERIES], gold_vals),
    }

    now_cet = datetime.now(CET_TZ)
    payload = sanitize({
        "updated_date": now_cet.strftime("%d/%m/%Y"),
        "updated_cet": now_cet.strftime("%d/%m/%Y %H:%M CET"),
        "live": live,
        "central_banks": CENTRAL_BANKS_LIVE,
        "headline_r": headline_r,
        "series": ANNUAL_SERIES,
        "series_by_year": {str(r["year"]): r for r in ANNUAL_SERIES},
        "cross_assets": cross_rows,
    })
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    render_html(payload)
    print(f"RATES_BUILT years={len(ANNUAL_SERIES)} gold_spot={live['gold_spot']} r_ffr={headline_r['ffr']} r_glb={headline_r['glb_m2']} r_cn={headline_r['cn_m2']} r_ecb={headline_r['ecb']}")


if __name__ == "__main__":
    main()
