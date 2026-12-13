import json
import math
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
RAW_DIR = ROOT / "data" / "raw_yf"
RAW_DIR.mkdir(parents=True, exist_ok=True)

CET_TZ = ZoneInfo("Europe/Berlin")

SLUG_MAP = {
    "AAPL": "aapl", "DELL": "dell", "AVGO": "avgo", "AMD": "amd", "SKHY": "skhy",
    "TSM": "tsm", "LRCX": "lrcx", "AMAT": "amat", "MRVL": "mrvl", "QCOM": "qcom", "INTC": "intc",
    "MSFT": "msft", "META": "meta", "ORCL": "orcl", "PLTR": "pltr", "CRWV": "crwv", "NBIS": "nbis",
    "DUOL": "duol", "ZM": "zm", "SHOP": "shop", "GRAB": "grab", "ADBE": "adbe", "NOW": "now", "CRM": "crm", "UBER": "uber",
    "AZN": "azn", "LLY": "lly", "NVO": "nvo", "ABBV": "abbv", "PFE": "pfe", "JNJ": "jnj",
    "ELV": "elv", "CNC": "cnc", "CI": "ci", "HUM": "hum", "CVS": "cvs",
    "V": "v", "MA": "ma", "C": "c", "WFC": "wfc", "BAC": "bac", "AXP": "axp",
    "SOFI": "sofi", "HOOD": "hood", "COIN": "coin", "CRCL": "crcl", "ETOR": "etor",
    "DBKGn": "dbk", "SWEDa": "sweda", "NDASE": "ndase", "SHBa": "shba", "SEBa": "seba",
    "AVANZ": "avanz", "DANSKE": "danske",
    "XOM": "xom", "CVX": "cvx", "COP": "cop", "CNQ": "cnq", "AKER": "aker", "AKRBP": "akrbp",
    "EQNR": "eqnr", "SHELI": "sheli",
    "RTX": "rtx", "LMT": "lmt", "RR": "rr", "RHMG": "rhmg", "KOG": "kog", "NTRS": "ntrs",
    "LDOF": "ldof", "DAST": "dast", "HAGG": "hagg", "TCFP": "tcfp",
    "VOLVb": "volvb", "AIR": "air", "TSLA": "tsla", "BA": "ba", "GEV": "gev", "ENR1n": "enr1n",
    "GE": "ge", "GD": "gd", "CAT": "cat", "DE": "de", "FSLR": "fslr", "GM": "gm", "F": "f", "ATCOb": "atcob",
    "SSABb": "ssabb", "NUE": "nue", "FCX": "fcx", "BOL": "bol", "NEM": "nem", "B": "b",
    "MSA": "msa", "MP": "mp", "UAMY": "uamy",
    "OREP": "orep", "EVOs": "evos", "APOTEA": "apotea", "AXFO": "axfo", "CLASb": "clasb",
    "RCL": "rcl", "ANF": "anf", "LULU": "lulu",
    "MCD": "mcd", "PEP": "pep", "KO": "ko", "COST": "cost", "WMT": "wmt",
    "ABNB": "abnb", "BKNG": "bkng", "HD": "hd",
    "FIA1S": "fia1s", "LHAG": "lhag", "UAL": "ual", "RYAAY": "ryaay", "NAS": "nas", "DAL": "dal", "AAL": "aal",
    "SPCX": "spcx", "FIG": "fig", "ANT": "ant", "KLAR": "klar",
    "PANW": "panw", "CRWD": "crwd", "FTNT": "ftnt", "NET": "net", "ZS": "zs",
    "OKTA": "okta", "CHKP": "chkp", "GEN": "gen", "S": "s", "AKAM": "akam",
    "BRKb": "brkb", "9984": "9984", "BN": "bn", "PRX": "prx", "INVEb": "inveb", "INDUc": "induc",
    "GSAT": "gsat", "VZ": "vz", "TMUS": "tmus", "TEL": "tel", "ERICb": "ericb", "TEL2b": "tel2b", "TELIA": "telia",
}


