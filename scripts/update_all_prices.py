import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PRICES_PATH = ROOT / "data" / "prices.json"
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
RAW_DIR = ROOT / "data" / "raw_yf"
RES_DIR = ROOT / "data" / "research"

CET_TZ = ZoneInfo("Europe/Berlin")

PROTECTED_ORIGINALS = {
    "oscr": {"ticker": "OSCR", "symbol": "OSCR", "exchange": "NYSE"},
    "nvda": {"ticker": "NVDA", "symbol": "NVDA", "exchange": "NASDAQ"},
    "goog": {"ticker": "GOOG", "symbol": "GOOG", "exchange": "NASDAQ"},
    "googl": {"ticker": "GOOGL", "symbol": "GOOGL", "exchange": "NASDAQ"},
    "amzn": {"ticker": "AMZN", "symbol": "AMZN", "exchange": "NASDAQ"},
    "mu": {"ticker": "MU", "symbol": "MU", "exchange": "NASDAQ"},
    "saab": {"ticker": "SAAB-B.ST", "symbol": "SAAB-B", "exchange": "Nasdaq Stockholm"},
    "lug": {"ticker": "LUG.ST", "symbol": "LUG", "exchange": "Nasdaq Stockholm"},
    "mtrs": {"ticker": "MTRS.ST", "symbol": "MTRS", "exchange": "Nasdaq Stockholm"},
    "lumi": {"ticker": "LUMI.ST", "symbol": "LUMI", "exchange": "Nasdaq Stockholm"},
    "unh": {"ticker": "UNH", "symbol": "UNH", "exchange": "NYSE"},
    "jpm": {"ticker": "JPM", "symbol": "JPM", "exchange": "NYSE"},
    "sand": {"ticker": "SAND.ST", "symbol": "SAND", "exchange": "Nasdaq Stockholm"},
    "abb": {"ticker": "ABB.ST", "symbol": "ABB", "exchange": "Nasdaq Stockholm"},
    "abbn": {"ticker": "ABBN.SW", "symbol": "ABBN", "exchange": "SIX Swiss"},
}


def sanitize(s):
    if s is None:
        return ""
    return str(s).replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def local_tz_for_ticker(ticker, exchange_name):
    t = ticker.upper()
    if t.endswith(".ST"):
        return ZoneInfo("Europe/Stockholm"), "CET/CEST"
    if t.endswith(".OL"):
        return ZoneInfo("Europe/Oslo"), "CET/CEST"
    if t.endswith(".CO"):
        return ZoneInfo("Europe/Copenhagen"), "CET/CEST"
    if t.endswith(".HE"):
        return ZoneInfo("Europe/Helsinki"), "EET/EEST"
    if t.endswith(".DE"):
        return ZoneInfo("Europe/Berlin"), "CET/CEST"
    if t.endswith(".PA"):
        return ZoneInfo("Europe/Paris"), "CET/CEST"
    if t.endswith(".MI"):
        return ZoneInfo("Europe/Rome"), "CET/CEST"
    if t.endswith(".L"):
        return ZoneInfo("Europe/London"), "GMT/BST"
    if t.endswith(".SW"):
        return ZoneInfo("Europe/Zurich"), "CET/CEST"
    if t.endswith(".KS"):
        return ZoneInfo("Asia/Seoul"), "KST"
    if t.endswith(".TO"):
        return ZoneInfo("America/Toronto"), "EST/EDT"
    return ZoneInfo("America/New_York"), "EST/EDT"


def nice_exchange(ticker, raw_exch):
    t = ticker.upper()
    if t.endswith(".ST"):
        return "Nasdaq Stockholm"
    if t.endswith(".OL"):
        return "Oslo Bors"
    if t.endswith(".CO"):
        return "Nasdaq Copenhagen"
    if t.endswith(".HE"):
        return "Nasdaq Helsinki"
    if t.endswith(".DE"):
        return "XETRA"
    if t.endswith(".PA"):
        return "Euronext Paris"
    if t.endswith(".MI"):
        return "Borsa Italiana"
    if t.endswith(".L"):
        return "LSE"
    if t.endswith(".SW"):
        return "SIX Swiss"
    if t.endswith(".KS"):
        return "KRX"
    if t.endswith(".TO"):
        return "TSX"
    ex = str(raw_exch or "")
    if "NY" in ex:
        return "NYSE"
    if "NMS" in ex or "NGM" in ex or "NAS" in ex:
        return "NASDAQ"
    return ex or "US Market"


