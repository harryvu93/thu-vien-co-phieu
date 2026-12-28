import html
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
HUB_PATH = ROOT / "index.html"
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
PRICES_PATH = ROOT / "data" / "prices.json"
RAW_DIR = ROOT / "data" / "raw_yf"
RES_DIR = ROOT / "data" / "research"
BASE13_PATH = ROOT / "data" / "base_13_cards.json"

CET_TZ = ZoneInfo("Europe/Berlin")

PROTECTED_META = {
    "nvda": {"symbol": "NVDA", "category": "Bán dẫn & Phần cứng", "market": "us", "score": 7.1},
    "amzn": {"symbol": "AMZN", "category": "Công nghệ & AI", "market": "us", "score": 7.5},
    "goog": {"symbol": "GOOG", "category": "Công nghệ & AI", "market": "us", "score": 7.8},
    "mu": {"symbol": "MU", "category": "Bán dẫn & Phần cứng", "market": "us", "score": 7.1},
    "oscr": {"symbol": "OSCR", "category": "Y tế & Dược phẩm", "market": "us", "score": 7.4},
    "saab": {"symbol": "SAABb", "category": "Quốc phòng & An ninh", "market": "eu", "score": 6.4},
    "lug": {"symbol": "LUNG", "category": "Khai khoáng & Kim loại", "market": "eu", "score": 7.1},
    "mtrs": {"symbol": "MTRS", "category": "Bán dẫn & Phần cứng", "market": "eu", "score": 6.5},
    "lumi": {"symbol": "LUN", "category": "Khai khoáng & Kim loại", "market": "eu", "score": 6.6},
    "unh": {"symbol": "UNH", "category": "Y tế & Dược phẩm", "market": "us", "score": 7.6},
    "jpm": {"symbol": "JPM", "category": "Tài chính & Ngân hàng", "market": "us", "score": 8.0},
    "sand": {"symbol": "SAND", "category": "Công nghiệp & Ô tô", "market": "eu", "score": 7.6},
    "abb": {"symbol": "ABB", "category": "Công nghiệp & Ô tô", "market": "eu", "score": 7.4},
}


def sanitize(s):
    if s is None:
        return ""
    return str(s).replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def esc(s):
    return html.escape(sanitize(s), quote=True)


def fmt_vi(num, dec=2):
    s = f"{float(num):,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_price(val, cur="USD"):
    if val is None:
        return "N/A"
    v = float(val)
    neg = "-" if v < 0 else ""
    av = abs(v)
    dec = 0 if cur in ("KRW", "JPY") else (1 if (cur == "GBp" and av >= 100) else (2 if av >= 1 else 3))
    ns = fmt_vi(av, dec)
    if cur == "USD":
        return f"{neg}${ns}"
    if cur == "EUR":
        return f"{neg}€{ns}"
    if cur == "GBP":
        return f"{neg}£{ns}"
    return f"{neg}{ns} {cur}"


def fmt_signed_pct(val, dec=1):
    if val is None:
        return "N/A"
    v = float(val)
    sg = "+" if v > 0 else ("-" if v < 0 else "")
    return f"{sg}{fmt_vi(abs(v), dec)}%"


def market_bucket(yf_ticker):
    t = yf_ticker.upper()
    if t.endswith((".ST", ".OL", ".CO", ".HE", ".DE", ".PA", ".MI", ".L", ".SW", ".AS")):
        return "eu"
    if t.endswith((".KS", ".TO", ".T")):
        return "other"
    return "us"


def market_label(yf_ticker):
    t = yf_ticker.upper()
    if t.endswith(".ST"):
        return "Thụy Điển"
    if t.endswith(".OL"):
        return "Na Uy"
    if t.endswith(".CO"):
        return "Đan Mạch"
    if t.endswith(".HE"):
        return "Phần Lan"
    if t.endswith(".DE"):
        return "Đức"
    if t.endswith(".PA"):
        return "Pháp"
    if t.endswith(".AS"):
        return "Hà Lan"
    if t.endswith(".MI"):
        return "Ý"
    if t.endswith(".L"):
        return "Anh (LSE)"
    if t.endswith(".SW"):
        return "Thụy Sĩ"
    if t.endswith(".KS"):
        return "Hàn Quốc"
    if t.endswith(".T"):
        return "Nhật Bản"
    if t.endswith(".TO"):
        return "Canada"
    return "Mỹ"


def ensure_base_13_cache(hub_html):
    if BASE13_PATH.exists():
        return json.loads(BASE13_PATH.read_text(encoding="utf-8"))
    # Extract CSS inside <style>...</style> and all 13 <article class="stock-card">...</article> blocks cleanly
    style_m = re.search(r"<style>(.*?)</style>", hub_html, flags=re.DOTALL)
    css_text = style_m.group(1) if style_m else ""
    cards = re.findall(r'<article class="stock-card".*?</article>', hub_html, flags=re.DOTALL)
    extracted = []
    for c in cards[:13]:
        key_m = re.search(r'data-price-key="([^"]+)"', c)
        slug = key_m.group(1) if key_m else ""
        ev_m = re.search(r'class="scen-tag scen-ev"[^>]*>.*?([+-]\d+[.,]\d+)%.*?</span>', c)
        ev_up = float(ev_m.group(1).replace(",", ".")) if ev_m else 0.0
        extracted.append({"slug": slug, "ev_upside": ev_up, "html": sanitize(c)})
    cache = {"css": sanitize(css_text), "cards": extracted}
    BASE13_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return cache


