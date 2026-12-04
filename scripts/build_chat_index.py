import html as html_lib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "data" / "research"
RAW_DIR = ROOT / "data" / "raw_yf"
PROGRESS_PATH = ROOT / "data" / "watchlist_progress.json"
PRICES_PATH = ROOT / "data" / "prices.json"
BASE13_PATH = ROOT / "data" / "base_13_cards.json"
OUT_PATH = ROOT / "data" / "chat_index.json"

LEGEND_KEYS = [
    ("graham", "Graham", ["graham"]),
    ("irving_fisher", "I. Fisher", ["irving fisher", "i. fisher"]),
    ("philip_fisher", "P. Fisher", ["philip fisher", "p. fisher"]),
    ("buffett", "Buffett", ["buffett"]),
    ("munger", "Munger", ["munger"]),
    ("lynch", "Lynch", ["lynch"]),
    ("dalio", "Dalio", ["dalio"]),
    ("housel", "Housel", ["housel"]),
]


def sanitize(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ").strip()
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html_lib.unescape(s)
    return sanitize(re.sub(r"\s+", " ", s))


def parse_vi_num(s):
    if not s:
        return None
    m = re.search(r"-?\d[\d.,]*", str(s))
    if not m:
        return None
    tok = m.group(0)
    # Handle Vietnamese formatting: dots are thousand separators if followed by 3 digits
    if "," in tok:
        tok = tok.replace(".", "").replace(",", ".")
    else:
        if re.match(r"^-?\d{1,3}(\.\d{3})+$", tok):
            tok = tok.replace(".", "")
    try:
        return float(tok)
    except Exception:
        return None


def trunc(s, n=180):
    s = sanitize(s or "")
    if len(s) <= n:
        return s
    return s[: n - 3].rstrip() + "..."


def extract_orig_details(slug, card_html, wp_comp, q):
    page_path = ROOT / slug / "index.html"
    txt = page_path.read_text(encoding="utf-8") if page_path.exists() else ""

    # Summary & hero
    sum_m = re.search(r'class="card-summary"[^>]*>(.*?)</p>', card_html, re.S)
    hero_sub = strip_tags(sum_m.group(1)) if sum_m else ""
    hsub_m = re.search(r'class="hero-sub"[^>]*>(.*?)</p>', txt, re.S)
    if hsub_m:
        hero_sub = strip_tags(hsub_m.group(1))

    # Scenarios from card .scen-strip and page .scen-prob
    tags = dict(re.findall(r'class="scen-tag ([^"]+)"[^>]*>([^<]+)<', card_html))
    bear_p = parse_vi_num(tags.get("scen-bear"))
    base_p = parse_vi_num(tags.get("scen-base"))
    bull_p = parse_vi_num(tags.get("scen-bull"))
    ev_str = tags.get("scen-ev", "")
    # Extract EV price before "("
    ev_p = parse_vi_num(ev_str.split("(")[0]) if ev_str else None

    sec_scen_idx = txt.find('id="sec-scenarios"')
    probs = [25, 50, 25]
    if sec_scen_idx != -1:
        found_probs = re.findall(r'scen-prob[^>]*>[^0-9]*(\d+)%', txt[sec_scen_idx : sec_scen_idx + 18000])
        if len(found_probs) >= 3:
            probs = [int(found_probs[0]), int(found_probs[1]), int(found_probs[2])]

    price = float(q.get("price") or 0.0) if q else 0.0
    if ev_p is None and bear_p is not None and base_p is not None and bull_p is not None:
        ev_p = round((probs[0] * bear_p + probs[1] * base_p + probs[2] * bull_p) / 100.0, 2)
    ev_up = round(((ev_p / price) - 1.0) * 100.0, 2) if (ev_p is not None and price) else 0.0

    # Legend scores
    legends = {}
    for k, label, aliases in LEGEND_KEYS:
        sc = None
        for al in aliases:
            pat = re.compile(rf'(?:{re.escape(al)})[^<\n]{{0,90}}?(\d+(?:[.,]\d+)?)\s*/\s*10', re.I)
            m = pat.search(txt)
            if m:
                val = parse_vi_num(m.group(1))
                if val is not None and 0 <= val <= 10:
                    sc = val
                    break
        if sc is None:
            sc = float(wp_comp.get("score_8") or 7.0)
        legends[k] = {"score": round(sc, 1), "verdict": ""}

    # Try parsing JS legend arrays for pages like LUG where text cards lack "/10"
    if slug == "lug":
        m_arr = re.findall(r'\{[^}]*score\s*:\s*(\d+(?:[.,]\d+)?)[^}]*\}', txt)
        if len(m_arr) >= 8:
            for (k, _, _), val_s in zip(LEGEND_KEYS, m_arr[:8]):
                legends[k]["score"] = float(val_s.replace(",", "."))

    score_avg = float(wp_comp.get("score_8") or round(sum(v["score"] for v in legends.values()) / 8.0, 1))

    # Extract 13F section snippet
    inst_pct = "N/A"
    top2 = "Xem chi tiết trong báo cáo"
    hf_sig = "Theo dõi 13F"
    m13 = re.search(r'(?:Sở hữu Tổ chức|Form 13F)[^<]*</h2>(.*?)</section>', txt, re.S | re.I)
    if m13:
        sec13 = strip_tags(m13.group(1))
        p_m = re.search(r'(\d+(?:[.,]\d+)?%)', sec13)
        if p_m:
            inst_pct = p_m.group(1)
        top2 = trunc(sec13, 140)

    # Extract Munger reasons & falsification triggers from bullet lists in legend section
    reasons = []
    triggers = []
    leg_idx = txt.find("legend-audit")
    if leg_idx != -1:
        leg_sec = txt[leg_idx : leg_idx + 12000]
        for ul in re.findall(r"<ul[^>]*>(.*?)</ul>", leg_sec, re.S):
            items = [trunc(strip_tags(li), 170) for li in re.findall(r"<li[^>]*>(.*?)</li>", ul, re.S)]
            joined = " ".join(items).lower()
            if items and not reasons and ("không nên mua" in leg_sec[max(0, leg_sec.find(ul) - 200) : leg_sec.find(ul)].lower() or "rủi ro" in joined):
                reasons = items[:4]
            elif items and not triggers:
                triggers = items[:3]
    if not reasons:
        reasons = [trunc(hero_sub, 160)]

    # Metrics from card
    metrics = {}
    for mc in re.findall(r'class="metric-k">([^<]+)</div><div class="metric-v[^"]*">([^<]+)</div>', card_html):
        metrics[strip_tags(mc[0])] = strip_tags(mc[1])

    exch = (q.get("exchange") if q else None) or ("Nasdaq Stockholm" if (wp_comp.get("yf_ticker") or "").endswith(".ST") else "US")
    cur = (q.get("currency") if q else None) or ("SEK" if exch == "Nasdaq Stockholm" else "USD")
    fin_cur = "CHF" if slug == "abb" else ("SEK" if cur == "SEK" else "USD")

    sub_m = re.search(r'class="sector-pill">([^<]+)<', card_html)
    sub_sec = strip_tags(sub_m.group(1)) if sub_m else wp_comp.get("category", "")

    rec = {
        "slug": slug,
        "symbol": wp_comp["symbol"],
        "yf_ticker": wp_comp["yf_ticker"],
        "name": wp_comp["name"],
        "category": wp_comp["category"],
        "sub_sector": sub_sec,
        "lynch_type": "Stalwart",
        "exchange": exch,
        "currency": cur,
        "fin_currency": fin_cur,
        "is_original": True,
        "price": round(price, 4),
        "prev_close": q.get("prevClose") if q else None,
        "change_pct": q.get("changePct") if q else None,
        "base_price": q.get("basePrice") if q else None,
        "base_date": q.get("baseDate") if q else None,
        "vs_base_pct": q.get("vsBasePct") if q else None,
        "w52_low": q.get("week52Low") if q else None,
        "w52_high": q.get("week52High") if q else None,
        "market_cap": None,
        "pe_trail": parse_vi_num(metrics.get("Trailing P/E")),
        "pe_fwd": parse_vi_num(metrics.get("FY28E P/E") or metrics.get("Forward P/E")),
        "pb": None,
        "ev_ebitda": None,
        "rev_growth": None,
        "gross_margin": None,
        "ebit_margin": None,
        "roe": None,
        "fcf": None,
        "cash": None,
        "debt": None,
        "div_yield": None,
        "beta": None,
        "target_mean": None,
        "shares_m": None,
        "implied_shares_m": None,
        "bear": bear_p,
        "base": base_p,
        "bull": bull_p,
        "bear_prob": probs[0],
        "base_prob": probs[1],
        "bull_prob": probs[2],
        "ev": ev_p,
        "ev_upside": ev_up,
        "buy_zone": "Xem bảng kịch bản 7B trong báo cáo",
        "hold_zone": "Theo dõi theo BCTC quý",
        "trim_zone": "Tiếp cận Bull Case",
        "score_avg": score_avg,
        "legends": legends,
        "hero_sub": trunc(hero_sub, 240),
        "verdict_summary": trunc(hero_sub, 260),
        "inst_pct": inst_pct,
        "insider_pct": "Xem 13F",
        "top2_summary": top2,
        "hf_signal": hf_sig,
        "reasons_not_to_buy": reasons,
        "falsification_triggers": triggers,
        "scuttlebutt_questions": [],
    }
    rec["audit_flags"] = compute_flags(rec, None)
    return rec


def compute_flags(rec, raw):
    flags = []
    if rec.get("currency") and rec.get("fin_currency") and rec["currency"] != rec["fin_currency"]:
        flags.append(f"cross_currency:{rec['currency']}/{rec['fin_currency']}")
    if raw:
        sh_raw = raw.get("quote", {}).get("shares_outstanding")
        sh_imp = raw.get("quote", {}).get("implied_shares_outstanding")
        sh_mod = rec.get("shares_m")
        if sh_raw and sh_imp and sh_imp > sh_raw * 1.05:
            if sh_mod and abs(sh_mod - (sh_imp / 1e6)) / (sh_imp / 1e6) < 0.05:
                flags.append("dual_class_adjusted")
            else:
                flags.append("dual_class_gap")
    if rec.get("ev_ebitda") is not None and rec["ev_ebitda"] < 0:
        flags.append("yf_ev_distortion")
    if rec.get("vs_base_pct") is not None and abs(float(rec["vs_base_pct"])) >= 5.0:
        flags.append("price_drift")
    if rec.get("ev_upside") is not None and float(rec["ev_upside"]) < 0:
        flags.append("neg_ev")
    if rec.get("score_avg") is not None and float(rec["score_avg"]) < 5.5:
        flags.append("low_score")
    if rec.get("fcf") is not None and float(rec["fcf"]) < 0:
        flags.append("neg_fcf")
    if rec["slug"] == "ant":
        flags.append("recent_ipo_no_13f")
    if rec["slug"] == "skhy":
        flags.append("adr_premium")
    b, ba, bu = rec.get("bear"), rec.get("base"), rec.get("bull")
    bp, bap, bup = rec.get("bear_prob", 25), rec.get("base_prob", 50), rec.get("bull_prob", 25)
    ev = rec.get("ev")
    if None not in (b, ba, bu, ev):
        if bp + bap + bup != 100 or not (b <= ba <= bu):
            flags.append("scen_math_err")
        elif abs(ev - (bp * b + bap * ba + bup * bu) / 100.0) > 0.15:
            flags.append("scen_math_err")
    return flags


def build_from_research(slug, wp_comp, q):
    raw = json.loads((RAW_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    res = json.loads((RES_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    rq = raw["quote"]
    mult = raw.get("multiples", {})
    pb = raw.get("profitability_and_balance", {})
    tgt = raw.get("analyst_targets", {})
    sc = res["scenarios"]
    vmod = res.get("valuation_model") or {}

    price = float(q.get("price")) if (q and q.get("price") is not None) else float(rq.get("price") or 0.0)
    b, ba, bu = sc["bear"], sc["base"], sc["bull"]
    ev = round((b["prob"] * b["price"] + ba["prob"] * ba["price"] + bu["prob"] * bu["price"]) / 100.0, 2)
    ev_up = round(((ev / price) - 1.0) * 100.0, 2) if price else 0.0

    legends = {}
    for k, _, _ in LEGEND_KEYS:
        item = res["legends"][k]
        legends[k] = {"score": round(float(item["score"]), 1), "verdict": trunc(item["verdict"], 170)}
    score_avg = round(sum(v["score"] for v in legends.values()) / 8.0, 1)

    f13 = res.get("institutional_13f", {})
    rec = {
        "slug": slug,
        "symbol": raw["symbol"],
        "yf_ticker": raw["yf_ticker"],
        "name": raw["name"],
        "category": res.get("category") or wp_comp.get("category"),
        "sub_sector": res.get("sub_sector"),
        "lynch_type": res.get("lynch_type"),
        "exchange": (q.get("exchange") if q else None) or rq.get("exchange"),
        "currency": rq.get("currency"),
        "fin_currency": rq.get("financial_currency") or rq.get("currency"),
        "is_original": False,
        "price": round(price, 4),
        "prev_close": q.get("prevClose") if q else rq.get("prev_close"),
        "change_pct": q.get("changePct") if q else rq.get("change_pct"),
        "base_price": q.get("basePrice") if q else rq.get("price"),
        "base_date": q.get("baseDate") if q else (raw.get("fetched_at_cet", "").split(" ")[0]),
        "vs_base_pct": q.get("vsBasePct") if q else 0.0,
        "w52_low": q.get("week52Low") if (q and q.get("week52Low") is not None) else rq.get("week52_low"),
        "w52_high": q.get("week52High") if (q and q.get("week52High") is not None) else rq.get("week52_high"),
        "market_cap": rq.get("market_cap"),
        "pe_trail": mult.get("trailing_pe"),
        "pe_fwd": mult.get("forward_pe"),
        "pb": mult.get("price_to_book"),
        "ev_ebitda": mult.get("ev_to_ebitda"),
        "rev_growth": pb.get("revenue_growth"),
        "gross_margin": pb.get("gross_margins"),
        "ebit_margin": pb.get("operating_margins"),
        "roe": pb.get("roe"),
        "fcf": pb.get("free_cashflow"),
        "cash": pb.get("total_cash"),
        "debt": pb.get("total_debt"),
        "div_yield": mult.get("dividend_yield"),
        "beta": rq.get("beta"),
        "target_mean": tgt.get("target_mean"),
        "shares_m": vmod.get("shares_m"),
        "implied_shares_m": round(rq["implied_shares_outstanding"] / 1e6, 2) if rq.get("implied_shares_outstanding") else None,
        "bear": b["price"],
        "base": ba["price"],
        "bull": bu["price"],
        "bear_prob": b["prob"],
        "base_prob": ba["prob"],
        "bull_prob": bu["prob"],
        "ev": ev,
        "ev_upside": ev_up,
        "buy_zone": trunc(sc.get("buy_zone"), 140),
        "hold_zone": trunc(sc.get("hold_zone"), 140),
        "trim_zone": trunc(sc.get("trim_zone"), 140),
        "score_avg": score_avg,
        "legends": legends,
        "hero_sub": trunc(res.get("hero_sub"), 240),
        "verdict_summary": trunc(res.get("verdict_summary"), 260),
        "inst_pct": f13.get("inst_pct"),
        "insider_pct": f13.get("insider_pct"),
        "top2_summary": trunc(f13.get("top2_summary"), 140),
        "hf_signal": f13.get("hf_signal"),
        "reasons_not_to_buy": [trunc(x, 180) for x in (res.get("reasons_not_to_buy") or [])[:4]],
        "falsification_triggers": [trunc(x, 180) for x in (res.get("falsification_triggers") or [])[:3]],
        "scuttlebutt_questions": [trunc(x, 180) for x in (res.get("scuttlebutt_questions") or [])[:4]],
    }
    rec["audit_flags"] = compute_flags(rec, raw)
    return rec


def main():
    wp = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    quotes = prices.get("quotes", {})
    base13 = json.loads(BASE13_PATH.read_text(encoding="utf-8"))
    base_cards = {c["slug"]: c["html"] for c in base13["cards"]}

    wp_by_slug = {}
    for sec in wp["sectors"]:
        for c in sec["companies"]:
            if c.get("slug"):
                wp_by_slug[c["slug"]] = c

    stocks = []
    for slug in sorted(wp_by_slug.keys()):
        wp_comp = wp_by_slug[slug]
        q = quotes.get(slug)
        if (RES_DIR / f"{slug}.json").exists() and (RAW_DIR / f"{slug}.json").exists():
            stocks.append(build_from_research(slug, wp_comp, q))
        elif slug in base_cards:
            stocks.append(extract_orig_details(slug, base_cards[slug], wp_comp, q))
        else:
            raise RuntimeError(f"Missing data source for slug={slug}")

    payload = sanitize({
        "generated_at_cet": prices.get("fetchedAtCET"),
        "total_stocks": len(stocks),
        "stocks": stocks,
    })
    out_text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    assert "\u2014" not in out_text and "\u2013" not in out_text
    OUT_PATH.write_text(out_text, encoding="utf-8")

    math_errs = [s["slug"] for s in stocks if "scen_math_err" in s["audit_flags"]]
    print(f"CHAT_INDEX_BUILT total={len(stocks)} size_kb={OUT_PATH.stat().st_size/1024:.1f} scen_math_err={len(math_errs)}")


if __name__ == "__main__":
    main()
