import json
import re
from pathlib import Path

from nvda_modules import (
    NVDA_JS_HELPERS,
    build_future_val_html,
    build_pnl_bullets_html,
    compute_future_model_2026_2030,
    compute_sankey_payload,
    esc,
    sanitize,
)

ROOT = Path(__file__).resolve().parent.parent
METRICS_PATH = ROOT / "data" / "orig_12_nvda_metrics.json"
SANKEY_SLUGS = {"unh", "jpm", "sand", "abb"}

SCOPED_CSS = """<!-- NVDA_MODULES_CSS_START -->
<style id="nvda-v3-module-css">
  .nvda-v3-module { margin: 18px 0; }
  .nvda-v3-module h3 { margin: 20px 0 10px; font-size: 16.5px; color: var(--fg, #f8fafc); }
  .nvda-v3-module .table-wrap { overflow-x: auto; border: 1px solid var(--border, #334155); border-radius: 10px; margin: 12px 0 16px; }
  .nvda-v3-module table { width: 100%; border-collapse: collapse; font-size: 13px; text-align: left; }
  .nvda-v3-module thead { background: var(--bg-subtle, #1e293b); border-bottom: 1px solid var(--border-strong, #334155); }
  .nvda-v3-module th, .nvda-v3-module td { padding: 9px 12px; border-bottom: 1px solid var(--border, #1e293b); vertical-align: top; }
  .nvda-v3-module tbody tr:last-child td { border-bottom: none; }
  .nvda-v3-module .row-highlight { background: rgba(56, 189, 248, 0.14); font-weight: 600; }
  .nvda-v3-module .text-pos { color: #10b981; font-weight: 600; }
  .nvda-v3-module .text-neg { color: #ef4444; font-weight: 600; }
  .nvda-v3-module .callout-warn { border-left: 4px solid #f59e0b; background: rgba(245, 158, 11, 0.12); border-radius: 8px; padding: 14px 16px; margin: 12px 0 16px; font-size: 14px; }
  .nvda-v3-module .diagram-box { margin: 16px 0; border: 1px solid var(--border-strong, #334155); border-radius: 12px; padding: 15px; background: var(--bg-subtle, #1e293b); }
  .nvda-v3-module .diagram-head { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 12px; }
  .nvda-v3-module .diagram-tag { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #38bdf8; }
  .nvda-v3-module .diagram-title { margin: 2px 0 0; font-size: 15px; font-weight: 700; color: var(--fg, #f8fafc); }
  .nvda-v3-module .actions { display: flex; gap: 8px; flex-wrap: wrap; }
  .nvda-v3-module .btn { border: 1px solid var(--border-strong, #334155); background: var(--bg-card, #0f172a); color: var(--fg, #f8fafc); padding: 6px 12px; border-radius: 7px; font-size: 12.5px; font-weight: 600; cursor: pointer; }
  .nvda-v3-module .btn-primary { background: #38bdf8; border-color: #38bdf8; color: #020617; }
  .nvda-v3-module .svg-container svg { width: 100%; height: auto; display: block; border-radius: 8px; }
  html:not(.dark) .nvda-v3-module .row-highlight { background: #e0f2fe; }
  html:not(.dark) .nvda-v3-module .text-pos { color: #059669; }
  html:not(.dark) .nvda-v3-module .text-neg { color: #dc2626; }
  html:not(.dark) .nvda-v3-module .diagram-tag { color: #0284c7; }
  html:not(.dark) .nvda-v3-module .diagram-box { background: #f1f5f9; border-color: #cbd5e1; }
  html:not(.dark) .nvda-v3-module .diagram-title { color: #0f172a; }
  html:not(.dark) .nvda-v3-module .btn { background: #ffffff; color: #0f172a; border-color: #cbd5e1; }
  html:not(.dark) .nvda-v3-module .btn-primary { background: #0284c7; border-color: #0284c7; color: #ffffff; }
  @media print { .nvda-v3-module .actions { display: none !important; } }
</style>
<!-- NVDA_MODULES_CSS_END -->"""