def fetch_chart_quote(key, ticker, symbol, exchange_hint, base_price, base_date, base_label):
    urls = [
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d",
        f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d",
    ]
    data = None
    last_err = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if data and data.get("chart", {}).get("result"):
                break
        except Exception as e:
            last_err = str(e)
    if not data or not data.get("chart", {}).get("result"):
        raise RuntimeError(f"Failed chart fetch for {ticker}: {last_err}")

    meta = data["chart"]["result"][0]["meta"]
    price = float(meta.get("regularMarketPrice") or meta.get("chartPreviousClose") or base_price or 0)
    prev_close = float(meta.get("chartPreviousClose") or meta.get("previousClose") or price)
    cur = meta.get("currency") or "USD"
    chg_abs = round(price - prev_close, 4)
    chg_pct = round((price - prev_close) / prev_close * 100.0, 2) if prev_close else 0.0
    q_epoch = int(meta.get("regularMarketTime") or datetime.now(timezone.utc).timestamp())
    dt_utc = datetime.fromtimestamp(q_epoch, tz=timezone.utc)
    dt_cet = dt_utc.astimezone(CET_TZ)
    ltz, tz_lbl = local_tz_for_ticker(ticker, exchange_hint)
    dt_loc = dt_utc.astimezone(ltz)
    tz_abbr = dt_loc.tzname() or tz_lbl.split("/")[0]
    w52l = meta.get("fiftyTwoWeekLow")
    w52h = meta.get("fiftyTwoWeekHigh")
    exch = nice_exchange(ticker, exchange_hint or meta.get("exchangeName"))

    # Determine session status cleanly
    sess = "Trong phiên"
    sess_code = "REGULAR"
    cp = meta.get("currentTradingPeriod") or {}
    reg = cp.get("regular") or {}
    if reg.get("end") and q_epoch >= int(reg["end"]) - 60:
        sess = "Đóng cửa"
        sess_code = "CLOSED"
    elif reg.get("start") and q_epoch < int(reg["start"]):
        sess = "Trước phiên"
        sess_code = "PRE"

    bp = float(base_price or price)
    vs_base = round(((price / bp) - 1.0) * 100.0, 2) if bp else 0.0

    return {
        "key": key,
        "ticker": ticker,
        "symbol": symbol,
        "exchange": exch,
        "currency": cur,
        "price": round(price, 4),
        "prevClose": round(prev_close, 4),
        "changeAbs": chg_abs,
        "changePct": chg_pct,
        "quoteEpoch": q_epoch,
        "quoteTimeCET": dt_cet.strftime("%d/%m/%Y %H:%M CET"),
        "quoteTimeLocal": f"{dt_loc.strftime('%d/%m/%Y %H:%M')} {tz_abbr}",
        "quoteHourLocal": f"{dt_loc.strftime('%H:%M')} {tz_abbr}",
        "sessionCode": sess_code,
        "sessionStatus": sess,
        "week52Low": round(float(w52l), 4) if w52l is not None else None,
        "week52High": round(float(w52h), 4) if w52h is not None else None,
        "basePrice": bp,
        "baseDate": base_date or dt_cet.strftime("%d/%m/%Y"),
        "baseLabel": base_label or (base_date[:5] if base_date else dt_cet.strftime("%d/%m")),
        "vsBasePct": vs_base,
    }