def sync_progress(progress, scores_by_sym):
    now_cet = datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET")
    progress["updated_at_cet"] = now_cet
    total_done = 0
    total_queued = 0
    for sec in progress["sectors"]:
        s_done = 0
        s_queued = 0
        for c in sec["companies"]:
            sym = c["symbol"]
            if sym in scores_by_sym:
                info = scores_by_sym[sym]
                c["status"] = "done"
                c["slug"] = info["slug"]
                c["has_13f"] = True
                c["score_8"] = info["score"]
                c["has_scenarios"] = True
                s_done += 1
            elif c.get("status") == "done":
                s_done += 1
            else:
                s_queued += 1
        sec["done"] = s_done
        sec["queued"] = s_queued
        total_done += s_done
        total_queued += s_queued
    progress["completed_deep_dive"] = total_done
    progress["remaining_queued"] = total_queued
    PROGRESS_PATH.write_text(json.dumps(progress, ensure_ascii=False, indent=2), encoding="utf-8")
    return progress


def render_price_box(slug, q):
    if not q:
        return f'<!-- PRICE_BOX_{slug}_START --><div class="price-box"><div class="price-main-row"><span class="price-val">N/A</span></div></div><!-- PRICE_BOX_{slug}_END -->'
    cur = q.get("currency", "USD")
    cpct = float(q.get("changePct") or 0.0)
    cabs = float(q.get("changeAbs") or 0.0)
    cls = "pos" if cpct >= 0 else "neg"
    sgn = "+" if cabs > 0 else ("-" if cabs < 0 else "")
    chg_s = f"{fmt_signed_pct(cpct, 2)} ({sgn}{fmt_price(abs(cabs), cur)})"
    dot_cls = "status-dot live" if q.get("sessionCode") == "REGULAR" else "status-dot"
    w52l = fmt_price(q.get("week52Low"), cur) if q.get("week52Low") is not None else "N/A"
    w52h = fmt_price(q.get("week52High"), cur) if q.get("week52High") is not None else "N/A"
    return (
        f'<!-- PRICE_BOX_{slug}_START -->\n'
        f'<div class="price-box">\n'
        f'  <div class="price-main-row"><span class="price-val">{esc(fmt_price(q.get("price"), cur))}</span>'
        f'<span class="price-chg {cls}">{esc(chg_s)}</span></div>\n'
        f'  <div class="price-time"><span class="{dot_cls}"></span>'
        f'<span>{esc(q.get("quoteTimeCET"))} ({esc(q.get("quoteHourLocal"))} · {esc(q.get("sessionStatus"))} {esc(q.get("exchange"))})</span></div>\n'
        f'  <div class="price-sub">52W: {esc(w52l)} - {esc(w52h)} · Nền {esc(q.get("baseLabel"))}: {esc(fmt_price(q.get("basePrice"), cur))} ({esc(fmt_signed_pct(q.get("vsBasePct"), 1))})</div>\n'
        f'</div>\n'
        f'<!-- PRICE_BOX_{slug}_END -->'
    )


