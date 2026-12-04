import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from html import escape as xml_esc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "data" / "research"
RAW_DIR = ROOT / "data" / "raw_yf"
PRICES_PATH = ROOT / "data" / "prices.json"
EXPORTS_DIR = ROOT / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def sanitize(s):
    if s is None:
        return ""
    return str(s).replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def fmt_vi(num, dec=2):
    if num is None:
        return "N/A"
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


def fmt_scale_money(val, cur="USD"):
    if val is None:
        return "N/A"
    v = float(val)
    sg = "-" if v < 0 else ""
    av = abs(v)
    pre = "$" if cur == "USD" else ""
    suf = "" if cur == "USD" else f" {cur}"
    if av >= 1e12:
        return f"{sg}{pre}{fmt_vi(av / 1e12, 2)}T{suf}"
    if av >= 1e9:
        return f"{sg}{pre}{fmt_vi(av / 1e9, 2)}B{suf}"
    if av >= 1e6:
        return f"{sg}{pre}{fmt_vi(av / 1e6, 1)}M{suf}"
    return f"{sg}{pre}{fmt_vi(av, 1)}{suf}"


def fmt_signed_pct(val, dec=1):
    if val is None:
        return "N/A"
    v = float(val)
    sg = "+" if v > 0 else ("-" if v < 0 else "")
    return f"{sg}{fmt_vi(abs(v), dec)}%"


def find_browser():
    for c in BROWSER_CANDIDATES:
        if Path(c).exists():
            return c
    raise RuntimeError("Khong tim thay Chrome hoac Edge de xuat PDF.")


def export_pdf(slug):
    src_html = ROOT / slug / "index.html"
    if not src_html.exists():
        raise FileNotFoundError(f"Missing HTML report: {src_html}")
    txt = src_html.read_text(encoding="utf-8")

    # Convert to crisp light-paper A4 print layout
    txt = txt.replace('<html lang="vi" class="dark">', '<html lang="vi">')
    txt = re.sub(r'<!-- CHATBOT_WIDGET_START -->.*?<!-- CHATBOT_WIDGET_END -->', '', txt, flags=re.S)
    print_override_css = """
<style id="pdf-export-override">
  @page { size: A4 portrait; margin: 11mm 11mm 12mm 11mm; }
  html, body { background: #ffffff !important; color: #0f172a !important; -webkit-print-color-adjust: exact; print-color-adjust: exact; font-size: 13px !important; }
  .topbar, .sidebar, .actions, .diagram-head .actions, .sim-presets, .sim-tabs, #hub-back-link, #tvcp-chat-root, #btn-sim-reset { display: none !important; }
  .layout { display: block !important; max-width: 100% !important; padding: 0 !important; }
  .section-card, .hero { box-shadow: none !important; border: 1px solid #cbd5e1 !important; margin-bottom: 14px !important; padding: 16px 18px !important; page-break-inside: auto; }
  .diagram-box, .scen-card, .commentary-card, .f13-card, .scen-ev-box, table { break-inside: avoid; page-break-inside: avoid; }
  .tab-pane { display: block !important; margin-bottom: 10px !important; }
  .svg-container svg { max-width: 100% !important; height: auto !important; }
</style>
<script>
  // Force light mode during PDF rendering regardless of saved browser preference
  try { window.localStorage.setItem("tvcp_theme", "light"); } catch (e) {}
  document.documentElement.classList.remove("dark");
</script>
"""
    txt = txt.replace("</head>", print_override_css + "\n</head>", 1)

    out_pdf = EXPORTS_DIR / f"{slug}_q3_fy26_report.pdf"
    if out_pdf.exists():
        out_pdf.unlink()

    with tempfile.TemporaryDirectory() as td:
        tmp_html = Path(td) / f"{slug}_print.html"
        # Copy prices.json into temp relative parent so even local fetch behaves cleanly if needed
        tmp_html.write_text(sanitize(txt), encoding="utf-8")
        browser = find_browser()
        uri = tmp_html.resolve().as_uri()
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=4000",
            f"--print-to-pdf={out_pdf}",
            uri,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if not out_pdf.exists() or out_pdf.stat().st_size < 10000:
            raise RuntimeError(f"PDF export failed rc={res.returncode}: {res.stderr[:300]}")

    pdf_bytes = out_pdf.read_bytes()
    assert pdf_bytes.startswith(b"%PDF-"), "Invalid PDF header"
    pages = len(re.findall(rb"/Type\s*/Page\b", pdf_bytes))
    return out_pdf, pages


