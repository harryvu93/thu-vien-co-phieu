(function () {
  "use strict";

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtVi(num, dec) {
    if (num == null || !isFinite(num)) return "N/A";
    return Number(num).toLocaleString("vi-VN", {
      minimumFractionDigits: dec,
      maximumFractionDigits: dec,
    });
  }

  function fmtScaleB(b, cur) {
    if (b == null || !isFinite(b)) return "N/A";
    var sg = b < 0 ? "-" : "";
    var av = Math.abs(b);
    var c = cur || "USD";
    var pre = c === "USD" ? "$" : (c === "EUR" ? "€" : (c === "GBP" ? "£" : ""));
    var suf = (c === "USD" || c === "EUR" || c === "GBP") ? "" : (" " + c);
    if (av >= 1000) return sg + pre + fmtVi(av / 1000, 2) + "T" + suf;
    if (av >= 1) return sg + pre + fmtVi(av, 2) + "B" + suf;
    return sg + pre + fmtVi(av * 1000, 1) + "M" + suf;
  }

  function fmtMoney(val, cur) {
    if (val == null || !isFinite(val)) return "N/A";
    var c = cur || "USD";
    var sg = val < 0 ? "-" : "";
    var av = Math.abs(val);
    var dec = (c === "KRW" || c === "JPY") ? 0 : (av >= 100 ? 2 : 2);
    var numStr = fmtVi(av, dec);
    if (c === "USD") return sg + "$" + numStr;
    if (c === "EUR") return sg + "€" + numStr;
    if (c === "GBP") return sg + "£" + numStr;
    return sg + numStr + " " + c;
  }

  function fmtPct(val, signed) {
    if (val == null || !isFinite(val)) return "N/A";
    var sg = signed ? (val > 0 ? "+" : (val < 0 ? "-" : "")) : (val < 0 ? "-" : "");
    return sg + fmtVi(Math.abs(val), 1) + "%";
  }

  function clsSigned(val) {
    if (val == null || !isFinite(val)) return "";
    return val >= 0 ? "ga-tag-pos" : "ga-tag-neg";
  }

  function mountSection(data) {
    if (!data || !data.consensus || document.getElementById("sec-guidance-audit")) return;

    var anchorAfter = document.getElementById("sec-catalysts");
    var anchorBefore = document.getElementById("sec-scenarios") || document.getElementById("sec-legend-audit");
    var sec = document.createElement("section");
    sec.id = "sec-guidance-audit";
    sec.className = "section-card ga-card";

    if (anchorAfter && anchorAfter.parentNode) {
      if (anchorAfter.nextSibling) {
        anchorAfter.parentNode.insertBefore(sec, anchorAfter.nextSibling);
      } else {
        anchorAfter.parentNode.appendChild(sec);
      }
    } else if (anchorBefore && anchorBefore.parentNode) {
      anchorBefore.parentNode.insertBefore(sec, anchorBefore);
    } else {
      var mainEl = document.querySelector("main") || document.body;
      mainEl.appendChild(sec);
    }

    var a = data.actuals || {};
    var c = data.consensus || {};
    var p = data.pillars || {};
    var finCur = data.finCur || "USD";
    var priceCur = data.priceCur || "USD";

    var maxRev = Math.max(0.01, a.ttmRevB || 0, a.runRateRevB || 0, c.fy0RevB || 0, c.fy1RevB || 0);
    function barW(v) {
      if (v == null || !isFinite(v)) return 0;
      return Math.max(4, Math.min(100, Math.round((v / maxRev) * 100)));
    }

    var rrCol = data.runRateStatus === "ahead" ? "#10b981" : (data.runRateStatus === "on_track" ? "#38bdf8" : "#f59e0b");

    var barsHtml = ''
      + '<div class="ga-bars">'
      +   '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;margin-bottom:8px;font-size:12px;">'
      +     '<span><strong>Bài test Tốc độ Thực tế (Run-Rate Check):</strong> <span class="' + (data.runRateStatus === "back_end_loaded" ? "ga-tag-warn" : "ga-tag-pos") + '">' + esc(data.runRateBadge) + '</span></span>'
      +     '<span style="color:var(--muted,#94a3b8)">Trạng thái cầu: <strong style="color:var(--fg,#f8fafc)">' + esc(data.demandRegime) + '</strong></span>'
      +   '</div>'
      +   '<div class="ga-bar-row">'
      +     '<span class="ga-bar-lbl">Doanh thu TTM Thực tế</span>'
      +     '<div class="ga-bar-track"><div class="ga-bar-fill" style="width:' + barW(a.ttmRevB) + '%;background:#64748b"></div></div>'
      +     '<span class="ga-bar-val">' + esc(fmtScaleB(a.ttmRevB, finCur)) + '</span>'
      +   '</div>'
      +   '<div class="ga-bar-row">'
      +     '<span class="ga-bar-lbl">Run-Rate (' + esc(a.q0Label || "Q0") + ' x 4)</span>'
      +     '<div class="ga-bar-track"><div class="ga-bar-fill" style="width:' + barW(a.runRateRevB) + '%;background:' + rrCol + '"></div></div>'
      +     '<span class="ga-bar-val">' + esc(fmtScaleB(a.runRateRevB, finCur)) + '</span>'
      +   '</div>'
      +   '<div class="ga-bar-row">'
      +     '<span class="ga-bar-lbl">Consensus ' + esc(c.fy0Label || "FY0E") + '</span>'
      +     '<div class="ga-bar-track"><div class="ga-bar-fill" style="width:' + barW(c.fy0RevB) + '%;background:#38bdf8"></div></div>'
      +     '<span class="ga-bar-val">' + esc(fmtScaleB(c.fy0RevB, finCur)) + ' (' + esc(fmtPct(c.fy0RevGrowth, true)) + ')</span>'
      +   '</div>'
      +   '<div class="ga-bar-row">'
      +     '<span class="ga-bar-lbl">Consensus ' + esc(c.fy1Label || "FY1E") + '</span>'
      +     '<div class="ga-bar-track"><div class="ga-bar-fill" style="width:' + barW(c.fy1RevB) + '%;background:#10b981"></div></div>'
      +     '<span class="ga-bar-val">' + esc(fmtScaleB(c.fy1RevB, finCur)) + ' (' + esc(fmtPct(c.fy1RevGrowth, true)) + ')</span>'
      +   '</div>'
      + '</div>';

    var tgtSummary = (c.targetAvg != null && c.analystCount > 0)
      ? (fmtMoney(c.targetAvg, priceCur) + " (" + c.analystCount + " chuyên gia" + (c.targetUpsidePct != null ? (" | Upside " + fmtPct(c.targetUpsidePct, true)) : "") + (c.targetLow != null && c.targetHigh != null ? (" | Biên độ " + fmtMoney(c.targetLow, priceCur) + " - " + fmtMoney(c.targetHigh, priceCur)) : "") + ")")
      : "Chưa đủ dữ liệu consensus định giá công khai";

    var tableRows = [
      { lbl: "Quý kế tiếp (Q+1E)", rev: c.q1eRevB, rg: c.q1eRevGrowth, eps: c.q1eEps, eg: c.q1eEpsGrowth, note: "Kiểm chứng ngắn hạn" },
      { lbl: "Quý sau nữa (Q+2E)", rev: c.q2eRevB, rg: c.q2eRevGrowth, eps: c.q2eEps, eg: c.q2eEpsGrowth, note: "Đà nối tiếp đơn hàng" },
      { lbl: c.fy0Label || "FY Hiện tại (E)", rev: c.fy0RevB, rg: c.fy0RevGrowth, eps: c.fy0Eps, eg: c.fy0EpsGrowth, note: c.fy0FcfB != null ? ("FCF E: " + fmtScaleB(c.fy0FcfB, finCur)) : ("Biên Gộp E: " + fmtPct(c.fy0GmPct, false)) },
      { lbl: c.fy1Label || "FY Kế tiếp (E)", rev: c.fy1RevB, rg: c.fy1RevGrowth, eps: c.fy1Eps, eg: c.fy1EpsGrowth, note: "Triển vọng trung hạn" }
    ];

    var rowsHtml = tableRows.map(function (r) {
      return '<tr>'
        + '<td>' + esc(r.lbl) + '</td>'
        + '<td><strong>' + esc(fmtScaleB(r.rev, finCur)) + '</strong></td>'
        + '<td class="' + clsSigned(r.rg) + '">' + esc(fmtPct(r.rg, true)) + '</td>'
        + '<td>' + esc(r.eps != null ? fmtMoney(r.eps, finCur) : "N/A") + '</td>'
        + '<td class="' + clsSigned(r.eg) + '">' + esc(fmtPct(r.eg, true)) + '</td>'
        + '<td>' + esc(r.note) + '</td>'
        + '</tr>';
    }).join("");

    function listHtml(arr) {
      if (!arr || !arr.length) return "<li>Đang cập nhật dữ liệu.</li>";
      return arr.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("");
    }

    sec.innerHTML = ''
      + '<div class="ga-head">'
      +   '<div>'
      +     '<h2 style="margin:0;">Kiểm định Tương lai, Nhu cầu &amp; Khả năng Hoàn thành Guidance</h2>'
      +     '<div class="ga-sub">Đối chiếu Guidance ban lãnh đạo, dự phóng Phố Wall (' + esc(tgtSummary) + ') với tốc độ run-rate và dòng tiền thực tế tại ' + esc(data.updatedCET || "") + '.</div>'
      +   '</div>'
      +   '<div class="ga-verdict-row">'
      +     '<span class="ga-verdict-pill ' + esc(data.verdictLevel || "conditional") + '">' + esc(data.verdictLabel || "") + '</span>'
      +     '<span class="ga-score-badge">Điểm khả thi: ' + esc(data.score) + '/100</span>'
      +   '</div>'
      + '</div>'
      + barsHtml
      + '<div class="ga-tbl-wrap"><table class="ga-tbl">'
      +   '<thead><tr><th>Kỳ Dự phóng</th><th>Doanh thu (E)</th><th>Tăng trưởng DT</th><th>EPS (E)</th><th>Tăng trưởng EPS</th><th>Ghi chú Kiểm định</th></tr></thead>'
      +   '<tbody>' + rowsHtml + '</tbody>'
      + '</table></div>'
      + '<div class="ga-grid">'
      +   '<div class="ga-box"><h4>1. Guidance &amp; Bài test Run-Rate</h4><ul>' + listHtml(p.guidanceAndRunRate) + '</ul></div>'
      +   '<div class="ga-box"><h4>2. Triển vọng Nhu cầu &amp; Năng lực Đáp ứng</h4><ul>' + listHtml(p.demandOutlook) + '</ul></div>'
      +   '<div class="ga-box"><h4>3. Thực lực Biên Lợi nhuận &amp; Dòng tiền</h4><ul>' + listHtml(p.marginAndCashReality) + '</ul></div>'
      +   '<div class="ga-box"><h4>4. Điều kiện Hoàn thành vs Rủi ro Trượt Guidance</h4><ul>'
      +     (p.conditions || []).map(function (x) { return '<li><span class="ga-tag-pos">[Điều kiện cần]</span> ' + esc(x) + '</li>'; }).join("")
      +     (p.risks || []).map(function (x) { return '<li><span class="ga-tag-neg">[Rủi ro trượt]</span> ' + esc(x) + '</li>'; }).join("")
      +   '</ul></div>'
      + '</div>';
  }

  function boot() {
    var embedded = document.getElementById("guidance-audit-data");
    if (embedded && embedded.textContent) {
      try {
        mountSection(JSON.parse(embedded.textContent));
        return;
      } catch (e) {}
    }
    var sc = document.querySelector('script[src*="guidance_audit.js"]');
    var slug = sc ? (sc.getAttribute("data-slug") || "") : "";
    if (!slug) {
      var parts = window.location.pathname.split("/").filter(Boolean);
      if (parts.length >= 1) slug = parts[parts.length - 1].replace(/\.html$/i, "");
    }
    if (!slug) return;
    if (window.location.protocol === "http:" || window.location.protocol === "https:") {
      fetch("../data/guidance_audit/" + encodeURIComponent(slug) + ".json?t=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) mountSection(d); })
        .catch(function () {});
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