def fmt_vi_py(num, dec=2):
    s = f"{float(num):,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_money_py(val, cur, signed=False):
    n = float(val)
    av = abs(n)
    dec = 0 if cur in ("KRW", "JPY") else (1 if (cur == "GBp" and av >= 100) else 2)
    abs_str = fmt_vi_py(av, dec)
    sign = ("+" if n > 0 else ("-" if n < 0 else "")) if signed else ("-" if n < 0 else "")
    return f"{sign}${abs_str}" if cur == "USD" else f"{sign}{abs_str} {cur}"


def fmt_pct_py(val, dec=2):
    n = float(val)
    sign = "+" if n > 0 else ("-" if n < 0 else "")
    return f"{sign}{fmt_vi_py(abs(n), dec)}%"


def update_page_markers(slug, q, fetched_cet, source, googl_q=None, abbn_q=None):
    page_path = ROOT / slug / "index.html"
    if not page_path.exists():
        return
    txt = page_path.read_text(encoding="utf-8")

    # Update MARKET_PRICE_JS fallback JSON inside script cleanly
    fallback_obj = {
        "key": slug,
        "fetchedAtCET": fetched_cet,
        "source": source,
        "quote": q,
        "googl": googl_q if slug == "goog" else None,
        "abbn": abbn_q if slug == "abb" else None,
    }
    fb_json = json.dumps(fallback_obj, ensure_ascii=False).replace("</", "<\\/")
    txt_new, n_js = re.subn(
        r"(<!-- MARKET_PRICE_JS_START -->\s*<script>\s*\(function\s*\(\)\s*\{\s*var fallback = )\{.*?\}(;)",
        lambda m: m.group(1) + fb_json + m.group(2),
        txt,
        flags=re.DOTALL,
    )

    # Also update visible SSR numbers inside MARKET_PRICE_BAR_START..END
    cur = q["currency"]
    chg_text = f"{fmt_money_py(q['changeAbs'], cur, True)} / {fmt_pct_py(q['changePct'], 2)}"
    pill_cls = "pos" if q["changePct"] >= 0 else "neg"
    prev_text = f"Đóng cửa phiên trước: {fmt_money_py(q['prevClose'], cur)}"
    if slug == "goog" and googl_q:
        prev_text = f"GOOGL: {fmt_money_py(googl_q['price'], googl_q['currency'])} ({fmt_pct_py(googl_q['changePct'], 2)}) · Trước: {fmt_money_py(q['prevClose'], cur)}"
    elif slug == "abb" and abbn_q:
        prev_text = f"ABBN (SIX): {fmt_money_py(abbn_q['price'], abbn_q['currency'])} ({fmt_pct_py(abbn_q['changePct'], 2)}) · Trước: {fmt_money_py(q['prevClose'], cur)}"

    dot_cls = "mpb-dot live" if q["sessionCode"] == "REGULAR" else "mpb-dot"
    sess_txt = f"{q['sessionStatus']} {q['exchange']}" if q["exchange"] == "Nasdaq Stockholm" else f"{q['quoteHourLocal']} · {q['sessionStatus']} {q['exchange']}"
    w52 = f"{fmt_money_py(q['week52Low'], cur)} - {fmt_money_py(q['week52High'], cur)}" if (q.get("week52Low") is not None and q.get("week52High") is not None) else "N/A"
    bar_html = f"""<!-- MARKET_PRICE_BAR_START -->
<div class="market-price-bar" id="market-price-bar" data-price-key="{slug}">
  <div class="mpb-grid">
    <div class="mpb-cell">
      <div class="mpb-k">Thị giá mới nhất ({q['exchange']}: {q['symbol']})</div>
      <div class="mpb-v"><span id="mpb-price">{fmt_money_py(q['price'], cur)}</span><span id="mpb-chg" class="mpb-pill {pill_cls}">{chg_text}</span></div>
      <div class="mpb-sub" id="mpb-prev">{prev_text}</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Ngày &amp; Giờ chốt giá</div>
      <div class="mpb-v"><span class="{dot_cls}" id="mpb-dot"></span><span id="mpb-time-cet">{q['quoteTimeCET']}</span></div>
      <div class="mpb-sub" id="mpb-session">{sess_txt}</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Biên độ 52 tuần &amp; Đồng bộ</div>
      <div class="mpb-v" id="mpb-52w">{w52}</div>
      <div class="mpb-sub" id="mpb-sync">Đồng bộ: {fetched_cet} · {source}</div>
    </div>
    <div class="mpb-cell">
      <div class="mpb-k">Mốc giá nền lập BCTC</div>
      <div class="mpb-v" id="mpb-base">{fmt_money_py(q['basePrice'], cur)} ({q['baseDate']})</div>
      <div class="mpb-sub" id="mpb-vs-base">Biến động từ ngày lập: {fmt_pct_py(q['vsBasePct'], 1)} (bảng định giá neo giá nền)</div>
    </div>
  </div>
</div>
<!-- MARKET_PRICE_BAR_END -->"""

    txt_new = re.sub(
        r"<!-- MARKET_PRICE_BAR_START -->.*?<!-- MARKET_PRICE_BAR_END -->",
        lambda _: bar_html,
        txt_new,
        flags=re.DOTALL,
    )
    txt_new = sanitize(txt_new)
    if txt_new != txt:
        page_path.write_text(txt_new, encoding="utf-8")


