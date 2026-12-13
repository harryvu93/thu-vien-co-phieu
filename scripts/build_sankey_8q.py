import json
import math
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_YF_DIR = DATA_DIR / "raw_yf"
RESEARCH_DIR = DATA_DIR / "research"
PRICES_PATH = DATA_DIR / "prices.json"
ORIG12_PATH = DATA_DIR / "orig_12_nvda_metrics.json"
OUT_ALL_PATH = DATA_DIR / "sankey_8q.json"
OUT_DIR = DATA_DIR / "sankey_8q"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CET_TZ = ZoneInfo("Europe/Berlin")
NON_STOCK_DIRS = {
    "macro", "rotation", "rates", "assets", "data",
    "scripts", "logs", "exports", "reports",
}

BANK_SLUGS = {
    "jpm", "bac", "wfc", "c", "axp", "v", "ma", "sofi", "hood", "coin",
    "crcl", "etor", "dbk", "sweda", "ndase", "shba", "seba", "avanz",
    "danske", "klar", "oscr", "unh", "elv", "cnc", "ci", "hum",
}

SPECIAL_SA_PATHS = {
    "skhy": ["quote/krx/000660"],
    "msa": ["stocks/msa", "quote/tsx/MSA"],
    "dbk": ["quote/etr/DBK"],
    "sheli": ["quote/lon/SHEL", "stocks/shel"],
    "abbn": ["quote/swx/ABBN"],
    "abb": ["quote/swx/ABBN", "quote/sto/ABB"],
    "lug": ["quote/tsx/LUG", "quote/sto/LUG"],
    "lumi": ["quote/tsx/LUN", "quote/sto/LUMI"],
    "eqnr": ["stocks/eqnr", "quote/osl/EQNR"],
    "nvo": ["stocks/nvo", "quote/cph/NOVO.B"],
    "azn": ["stocks/azn", "quote/lon/AZN"],
    "ryaay": ["stocks/ryaay"],
    "googl": ["stocks/googl", "stocks/goog"],
    "goog": ["stocks/goog"],
    "atcob": ["quote/sto/ATCO.B", "quote/sto/ATCO.A"],
    "clasb": ["quote/sto/CLAS.B"],
    "ndase": ["quote/sto/NDA.SE", "quote/hel/NDA.FI"],
    "saab": ["quote/sto/SAAB.B"],
    "seba": ["quote/sto/SEB.A"],
    "shba": ["quote/sto/SHB.A"],
    "ssabb": ["quote/sto/SSAB.A", "quote/sto/SSAB.B"],
    "sweda": ["quote/sto/SWED.A"],
    "volvb": ["quote/sto/VOLV.B"],
    "enr1n": ["quote/etr/ENR"],
    "hagg": ["quote/etr/HAG"],
    "lhag": ["quote/etr/LHA"],
    "rhmg": ["quote/etr/RHM"],
    "dast": ["quote/epa/DSY"],
    "orep": ["quote/epa/OR"],
    "tcfp": ["quote/epa/HO"],
    "air": ["quote/epa/AIR"],
    "ldof": ["quote/bit/LDO"],
    "fia1s": ["quote/hel/FIA1S"],
    "danske": ["quote/cph/DANSKE"],
    "rr": ["quote/lon/RR."],
    "avanz": ["quote/sto/AZA"],
    "evos": ["quote/sto/EVO"],
    "aker": ["quote/osl/AKER"],
    "akrbp": ["quote/osl/AKRBP"],
    "kog": ["quote/osl/KOG"],
    "nas": ["quote/osl/NAS"],
    "brkb": ["stocks/brk.b"],
    "9984": ["quote/tyo/9984"],
    "bn": ["stocks/bn"],
    "prx": ["quote/ams/PRX", "quote/otc/PROSY"],
    "inveb": ["quote/sto/INVE.A"],
    "induc": ["quote/sto/INDU.A"],
    "gsat": ["stocks/gsat"],
    "vz": ["stocks/vz"],
    "tmus": ["stocks/tmus"],
    "tel": ["quote/osl/TEL"],
    "ericb": ["quote/sto/ERIC.B"],
    "tel2b": ["quote/sto/TEL2.B"],
    "telia": ["quote/sto/TELIA"],
}