def render_new_card(slug, raw, res, q):
    cur = raw["quote"].get("currency", "USD")
    price = float(q["price"]) if q else float(raw["quote"].get("price") or 0.0)
    chg_pct = float(q["changePct"]) if q else float(raw["quote"].get("change_pct") or 0.0)
    scen = res["scenarios"]
    p_bear = float(scen["bear"]["price"])
    p_base = float(scen["base"]["price"])
    p_bull = float(scen["bull"]["price"])
    ev = (scen["bear"]["prob"] * p_bear + scen["base"]["prob"] * p_base + scen["bull"]["prob"] * p_bull) / 100.0
    ev_up = ((ev / price) - 1.0) * 100.0 if price else 0.0
    legends = res["legends"]
    avg_sc = round(sum(float(v["score"]) for v in legends.values()) / 8.0, 1)
    symbol = raw["symbol"]
    name = raw["name"]
    category = res.get("category") or raw.get("category") or ""
    sub_sec = res.get("sub_sector") or ""
    lynch = res.get("lynch_type") or ""
    exch = (q.get("exchange") if q else None) or raw["quote"].get("exchange") or "Market"
    mkt_b = market_bucket(raw["yf_ticker"])
    mkt_lbl = market_label(raw["yf_ticker"])
    mult = raw.get("multiples", {})
    pb = raw.get("profitability_and_balance", {})
    pe_s = f"{fmt_vi(mult['trailing_pe'], 1)}x" if mult.get("trailing_pe") else "N/A"
    fpe_s = f"{fmt_vi(mult['forward_pe'], 1)}x" if mult.get("forward_pe") else "N/A"
    roe_s = f"{fmt_vi(pb['roe'] * 100.0, 1)}%" if pb.get("roe") is not None else "N/A"
    kw = f"{symbol} {name} {category} {sub_sec} {lynch}".lower()
    pb_html = render_price_box(slug, q)
    ev_cls = "text-pos" if ev_up >= 10 else ("text-neg" if ev_up < 0 else "")

    return f"""      <article class="stock-card" data-price-key="{esc(slug)}" data-market="{esc(mkt_b)}" data-sector="{esc(category)}" data-ev="{ev_up:.2f}" data-score="{avg_sc:.1f}" data-chg="{chg_pct:.2f}" data-sym="{esc(symbol)}" data-orig="0" data-keywords="{esc(kw)}">
        <div>
          <div class="card-top">
            <div>
              <div class="ticker-row">
                <span class="ticker">{esc(symbol)}</span>
                <span class="mkt-pill">{esc(exch)} · {esc(mkt_lbl)}</span>
                <span class="sector-pill">{esc(category)}</span>
              </div>
              <div class="company-name">{esc(name)} - {esc(sub_sec)}</div>
            </div>
            {pb_html}
          </div>
          <p class="card-summary" style="margin-top:12px;">{esc(res.get('hero_sub'))}</p>
        </div>
        <div class="card-metrics">
          <div class="metric-cell"><div class="metric-k">8 Huyền thoại</div><div class="metric-v">{esc(fmt_vi(avg_sc, 1))}/10 ({esc(lynch)})</div></div>
          <div class="metric-cell"><div class="metric-k">P/E (Trail / Fwd)</div><div class="metric-v">{esc(pe_s)} / {esc(fpe_s)}</div></div>
          <div class="metric-cell"><div class="metric-k">ROE / EV Upside</div><div class="metric-v {ev_cls}">{esc(roe_s)} / {esc(fmt_signed_pct(ev_up, 1))}</div></div>
        </div>
        <div class="scen-strip">
          <span class="scen-tag scen-bear">Bear: {esc(fmt_price(p_bear, cur))}</span>
          <span class="scen-tag scen-base">Base: {esc(fmt_price(p_base, cur))}</span>
          <span class="scen-tag scen-bull">Bull: {esc(fmt_price(p_bull, cur))}</span>
          <span class="scen-tag scen-ev">EV: {esc(fmt_price(ev, cur))} ({esc(fmt_signed_pct(ev_up, 1))})</span>
        </div>
        <div class="card-foot">
          <span><code>./{esc(slug)}/</code> · 13F + Mô phỏng DCF &amp; 8 Huyền thoại</span>
          <a class="open-btn" href="./{esc(slug)}/index.html">Mở báo cáo -></a>
        </div>
      </article>"""