def safe_json_js(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def build_iife_script(sankey_payload, future_payload):
    return f"""<!-- NVDA_MODULES_JS_START -->
<script>
(function () {{
  var S = {safe_json_js(sankey_payload)};
  var F = {safe_json_js(future_payload)};

  function nvTheme() {{
    var dark = document.documentElement.classList.contains("dark");
    return {{
      dark: dark,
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
    return '<svg id="' + id + '" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + w + ' ' + h + '" width="' + w + '" height="' + h + '" style="background:' + T.bg + ';font-family:system-ui,-apple-system,sans-serif;">' + inner + '</svg>';
  }}

  function fmtNum(v, d) {{
    return Number(v).toLocaleString("vi-VN", {{ minimumFractionDigits: d, maximumFractionDigits: d }});
  }}

  function fmtCurVal(v, cur) {{
    var sg = v < 0 ? "-" : "";
    var av = Math.abs(v);
    var dec = (cur === "KRW" || cur === "JPY") ? 0 : (cur === "GBp" ? (av >= 100 ? 1 : 2) : (av >= 1 ? 2 : 3));
    var abs = fmtNum(av, dec);
    return cur === "USD" ? (sg + "$" + abs) : (sg + abs + " " + cur);
  }}

  if (typeof window.exportSVG !== "function") {{
    window.exportSVG = function (svgId, filename) {{
      var svg = document.getElementById(svgId);
      if (!svg) return;
      var xml = new XMLSerializer().serializeToString(svg);
      var blob = new Blob(['<?xml version="1.0" encoding="UTF-8"?>\\n' + xml], {{ type: "image/svg+xml;charset=utf-8" }});
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () {{ URL.revokeObjectURL(url); }}, 1000);
    }};
  }}

  if (typeof window.exportPNG !== "function") {{
    window.exportPNG = function (svgId, filename) {{
      var svg = document.getElementById(svgId);
      if (!svg) return;
      var w = Number(svg.getAttribute("width")) || 1080;
      var h = Number(svg.getAttribute("height")) || 540;
      var xml = new XMLSerializer().serializeToString(svg);
      var blob = new Blob([xml], {{ type: "image/svg+xml;charset=utf-8" }});
      var url = URL.createObjectURL(blob);
      var img = new Image();
      img.onload = function () {{
        var canvas = document.createElement("canvas");
        canvas.width = w * 2; canvas.height = h * 2;
        var ctx = canvas.getContext("2d");
        ctx.scale(2, 2);
        ctx.drawImage(img, 0, 0, w, h);
        URL.revokeObjectURL(url);
        canvas.toBlob(function (pngBlob) {{
          var pUrl = URL.createObjectURL(pngBlob);
          var a = document.createElement("a");
          a.href = pUrl; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () {{ URL.revokeObjectURL(pUrl); }}, 1000);
        }}, "image/png");
      }};
      img.src = url;
    }};
  }}

{NVDA_JS_HELPERS}

  function bindLocalTooltips() {{
    var tip = document.getElementById("tooltip");
    if (!tip) return;
    document.querySelectorAll(".nvda-v3-module .interactive-node").forEach(function (el) {{
      el.addEventListener("mousemove", function (e) {{
        var msg = el.getAttribute("data-tip");
        if (!msg) return;
        tip.textContent = msg;
        tip.style.display = "block";
        tip.style.left = Math.min(e.clientX + 14, window.innerWidth - 355) + "px";
        tip.style.top = Math.min(e.clientY + 14, window.innerHeight - 95) + "px";
      }});
      el.addEventListener("mouseleave", function () {{ tip.style.display = "none"; }});
    }});
  }}

  function renderAllInjected() {{
    var T = nvTheme();
    if (S && document.getElementById("wrap-nvda-sankey")) {{
      renderNvdaSankey("wrap-nvda-sankey", "svg-nvda-sankey", S, T);
    }}
    if (F && document.getElementById("wrap-future-val")) {{
      renderNvdaFuture("wrap-future-val", "svg-future-val", F, T);
    }}
    bindLocalTooltips();
  }}

  renderAllInjected();
  try {{
    var obs = new MutationObserver(function (muts) {{
      muts.forEach(function (m) {{
        if (m.attributeName === "class") renderAllInjected();
      }});
    }});
    obs.observe(document.documentElement, {{ attributes: true }});
  }} catch (e) {{}}
}})();
</script>
<!-- NVDA_MODULES_JS_END -->"""


def strip_old_injections(txt):
    txt = re.sub(r"<!-- NVDA_MODULES_CSS_START -->.*?<!-- NVDA_MODULES_CSS_END -->\s*", "", txt, flags=re.S)
    txt = re.sub(r"<!-- NVDA_SANKEY_MODULE_START -->.*?<!-- NVDA_SANKEY_MODULE_END -->\s*", "", txt, flags=re.S)
    txt = re.sub(r"<!-- NVDA_FUTURE_VAL_MODULE_START -->.*?<!-- NVDA_FUTURE_VAL_MODULE_END -->\s*", "", txt, flags=re.S)
    txt = re.sub(r"<!-- NVDA_MODULES_JS_START -->.*?<!-- NVDA_MODULES_JS_END -->\s*", "", txt, flags=re.S)
    return txt


def inject_one(slug, m):
    page_path = ROOT / slug / "index.html"
    txt = strip_old_injections(page_path.read_text(encoding="utf-8"))

    # Inject scoped CSS right before </head>
    assert "</head>" in txt, f"{slug}: missing </head>"
    txt = txt.replace("</head>", SCOPED_CSS + "\n</head>", 1)

    sankey_payload = None
    if slug in SANKEY_SLUGS:
        sankey_payload = compute_sankey_payload(
            symbol=m["symbol"],
            fin_cur=m["fin_cur"],
            rev_ttm=m["rev_ttm"],
            gross_profit=m["gross_profit"],
            ebit=m["ebit"],
            net_income=m["net_income"],
            fcf=m["fcf_ttm"],
            segments=m["segments"],
            is_bank=m["is_bank"],
        )
        bullets = build_pnl_bullets_html(sankey_payload)
        sankey_block = f"""<!-- NVDA_SANKEY_MODULE_START -->
<div class="nvda-v3-module" id="nvda-sankey-box">
  <h3>Bức tranh Dòng chảy Báo cáo Thu nhập Hợp nhất (Chuẩn NVDA Sankey)</h3>
  {bullets}
  <div class="diagram-box">
    <div class="diagram-head">
      <div>
        <div class="diagram-tag">Sơ đồ Dòng chảy Tài chính (Chuẩn NVDA Sankey)</div>
        <h4 class="diagram-title">Dòng chảy Sankey Báo cáo Thu nhập Hợp nhất {esc(m['symbol'])} ({esc(m['fin_cur'])})</h4>
      </div>
      <div class="actions">
        <button class="btn" onclick="exportSVG('svg-nvda-sankey','{esc(slug)}-sankey.svg')" type="button">Tải SVG</button>
        <button class="btn btn-primary" onclick="exportPNG('svg-nvda-sankey','{esc(slug)}-sankey.png')" type="button">Xuất PNG 2x</button>
      </div>
    </div>
    <div class="svg-container" id="wrap-nvda-sankey"></div>
  </div>
</div>
<!-- NVDA_SANKEY_MODULE_END -->"""
        m_sec3 = re.search(r'(<section[^>]*id="sec-3"[^>]*>.*?)(</section>)', txt, flags=re.S)
        assert m_sec3, f"{slug}: missing #sec-3"
        txt = txt[:m_sec3.start(2)] + sankey_block + "\n      " + txt[m_sec3.start(2):]

    future_model = compute_future_model_2026_2030(
        rev_b=m["rev_b"],
        rev_growth=m["rev_growth_pct"],
        ebit_margin=m["ebit_margin_pct"],
        tax_rate=m["tax_rate_pct"],
        target_pe=m["target_pe"],
        term_g=m["term_growth_pct"],
        shares_m=m["shares_m"],
        net_cash_b=m["net_cash_b"],
        fx_ratio=m["fx_ratio"],
        price=m["price"],
        cur=m["cur"],
        fin_cur=m["fin_cur"],
        p_bear=m["p_bear"],
        p_base=m["p_base"],
        p_bull=m["p_bull"],
        w_bear=m["w_bear"],
        w_base=m["w_base"],
        w_bull=m["w_bull"],
        fcf_ttm=m["fcf_ttm"],
        week52_low=m["w52_low"],
    )
    future_model["svg_payload"]["symbol"] = m["symbol"]
    fv_inner = build_future_val_html(future_model, m["symbol"], m["fin_cur"], m["cur"], slug)
    fv_block = f"""<!-- NVDA_FUTURE_VAL_MODULE_START -->
<div class="nvda-v3-module" id="nvda-future-val-box">
{fv_inner}
</div>
<!-- NVDA_FUTURE_VAL_MODULE_END -->"""

    # Find anchor inside #sec-scenarios: after .section-header if present, else after first </h2>
    sec_pos = txt.find('id="sec-scenarios"')
    assert sec_pos != -1, f"{slug}: missing #sec-scenarios"
    tail = txt[sec_pos : sec_pos + 1200]
    m_hdr = re.search(r'<div class="section-header">.*?</div>', tail, flags=re.S)
    if m_hdr:
        insert_at = sec_pos + m_hdr.end()
    else:
        m_h2 = re.search(r'</h2>', tail)
        assert m_h2, f"{slug}: missing </h2> in sec-scenarios"
        insert_at = sec_pos + m_h2.end()
    txt = txt[:insert_at] + "\n" + fv_block + "\n" + txt[insert_at:]

    # Insert self-contained IIFE script right before </body>
    iife = build_iife_script(sankey_payload, future_model["svg_payload"])
    b_idx = txt.rfind("</body>")
    assert b_idx != -1, f"{slug}: missing </body>"
    txt = txt[:b_idx] + iife + "\n" + txt[b_idx:]

    page_path.write_text(sanitize(txt), encoding="utf-8")
    print(f"INJECTED {slug:5s} | sankey={slug in SANKEY_SLUGS} | fv2030=True")


def main():
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    for slug in ["oscr", "goog", "amzn", "mu", "saab", "lug", "mtrs", "lumi", "unh", "jpm", "sand", "abb"]:
        inject_one(slug, metrics[slug])


if __name__ == "__main__":
    main()