def sanitize(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def clean_num(val):
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 6)
    except Exception:
        return None


def df_val(df, candidates, col):
    if df is None or df.empty or col not in df.columns:
        return None
    idx_map = {str(i).lower(): i for i in df.index}
    for name in candidates:
        key = name.lower()
        if key in idx_map:
            v = df.loc[idx_map[key], col]
            return clean_num(v)
    return None


def extract_periods(inc, bal, cf, limit):
    cols = []
    if inc is not None and not inc.empty:
        cols = list(inc.columns)
    elif bal is not None and not bal.empty:
        cols = list(bal.columns)
    elif cf is not None and not cf.empty:
        cols = list(cf.columns)
    rows = []
    for col in cols[:limit]:
        period_str = str(col)[:10]
        ocf = df_val(cf, ["Operating Cash Flow", "Total Cash From Operating Activities", "Cash Flow From Continuing Operating Activities"], col)
        capex = df_val(cf, ["Capital Expenditure", "Purchase Of PPE", "Capital Expenditures"], col)
        fcf = df_val(cf, ["Free Cash Flow"], col)
        if fcf is None and ocf is not None and capex is not None:
            fcf = round(ocf + capex if capex < 0 else ocf - capex, 2)
        rows.append({
            "period": period_str,
            "revenue": df_val(inc, ["Total Revenue", "Operating Revenue"], col),
            "gross_profit": df_val(inc, ["Gross Profit"], col),
            "operating_income": df_val(inc, ["Operating Income", "Operating Profit", "EBIT"], col),
            "net_income": df_val(inc, ["Net Income", "Net Income Common Stockholders", "Net Income Continuous Operations"], col),
            "ebitda": df_val(inc, ["EBITDA", "Normalized EBITDA"], col),
            "eps_diluted": df_val(inc, ["Diluted EPS", "Basic EPS"], col),
            "operating_cashflow": ocf,
            "capex": capex,
            "free_cashflow": fcf,
            "total_cash": df_val(bal, ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"], col),
            "total_debt": df_val(bal, ["Total Debt", "Long Term Debt"], col),
            "equity": df_val(bal, ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"], col),
            "receivables": df_val(bal, ["Accounts Receivable", "Receivables"], col),
            "inventory": df_val(bal, ["Inventory"], col),
        })
    return rows


def extract_holders(df, limit):
    if df is None or df.empty:
        return []
    out = []
    for _, row in df.head(limit).iterrows():
        dt = row.get("Date Reported")
        dt_str = str(dt)[:10] if dt is not None else None
        out.append({
            "holder": str(row.get("Holder", "")).strip(),
            "pct_held": clean_num(row.get("pctHeld")),
            "shares": clean_num(row.get("Shares")),
            "value": clean_num(row.get("Value")),
            "pct_change": clean_num(row.get("pctChange")),
            "date_reported": dt_str,
        })
    return out


def fetch_one(comp):
    symbol = comp["symbol"]
    yf_ticker = comp["yf_ticker"]
    slug = SLUG_MAP[symbol]
    out_path = RAW_DIR / f"{slug}.json"
    if out_path.exists() and "--force" not in sys.argv:
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
            if existing.get("quote", {}).get("price") is not None:
                return slug, "cached"
        except Exception:
            pass

    last_err = None
    for attempt in range(3):
        try:
            t = yf.Ticker(yf_ticker)
            info = t.info or {}
            price = clean_num(info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose"))
            prev_close = clean_num(info.get("regularMarketPreviousClose") or info.get("previousClose"))
            if price is None:
                hist = t.history(period="5d")
                if hist is not None and not hist.empty:
                    price = clean_num(hist["Close"].iloc[-1])
                    if len(hist) >= 2:
                        prev_close = clean_num(hist["Close"].iloc[-2])

            if price is None:
                raise ValueError(f"Missing price for {yf_ticker}")

            change_abs = round(price - prev_close, 4) if (price is not None and prev_close) else None
            change_pct = round((price - prev_close) / prev_close * 100.0, 2) if (price is not None and prev_close) else None

            q_inc = getattr(t, "quarterly_income_stmt", None)
            q_bal = getattr(t, "quarterly_balance_sheet", None)
            q_cf = getattr(t, "quarterly_cashflow", None)
            a_inc = getattr(t, "income_stmt", None)
            a_bal = getattr(t, "balance_sheet", None)
            a_cf = getattr(t, "cashflow", None)

            major_dict = {}
            try:
                mh = t.major_holders
                if mh is not None and not mh.empty:
                    for idx, r in mh.iterrows():
                        key = str(idx).strip()
                        val = clean_num(r.iloc[0]) if len(r) > 0 else None
                        major_dict[key] = val
            except Exception:
                pass

            inst_list = []
            try:
                inst_list = extract_holders(t.institutional_holders, 10)
            except Exception:
                pass

            mf_list = []
            try:
                mf_list = extract_holders(t.mutualfund_holders, 8)
            except Exception:
                pass

            officers = []
            for o in (info.get("companyOfficers") or [])[:8]:
                officers.append({
                    "name": o.get("name"),
                    "title": o.get("title"),
                    "age": o.get("age"),
                    "total_pay": clean_num(o.get("totalPay")),
                    "exercised_value": clean_num(o.get("exercisedValue")),
                })

            news_items = []
            try:
                for n in (t.news or [])[:6]:
                    content = n.get("content") if isinstance(n.get("content"), dict) else n
                    title = content.get("title") or n.get("title")
                    pub = None
                    if isinstance(content.get("provider"), dict):
                        pub = content["provider"].get("displayName")
                    else:
                        pub = n.get("publisher")
                    pub_date = content.get("pubDate") or n.get("providerPublishTime")
                    news_items.append({
                        "title": title,
                        "publisher": pub,
                        "published": str(pub_date)[:19] if pub_date else None,
                    })
            except Exception:
                pass

            now_cet = datetime.now(CET_TZ)
            payload = {
                "slug": slug,
                "symbol": symbol,
                "yf_ticker": yf_ticker,
                "name": comp.get("name") or info.get("longName") or info.get("shortName") or symbol,
                "category": comp["category"],
                "alt_listings": comp.get("alt_listings", []),
                "fetched_at_cet": now_cet.strftime("%d/%m/%Y %H:%M CET"),
                "fetched_at_epoch": int(now_cet.timestamp()),
                "quote": {
                    "price": price,
                    "prev_close": prev_close,
                    "change_abs": change_abs,
                    "change_pct": change_pct,
                    "currency": info.get("currency") or "USD",
                    "financial_currency": info.get("financialCurrency") or info.get("currency") or "USD",
                    "exchange": info.get("exchange") or info.get("fullExchangeName"),
                    "market_cap": clean_num(info.get("marketCap")),
                    "enterprise_value": clean_num(info.get("enterpriseValue")),
                    "week52_low": clean_num(info.get("fiftyTwoWeekLow")),
                    "week52_high": clean_num(info.get("fiftyTwoWeekHigh")),
                    "beta": clean_num(info.get("beta")),
                    "shares_outstanding": clean_num(info.get("sharesOutstanding")),
                    "implied_shares_outstanding": clean_num(info.get("impliedSharesOutstanding")),
                    "float_shares": clean_num(info.get("floatShares")),
                },
                "multiples": {
                    "trailing_pe": clean_num(info.get("trailingPE")),
                    "forward_pe": clean_num(info.get("forwardPE")),
                    "price_to_book": clean_num(info.get("priceToBook")),
                    "price_to_sales": clean_num(info.get("priceToSalesTrailing12Months")),
                    "ev_to_ebitda": clean_num(info.get("enterpriseToEbitda")),
                    "ev_to_revenue": clean_num(info.get("enterpriseToRevenue")),
                    "peg_ratio": clean_num(info.get("trailingPegRatio")),
                    "dividend_yield": clean_num(info.get("dividendYield")),
                    "payout_ratio": clean_num(info.get("payoutRatio")),
                },
                "profitability_and_balance": {
                    "total_revenue": clean_num(info.get("totalRevenue")),
                    "ebitda": clean_num(info.get("ebitda")),
                    "gross_margins": clean_num(info.get("grossMargins")),
                    "operating_margins": clean_num(info.get("operatingMargins")),
                    "ebitda_margins": clean_num(info.get("ebitdaMargins")),
                    "profit_margins": clean_num(info.get("profitMargins")),
                    "roe": clean_num(info.get("returnOnEquity")),
                    "roa": clean_num(info.get("returnOnAssets")),
                    "revenue_growth": clean_num(info.get("revenueGrowth")),
                    "earnings_growth": clean_num(info.get("earningsGrowth")),
                    "total_cash": clean_num(info.get("totalCash")),
                    "total_debt": clean_num(info.get("totalDebt")),
                    "debt_to_equity": clean_num(info.get("debtToEquity")),
                    "current_ratio": clean_num(info.get("currentRatio")),
                    "quick_ratio": clean_num(info.get("quickRatio")),
                    "free_cashflow": clean_num(info.get("freeCashflow")),
                    "operating_cashflow": clean_num(info.get("operatingCashflow")),
                },
                "analyst_targets": {
                    "target_mean": clean_num(info.get("targetMeanPrice")),
                    "target_low": clean_num(info.get("targetLowPrice")),
                    "target_high": clean_num(info.get("targetHighPrice")),
                    "target_median": clean_num(info.get("targetMedianPrice")),
                    "recommendation_key": info.get("recommendationKey"),
                    "number_of_analyst_opinions": info.get("numberOfAnalystOpinions"),
                },
                "profile": {
                    "sector_yf": info.get("sector"),
                    "industry_yf": info.get("industry"),
                    "country": info.get("country"),
                    "website": info.get("website"),
                    "full_time_employees": info.get("fullTimeEmployees"),
                    "long_business_summary": info.get("longBusinessSummary"),
                },
                "officers": officers,
                "ownership_summary": {
                    "held_percent_insiders": clean_num(info.get("heldPercentInsiders")),
                    "held_percent_institutions": clean_num(info.get("heldPercentInstitutions")),
                    "major_holders": major_dict,
                },
                "institutional_holders": inst_list,
                "mutualfund_holders": mf_list,
                "quarterly_financials": extract_periods(q_inc, q_bal, q_cf, 6),
                "annual_financials": extract_periods(a_inc, a_bal, a_cf, 4),
                "news": news_items,
            }
            payload = sanitize(payload)
            out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return slug, "ok"
        except Exception as e:
            last_err = str(e)
            time.sleep(1.0 * (attempt + 1))
    return slug, f"ERR: {last_err}"


def main():
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    queued = []
    for sec in progress["sectors"]:
        for c in sec["companies"]:
            if c["status"] == "queued":
                queued.append(c)

    print(f"Queued count: {len(queued)}")
    missing_map = [c["symbol"] for c in queued if c["symbol"] not in SLUG_MAP]
    if missing_map:
        print(f"Missing SLUG_MAP entries: {missing_map}")
        sys.exit(1)

    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_one, c): c for c in queued}
        for fut in as_completed(futs):
            slug, status = fut.result()
            results.append((slug, status))
            if status.startswith("ERR"):
                print(f"[FAIL] {slug}: {status}")

    ok_cnt = sum(1 for _, s in results if s in ("ok", "cached"))
    err_cnt = len(results) - ok_cnt
    print(f"FETCH_SUMMARY total={len(results)} ok={ok_cnt} err={err_cnt}")
    if err_cnt > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