def main():
    hub_html = HUB_PATH.read_text(encoding="utf-8") if HUB_PATH.exists() else ""
    base_cache = ensure_base_13_cache(hub_html)
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8")) if PRICES_PATH.exists() else {"fetchedAtCET": "", "quotes": {}}
    quotes = prices.get("quotes", {})

    # Collect scores & build card list
    scores_by_sym = {}
    cards_html = []

    # First: the 13 protected originals
    for item in base_cache["cards"]:
        slug = item["slug"]
        meta = PROTECTED_META[slug]
        q = quotes.get(slug)
        chg_pct = float(q.get("changePct") or 0.0) if q else 0.0
        scores_by_sym[meta["symbol"]] = {"slug": slug, "score": meta["score"]}
        card_s = item["html"]
        ev_up_live = float(item["ev_upside"])
        if q and q.get("price") is not None and float(q["price"]) > 0:
            ev_m = re.search(r'class="scen-tag scen-ev"[^>]*>.*?EV:\s*(?:[^\d\-]*)([\d.,]+)', card_s)
            if ev_m:
                try:
                    ev_val = float(ev_m.group(1).replace(".", "").replace(",", "."))
                    ratio = ev_val / float(q["price"])
                    if 0.25 < ratio < 4.0:
                        ev_up_live = round((ratio - 1.0) * 100.0, 2)
                except ValueError:
                    pass
        # Inject missing sort/filter data-* attributes cleanly onto <article ...>
        extra_attrs = (
            f' data-sector="{esc(meta["category"])}" data-ev="{ev_up_live:.2f}" '
            f'data-score="{meta["score"]:.1f}" data-chg="{chg_pct:.2f}" data-sym="{esc(meta["symbol"])}" data-orig="1"'
        )
        card_s = re.sub(r'data-sector="[^"]*"\s*', "", card_s)
        card_s = re.sub(r'data-ev="[^"]*"\s*', "", card_s)
        card_s = re.sub(r'data-score="[^"]*"\s*', "", card_s)
        card_s = re.sub(r'data-chg="[^"]*"\s*', "", card_s)
        card_s = re.sub(r'data-sym="[^"]*"\s*', "", card_s)
        card_s = re.sub(r'data-orig="[^"]*"\s*', "", card_s)
        card_s = card_s.replace("<article class=\"stock-card\"", f"<article class=\"stock-card\"{extra_attrs}", 1)
        # Normalize any market="se" to "eu" filter bucket
        card_s = re.sub(
            rf'<!-- PRICE_BOX_{slug}_START -->.*?<!-- PRICE_BOX_{slug}_END -->',
            lambda _: render_price_box(slug, q),
            card_s,
            flags=re.DOTALL,
        )
        cards_html.append(sanitize(card_s))

    # Next: all completed stocks from data/research/*.json
    for res_file in sorted(RES_DIR.glob("*.json")):
        slug = res_file.stem
        if slug in PROTECTED_META:
            continue
        raw_file = RAW_DIR / f"{slug}.json"
        if not raw_file.exists():
            continue
        raw = json.loads(raw_file.read_text(encoding="utf-8"))
        res = json.loads(res_file.read_text(encoding="utf-8"))
        avg_sc = round(sum(float(v["score"]) for v in res["legends"].values()) / 8.0, 1)
        scores_by_sym[raw["symbol"]] = {"slug": slug, "score": avg_sc}
        cards_html.append(sanitize(render_new_card(slug, raw, res, quotes.get(slug))))

    progress = sync_progress(progress, scores_by_sym)

    done_cnt = progress["completed_deep_dive"]
    total_cnt = progress["total_unique_public"]
    pct_done = round(done_cnt / total_cnt * 100.0, 1) if total_cnt else 100.0
    fetched_cet = prices.get("fetchedAtCET") or datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET")

    # Build sector dropdown options
    sec_options = [f'<option value="all">Tất cả {len(progress["sectors"])} Ngành ({done_cnt} mã)</option>']
    for s in progress["sectors"]:
        sec_options.append(f'<option value="{esc(s["category"])}">{esc(s["category"])} ({s["done"]}/{s["total"]})</option>')

    # Build watchlist tracker cards
    wl_cards = []
    for s in progress["sectors"]:
        pct_s = round((s["done"] / s["total"]) * 100.0) if s["total"] else 100
        chips = []
        for c in s["companies"]:
            sym = c["symbol"]
            if c["status"] == "done" and c.get("slug"):
                chips.append(
                    f'<a class="wl-chip done" href="./{esc(c["slug"])}/index.html" '
                    f'title="{esc(c["name"])} · Điểm 8HT: {c.get("score_8")}/10">'
                    f'{esc(sym)} <span>{esc(str(c.get("score_8") or ""))}</span></a>'
                )
            else:
                chips.append(f'<span class="wl-chip queued" title="{esc(c["name"])} (Đang xếp hàng)">{esc(sym)}</span>')
        wl_cards.append(
            f'<div class="wl-sec-card">'
            f'<div class="wl-sec-head"><strong>{esc(s["category"])}</strong><span>{s["done"]}/{s["total"]} ({pct_s}%)</span></div>'
            f'<div class="wl-bar"><div class="wl-fill" style="width:{pct_s}%"></div></div>'
            f'<div class="wl-chips">{"".join(chips)}</div>'
            f'</div>'
        )

    extra_css = """
    html.dark { color-scheme: dark; }
    .container, .topbar-inner { max-width:1340px; }
    .hero { padding:18px 22px; }
    .controls-row { display:flex; flex-wrap:wrap; gap:10px; align-items:center; width:100%; }
    .hub-select {
      padding:8px 12px; border-radius:9px; border:1px solid var(--border);
      background:var(--bg-card); color:var(--fg); font-size:13px; font-weight:600; cursor:pointer;
    }
    .wl-section { margin:0; }
    .wl-section h2 { font-size:20px; margin:0 0 8px; }
    .wl-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:12px; margin-top:10px; }
    .wl-sec-card { background:var(--bg-card); border:1px solid var(--border); border-radius:12px; padding:14px 16px; }
    .wl-sec-head { display:flex; justify-content:space-between; font-size:13.5px; margin-bottom:8px; gap:8px; }
    .wl-bar { height:7px; border-radius:999px; background:var(--bg-subtle, #e2e8f0); overflow:hidden; margin-bottom:10px; }
    .wl-fill { height:100%; background:linear-gradient(90deg, #0284c7, #10b981); border-radius:999px; }
    .wl-chips { display:flex; flex-wrap:wrap; gap:5px; }
    .wl-chip { display:inline-flex; align-items:center; gap:4px; padding:3px 7px; border-radius:6px; font-size:11.5px; font-weight:700; text-decoration:none; }
    .wl-chip.done { background:rgba(16,185,129,0.14); color:#059669; border:1px solid rgba(16,185,129,0.35); }
    html.dark .wl-chip.done { color:#34d399; }
    .wl-chip.queued { background:rgba(148,163,184,0.12); color:var(--muted); border:1px solid var(--border); }
    .btn-macro { background:linear-gradient(135deg,#0284c7,#10b981); color:#ffffff !important; border:none; font-weight:700; text-decoration:none; }
    .btn-macro:hover { opacity:0.92; text-decoration:none; }
    .btn-rot { background:linear-gradient(135deg,#7c3aed,#0ea5e9); color:#ffffff !important; border:none; font-weight:700; text-decoration:none; }
    .btn-rot:hover { opacity:0.92; text-decoration:none; }
    .btn-rates { background:linear-gradient(135deg,#d97706,#eab308); color:#0b1120 !important; border:none; font-weight:800; text-decoration:none; }
    .btn-rates:hover { opacity:0.92; text-decoration:none; }
    .btn-val { background:linear-gradient(135deg,#059669,#0284c7); color:#ffffff !important; border:none; font-weight:700; text-decoration:none; }
    .btn-val:hover { opacity:0.92; text-decoration:none; }
    .macro-strip {
      background:var(--bg-card); border:1px solid var(--border); border-radius:14px;
      padding:14px 18px; display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
    }
    .macro-pills { display:flex; flex-wrap:wrap; gap:7px; align-items:center; }
    .macro-pill {
      display:inline-flex; align-items:center; gap:5px; padding:5px 10px; border-radius:999px;
      background:var(--bg-subtle, rgba(148,163,184,0.12)); border:1px solid var(--border);
      color:var(--fg); font-size:12px; font-weight:700; text-decoration:none;
    }
    .macro-pill:hover { border-color:var(--primary, #38bdf8); color:var(--primary, #38bdf8); text-decoration:none; }
    """

    prog_json_str = json.dumps(progress, ensure_ascii=False).replace("</", "<\\/")
    prices_json_str = json.dumps(prices, ensure_ascii=False).replace("</", "<\\/")

    unlisted_note = (
        f" + {len(progress['unlisted_watch'])} công ty chưa niêm yết: {', '.join(u['symbol'] for u in progress['unlisted_watch'])}"
        if progress.get("unlisted_watch")
        else " - đã bao gồm 4 mã IPO mới SPCX, FIG, ANT, KLAR"
    )
    out_html = f"""<!DOCTYPE html>
<html lang="vi" class="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <title>Thư viện Phân tích Cổ phiếu Chuyên sâu (8 Huyền thoại · Form 13F · Bear/Base/Bull EV)</title>
  <style>{base_cache['css']}
  {extra_css}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">
        <span class="brand-badge">HUB PHÂN TÍCH</span>
        <span class="brand-title">Thư viện Cổ phiếu 8 Huyền thoại &amp; Form 13F</span>
      </div>
      <div class="top-actions">
        <a class="btn btn-val" href="./valuation/index.html">Định giá Under/Fair/Over</a>
        <a class="btn btn-macro" href="./macro/index.html">Dashboard Vĩ mô &amp; Danh mục</a>
        <a class="btn btn-rot" href="./rotation/index.html">Sector Rotation (RRG)</a>
        <a class="btn btn-rates" href="./rates/index.html">Lãi suất &amp; M2 vs Vàng</a>
        <span class="chip" id="hdr-count">{done_cnt} / {total_cnt} Công ty Niêm yết ({fmt_vi(pct_done, 1)}%)</span>
        <button class="btn" id="theme-toggle" type="button">Đổi Sáng / Tối</button>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="hero">
      <h1>Thư viện Báo cáo Phân tích Doanh nghiệp &amp; Định giá Chuyên sâu</h1>
      <p>
        Hệ thống nghiên cứu độc lập tích hợp chuẩn kiểm toán <strong>8 Huyền thoại Đầu tư</strong> (Graham, I. Fisher, P. Fisher, Buffett, Munger, Lynch, Dalio, Housel), chỉ số đặc thù Section 9 theo từng phân ngành, theo dõi cổ đông tổ chức <strong>Form 13F Q3/2026</strong> và định giá xác suất có trọng số <strong>Bear / Base / Bull (EV)</strong>.
      </p>
      <div class="price-sync-bar">
        <span><span class="status-dot live"></span><strong>Cập nhật giá thị trường:</strong> <span id="sync-time">{esc(fetched_cet)}</span> · <span id="sync-count">{done_cnt} mã đang hiển thị</span></span>
        <span style="display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap"><span>Nguồn: Yahoo Finance (v8/finance/chart)</span><span class="chip" id="auto-sync-badge">Tự làm mới: 15:00</span><button class="btn" id="btn-manual-refresh" type="button" style="padding:4px 10px;font-size:12px">Làm mới</button></span>
      </div>
    </section>

    <section class="macro-strip" id="macro-quick-strip">
      <div>
        <strong style="font-size:14.5px;">Dashboard Tác động Vĩ mô &amp; Stress-Test Danh mục (Ray Dalio · {total_cnt} Mã)</strong>
        <div style="font-size:12.5px;color:var(--muted);">Chọn nhanh cú sốc vĩ mô để xem nhóm Cổ phiếu Hưởng lợi vs. Tổn thương, hoặc kiểm tra riêng các mã bạn đang nắm giữ:</div>
      </div>
      <div class="macro-pills">
        <a class="macro-pill" href="./macro/index.html#fed_hike">Fed Tăng Lãi suất</a>
        <a class="macro-pill" href="./macro/index.html#fed_cut">Fed Hạ Lãi suất</a>
        <a class="macro-pill" style="background:rgba(16,185,129,0.16);color:#10b981;border-color:#10b981;" href="./macro/index.html#indicators">Chỉ số GDP · PCE · PPI · PMI -&gt; Lãi suất</a>
        <a class="macro-pill" href="./macro/index.html#trade_war_tariffs">Thuế quan &amp; Thương chiến</a>
        <a class="macro-pill" href="./macro/index.html#us_elections_policy">Bầu cử &amp; Chính sách Mỹ</a>
        <a class="macro-pill" href="./macro/index.html#inflation_oil_shock">Lạm phát &amp; Giá dầu</a>
        <a class="macro-pill" href="./macro/index.html#geopolitics_nato">Địa chính trị &amp; NATO</a>
        <a class="macro-pill" href="./macro/index.html#ai_capex_slowdown">Chững CapEx AI</a>
        <a class="macro-pill" href="./macro/index.html#credit_recession">Suy thoái &amp; Tín dụng</a>
        <a class="macro-pill" style="background:rgba(56,189,248,0.16);color:var(--primary,#38bdf8);border-color:var(--primary,#38bdf8);" href="./macro/index.html#portfolio-section">Kiểm tra Danh mục Tôi -&gt;</a>
        <a class="macro-pill" style="background:rgba(124,58,237,0.16);color:#a78bfa;border-color:#7c3aed;" href="./rotation/index.html">Sector Rotation RRG (US &amp; Nordic) -&gt;</a>
        <a class="macro-pill" style="background:rgba(234,179,8,0.16);color:#eab308;border-color:#eab308;" href="./rates/index.html">Lãi suất NHTW &amp; M2 vs Vàng -&gt;</a>
        <a class="macro-pill" style="background:rgba(16,185,129,0.16);color:#10b981;border-color:#10b981;" href="./valuation/index.html">Bảng Định giá Under / Fair / Over ({total_cnt} Mã) -&gt;</a>
        <a class="macro-pill" style="background:rgba(239,68,68,0.16);color:#ef4444;border-color:#ef4444;" href="./macro/index.html#cuba_caribbean_crisis">Xung đột Cuba &amp; Caribe (28/12)</a>
      </div>
    </section>

    <section class="wl-section" id="watchlist-tracker">
      <h2>Tiến độ Danh mục Theo dõi Watchlist ({done_cnt} / {total_cnt} Doanh nghiệp Niêm yết)</h2>
      <p style="color:var(--muted);font-size:14px;margin:4px 0 12px;">
        Bao phủ {len(progress['sectors'])} nhóm ngành ({progress['raw_listed_tickers']} mã niêm yết gốc sau khử trùng {progress['dual_listing_pairs']} cặp niêm yết kép = {total_cnt} doanh nghiệp{unlisted_note}).
      </p>
      <div class="wl-grid">
        {''.join(wl_cards)}
      </div>
    </section>

    <section class="controls-bar" style="margin:0;">
      <div class="controls-row">
        <input id="search-input" class="search-input" type="search" placeholder="Tìm mã cổ phiếu, tên doanh nghiệp, sub-sector, từ khóa (VD: NVDA, AAPL, BANK, AI, MINING)..." style="flex:1;min-width:240px;" />
        <select id="sector-filter" class="hub-select">{''.join(sec_options)}</select>
        <select id="sort-select" class="hub-select">
          <option value="default">Sắp xếp: Mặc định (13 Gốc + Theo sóng)</option>
          <option value="ev_desc">EV Upside (%) Cao -&gt; Thấp</option>
          <option value="score_desc">Điểm 8 Huyền thoại Cao -&gt; Thấp</option>
          <option value="chg_desc">Biến động Ngày (%) Cao -&gt; Thấp</option>
          <option value="sym_asc">Mã Cổ phiếu (A -&gt; Z)</option>
        </select>
      </div>
      <div class="filter-group" style="margin-top:10px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
        <button class="filter-btn active" data-mkt="all" type="button">Tất cả Thị trường</button>
        <button class="filter-btn" data-mkt="us" type="button">Mỹ (NYSE / NASDAQ)</button>
        <button class="filter-btn" data-mkt="eu" type="button">Bắc Âu &amp; Châu Âu</button>
        <button class="filter-btn" data-mkt="other" type="button">Châu Á / Canada</button>
        <span style="width:1px;height:18px;background:var(--border-strong);margin:0 2px;"></span>
        <button class="filter-btn active" data-val="all" type="button">Tất cả Định giá</button>
        <button class="filter-btn" data-val="under" type="button">Undervalued (&gt;=+10%)</button>
        <button class="filter-btn" data-val="fair" type="button">Fair (-5%..+10%)</button>
        <button class="filter-btn" data-val="over" type="button">Overvalued (&lt;-5%)</button>
        <span id="visible-counter" style="margin-left:auto;font-size:13px;font-weight:700;color:var(--muted);">Hiển thị: {len(cards_html)} mã</span>
      </div>
    </section>

    <section class="cards-grid" id="cards-grid">
{chr(10).join(cards_html)}
    </section>
  </main>

  <script id="watchlist-snapshot-data" type="application/json">{prog_json_str}</script>
  <script id="price-snapshot-data" type="application/json">{prices_json_str}</script>
  <script>
    (function () {{
      try {{
        if (localStorage.getItem("tvcp_theme") === "light") {{
          document.documentElement.classList.remove("dark");
        }}
      }} catch (e) {{}}
      var btnTheme = document.getElementById("theme-toggle");
      if (btnTheme) {{
        btnTheme.addEventListener("click", function () {{
          var isDark = document.documentElement.classList.toggle("dark");
          try {{ localStorage.setItem("tvcp_theme", isDark ? "dark" : "light"); }} catch (e) {{}}
        }});
      }}
      var grid = document.getElementById("cards-grid");
      var cards = Array.prototype.slice.call(grid.querySelectorAll(".stock-card"));
      var searchEl = document.getElementById("search-input");
      var sectorEl = document.getElementById("sector-filter");
      var sortEl = document.getElementById("sort-select");
      var mktBtns = Array.prototype.slice.call(document.querySelectorAll(".filter-btn[data-mkt]"));
      var valBtns = Array.prototype.slice.call(document.querySelectorAll(".filter-btn[data-val]"));
      var visEl = document.getElementById("visible-counter");
      var activeMkt = "all";
      var activeVal = "all";

      function normMkt(raw) {{
        if (!raw) return "us";
        if (raw === "se") return "eu";
        return raw;
      }}

      function applyFilterAndSort() {{
        var q = (searchEl.value || "").trim().toLowerCase();
        var sec = sectorEl.value || "all";
        var sortMode = sortEl.value || "default";

        var sorted = cards.slice().sort(function (a, b) {{
          if (sortMode === "ev_desc") return (parseFloat(b.getAttribute("data-ev")) || -999) - (parseFloat(a.getAttribute("data-ev")) || -999);
          if (sortMode === "score_desc") return (parseFloat(b.getAttribute("data-score")) || 0) - (parseFloat(a.getAttribute("data-score")) || 0);
          if (sortMode === "chg_desc") return (parseFloat(b.getAttribute("data-chg")) || -999) - (parseFloat(a.getAttribute("data-chg")) || -999);
          if (sortMode === "sym_asc") return (a.getAttribute("data-sym") || "").localeCompare(b.getAttribute("data-sym") || "");
          return 0;
        }});

        var visCount = 0;
        sorted.forEach(function (card) {{
          grid.appendChild(card);
          var cmkt = normMkt(card.getAttribute("data-market"));
          var csec = card.getAttribute("data-sector") || "";
          var txt = (card.getAttribute("data-keywords") || "") + " " + (card.textContent || "").toLowerCase();
          var okMkt = (activeMkt === "all" || cmkt === activeMkt);
          var okSec = (sec === "all" || csec === sec);
          var okQ = (!q || txt.indexOf(q) !== -1);
          var cev = parseFloat(card.getAttribute("data-ev"));
          var okVal = (activeVal === "all") ||
            (activeVal === "under" && !isNaN(cev) && cev >= 10) ||
            (activeVal === "fair" && !isNaN(cev) && cev >= -5 && cev < 10) ||
            (activeVal === "over" && !isNaN(cev) && cev < -5);
          var show = okMkt && okSec && okQ && okVal;
          card.style.display = show ? "" : "none";
          if (show) visCount++;
        }});
        if (visEl) visEl.textContent = "Hiển thị: " + visCount + " / " + cards.length + " mã";
      }}

      mktBtns.forEach(function (b) {{
        b.addEventListener("click", function () {{
          mktBtns.forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          activeMkt = b.getAttribute("data-mkt") || "all";
          applyFilterAndSort();
        }});
      }});
      valBtns.forEach(function (b) {{
        b.addEventListener("click", function () {{
          valBtns.forEach(function (x) {{ x.classList.remove("active"); }});
          b.classList.add("active");
          activeVal = b.getAttribute("data-val") || "all";
          applyFilterAndSort();
        }});
      }});
      searchEl.addEventListener("input", applyFilterAndSort);
      sectorEl.addEventListener("change", applyFilterAndSort);
      sortEl.addEventListener("change", applyFilterAndSort);

      function fmtVi(n, dec) {{
        return Number(n).toLocaleString("vi-VN", {{ minimumFractionDigits: dec, maximumFractionDigits: dec }});
      }}
      function fmtMoney(val, cur, signed) {{
        var n = Number(val);
        var av = Math.abs(n);
        var dec = (cur === "KRW" || cur === "JPY") ? 0 : (cur === "GBp" ? (av >= 100 ? 1 : 2) : (av >= 1 ? 2 : 3));
        var absStr = fmtVi(av, dec);
        var sg = signed ? (n > 0 ? "+" : (n < 0 ? "-" : "")) : (n < 0 ? "-" : "");
        if (cur === "USD") return sg + "$" + absStr;
        if (cur === "EUR") return sg + "€" + absStr;
        if (cur === "GBP") return sg + "£" + absStr;
        return sg + absStr + " " + cur;
      }}
      function fmtPct(val, dec) {{
        var n = Number(val);
        return (n > 0 ? "+" : (n < 0 ? "-" : "")) + fmtVi(Math.abs(n), dec) + "%";
      }}

      function hydratePrices(data) {{
        if (!data || !data.quotes) return;
        var syncEl = document.getElementById("sync-time");
        if (syncEl && data.fetchedAtCET) syncEl.textContent = data.fetchedAtCET;
        cards.forEach(function (card) {{
          var k = card.getAttribute("data-price-key");
          var q = data.quotes[k];
          if (!q) return;
          card.setAttribute("data-chg", String(q.changePct || 0));
          var box = card.querySelector(".price-box");
          if (!box) return;
          var pEl = box.querySelector(".price-val");
          var cEl = box.querySelector(".price-chg");
          var tEl = box.querySelector(".price-time span:last-child");
          var dotEl = box.querySelector(".status-dot");
          var subEl = box.querySelector(".price-sub");
          if (pEl) pEl.textContent = fmtMoney(q.price, q.currency, false);
          if (cEl) {{
            cEl.textContent = fmtPct(q.changePct, 2) + " (" + fmtMoney(q.changeAbs, q.currency, true) + ")";
            cEl.className = "price-chg " + (Number(q.changePct) >= 0 ? "pos" : "neg");
          }}
          if (tEl) tEl.textContent = q.quoteTimeCET + " (" + q.quoteHourLocal + " · " + q.sessionStatus + " " + q.exchange + ")";
          if (dotEl) dotEl.className = "status-dot" + (q.sessionCode === "REGULAR" ? " live" : "");
          if (subEl && q.week52Low != null && q.week52High != null) {{
            subEl.textContent = "52W: " + fmtMoney(q.week52Low, q.currency, false) + " - " + fmtMoney(q.week52High, q.currency, false) + " · Nền " + q.baseLabel + ": " + fmtMoney(q.basePrice, q.currency, false) + " (" + fmtPct(q.vsBasePct, 1) + ")";
          }}
        }});
      }}

      var lastFetchedEpoch = 0;
      var origHydrate = hydratePrices;
      hydratePrices = function (data) {{
        origHydrate(data);
        if (data && data.fetchedAtEpoch) {{
          lastFetchedEpoch = Number(data.fetchedAtEpoch) || lastFetchedEpoch;
        }}
      }};

      try {{
        var snap = JSON.parse(document.getElementById("price-snapshot-data").textContent || "{{}}");
        hydratePrices(snap);
      }} catch (e) {{}}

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

      function fetchLivePrices(isManual) {{
        if (!isHttp) {{
          if (isManual) window.location.reload();
          return;
        }}
        if (manualBtn && isManual) {{
          manualBtn.disabled = true;
          manualBtn.textContent = "Đang tải...";
        }}
        fetch("./data/prices.json?t=" + Date.now(), {{ cache: "no-store" }})
          .then(function (r) {{ return r.ok ? r.json() : null; }})
          .then(function (d) {{
            if (d) {{
              hydratePrices(d);
            }}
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

      if (isHttp) {{
        fetchLivePrices(false);
        setInterval(function () {{
          remainSec -= 1;
          if (remainSec <= 0) {{
            remainSec = 900;
            fetchLivePrices(false);
          }} else if (syncBadge) {{
            syncBadge.textContent = "Tự làm mới: " + fmtCountdown(remainSec);
          }}
        }}, 1000);
      }} else if (syncBadge) {{
        syncBadge.textContent = "Local File";
      }}

      if (manualBtn) {{
        manualBtn.addEventListener("click", function () {{ fetchLivePrices(true); }});
      }}
    }})();
  </script>
<!-- CHATBOT_WIDGET_START -->
<link rel="stylesheet" href="./assets/chatbot.css?v=1" />
<script src="./assets/chatbot.js?v=1" data-root="." data-slug="" defer></script>
<!-- CHATBOT_WIDGET_END -->
</body>
</html>"""

    HUB_PATH.write_text(sanitize(out_html), encoding="utf-8")
    print(f"HUB_REBUILT cards={len(cards_html)} progress={done_cnt}/{total_cnt}")


if __name__ == "__main__":
    main()