# --- OOXML DOCX BUILDER (Pure Python stdlib) ---
def w_p(text, style=None, bold=False, color=None, size_half_pt=None, space_after=100, border_bottom=False):
    p_pr = []
    if style:
        p_pr.append(f'<w:pStyle w:val="{style}"/>')
    if border_bottom:
        p_pr.append('<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="CBD5E1"/></w:pBdr>')
    p_pr.append(f'<w:spacing w:after="{space_after}"/>')
    r_pr = ['<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>']
    if bold:
        r_pr.append('<w:b/>')
    if color:
        r_pr.append(f'<w:color w:val="{color}"/>')
    if size_half_pt:
        r_pr.append(f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>')
    safe_t = xml_esc(sanitize(text))
    return f'<w:p><w:pPr>{"".join(p_pr)}</w:pPr><w:r><w:rPr>{"".join(r_pr)}</w:rPr><w:t xml:space="preserve">{safe_t}</w:t></w:r></w:p>'


def w_bullet(lead, body):
    lead_x = xml_esc(sanitize(lead))
    body_x = xml_esc(sanitize(body))
    if lead:
        return (
            '<w:p><w:pPr><w:spacing w:after="70"/><w:ind w:left="360" w:hanging="180"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="0284C7"/></w:rPr><w:t xml:space="preserve">- </w:t></w:r>'
            f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/></w:rPr><w:t xml:space="preserve">{lead_x}: </w:t></w:r>'
            f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr><w:t xml:space="preserve">{body_x}</w:t></w:r></w:p>'
        )
    return (
        '<w:p><w:pPr><w:spacing w:after="70"/><w:ind w:left="360" w:hanging="180"/></w:pPr>'
        '<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:color w:val="0284C7"/></w:rPr><w:t xml:space="preserve">- </w:t></w:r>'
        f'<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr><w:t xml:space="preserve">{body_x}</w:t></w:r></w:p>'
    )


def w_table(headers, rows, col_widths=None):
    ncols = len(headers)
    total_w = 9600
    if not col_widths:
        col_widths = [total_w // ncols] * ncols
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
    tbl_pr = (
        '<w:tblPr>'
        f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
        '</w:tblPr>'
    )

    def make_row(cells, is_hdr=False):
        tds = []
        for idx, c in enumerate(cells):
            w = col_widths[idx]
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="E0F2FE"/>' if is_hdr else ""
            b_tag = "<w:b/>" if is_hdr or idx == 0 else ""
            clr = '<w:color w:val="0F172A"/>'
            txt = xml_esc(sanitize(c))
            tds.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}'
                '<w:tcMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tcMar>'
                '</w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:after="20"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>{b_tag}{clr}<w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr><w:t xml:space="preserve">{txt}</w:t></w:r></w:p></w:tc>'
            )
        hdr_flag = "<w:trPr><w:tblHeader/></w:trPr>" if is_hdr else ""
        return f'<w:tr>{hdr_flag}{"".join(tds)}</w:tr>'

    trs = [make_row(headers, True)] + [make_row(r, False) for r in rows]
    return f'<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>' + w_p("", space_after=80)