SA_SUFFIX_MAP = {
    "ST": "sto",
    "DE": "etr",
    "PA": "epa",
    "OL": "osl",
    "L": "lon",
    "CO": "cph",
    "HE": "hel",
    "MI": "bit",
    "SW": "swx",
    "TO": "tsx",
    "AS": "ams",
    "T": "tyo",
}

HEADERS_WEB = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}
HEADERS_SEC = {"User-Agent": "TVCPResearch/1.0 (portfolio-research@local.invalid)"}


def sanitize(obj):
    if isinstance(obj, str):
        return obj.replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")
    if isinstance(obj, list):
        return [sanitize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    return obj


def clean_num(val):
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def parse_js_array(raw_str):
    if raw_str is None:
        return []
    s = raw_str.strip()
    if not s:
        return []
    # Normalize JS leading dots (.76, -.53) and bare undefined/NaN
    s = re.sub(r'(^|[,:\s\[])(-?)\.(\d)', r'\g<1>\g<2>0.\3', s)
    s = re.sub(r'\b(undefined|NaN|Infinity|-Infinity)\b', 'null', s)
    try:
        return json.loads("[" + s + "]")
    except Exception:
        return []


def build_sa_candidates(slug, yf_ticker):
    paths = []
    if slug in SPECIAL_SA_PATHS:
        paths.extend(SPECIAL_SA_PATHS[slug])
    tk = (yf_ticker or slug).strip()
    if "." in tk:
        base, suf = tk.rsplit(".", 1)
        ex = SA_SUFFIX_MAP.get(suf.upper())
        if ex:
            variants = [
                base.replace("-", "."),
                base,
                base.replace("-", ""),
            ]
            if suf.upper() == "L" and not base.endswith("."):
                variants.append(base + ".")
            for v in variants:
                p = f"quote/{ex}/{v}"
                if p not in paths:
                    paths.append(p)
    else:
        p = f"stocks/{tk.lower().replace('-', '.')}"
        if p not in paths:
            paths.append(p)
    return paths


def fetch_url_text(url, headers, retries=2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=14) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                time.sleep(1.0 + attempt * 1.5)
                continue
            return None
        except Exception:
            if attempt + 1 < retries:
                time.sleep(0.7)
                continue
            return None
    return None


def extract_sa_data(html_text):
    if not html_text:
        return None
    m_fy = re.search(r'fiscalYear:\[([^\]]+)\]', html_text)
    if not m_fy:
        return None
    fy = parse_js_array(m_fy.group(1))
    n = len(fy)
    if n == 0:
        return None

    m_fq = re.search(r'fiscalQuarter:\[([^\]]+)\]', html_text[m_fy.start():m_fy.start() + 3000])
    fq = parse_js_array(m_fq.group(1)) if m_fq else []
    m_dk = re.search(r'datekey:\[([^\]]+)\]', html_text[max(0, m_fy.start() - 2500):m_fy.end() + 2500])
    dk = parse_js_array(m_dk.group(1)) if m_dk else []

    m_cur = re.search(r'currency:"([A-Z]{3})"', html_text)
    if not m_cur:
        m_cur = re.search(r'in\s+(?:millions|billions|thousands)\s+([A-Z]{3})\b', html_text, re.I)
    fin_cur = m_cur.group(1).upper() if m_cur else "USD"

    def find_series(key):
        for m in re.finditer(rf'(?<![a-zA-Z0-9_]){re.escape(key)}:\[([^\]]+)\]', html_text):
            arr = parse_js_array(m.group(1))
            if len(arr) == n:
                return arr
        return [None] * n

    rev = find_series("revenue")
    gp = find_series("gp")
    opinc = find_series("opinc")
    ni = find_series("netinccmn")
    eps = find_series("epsdil")
    fcf = find_series("fcf")
    ncfo = find_series("ncfo")
    capex = find_series("capex")

    # Segments extraction
    seg_meta = []
    m_seg_block = re.search(r'id:"revenue-segments"[\s\S]{0,2200}?rows:\[(.*?)\](?:,|})', html_text)
    if m_seg_block:
        for rm in re.finditer(r'\{id:"([^"]+)",title:"([^"]+)"([^}]*)\}', m_seg_block.group(1)):
            sid, stitle, extra = rm.group(1), rm.group(2), rm.group(3)
            if "isTotal:true" in extra or "total" in sid.lower() or "reconcil" in sid.lower() or "elimination" in sid.lower():
                continue
            arr = find_series(sid)
            if any(clean_num(x) is not None for x in arr[:8]):
                seg_meta.append((stitle, arr))

    quarters_raw = []
    for i in range(min(n, 16)):
        r_val = clean_num(rev[i]) if i < len(rev) else None
        if r_val is None or r_val <= 0:
            continue
        f_val = clean_num(fcf[i]) if i < len(fcf) else None
        if f_val is None:
            o_v = clean_num(ncfo[i]) if i < len(ncfo) else None
            c_v = clean_num(capex[i]) if i < len(capex) else None
            if o_v is not None and c_v is not None:
                f_val = o_v + c_v if c_v < 0 else o_v - c_v
        dk_i = str(dk[i])[:10] if i < len(dk) else ""
        fy_i = str(fy[i]) if i < len(fy) else (dk_i[:4] if dk_i else "")
        fq_i = str(fq[i]) if i < len(fq) else ""
        lbl = f"{fq_i} {fy_i}".strip() if fq_i and fy_i else dk_i

        q_segs = []
        for stitle, arr in seg_meta:
            sv = clean_num(arr[i]) if i < len(arr) else None
            if sv is not None and sv > 0:
                q_segs.append({"name": sanitize(stitle)[:30], "val_raw": sv})
        q_segs.sort(key=lambda x: x["val_raw"], reverse=True)
        q_segs = q_segs[:5]

        quarters_raw.append({
            "label": lbl,
            "date": dk_i or lbl,
            "revenue": r_val,
            "gross_profit": clean_num(gp[i]) if i < len(gp) else None,
            "operating_income": clean_num(opinc[i]) if i < len(opinc) else None,
            "net_income": clean_num(ni[i]) if i < len(ni) else None,
            "eps": clean_num(eps[i]) if i < len(eps) else None,
            "fcf": f_val,
            "q_segments": q_segs,
        })

    if not quarters_raw:
        return None
    return {"fin_cur": fin_cur, "source": "stockanalysis", "quarters": quarters_raw}


def load_sec_ticker_map():
    try:
        txt = fetch_url_text("https://www.sec.gov/files/company_tickers.json", HEADERS_SEC, retries=2)
        if not txt:
            return {}
        data = json.loads(txt)
        return {v["ticker"].upper(): str(v["cik_str"]).zfill(10) for v in data.values()}
    except Exception:
        return {}


def extract_sec_series(us_gaap, tags):
    """Return dict {(fy, fp, end): val} merging across tags, preferring newest end date."""
    candidates = []
    for idx, tag in enumerate(tags):
        node = us_gaap.get(tag)
        if not node:
            continue
        items = node.get("units", {}).get("USD") or node.get("units", {}).get("USD/shares") or []
        cur = {}
        for it in items:
            form = it.get("form")
            if form not in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
                continue
            val = clean_num(it.get("val"))
            if val is None:
                continue
            end = str(it.get("end") or "")[:10]
            start = str(it.get("start") or "")[:10]
            fy = it.get("fy")
            fp = it.get("fp")
            if not end or not fy or not fp:
                continue
            dur = None
            if start:
                try:
                    d0 = datetime.strptime(start, "%Y-%m-%d")
                    d1 = datetime.strptime(end, "%Y-%m-%d")
                    dur = (d1 - d0).days
                except Exception:
                    dur = None
            key = (str(fy), str(fp), end)
            if fp in ("Q1", "Q2", "Q3"):
                if dur is not None and 70 <= dur <= 115:
                    cur[key] = val
            elif fp == "FY":
                if dur is not None and dur >= 340:
                    cur[(str(fy), "FY", end)] = val
        if cur:
            max_end = max(k[2] for k in cur)
            candidates.append((max_end, -idx, cur))
    candidates.sort(reverse=True)
    out = {}
    for _, _, cur in candidates:
        for k, v in cur.items():
            if k not in out:
                out[k] = v
    return out


def fetch_sec_fallback(symbol, cik_map):
    cik = cik_map.get(symbol.upper()) or cik_map.get(symbol.upper().replace("-", "."))
    if not cik:
        return None
    txt = fetch_url_text(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", HEADERS_SEC, retries=2)
    if not txt:
        return None
    try:
        cf = json.loads(txt)
    except Exception:
        return None
    ug = cf.get("facts", {}).get("us-gaap", {})
    if not ug:
        return None

    rev_map = extract_sec_series(ug, [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
        "RevenuesNetOfInterestExpense",
    ])
    if not rev_map:
        return None
    gp_map = extract_sec_series(ug, ["GrossProfit"])
    op_map = extract_sec_series(ug, ["OperatingIncomeLoss"])
    ni_map = extract_sec_series(ug, ["NetIncomeLoss", "ProfitLoss"])
    eps_map = extract_sec_series(ug, ["EarningsPerShareDiluted", "EarningsPerShareBasic"])

    def collapse_by_year(mp):
        by_yp = {}
        for (fy, fp, end), val in mp.items():
            prev = by_yp.get((fy, fp))
            if prev is None or end > prev[0]:
                by_yp[(fy, fp)] = (end, val)
        return by_yp

    r_yp = collapse_by_year(rev_map)
    g_yp = collapse_by_year(gp_map)
    o_yp = collapse_by_year(op_map)
    n_yp = collapse_by_year(ni_map)
    e_yp = collapse_by_year(eps_map)

    rows = []
    years = sorted({fy for (fy, _fp) in r_yp.keys()}, reverse=True)
    for fy in years[:4]:
        # Derive Q4 = FY - (Q1+Q2+Q3) when all 4 exist
        for fp in ("Q4", "Q3", "Q2", "Q1"):
            if fp == "Q4":
                if not all((fy, p) in r_yp for p in ("FY", "Q1", "Q2", "Q3")):
                    continue
                end = r_yp[(fy, "FY")][0]
                rv = r_yp[(fy, "FY")][1] - sum(r_yp[(fy, q)][1] for q in ("Q1", "Q2", "Q3"))
                gv = (g_yp[(fy, "FY")][1] - sum(g_yp[(fy, q)][1] for q in ("Q1", "Q2", "Q3"))) if all((fy, p) in g_yp for p in ("FY", "Q1", "Q2", "Q3")) else None
                ov = (o_yp[(fy, "FY")][1] - sum(o_yp[(fy, q)][1] for q in ("Q1", "Q2", "Q3"))) if all((fy, p) in o_yp for p in ("FY", "Q1", "Q2", "Q3")) else None
                nv = (n_yp[(fy, "FY")][1] - sum(n_yp[(fy, q)][1] for q in ("Q1", "Q2", "Q3"))) if all((fy, p) in n_yp for p in ("FY", "Q1", "Q2", "Q3")) else None
                ev = (e_yp[(fy, "FY")][1] - sum(e_yp[(fy, q)][1] for q in ("Q1", "Q2", "Q3"))) if all((fy, p) in e_yp for p in ("FY", "Q1", "Q2", "Q3")) else None
            else:
                if (fy, fp) not in r_yp:
                    continue
                end, rv = r_yp[(fy, fp)]
                gv = g_yp[(fy, fp)][1] if (fy, fp) in g_yp else None
                ov = o_yp[(fy, fp)][1] if (fy, fp) in o_yp else None
                nv = n_yp[(fy, fp)][1] if (fy, fp) in n_yp else None
                ev = e_yp[(fy, fp)][1] if (fy, fp) in e_yp else None
            if rv is None or rv <= 0:
                continue
            rows.append({
                "label": f"{fp} {fy}",
                "date": end,
                "revenue": rv,
                "gross_profit": gv,
                "operating_income": ov,
                "net_income": nv,
                "eps": ev,
                "fcf": None,
                "q_segments": [],
            })
    rows.sort(key=lambda x: x["date"], reverse=True)
    if not rows:
        return None
    return {"fin_cur": "USD", "source": "sec_edgar", "quarters": rows[:12]}


def load_raw_yf_fallback(slug, fin_cur_default):
    rf = RAW_YF_DIR / f"{slug}.json"
    if not rf.exists():
        return None
    d = json.loads(rf.read_text(encoding="utf-8"))
    qf = d.get("quarterly_financials") or []
    rows = []
    for item in qf:
        rv = clean_num(item.get("revenue"))
        if rv is None or rv <= 0:
            continue
        dt = str(item.get("period") or "")[:10]
        yr = dt[:4] if len(dt) >= 4 else ""
        mo = int(dt[5:7]) if len(dt) >= 7 and dt[5:7].isdigit() else 0
        qn = ((mo - 1) // 3 + 1) if 1 <= mo <= 12 else 0
        lbl = f"Q{qn} {yr}".strip() if qn and yr else dt
        rows.append({
            "label": lbl,
            "date": dt,
            "revenue": rv,
            "gross_profit": clean_num(item.get("gross_profit")),
            "operating_income": clean_num(item.get("operating_income")),
            "net_income": clean_num(item.get("net_income")),
            "eps": clean_num(item.get("eps_diluted")),
            "fcf": clean_num(item.get("free_cashflow")),
            "q_segments": [],
        })
    if not rows:
        return None
    cur = d.get("profitability_and_balance", {}).get("financial_currency") or fin_cur_default or "USD"
    return {"fin_cur": cur, "source": "raw_yf", "quarters": rows}


def check_unit_sanity(slug, q_rows):
    """Compare Q0 revenue against raw_yf q0 to prevent 1000x unit mismatch."""
    rf = RAW_YF_DIR / f"{slug}.json"
    if not rf.exists() or not q_rows:
        return None
    d = json.loads(rf.read_text(encoding="utf-8"))
    qf = d.get("quarterly_financials") or []
    yf_revs = [clean_num(x.get("revenue")) for x in qf if clean_num(x.get("revenue"))]
    if not yf_revs:
        return None
    sa_r = q_rows[0]["revenue"]
    yf_r = yf_revs[0]
    ratio = sa_r / max(1.0, yf_r)
    if ratio > 50 or ratio < 0.02:
        return f"UNIT_MISMATCH({slug}): sa={sa_r} vs yf={yf_r} ratio={ratio:.2f}"
    return None


def pct_delta(cur_v, prev_v):
    if cur_v is None or prev_v is None or prev_v == 0:
        return None
    return round(((cur_v - prev_v) / abs(prev_v)) * 100.0, 1)


def bps_delta(cur_m, prev_m):
    if cur_m is None or prev_m is None:
        return None
    return int(round((cur_m - prev_m) * 100.0))


def fmt_pct_str(val):
    if val is None:
        return ""
    s = f"{abs(val):.1f}".replace(".", ",")
    return ("+" if val > 0 else ("-" if val < 0 else "")) + s + "%"


def build_quarter_record(slug, symbol, raw_q, prev_1q, prev_4q, fallback_segments, is_bank_hint):
    rev_b = max(0.001, raw_q["revenue"] / 1e9)
    gp_raw = raw_q.get("gross_profit")
    gp_b = (gp_raw / 1e9) if gp_raw is not None else None
    op_raw = raw_q.get("operating_income")
    ebit_b = (op_raw / 1e9) if op_raw is not None else None
    ni_raw = raw_q.get("net_income")
    ni_b = (ni_raw / 1e9) if ni_raw is not None else 0.0
    fcf_raw = raw_q.get("fcf")
    fcf_b = (fcf_raw / 1e9) if fcf_raw is not None else None
    eps = raw_q.get("eps")

    is_bank = bool(is_bank_hint or gp_b is None or gp_b >= rev_b * 0.965)
    if is_bank:
        mode = "bank"
        gp_b = None
        cogs_b = None
        opex_b = round(max(0.0, rev_b - (ebit_b if ebit_b is not None else ni_b)), 4)
        gm_pct = None
    else:
        cogs_b = round(max(0.0, rev_b - gp_b), 4)
        gm_pct = round((gp_b / rev_b) * 100.0, 1)
        if (ebit_b is not None and ebit_b <= 0) or ni_b <= 0 or gp_b <= 0:
            mode = "loss"
        else:
            mode = "corporate"
        opex_b = round(max(0.0, gp_b - (ebit_b if ebit_b is not None else 0.0)), 4)

    om_pct = round((ebit_b / rev_b) * 100.0, 1) if ebit_b is not None else None
    nm_pct = round((ni_b / rev_b) * 100.0, 1)
    fcf_pct = round((fcf_b / rev_b) * 100.0, 1) if fcf_b is not None else None
    tax_other_b = round((ebit_b - ni_b), 4) if ebit_b is not None else round((rev_b - ni_b), 4)

    # YoY & QoQ calculations
    rev_yoy = pct_delta(raw_q["revenue"], prev_4q["revenue"]) if prev_4q else None
    rev_qoq = pct_delta(raw_q["revenue"], prev_1q["revenue"]) if prev_1q else None
    ebit_yoy = pct_delta(raw_q.get("operating_income"), prev_4q.get("operating_income")) if prev_4q else None
    ni_yoy = pct_delta(raw_q.get("net_income"), prev_4q.get("net_income")) if prev_4q else None

    p4_rev = (prev_4q["revenue"] / 1e9) if prev_4q else None
    p4_gp = (prev_4q["gross_profit"] / 1e9) if (prev_4q and prev_4q.get("gross_profit") is not None) else None
    p4_eb = (prev_4q["operating_income"] / 1e9) if (prev_4q and prev_4q.get("operating_income") is not None) else None
    p4_ni = (prev_4q["net_income"] / 1e9) if (prev_4q and prev_4q.get("net_income") is not None) else None

    gm_yoy_bps = bps_delta(gm_pct, (p4_gp / p4_rev * 100.0)) if (gm_pct is not None and p4_rev and p4_gp is not None) else None
    om_yoy_bps = bps_delta(om_pct, (p4_eb / p4_rev * 100.0)) if (om_pct is not None and p4_rev and p4_eb is not None) else None
    nm_yoy_bps = bps_delta(nm_pct, (p4_ni / p4_rev * 100.0)) if (p4_rev and p4_ni is not None) else None

    # Build segments: prefer real quarterly segments if summing sensibly to >70% rev
    q_segs = raw_q.get("q_segments") or []
    seg_source = "core"
    segments = []
    if q_segs:
        seg_sum = sum(s["val_raw"] for s in q_segs)
        if seg_sum > raw_q["revenue"] * 0.60:
            seg_source = "quarterly"
            tot = max(seg_sum, raw_q["revenue"] if seg_sum <= raw_q["revenue"] else seg_sum)
            for idx_s, s in enumerate(q_segs):
                sv_b = s["val_raw"] / 1e9
                w = (s["val_raw"] / tot) * 100.0
                # Check segment YoY if prev_4q has matching name
                yoy_str = ""
                if prev_4q and prev_4q.get("q_segments"):
                    for ps in prev_4q["q_segments"]:
                        if ps["name"] == s["name"]:
                            yoy_str = fmt_pct_str(pct_delta(s["val_raw"], ps["val_raw"]))
                            break
                segments.append({
                    "name": s["name"][:28],
                    "valB": round(sv_b, 4),
                    "pct": f"{w:.1f}".replace(".", ",") + "%",
                    "yoy": yoy_str,
                })
    if not segments and fallback_segments:
        seg_source = "ttm_mix"
        raw_sh = [max(1.0, float(s.get("share_pct") or 0.0)) for s in fallback_segments[:5]]
        tot_sh = sum(raw_sh)
        if tot_sh > 0:
            for s, sh in zip(fallback_segments[:5], raw_sh):
                w = sh / tot_sh
                segments.append({
                    "name": sanitize(s.get("name") or "Mảng KD")[:28],
                    "valB": round(rev_b * w, 4),
                    "pct": f"{w * 100.0:.1f}".replace(".", ",") + "%",
                    "yoy": sanitize(s.get("yoy_growth") or "")[:18],
                })
    if not segments:
        segments = [{
            "name": f"Hoạt động Lõi ({symbol})",
            "valB": round(rev_b, 4),
            "pct": "100,0%",
            "yoy": fmt_pct_str(rev_yoy),
        }]

    return sanitize({
        "label": raw_q["label"],
        "date": raw_q["date"],
        "mode": mode,
        "segSource": seg_source,
        "revB": round(rev_b, 4),
        "gpB": round(gp_b, 4) if gp_b is not None else None,
        "cogsB": cogs_b,
        "opexB": opex_b,
        "ebitB": round(ebit_b, 4) if ebit_b is not None else None,
        "niB": round(ni_b, 4),
        "taxOtherB": tax_other_b,
        "fcfB": round(fcf_b, 4) if fcf_b is not None else None,
        "eps": round(eps, 3) if eps is not None else None,
        "gmPct": gm_pct,
        "omPct": om_pct,
        "nmPct": nm_pct,
        "fcfPct": fcf_pct,
        "revYoyPct": rev_yoy,
        "revQoqPct": rev_qoq,
        "ebitYoyPct": ebit_yoy,
        "niYoyPct": ni_yoy,
        "gmYoyBps": gm_yoy_bps,
        "omYoyBps": om_yoy_bps,
        "nmYoyBps": nm_yoy_bps,
        "segments": segments,
    })


def build_ttm_record(slug, symbol, q_list, fallback_segments, is_bank_hint):
    top4 = q_list[:4]
    if not top4:
        return None
    prev4 = q_list[4:8] if len(q_list) >= 8 else None
    agg = {
        "label": f"TTM ({len(top4)}Q)",
        "date": top4[0]["date"],
        "revenue": sum(q["revenue"] for q in top4),
        "gross_profit": sum(q["gross_profit"] for q in top4) if all(q.get("gross_profit") is not None for q in top4) else None,
        "operating_income": sum(q["operating_income"] for q in top4) if all(q.get("operating_income") is not None for q in top4) else None,
        "net_income": sum(q["net_income"] for q in top4 if q.get("net_income") is not None) if any(q.get("net_income") is not None for q in top4) else None,
        "eps": sum(q["eps"] for q in top4) if all(q.get("eps") is not None for q in top4) else None,
        "fcf": sum(q["fcf"] for q in top4) if all(q.get("fcf") is not None for q in top4) else None,
        "q_segments": [],
    }
    # Aggregate quarterly segments across top4 if available consistently
    if all(q.get("q_segments") for q in top4):
        seg_totals = {}
        for q in top4:
            for s in q["q_segments"]:
                seg_totals[s["name"]] = seg_totals.get(s["name"], 0.0) + s["val_raw"]
        agg["q_segments"] = [{"name": k, "val_raw": v} for k, v in sorted(seg_totals.items(), key=lambda x: x[1], reverse=True)[:5]]

    prev_agg = None
    if prev4:
        prev_agg = {
            "revenue": sum(q["revenue"] for q in prev4),
            "gross_profit": sum(q["gross_profit"] for q in prev4) if all(q.get("gross_profit") is not None for q in prev4) else None,
            "operating_income": sum(q["operating_income"] for q in prev4) if all(q.get("operating_income") is not None for q in prev4) else None,
            "net_income": sum(q["net_income"] for q in prev4 if q.get("net_income") is not None) if any(q.get("net_income") is not None for q in prev4) else None,
            "q_segments": [],
        }
    return build_quarter_record(slug, symbol, agg, None, prev_agg, fallback_segments, is_bank_hint)


def process_one(item, sec_map):
    slug = item["slug"]
    symbol = item["symbol"]
    yf_ticker = item["yf_ticker"]
    is_bank = item["is_bank"]
    fallback_segs = item["segments"]
    fin_cur_def = item["fin_cur"]

    result = None
    # Tier 1: StockAnalysis quarterly
    for p in build_sa_candidates(slug, yf_ticker):
        url = f"https://stockanalysis.com/{p}/financials/?p=quarterly"
        html_txt = fetch_url_text(url, HEADERS_WEB, retries=2)
        if html_txt:
            parsed = extract_sa_data(html_txt)
            if parsed and len(parsed["quarters"]) >= 1:
                result = parsed
                break

    # Tier 2: SEC EDGAR XBRL if missing or < 8 quarters on US ticker
    if (result is None or len(result["quarters"]) < 8) and "." not in yf_ticker and sec_map:
        sec_res = fetch_sec_fallback(symbol, sec_map)
        if sec_res and (result is None or len(sec_res["quarters"]) > len(result["quarters"])):
            result = sec_res

    # Tier 3: Local raw_yf fallback
    yf_res = load_raw_yf_fallback(slug, fin_cur_def)
    if result is None or (yf_res and len(yf_res["quarters"]) > len(result["quarters"])):
        if yf_res:
            result = yf_res

    if result is None:
        # Synthesize minimal 1-period fallback from orig12 or research if totally unlisted (e.g. SPCX, ANT)
        if item.get("static_rev_b"):
            result = {
                "fin_cur": fin_cur_def or "USD",
                "source": "research_static",
                "quarters": [{
                    "label": "TTM Mới nhất",
                    "date": item.get("updated_date") or "2026-09-30",
                    "revenue": item["static_rev_b"] * 1e9,
                    "gross_profit": (item["static_gp_b"] * 1e9) if item.get("static_gp_b") is not None else None,
                    "operating_income": (item["static_ebit_b"] * 1e9) if item.get("static_ebit_b") is not None else None,
                    "net_income": (item["static_ni_b"] * 1e9) if item.get("static_ni_b") is not None else 0.0,
                    "eps": None,
                    "fcf": (item["static_fcf_b"] * 1e9) if item.get("static_fcf_b") is not None else None,
                    "q_segments": [],
                }],
            }
        else:
            return slug, None, "NO_DATA"

    sanity_warn = check_unit_sanity(slug, result["quarters"])
    q_raw = result["quarters"]
    # Emit newest 8 quarters (keep 12 internally for YoY lookup)
    n_emit = min(8, len(q_raw))
    quarters_out = []
    for i in range(n_emit):
        p1 = q_raw[i + 1] if (i + 1) < len(q_raw) else None
        p4 = q_raw[i + 4] if (i + 4) < len(q_raw) else None
        quarters_out.append(build_quarter_record(slug, symbol, q_raw[i], p1, p4, fallback_segs, is_bank))

    ttm_out = build_ttm_record(slug, symbol, q_raw, fallback_segs, is_bank) if len(q_raw) >= 4 else None

    payload = sanitize({
        "slug": slug,
        "symbol": symbol,
        "finCur": result["fin_cur"],
        "source": result["source"],
        "updatedCET": datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET"),
        "quarterCount": len(quarters_out),
        "ttm": ttm_out,
        "quarters": quarters_out,
    })
    return slug, payload, sanity_warn


def main():
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    quotes = prices.get("quotes", {})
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
        res_file = RESEARCH_DIR / f"{slug}.json"
        res = json.loads(res_file.read_text(encoding="utf-8")) if res_file.exists() else {}
        o12 = orig12.get(slug, {})
        segments = res.get("segments") or o12.get("segments")
        sub_sec = (res.get("sub_sector") or "").lower()
        cat = (res.get("category") or "").lower()
        is_bank = (slug in BANK_SLUGS) or bool(o12.get("is_bank")) or ("ngân hàng" in sub_sec or "bảo hiểm" in sub_sec or "tài chính" in cat and "bank" in sub_sec)
        fin_cur = o12.get("fin_cur") or q.get("currency") or "USD"
        items.append({
            "slug": slug,
            "symbol": symbol,
            "yf_ticker": yf_ticker,
            "is_bank": is_bank,
            "segments": segments,
            "fin_cur": fin_cur,
            "static_rev_b": o12.get("rev_b"),
            "static_gp_b": (o12.get("gross_profit") / 1e9) if o12.get("gross_profit") else None,
            "static_ebit_b": (o12.get("ebit") / 1e9) if o12.get("ebit") else None,
            "static_ni_b": (o12.get("net_income") / 1e9) if o12.get("net_income") else None,
            "static_fcf_b": (o12.get("fcf_ttm") / 1e9) if o12.get("fcf_ttm") else None,
            "updated_date": res.get("updated_date"),
        })

    sec_map = load_sec_ticker_map()
    all_out = {}
    warnings = []
    q_counts = []
    src_counts = {}

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(process_one, it, sec_map) for it in items]
        for fut in as_completed(futs):
            slug, payload, warn = fut.result()
            if warn:
                warnings.append(warn)
            if payload:
                all_out[slug] = payload
                (OUT_DIR / f"{slug}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
                q_counts.append((slug, payload["quarterCount"], payload["source"], payload["finCur"]))
                src_counts[payload["source"]] = src_counts.get(payload["source"], 0) + 1

    bundle = {
        "updatedCET": datetime.now(CET_TZ).strftime("%d/%m/%Y %H:%M CET"),
        "totalStocks": len(all_out),
        "stocks": {k: all_out[k] for k in sorted(all_out)},
    }
    OUT_ALL_PATH.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")

    n8 = sum(1 for _, c, _, _ in q_counts if c == 8)
    n57 = sum(1 for _, c, _, _ in q_counts if 5 <= c <= 7)
    n14 = sum(1 for _, c, _, _ in q_counts if c < 5)
    print(f"SANKEY_8Q_BUILT total={len(all_out)}/{len(slugs)} q8={n8} q5_7={n57} q1_4={n14} sources={src_counts} warnings={len(warnings)}")
    for w in warnings[:20]:
        print("WARN:", w)
    less8 = [(s, c, src) for s, c, src, _ in sorted(q_counts) if c < 8]
    if less8:
        print("LESS_THAN_8Q:", less8[:30])


if __name__ == "__main__":
    main()