def main():
    old_prices = {}
    if PRICES_PATH.exists():
        old_prices = json.loads(PRICES_PATH.read_text(encoding="utf-8")).get("quotes", {})

    targets = {}
    for k, meta in PROTECTED_ORIGINALS.items():
        old = old_prices.get(k, {})
        targets[k] = {
            "ticker": meta["ticker"],
            "symbol": meta["symbol"],
            "exchange": meta["exchange"],
            "basePrice": old.get("basePrice"),
            "baseDate": old.get("baseDate"),
            "baseLabel": old.get("baseLabel"),
        }

    for res_file in sorted(RES_DIR.glob("*.json")):
        slug = res_file.stem
        if slug in targets:
            continue
        raw_file = RAW_DIR / f"{slug}.json"
        if not raw_file.exists():
            continue
        raw = json.loads(raw_file.read_text(encoding="utf-8"))
        old = old_prices.get(slug, {})
        bdate = old.get("baseDate") or (raw.get("fetched_at_cet", "03/12/2026").split(" ")[0])
        targets[slug] = {
            "ticker": raw["yf_ticker"],
            "symbol": raw["symbol"],
            "exchange": raw["quote"].get("exchange"),
            "basePrice": old.get("basePrice") or raw["quote"].get("price"),
            "baseDate": bdate,
            "baseLabel": old.get("baseLabel") or bdate[:5],
        }

    now_cet = datetime.now(CET_TZ)
    fetched_cet = now_cet.strftime("%d/%m/%Y %H:%M CET")
    source = "Yahoo Finance (v8/finance/chart)"
    quotes = {}
    errs = []

    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = {
            ex.submit(
                fetch_chart_quote,
                k,
                v["ticker"],
                v["symbol"],
                v["exchange"],
                v["basePrice"],
                v["baseDate"],
                v["baseLabel"],
            ): k
            for k, v in targets.items()
        }
        for fut in as_completed(futs):
            k = futs[fut]
            try:
                quotes[k] = fut.result()
            except Exception as e:
                if k in old_prices:
                    quotes[k] = old_prices[k]
                errs.append((k, str(e)))

    # Order deterministically
    ordered_quotes = {k: quotes[k] for k in sorted(quotes.keys())}
    payload = {
        "fetchedAtEpoch": int(now_cet.timestamp()),
        "fetchedAtCET": fetched_cet,
        "source": source,
        "quotes": ordered_quotes,
    }
    PRICES_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    googl_q = ordered_quotes.get("googl")
    abbn_q = ordered_quotes.get("abbn")
    for k in ordered_quotes:
        if k in ("googl", "abbn"):
            continue
        update_page_markers(k, ordered_quotes[k], fetched_cet, source, googl_q, abbn_q)

    print(f"PRICES_UPDATED count={len(ordered_quotes)} err={len(errs)} at='{fetched_cet}'")
    if errs:
        print("ERRORS:", errs[:10])


if __name__ == "__main__":
    main()