def export_docx(slug):
    raw = json.loads((RAW_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    res = json.loads((RES_DIR / f"{slug}.json").read_text(encoding="utf-8"))
    prices = json.loads(PRICES_PATH.read_text(encoding="utf-8")).get("quotes", {})
    live_q = prices.get(slug) or {}

    rq = raw["quote"]
    cur = live_q.get("currency") or rq.get("currency") or "USD"
    fin_cur = rq.get("financial_currency") or cur
    price = float(live_q.get("price") or rq.get("price") or 0.0)
    prev_close = float(live_q.get("prevClose") or rq.get("prev_close") or price)
    chg_pct = float(live_q.get("changePct") if live_q.get("changePct") is not None else (rq.get("change_pct") or 0.0))
    quote_time = live_q.get("quoteTimeCET") or raw.get("fetched_at_cet") or ""
    base_price = float(live_q.get("basePrice") or rq.get("price") or price)
    base_date = live_q.get("baseDate") or ""
    vs_base = ((price / base_price) - 1.0) * 100.0 if base_price else 0.0

    scen = res["scenarios"]
    bear, base, bull = scen["bear"], scen["base"], scen["bull"]
    ev = round((bear["prob"] * bear["price"] + base["prob"] * base["price"] + bull["prob"] * bull["price"]) / 100.0, 2)
    ev_up = ((ev / price) - 1.0) * 100.0 if price else 0.0

    legend_order = [
        ("graham", "Benjamin Graham"), ("irving_fisher", "Irving Fisher"),
        ("philip_fisher", "Philip Fisher"), ("buffett", "Warren Buffett"),
        ("munger", "Charlie Munger"), ("lynch", "Peter Lynch"),
        ("dalio", "Ray Dalio"), ("housel", "Morgan Housel"),
    ]
    legends = res["legends"]
    avg_sc = round(sum(float(legends[k]["score"]) for k, _ in legend_order) / 8.0, 1)

    parts = []
    parts.append(w_p(f"{raw['name'].upper()} ({raw['symbol']}): BÁO CÁO PHÂN TÍCH DOANH NGHIỆP & ĐỊNH GIÁ Q3/2026", style="Title", bold=True, color="0F172A", size_half_pt=34, space_after=80))
    parts.append(w_p(res.get("hero_sub"), color="475569", size_half_pt=21, space_after=120, border_bottom=True))

    # Meta snapshot table
    parts.append(w_table(
        ["Thông số Thị trường (Live)", "Giá trị", "Thông số Định giá", "Giá trị"],
        [
            ["Thị giá mới nhất", f"{fmt_price(price, cur)} ({fmt_signed_pct(chg_pct, 2)})", "Weighted EV (12T)", f"{fmt_price(ev, cur)} ({fmt_signed_pct(ev_up, 1)})"],
            ["Giờ chốt Yahoo Finance", quote_time, "Bear / Base / Bull", f"{fmt_price(bear['price'], cur)} / {fmt_price(base['price'], cur)} / {fmt_price(bull['price'], cur)}"],
            ["Giá nền lập BCTC", f"{fmt_price(base_price, cur)} ({base_date}, lệch {fmt_signed_pct(vs_base, 1)})", "Điểm 8 Huyền thoại", f"{fmt_vi(avg_sc, 1)} / 10 ({res.get('lynch_type')})"],
            ["Vốn hóa / Ngành", f"{fmt_scale_money(rq.get('market_cap'), cur)} | {res.get('category')}", "Sub-sector", res.get("sub_sector")],
        ],
        [2100, 2700, 2100, 2700],
    ))

    # Section 1
    parts.append(w_p("1. Tóm tắt Điều hành & Chỉ số Đặc thù Ngành (Section 9)", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    for p in (res.get("executive_summary") or []):
        parts.append(w_p(p, size_half_pt=21))
    parts.append(w_table(
        ["Chỉ số Đặc thù Ngành", "Hiện tại", "Ngưỡng Chuẩn", "Đánh giá"],
        [[r["metric"], r["current"], r["benchmark"], r["assessment"]] for r in (res.get("subsector_kpis") or [])],
        [2400, 1800, 2000, 3400],
    ))
    parts.append(w_p(res.get("subsector_analysis"), size_half_pt=21))

    # Section 2
    parts.append(w_p(f"2. Kiểm toán Kế toán & Dòng tiền ({fin_cur})", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    acct = res["accounting_audit"]
    parts.append(w_bullet("Bộ xương Bảng CĐKT (Graham)", acct.get("graham_skeleton")))
    parts.append(w_bullet("Dòng máu Lợi nhuận & Dòng tiền", acct.get("graham_bloodflow")))
    parts.append(w_bullet("Độ nhạy Mô hình (Irving Fisher)", acct.get("irving_fisher_sensitivity")))

    q_rows = []
    for r in reversed((raw.get("quarterly_financials") or [])[:6]):
        q_rows.append([
            str(r.get("period") or "")[:10],
            fmt_scale_money(r.get("revenue"), fin_cur),
            fmt_scale_money(r.get("operating_income"), fin_cur),
            fmt_scale_money(r.get("net_income"), fin_cur),
            fmt_scale_money(r.get("operating_cashflow"), fin_cur),
            fmt_scale_money(r.get("free_cashflow"), fin_cur),
        ])
    if q_rows:
        parts.append(w_p("Kết quả Kinh doanh theo Quý gần nhất:", bold=True, size_half_pt=21, space_after=60))
        parts.append(w_table(["Kỳ BCTC", "Doanh thu", "EBIT", "LN Ròng", "OCF", "FCF"], q_rows, [1600, 1600, 1600, 1600, 1600, 1600]))

    # Section 3
    parts.append(w_p("3. Con hào Kinh tế, Vòng đời & Vĩ mô (Buffett, Lynch, P. Fisher, Dalio, Housel)", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    moat = res["moat_and_macro"]
    parts.append(w_bullet("Warren Buffett (Con hào & ROIC)", moat.get("buffett_moat")))
    parts.append(w_bullet(f"Peter Lynch ({res.get('lynch_type')})", moat.get("peter_lynch_lifecycle")))
    parts.append(w_bullet("Philip Fisher (R&D & Lãnh đạo)", moat.get("philip_fisher_rd_and_leadership")))
    parts.append(w_bullet("Ray Dalio (Chu kỳ Vĩ mô & Chính sách)", moat.get("ray_dalio_macro")))
    parts.append(w_bullet("Morgan Housel (Khả năng Trụ vững)", moat.get("morgan_housel_resilience")))

    # Section 4
    parts.append(w_p("4. Ban Lãnh đạo & Sở hữu Tổ chức Form 13F Q3/2026", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    parts.append(w_p(res.get("governance_note"), size_half_pt=21))
    off_rows = [[o.get("name"), o.get("title"), str(o.get("age") or "N/A"), fmt_scale_money(o.get("total_pay"), fin_cur)] for o in (raw.get("officers") or [])[:6]]
    if off_rows:
        parts.append(w_table(["Họ và Tên", "Chức danh", "Tuổi", "Tổng Thù lao"], off_rows, [2600, 3800, 1000, 2200]))

    f13 = res["institutional_13f"]
    parts.append(w_p(f"Sở hữu Tổ chức: {f13.get('inst_pct')} | Nội bộ: {f13.get('insider_pct')} | Tín hiệu: {f13.get('hf_signal')}", bold=True, size_half_pt=21))
    parts.append(w_p(f13.get("headline"), size_half_pt=21))
    inst_src = raw.get("institutional_holders") or f13.get("custom_holders") or []
    if inst_src:
        ih_rows = []
        for h in inst_src[:8]:
            pct_s = f"{fmt_vi((h.get('pct_held') or 0) * 100, 2)}%" if h.get("pct_held") is not None else "N/A"
            chg_s = h.get("note") or fmt_signed_pct((h.get("pct_change") or 0) * 100, 2)
            ih_rows.append([h.get("holder"), pct_s, fmt_scale_money(h.get("value"), cur), chg_s])
        parts.append(w_table(["Định chế / Quỹ (Form 13F)", "Tỷ lệ", "Giá trị Vị thế", "Biến động / Ghi chú"], ih_rows, [3200, 1400, 2000, 3000]))
    for note in (f13.get("qoq_notes") or []):
        parts.append(w_bullet("", note))

    # Section 5
    parts.append(w_p("5. Định giá 3 Kịch bản Bear / Base / Bull & Vùng Giải ngân", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    parts.append(w_p(scen.get("methodology"), size_half_pt=21))
    parts.append(w_table(
        ["Kịch bản (Xác suất)", "Giá Mục tiêu", "vs. Thị giá Live", "Giả định Cốt lõi & Ngưỡng phá vỡ"],
        [
            [f"Bear ({bear['prob']}%)", fmt_price(bear["price"], cur), fmt_signed_pct((bear["price"] / price - 1) * 100, 1), f"{bear['assumption']} Trigger: {bear['trigger']}"],
            [f"Base ({base['prob']}%)", fmt_price(base["price"], cur), fmt_signed_pct((base["price"] / price - 1) * 100, 1), f"{base['assumption']} Trigger: {base['trigger']}"],
            [f"Bull ({bull['prob']}%)", fmt_price(bull["price"], cur), fmt_signed_pct((bull["price"] / price - 1) * 100, 1), f"{bull['assumption']} Trigger: {bull['trigger']}"],
            ["Weighted EV (100%)", fmt_price(ev, cur), fmt_signed_pct(ev_up, 1), f"Vùng mua: {scen.get('buy_zone')} | Vùng chốt: {scen.get('trim_zone')}"],
        ],
        [1800, 1400, 1400, 5000],
    ))

    # Section 6
    parts.append(w_p(f"6. Bảng điểm 8 Huyền thoại ({fmt_vi(avg_sc, 1)}/10), Phản đề & Scuttlebutt", style="Heading1", bold=True, color="0284C7", size_half_pt=26, border_bottom=True))
    parts.append(w_p(res.get("verdict_summary"), size_half_pt=21))
    parts.append(w_table(
        ["Huyền thoại", "Điểm", "Nhận định Kiểm toán"],
        [[lname, f"{fmt_vi(legends[k]['score'], 1)}/10", legends[k]["verdict"]] for k, lname in legend_order],
        [2200, 1100, 6300],
    ))
    parts.append(w_p("Lý do KHÔNG NÊN MUA (Munger Inversion):", bold=True, color="DC2626", size_half_pt=21))
    for r in (res.get("reasons_not_to_buy") or []):
        parts.append(w_bullet("", r))
    parts.append(w_p("Điều kiện Bác bỏ Luận điểm (Falsification Triggers):", bold=True, color="B45309", size_half_pt=21))
    for t in (res.get("falsification_triggers") or []):
        parts.append(w_bullet("", t))
    parts.append(w_p("Câu hỏi Điều tra Thực địa (Philip Fisher Scuttlebutt):", bold=True, color="059669", size_half_pt=21))
    for q in (res.get("scuttlebutt_questions") or []):
        parts.append(w_bullet("", q))

    content_types = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-package.styles+xml"/></Types>'
    rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    doc_rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'
    styles_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="34"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="Heading 1"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style></w:styles>'
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(parts)}'
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr>'
        '</w:body></w:document>'
    )
    assert "\u2014" not in document_xml and "\u2013" not in document_xml

    xml_files = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": rels,
        "word/_rels/document.xml.rels": doc_rels,
        "word/styles.xml": styles_xml,
        "word/document.xml": document_xml,
    }
    for name, body in xml_files.items():
        ET.fromstring(body.encode("utf-8"))

    out_docx = EXPORTS_DIR / f"{slug}_q3_fy26_report.docx"
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, body in xml_files.items():
            zf.writestr(name, body.encode("utf-8"))
    return out_docx


def main():
    if len(sys.argv) < 2:
        print("Usage: export_report.py <slug1> [slug2 ...]")
        sys.exit(1)
    for slug in sys.argv[1:]:
        pdf_path, pdf_pages = export_pdf(slug)
        print(f"PDF_OK path={pdf_path} size={pdf_path.stat().st_size} pages={pdf_pages}")
        if (RES_DIR / f"{slug}.json").exists():
            docx_path = export_docx(slug)
            print(f"DOCX_OK path={docx_path} size={docx_path.stat().st_size}")
        else:
            print(f"DOCX_SKIP ({slug} is legacy custom HTML without research JSON)")


if __name__ == "__main__":
    main()
