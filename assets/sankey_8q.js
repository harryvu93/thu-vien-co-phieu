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
    if (av >= 0.001) return sg + pre + fmtVi(av * 1000, 1) + "M" + suf;
    return sg + pre + fmtVi(av * 1000, 2) + "M" + suf;
  }

  function fmtPct(v, signed) {
    if (v == null || !isFinite(v)) return "N/A";
    var sg = signed ? (v > 0 ? "+" : (v < 0 ? "-" : "")) : (v < 0 ? "-" : "");
    return sg + fmtVi(Math.abs(v), 1) + "%";
  }

  function fmtBps(bps) {
    if (bps == null || !isFinite(bps)) return "";
    return (bps > 0 ? "+" : (bps < 0 ? "-" : "")) + Math.abs(Math.round(bps)) + " bps";
  }

  function fmtEps(eps, cur) {
    if (eps == null || !isFinite(eps)) return "N/A";
    var c = cur || "USD";
    var sg = eps < 0 ? "-" : "";
    var av = Math.abs(eps);
    var pre = c === "USD" ? "$" : (c === "EUR" ? "€" : (c === "GBP" ? "£" : ""));
    var suf = (c === "USD" || c === "EUR" || c === "GBP") ? "" : (" " + c);
    var dec = av >= 100 ? 0 : 2;
    return sg + pre + fmtVi(av, dec) + suf;
  }

  function getTheme() {
    var dark = document.documentElement.classList.contains("dark");
    return dark ? {
      dark: true, bg: "#0f172a", subtle: "#1e293b", border: "#334155",
      fg: "#f8fafc", muted: "#94a3b8",
      c1: "#38bdf8", c2: "#10b981", c3: "#f59e0b", c4: "#a78bfa", c5: "#f472b6", neg: "#ef4444"
    } : {
      dark: false, bg: "#ffffff", subtle: "#f8fafc", border: "#cbd5e1",
      fg: "#0f172a", muted: "#475569",
      c1: "#0284c7", c2: "#059669", c3: "#d97706", c4: "#7c3aed", c5: "#db2777", neg: "#dc2626"
    };
  }

  function ribbonPath(x1, y1a, y1b, x2, y2a, y2b) {
    var mx = (x1 + x2) / 2;
    return "M " + x1 + " " + y1a + " C " + mx + " " + y1a + ", " + mx + " " + y2a + ", " + x2 + " " + y2a +
      " L " + x2 + " " + y2b + " C " + mx + " " + y2b + ", " + mx + " " + y1b + ", " + x1 + " " + y1b + " Z";
  }

  function findSankeyWrap() {
    var ids = ["wrap-sankey", "wrap-nvda-sankey", "wrap-d1"];
    for (var i = 0; i < ids.length; i++) {
      var el = document.getElementById(ids[i]);
      if (el) return el;
    }
    return null;
  }

  function pctChange(curV, refV) {
    if (curV == null || refV == null || refV === 0) return null;
    return Math.round(((curV - refV) / Math.abs(refV)) * 1000) / 10;
  }

  function initWithPayload(data) {
    if (!data || !data.quarters || !data.quarters.length) return;
    var wrapEl = findSankeyWrap();
    if (!wrapEl) return;

    var existingSvg = wrapEl.querySelector("svg");
    var svgId = (existingSvg && existingSvg.id) ? existingSvg.id : (
      wrapEl.id === "wrap-d1" ? "svg-d1" : (wrapEl.id === "wrap-nvda-sankey" ? "svg-nvda-sankey" : "svg-sankey")
    );
    var isFlagship = (wrapEl.id === "wrap-d1");
    var origHtml = isFlagship ? wrapEl.innerHTML : "";

    var tipEl = document.getElementById("s8q-tooltip");
    if (!tipEl) {
      tipEl = document.createElement("div");
      tipEl.id = "s8q-tooltip";
      document.body.appendChild(tipEl);
    }

    var panel = document.createElement("div");
    panel.className = "s8q-panel s8q-no-print";
    wrapEl.parentNode.insertBefore(panel, wrapEl);

    var tblWrap = document.createElement("div");
    tblWrap.className = "s8q-table-wrap s8q-no-print";
    tblWrap.style.display = "none";
    if (wrapEl.nextSibling) {
      wrapEl.parentNode.insertBefore(tblWrap, wrapEl.nextSibling);
    } else {
      wrapEl.parentNode.appendChild(tblWrap);
    }

    var state = {
      activeKey: "0", // "0".."N-1" or "ttm" or "orig"
      cmpMode: "yoy", // "yoy" | "qoq" | "none" | "q:<idx>"
      showTable: false,
    };

    function getActiveRecord() {
      if (state.activeKey === "ttm" && data.ttm) return data.ttm;
      if (state.activeKey === "orig") return data.quarters[0];
      var idx = parseInt(state.activeKey, 10);
      if (isNaN(idx) || idx < 0 || idx >= data.quarters.length) idx = 0;
      return data.quarters[idx];
    }

    function getCompareInfo(rec) {
      if (state.cmpMode === "none" || state.activeKey === "orig") return { label: "", ref: null };
      if (state.activeKey === "ttm") return { label: "TTM Trước (-4Q)", ref: null, useBuiltinYoy: true };
      var idx = parseInt(state.activeKey, 10) || 0;
      if (state.cmpMode === "yoy") {
        var r4 = data.quarters[idx + 4] || null;
        return { label: r4 ? ("vs " + r4.label) : "Cùng kỳ (-4Q)", ref: r4, useBuiltinYoy: !r4 };
      }
      if (state.cmpMode === "qoq") {
        var r1 = data.quarters[idx + 1] || null;
        return { label: r1 ? ("vs " + r1.label) : "Quý trước (-1Q)", ref: r1, useBuiltinQoq: !r1 };
      }
      if (state.cmpMode.indexOf("q:") === 0) {
        var cIdx = parseInt(state.cmpMode.slice(2), 10);
        var rc = data.quarters[cIdx] || null;
        return { label: rc ? ("vs " + rc.label) : "", ref: rc };
      }
      return { label: "", ref: null };
    }

    function renderSvg(rec) {
      var T = getTheme();
      var cur = data.finCur || "USD";
      var W = 1080, H = 560;
      var rev = Math.max(0.001, rec.revB || 0.001);
      var maxFlowH = 232;
      var topY = 98;
      var wBar = 16;
      var segs = (rec.segments && rec.segments.length) ? rec.segments : [{ name: data.symbol, valB: rev, pct: "100,0%", yoy: "" }];
      var segCols = [T.c1, T.c2, T.c3, T.c4, T.c5];

      var yoyStr = rec.revYoyPct != null ? (" | YoY " + fmtPct(rec.revYoyPct, true)) : "";
      var qoqStr = rec.revQoqPct != null ? (" | QoQ " + fmtPct(rec.revQoqPct, true)) : "";
      var gmStr = rec.gmPct != null ? (" · Biên Gộp " + fmtPct(rec.gmPct, false)) : "";
      var omStr = rec.omPct != null ? (" · Biên EBIT " + fmtPct(rec.omPct, false)) : "";
      var nmStr = " · Biên Ròng " + fmtPct(rec.nmPct, false);
      var segNote = rec.segSource === "quarterly" ? " · Mảng KD thực tế theo quý" : "";

      var out = [];
      out.push('<rect x="0" y="0" width="' + W + '" height="' + H + '" fill="' + T.bg + '"/>');
      out.push('<text x="28" y="32" fill="' + T.fg + '" font-size="16" font-weight="800">' + esc(data.symbol) + ' [' + esc(rec.label) + '] - DÒNG CHẢY DOANH THU SANKEY (' + esc(cur) + ')</text>');
      out.push('<text x="28" y="52" fill="' + T.muted + '" font-size="11.5">Doanh thu ' + esc(fmtScaleB(rev, cur)) + esc(yoyStr) + esc(qoqStr) + esc(gmStr) + esc(omStr) + esc(nmStr) + esc(segNote) + '</text>');

      // Compute left segments cleanly inside [topY..topY+maxFlowH] without label overlap
      var sumSegVal = segs.reduce(function (acc, s) { return acc + Math.max(0.0001, s.valB || 0); }, 0) || rev;
      var x1 = 235, x2 = 430;
      var totalGaps = Math.max(0, segs.length - 1) * 7;
      var availH = Math.max(120, maxFlowH - totalGaps);
      var rawHeights = segs.map(function (s) { return Math.max(12, (Math.max(0.0001, s.valB || 0) / sumSegVal) * availH); });
      var sumRawH = rawHeights.reduce(function (a, b) { return a + b; }, 0);
      if (sumRawH > availH) {
        var shrink = availH / sumRawH;
        rawHeights = rawHeights.map(function (h) { return Math.max(8, h * shrink); });
      }
      var revH = rawHeights.reduce(function (a, b) { return a + b; }, 0);
      var revTop = topY + 12;

      var segBoxes = [];
      var curY1 = topY;
      var curY2 = revTop;
      segs.forEach(function (sg, idx) {
        var h = rawHeights[idx];
        var y1a = curY1, y1b = curY1 + h;
        var y2a = curY2, y2b = curY2 + h;
        var col = segCols[idx % segCols.length];
        var tip = sg.name + ": " + fmtScaleB(sg.valB, cur) + " (" + sg.pct + (sg.yoy ? (" | YoY " + sg.yoy) : "") + ")";
        out.push('<path d="' + ribbonPath(x1 + wBar, y1a, y1b, x2, y2a, y2b) + '" fill="' + col + '" fill-opacity="0.28" class="s8q-node" data-tip="' + esc(tip) + '"/>');
        out.push('<rect x="' + x1 + '" y="' + y1a + '" width="' + wBar + '" height="' + h + '" rx="3" fill="' + col + '" class="s8q-node" data-tip="' + esc(tip) + '"/>');
        segBoxes.push({ cy: (y1a + y1b) / 2, sg: sg, col: col });
        curY1 += h + 7;
        curY2 = y2b;
      });

      // Prevent vertical text collision on segment labels
      for (var bi = 1; bi < segBoxes.length; bi++) {
        if (segBoxes[bi].cy - segBoxes[bi - 1].cy < 30) {
          segBoxes[bi].cy = segBoxes[bi - 1].cy + 30;
        }
      }
      segBoxes.forEach(function (b) {
        out.push('<text x="' + (x1 - 8) + '" y="' + (b.cy - 2) + '" text-anchor="end" fill="' + T.fg + '" font-size="11" font-weight="700">' + esc(b.sg.name) + '</text>');
        out.push('<text x="' + (x1 - 8) + '" y="' + (b.cy + 11) + '" text-anchor="end" fill="' + T.muted + '" font-size="10">' + esc(fmtScaleB(b.sg.valB, cur)) + ' (' + esc(b.sg.pct) + ')' + (b.sg.yoy ? (' · ' + esc(b.sg.yoy)) : '') + '</text>');
      });

      // Middle Total Revenue bar
      out.push('<rect x="' + x2 + '" y="' + revTop + '" width="' + wBar + '" height="' + revH + '" rx="3" fill="' + T.fg + '" class="s8q-node" data-tip="Tổng Doanh thu ' + esc(rec.label) + ': ' + esc(fmtScaleB(rev, cur)) + '"/>');
      out.push('<text x="' + (x2 + 8) + '" y="' + (revTop - 21) + '" text-anchor="middle" fill="' + T.fg + '" font-size="11.5" font-weight="800">Tổng Doanh thu</text>');
      out.push('<text x="' + (x2 + 8) + '" y="' + (revTop - 7) + '" text-anchor="middle" fill="' + T.c1 + '" font-size="12" font-weight="800">' + esc(fmtScaleB(rev, cur)) + '</text>');

      if (rec.mode === "corporate") {
        var x3 = 625, x4 = 820, x5 = 995;
        var gp = Math.max(0.001, Math.min(rev, rec.gpB));
        var cogs = Math.max(0, rev - gp);
        var gpH = Math.max(18, (gp / rev) * revH);
        var cogsH = Math.max(10, revH - gpH);
        var gpTop = revTop - 4;
        var cogsTop = gpTop + gpH + 30;

        out.push('<path d="' + ribbonPath(x2 + wBar, revTop, revTop + gpH, x3, gpTop, gpTop + gpH) + '" fill="' + T.c2 + '" fill-opacity="0.28" class="s8q-node" data-tip="Lợi nhuận Gộp: ' + esc(fmtScaleB(gp, cur)) + ' (' + esc(fmtPct(rec.gmPct, false)) + ')"/>');
        if (cogs > 0.0005) {
          out.push('<path d="' + ribbonPath(x2 + wBar, revTop + gpH, revTop + revH, x3, cogsTop, cogsTop + cogsH) + '" fill="' + T.neg + '" fill-opacity="0.25" class="s8q-node" data-tip="Giá vốn hàng bán: ' + esc(fmtScaleB(cogs, cur)) + '"/>');
          out.push('<rect x="' + x3 + '" y="' + cogsTop + '" width="' + wBar + '" height="' + cogsH + '" rx="3" fill="' + T.neg + '"/>');
          out.push('<text x="' + (x3 + 8) + '" y="' + (cogsTop + cogsH + 15) + '" text-anchor="middle" fill="' + T.neg + '" font-size="10.5" font-weight="700">Giá vốn ' + esc(fmtScaleB(cogs, cur)) + '</text>');
        }
        out.push('<rect x="' + x3 + '" y="' + gpTop + '" width="' + wBar + '" height="' + gpH + '" rx="3" fill="' + T.c2 + '"/>');
        out.push('<text x="' + (x3 + 8) + '" y="' + (gpTop - 21) + '" text-anchor="middle" fill="' + T.c2 + '" font-size="11.5" font-weight="800">Lợi nhuận Gộp</text>');
        out.push('<text x="' + (x3 + 8) + '" y="' + (gpTop - 7) + '" text-anchor="middle" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(gp, cur)) + ' (' + esc(fmtPct(rec.gmPct, false)) + ')</text>');

        var ebit = Math.max(0.001, rec.ebitB != null ? rec.ebitB : gp * 0.5);
        var ebitH = Math.max(14, Math.min(gpH, (ebit / gp) * gpH));
        var opexH = Math.max(10, gpH - ebitH);
        var opexV = Math.max(0, gp - ebit);
        var ebitTop = topY;
        var opexTop = ebitTop + ebitH + 30;

        out.push('<path d="' + ribbonPath(x3 + wBar, gpTop, gpTop + ebitH, x4, ebitTop, ebitTop + ebitH) + '" fill="' + T.c2 + '" fill-opacity="0.34" class="s8q-node" data-tip="EBIT Hoạt động: ' + esc(fmtScaleB(ebit, cur)) + ' (' + esc(fmtPct(rec.omPct, false)) + ')"/>');
        if (opexV > 0.0005) {
          out.push('<path d="' + ribbonPath(x3 + wBar, gpTop + ebitH, gpTop + gpH, x4, opexTop, opexTop + opexH) + '" fill="' + T.c3 + '" fill-opacity="0.28" class="s8q-node" data-tip="Chi phí Vận hành (R&amp;D, SG&amp;A): ' + esc(fmtScaleB(opexV, cur)) + '"/>');
          out.push('<rect x="' + x4 + '" y="' + opexTop + '" width="' + wBar + '" height="' + opexH + '" rx="3" fill="' + T.c3 + '"/>');
          out.push('<text x="' + (x4 + 8) + '" y="' + (opexTop + opexH + 15) + '" text-anchor="middle" fill="' + T.c3 + '" font-size="10.5" font-weight="700">OpEx ' + esc(fmtScaleB(opexV, cur)) + '</text>');
        }
        out.push('<rect x="' + x4 + '" y="' + ebitTop + '" width="' + wBar + '" height="' + ebitH + '" rx="3" fill="' + T.c2 + '"/>');
        out.push('<text x="' + (x4 + 8) + '" y="' + (ebitTop - 21) + '" text-anchor="middle" fill="' + T.c2 + '" font-size="11.5" font-weight="800">EBIT Hoạt động</text>');
        out.push('<text x="' + (x4 + 8) + '" y="' + (ebitTop - 7) + '" text-anchor="middle" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(ebit, cur)) + ' (' + esc(fmtPct(rec.omPct, false)) + ')</text>');

        var ni = Math.max(0.001, rec.niB || 0.001);
        var niH = Math.max(14, Math.min(ebitH * 1.15, (ni / ebit) * ebitH));
        var netTop = topY;
        out.push('<path d="' + ribbonPath(x4 + wBar, ebitTop, ebitTop + Math.min(ebitH, niH), x5, netTop, netTop + niH) + '" fill="' + T.c1 + '" fill-opacity="0.34" class="s8q-node" data-tip="Lợi nhuận Ròng: ' + esc(fmtScaleB(rec.niB, cur)) + ' (' + esc(fmtPct(rec.nmPct, false)) + ')"/>');
        out.push('<rect x="' + x5 + '" y="' + netTop + '" width="' + wBar + '" height="' + niH + '" rx="3" fill="' + T.c1 + '"/>');
        out.push('<text x="' + (x5 - 8) + '" y="' + (netTop + niH / 2 - 4) + '" text-anchor="end" fill="' + T.c1 + '" font-size="12" font-weight="800">Lợi nhuận Ròng</text>');
        out.push('<text x="' + (x5 - 8) + '" y="' + (netTop + niH / 2 + 10) + '" text-anchor="end" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(rec.niB, cur)) + ' (' + esc(fmtPct(rec.nmPct, false)) + ')</text>');

        var taxDiff = ebit - (rec.niB || 0);
        if (Math.abs(taxDiff) > 0.0005) {
          var taxH = Math.max(10, Math.min(90, Math.abs(ebitH - niH) + 10));
          var taxTop = netTop + Math.min(ebitH, niH) + 26;
          var taxCol = taxDiff >= 0 ? T.neg : T.c2;
          var taxLbl = taxDiff >= 0 ? ("Thuế &amp; Khác: -" + esc(fmtScaleB(taxDiff, cur))) : ("Thu nhập Khác: +" + esc(fmtScaleB(-taxDiff, cur)));
          out.push('<path d="' + ribbonPath(x4 + wBar, ebitTop + Math.min(ebitH, niH), ebitTop + ebitH, x5, taxTop, taxTop + taxH) + '" fill="' + taxCol + '" fill-opacity="0.22"/>');
          out.push('<rect x="' + x5 + '" y="' + taxTop + '" width="' + wBar + '" height="' + taxH + '" rx="3" fill="' + taxCol + '"/>');
          out.push('<text x="' + (x5 - 8) + '" y="' + (taxTop + taxH / 2 + 4) + '" text-anchor="end" fill="' + taxCol + '" font-size="10.5" font-weight="700">' + taxLbl + '</text>');
        }
      } else if (rec.mode === "bank") {
        var bx3 = 695, bx4 = 990;
        var hasEbit = rec.ebitB != null && rec.ebitB > 0;
        if (hasEbit && rec.niB > 0) {
          var bebit = rec.ebitB;
          var beH = Math.max(18, Math.min(revH, (bebit / rev) * revH));
          var bopH = Math.max(14, revH - beH);
          var bopV = Math.max(0, rev - bebit);
          var beTop = topY + 2;
          var bopTop = beTop + beH + 30;
          out.push('<path d="' + ribbonPath(x2 + wBar, revTop, revTop + beH, bx3, beTop, beTop + beH) + '" fill="' + T.c2 + '" fill-opacity="0.32" class="s8q-node" data-tip="Lợi nhuận Hoạt động / EBT: ' + esc(fmtScaleB(bebit, cur)) + '"/>');
          out.push('<path d="' + ribbonPath(x2 + wBar, revTop + beH, revTop + revH, bx3, bopTop, bopTop + bopH) + '" fill="' + T.c3 + '" fill-opacity="0.28" class="s8q-node" data-tip="Chi phí Vận hành / Bồi thường: ' + esc(fmtScaleB(bopV, cur)) + '"/>');
          out.push('<rect x="' + bx3 + '" y="' + beTop + '" width="' + wBar + '" height="' + beH + '" rx="3" fill="' + T.c2 + '"/>');
          out.push('<text x="' + (bx3 + 8) + '" y="' + (beTop - 21) + '" text-anchor="middle" fill="' + T.c2 + '" font-size="11.5" font-weight="800">EBIT / EBT</text>');
          out.push('<text x="' + (bx3 + 8) + '" y="' + (beTop - 7) + '" text-anchor="middle" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(bebit, cur)) + ' (' + esc(fmtPct(rec.omPct, false)) + ')</text>');
          out.push('<rect x="' + bx3 + '" y="' + bopTop + '" width="' + wBar + '" height="' + bopH + '" rx="3" fill="' + T.c3 + '"/>');
          out.push('<text x="' + (bx3 + 8) + '" y="' + (bopTop + bopH + 15) + '" text-anchor="middle" fill="' + T.c3 + '" font-size="10.5" font-weight="700">Chi phí Vận hành ' + esc(fmtScaleB(bopV, cur)) + '</text>');

          var bni = Math.min(bebit, Math.max(0.001, rec.niB));
          var bniH = Math.max(14, (bni / bebit) * beH);
          var btaxH = Math.max(8, beH - bniH);
          out.push('<path d="' + ribbonPath(bx3 + wBar, beTop, beTop + bniH, bx4, beTop, beTop + bniH) + '" fill="' + T.c1 + '" fill-opacity="0.34"/>');
          out.push('<rect x="' + bx4 + '" y="' + beTop + '" width="' + wBar + '" height="' + bniH + '" rx="3" fill="' + T.c1 + '"/>');
          out.push('<text x="' + (bx4 - 8) + '" y="' + (beTop + bniH / 2 - 4) + '" text-anchor="end" fill="' + T.c1 + '" font-size="12" font-weight="800">Lợi nhuận Ròng</text>');
          out.push('<text x="' + (bx4 - 8) + '" y="' + (beTop + bniH / 2 + 10) + '" text-anchor="end" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(rec.niB, cur)) + ' (' + esc(fmtPct(rec.nmPct, false)) + ')</text>');
          if (bebit - rec.niB > 0.001) {
            var btaxTop = beTop + bniH + 26;
            out.push('<path d="' + ribbonPath(bx3 + wBar, beTop + bniH, beTop + beH, bx4, btaxTop, btaxTop + btaxH) + '" fill="' + T.neg + '" fill-opacity="0.24"/>');
            out.push('<rect x="' + bx4 + '" y="' + btaxTop + '" width="' + wBar + '" height="' + btaxH + '" rx="3" fill="' + T.neg + '"/>');
            out.push('<text x="' + (bx4 - 8) + '" y="' + (btaxTop + btaxH / 2 + 4) + '" text-anchor="end" fill="' + T.neg + '" font-size="10.5" font-weight="700">Thuế &amp; Khác -' + esc(fmtScaleB(bebit - rec.niB, cur)) + '</text>');
          }
        } else {
          // Pure bank reporting Revenue -> Net Income & Total Expense/Provision (or Loss)
          var bniPos = Math.max(0, rec.niB || 0);
          var bcost = Math.max(0, rev - bniPos);
          var bnetH = rec.niB > 0 ? Math.max(18, Math.min(revH - 16, (bniPos / rev) * revH)) : 0;
          var bcostH = Math.max(20, revH - bnetH);
          var bTop = topY + 4;
          if (rec.niB > 0) {
            out.push('<path d="' + ribbonPath(x2 + wBar, revTop, revTop + bnetH, bx4, bTop, bTop + bnetH) + '" fill="' + T.c1 + '" fill-opacity="0.34"/>');
            out.push('<rect x="' + bx4 + '" y="' + bTop + '" width="' + wBar + '" height="' + bnetH + '" rx="3" fill="' + T.c1 + '"/>');
            out.push('<text x="' + (bx4 - 8) + '" y="' + (bTop + bnetH / 2 - 4) + '" text-anchor="end" fill="' + T.c1 + '" font-size="12" font-weight="800">Lợi nhuận Ròng</text>');
            out.push('<text x="' + (bx4 - 8) + '" y="' + (bTop + bnetH / 2 + 10) + '" text-anchor="end" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(rec.niB, cur)) + ' (' + esc(fmtPct(rec.nmPct, false)) + ')</text>');
          } else {
            out.push('<rect x="' + (bx4 - 230) + '" y="' + bTop + '" width="230" height="58" rx="8" fill="' + T.subtle + '" stroke="' + T.neg + '"/>');
            out.push('<text x="' + (bx4 - 216) + '" y="' + (bTop + 24) + '" fill="' + T.neg + '" font-size="12" font-weight="800">Kỳ lỗ / Dự phòng cao</text>');
            out.push('<text x="' + (bx4 - 216) + '" y="' + (bTop + 44) + '" fill="' + T.fg + '" font-size="11.5" font-weight="700">LN Ròng: ' + esc(fmtScaleB(rec.niB, cur)) + '</text>');
          }
          var bcTop = bTop + bnetH + 28;
          out.push('<path d="' + ribbonPath(x2 + wBar, revTop + bnetH, revTop + revH, bx3, bcTop, bcTop + bcostH) + '" fill="' + T.c3 + '" fill-opacity="0.28"/>');
          out.push('<rect x="' + bx3 + '" y="' + bcTop + '" width="' + wBar + '" height="' + bcostH + '" rx="3" fill="' + T.c3 + '"/>');
          out.push('<text x="' + (bx3 + 8) + '" y="' + (bcTop + bcostH + 15) + '" text-anchor="middle" fill="' + T.c3 + '" font-size="10.5" font-weight="700">Chi phí, Dự phòng &amp; Thuế: ' + esc(fmtScaleB(bcost, cur)) + '</text>');
        }
      } else {
        // Loss / investment compression quarter
        var lx3 = 640, lx4 = 985;
        var lgp = Math.max(0.001, Math.min(rev, (rec.gpB != null && rec.gpB > 0) ? rec.gpB : rev * 0.5));
        var lcogs = Math.max(0, rev - lgp);
        var lgpH = Math.max(20, (lgp / rev) * revH);
        var lcogsH = Math.max(10, revH - lgpH);
        var lgpTop = revTop - 4;
        var lcogsTop = lgpTop + lgpH + 30;

        out.push('<path d="' + ribbonPath(x2 + wBar, revTop, revTop + lgpH, lx3, lgpTop, lgpTop + lgpH) + '" fill="' + T.c2 + '" fill-opacity="0.28"/>');
        if (lcogs > 0.0005) {
          out.push('<path d="' + ribbonPath(x2 + wBar, revTop + lgpH, revTop + revH, lx3, lcogsTop, lcogsTop + lcogsH) + '" fill="' + T.neg + '" fill-opacity="0.24"/>');
          out.push('<rect x="' + lx3 + '" y="' + lcogsTop + '" width="' + wBar + '" height="' + lcogsH + '" rx="3" fill="' + T.neg + '"/>');
          out.push('<text x="' + (lx3 + 8) + '" y="' + (lcogsTop + lcogsH + 15) + '" text-anchor="middle" fill="' + T.neg + '" font-size="10.5" font-weight="700">Giá vốn ' + esc(fmtScaleB(lcogs, cur)) + '</text>');
        }
        out.push('<rect x="' + lx3 + '" y="' + lgpTop + '" width="' + wBar + '" height="' + lgpH + '" rx="3" fill="' + T.c2 + '"/>');
        out.push('<text x="' + (lx3 + 8) + '" y="' + (lgpTop - 21) + '" text-anchor="middle" fill="' + T.c2 + '" font-size="11.5" font-weight="800">Lợi nhuận Gộp</text>');
        out.push('<text x="' + (lx3 + 8) + '" y="' + (lgpTop - 7) + '" text-anchor="middle" fill="' + T.fg + '" font-size="10.5">' + esc(fmtScaleB(rec.gpB != null ? rec.gpB : lgp, cur)) + ' (' + esc(fmtPct(rec.gmPct, false)) + ')</text>');

        var lopTot = Math.max(lgp, lgp - (rec.ebitB || 0));
        var lopH = Math.min(220, Math.max(26, lgpH * 1.15));
        out.push('<path d="' + ribbonPath(lx3 + wBar, lgpTop, lgpTop + lgpH, lx4, topY + 4, topY + 4 + lopH) + '" fill="' + T.c3 + '" fill-opacity="0.28"/>');
        out.push('<rect x="' + lx4 + '" y="' + (topY + 4) + '" width="' + wBar + '" height="' + lopH + '" rx="3" fill="' + T.c3 + '"/>');
        out.push('<text x="' + (lx4 - 8) + '" y="' + (topY + 26) + '" text-anchor="end" fill="' + T.c3 + '" font-size="11.5" font-weight="800">OpEx Tái đầu tư: ' + esc(fmtScaleB(lopTot, cur)) + '</text>');
        out.push('<text x="' + (lx4 - 8) + '" y="' + (topY + 46) + '" text-anchor="end" fill="' + T.neg + '" font-size="11.5" font-weight="700">EBIT: ' + esc(fmtScaleB(rec.ebitB, cur)) + ' | LN Ròng: ' + esc(fmtScaleB(rec.niB, cur)) + '</text>');
      }

      // Bottom 4 KPI summary cards strictly at y = 444..544 (zero overlap guaranteed)
      var cards = [
        { k: "DOANH THU (" + rec.label + ")", v: fmtScaleB(rec.revB, cur), s: "YoY: " + fmtPct(rec.revYoyPct, true) + " | QoQ: " + fmtPct(rec.revQoqPct, true), col: T.c1 },
        { k: rec.gmPct != null ? "LÃI GỘP & BIÊN GỘP" : "CHI PHÍ VẬN HÀNH", v: rec.gpB != null ? fmtScaleB(rec.gpB, cur) : fmtScaleB(rec.opexB, cur), s: rec.gmPct != null ? ("Biên gộp " + fmtPct(rec.gmPct, false) + (rec.gmYoyBps != null ? (" (" + fmtBps(rec.gmYoyBps) + " YoY)") : "")) : ("Tỷ lệ OpEx/DT: " + fmtPct((rec.opexB / rev) * 100, false)), col: rec.gmPct != null ? T.c2 : T.c3 },
        { k: rec.ebitB != null ? "EBIT HOẠT ĐỘNG" : "EPS PHA LOÃNG", v: rec.ebitB != null ? fmtScaleB(rec.ebitB, cur) : fmtEps(rec.eps, cur), s: rec.ebitB != null ? ("Biên EBIT " + fmtPct(rec.omPct, false) + (rec.ebitYoyPct != null ? (" | YoY " + fmtPct(rec.ebitYoyPct, true)) : "")) : ("Biên ròng " + fmtPct(rec.nmPct, false)), col: (rec.ebitB == null || rec.ebitB >= 0) ? T.c2 : T.neg },
        { k: "LỢI NHUẬN RÒNG & FCF", v: fmtScaleB(rec.niB, cur), s: "Biên Ròng " + fmtPct(rec.nmPct, false) + (rec.fcfB != null ? (" | FCF: " + fmtScaleB(rec.fcfB, cur)) : (rec.eps != null ? (" | EPS: " + fmtEps(rec.eps, cur)) : "")), col: rec.niB >= 0 ? T.c4 : T.neg }
      ];
      cards.forEach(function (c, ci) {
        var cx = 28 + ci * 260;
        out.push('<rect x="' + cx + '" y="444" width="244" height="98" rx="8" fill="' + T.subtle + '" stroke="' + T.border + '"/>');
        out.push('<text x="' + (cx + 14) + '" y="468" fill="' + T.muted + '" font-size="10.5" font-weight="700">' + esc(c.k) + '</text>');
        out.push('<text x="' + (cx + 14) + '" y="501" fill="' + c.col + '" font-size="18.5" font-weight="800">' + esc(c.v) + '</text>');
        out.push('<text x="' + (cx + 14) + '" y="527" fill="' + T.muted + '" font-size="10">' + esc(c.s) + '</text>');
      });

      wrapEl.innerHTML = '<svg id="' + esc(svgId) + '" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + ' ' + H + '" width="' + W + '" height="' + H + '" style="width:100%;height:auto;display:block;border-radius:8px;background:' + T.bg + ';font-family:system-ui,-apple-system,sans-serif;">' + out.join("") + '</svg>';

      wrapEl.querySelectorAll(".s8q-node").forEach(function (node) {
        node.addEventListener("mouseenter", function () {
          tipEl.style.display = "block";
          tipEl.textContent = node.getAttribute("data-tip") || "";
        });
        node.addEventListener("mousemove", function (ev) {
          tipEl.style.left = Math.min(window.innerWidth - 355, ev.clientX + 14) + "px";
          tipEl.style.top = Math.min(window.innerHeight - 90, ev.clientY + 14) + "px";
        });
        node.addEventListener("mouseleave", function () {
          tipEl.style.display = "none";
        });
      });
    }

    function renderPanel() {
      var rec = getActiveRecord();
      var cmp = getCompareInfo(rec);
      var cur = data.finCur || "USD";
      var qCount = data.quarters.length;
      var curIdx = state.activeKey === "orig" || state.activeKey === "ttm" ? -1 : (parseInt(state.activeKey, 10) || 0);

      var pillsHtml = data.quarters.map(function (q, i) {
        var activeCls = (state.activeKey === String(i)) ? " active" : "";
        return '<button type="button" class="s8q-pill' + activeCls + '" data-qkey="' + i + '">' + esc(q.label) + '</button>';
      }).join("");
      if (data.ttm) {
        pillsHtml += '<button type="button" class="s8q-pill' + (state.activeKey === "ttm" ? " active" : "") + '" data-qkey="ttm">' + esc(data.ttm.label) + '</button>';
      }
      if (isFlagship) {
        pillsHtml += '<button type="button" class="s8q-pill is-orig' + (state.activeKey === "orig" ? " active" : "") + '" data-qkey="orig">Bản gốc chi tiết</button>';
      }

      var cmpOpts = [
        '<option value="yoy"' + (state.cmpMode === "yoy" ? " selected" : "") + '>Cùng kỳ YoY (-4Q)</option>',
        '<option value="qoq"' + (state.cmpMode === "qoq" ? " selected" : "") + '>Quý trước QoQ (-1Q)</option>',
        '<option value="none"' + (state.cmpMode === "none" ? " selected" : "") + '>Tắt so sánh</option>'
      ];
      data.quarters.forEach(function (q, i) {
        cmpOpts.push('<option value="q:' + i + '"' + (state.cmpMode === ("q:" + i) ? " selected" : "") + '>So với ' + esc(q.label) + '</option>');
      });

      function cmpCardHtml(title, valStr, pctDiff, bpsDiff, subLbl) {
        var deltaHtml = "Đang chọn kỳ đối chiếu";
        if (state.cmpMode === "none") {
          deltaHtml = "Không bật so sánh";
        } else if (pctDiff != null || bpsDiff != null) {
          var parts = [];
          if (pctDiff != null) {
            var cls = pctDiff >= 0 ? "s8q-pos" : "s8q-neg";
            parts.push('<span class="' + cls + '">' + esc(fmtPct(pctDiff, true)) + '</span>');
          }
          if (bpsDiff != null) {
            var clsB = bpsDiff >= 0 ? "s8q-pos" : "s8q-neg";
            parts.push('<span class="' + clsB + '">(' + esc(fmtBps(bpsDiff)) + ')</span>');
          }
          deltaHtml = parts.join(" ") + (subLbl ? (' <span style="opacity:0.8">' + esc(subLbl) + '</span>') : "");
        } else if (subLbl) {
          deltaHtml = "Chưa đủ dữ liệu kỳ gốc (" + esc(subLbl) + ")";
        }
        return '<div class="s8q-cmp-card"><div class="s8q-cmp-k">' + esc(title) + '</div><div class="s8q-cmp-v">' + esc(valStr) + '</div><div class="s8q-cmp-d">' + deltaHtml + '</div></div>';
      }

      var rPct = null, gBps = null, ePct = null, oBps = null, nPct = null, nBps = null, gPct = null;
      if (cmp.ref) {
        rPct = pctChange(rec.revB, cmp.ref.revB);
        gPct = (rec.gpB != null && cmp.ref.gpB != null) ? pctChange(rec.gpB, cmp.ref.gpB) : null;
        gBps = (rec.gmPct != null && cmp.ref.gmPct != null) ? Math.round((rec.gmPct - cmp.ref.gmPct) * 100) : null;
        ePct = (rec.ebitB != null && cmp.ref.ebitB != null) ? pctChange(rec.ebitB, cmp.ref.ebitB) : null;
        oBps = (rec.omPct != null && cmp.ref.omPct != null) ? Math.round((rec.omPct - cmp.ref.omPct) * 100) : null;
        nPct = pctChange(rec.niB, cmp.ref.niB);
        nBps = (rec.nmPct != null && cmp.ref.nmPct != null) ? Math.round((rec.nmPct - cmp.ref.nmPct) * 100) : null;
      } else if (cmp.useBuiltinYoy) {
        rPct = rec.revYoyPct; gBps = rec.gmYoyBps; ePct = rec.ebitYoyPct; oBps = rec.omYoyBps; nPct = rec.niYoyPct; nBps = rec.nmYoyBps;
      } else if (cmp.useBuiltinQoq) {
        rPct = rec.revQoqPct;
      }

      var c2Title = rec.gpB != null ? ("Lãi gộp (" + fmtPct(rec.gmPct, false) + ")") : "Chi phí Vận hành";
      var c2Val = rec.gpB != null ? fmtScaleB(rec.gpB, cur) : fmtScaleB(rec.opexB, cur);
      var c3Title = rec.ebitB != null ? ("EBIT (" + fmtPct(rec.omPct, false) + ")") : "EPS Pha loãng";
      var c3Val = rec.ebitB != null ? fmtScaleB(rec.ebitB, cur) : fmtEps(rec.eps, cur);
      var c4Title = "LN Ròng (" + fmtPct(rec.nmPct, false) + ")";
      var c4Val = fmtScaleB(rec.niB, cur) + (rec.fcfB != null ? (" · FCF " + fmtScaleB(rec.fcfB, cur)) : "");

      var cardsHtml = (state.activeKey === "orig") ? "" : (
        '<div class="s8q-cmp-grid">'
        + cmpCardHtml("Doanh thu (" + rec.label + ")", fmtScaleB(rec.revB, cur), rPct, null, cmp.label)
        + cmpCardHtml(c2Title, c2Val, rec.gpB != null ? gPct : null, rec.gpB != null ? gBps : null, cmp.label)
        + cmpCardHtml(c3Title, c3Val, rec.ebitB != null ? ePct : null, rec.ebitB != null ? oBps : null, cmp.label)
        + cmpCardHtml(c4Title, c4Val, nPct, nBps, cmp.label)
        + '</div>'
      );

      var disableOlder = (curIdx === -1 && qCount <= 1) || (curIdx >= qCount - 1);
      var disableNewer = (curIdx <= 0);

      panel.innerHTML = ''
        + '<div class="s8q-top-row">'
        +   '<div class="s8q-title-meta">Dòng chảy Doanh thu ' + qCount + ' Quý gần nhất (' + esc(data.symbol) + ' · ' + esc(cur) + ' · Nhấp quý để xem &amp; so sánh)</div>'
        +   '<div class="s8q-title-meta" style="font-weight:600">' + esc(rec.date || "") + '</div>'
        + '</div>'
        + '<div class="s8q-pills">' + pillsHtml + '</div>'
        + '<div class="s8q-controls">'
        +   '<div class="s8q-btn-grp">'
        +     '<button type="button" class="s8q-btn" id="s8q-prev"' + (disableOlder ? " disabled" : "") + '>&lt; Quý cũ hơn</button>'
        +     '<button type="button" class="s8q-btn" id="s8q-next"' + (disableNewer ? " disabled" : "") + '>Quý mới hơn &gt;</button>'
        +   '</div>'
        +   '<div class="s8q-btn-grp">'
        +     '<label for="s8q-cmp-sel" style="font-size:11.5px;color:var(--muted,#94a3b8);font-weight:700">So sánh:</label>'
        +     '<select id="s8q-cmp-sel" class="s8q-select">' + cmpOpts.join("") + '</select>'
        +     '<button type="button" class="s8q-btn" id="s8q-tbl-toggle">' + (state.showTable ? "Ẩn bảng 8 quý" : "Bảng so sánh 8 quý") + '</button>'
        +   '</div>'
        + '</div>'
        + cardsHtml;

      panel.querySelectorAll(".s8q-pill[data-qkey]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          state.activeKey = btn.getAttribute("data-qkey");
          renderAll();
        });
      });

      var prevBtn = document.getElementById("s8q-prev");
      if (prevBtn) {
        prevBtn.addEventListener("click", function () {
          var ci = parseInt(state.activeKey, 10);
          if (isNaN(ci)) state.activeKey = String(Math.min(1, qCount - 1));
          else if (ci < qCount - 1) state.activeKey = String(ci + 1);
          renderAll();
        });
      }
      var nextBtn = document.getElementById("s8q-next");
      if (nextBtn) {
        nextBtn.addEventListener("click", function () {
          var ci = parseInt(state.activeKey, 10);
          if (!isNaN(ci) && ci > 0) state.activeKey = String(ci - 1);
          renderAll();
        });
      }
      var cmpSel = document.getElementById("s8q-cmp-sel");
      if (cmpSel) {
        cmpSel.addEventListener("change", function (e) {
          state.cmpMode = e.target.value || "yoy";
          renderPanel();
        });
      }
      var tblBtn = document.getElementById("s8q-tbl-toggle");
      if (tblBtn) {
        tblBtn.addEventListener("click", function () {
          state.showTable = !state.showTable;
          renderTable();
          renderPanel();
        });
      }
    }

    function renderTable() {
      if (!state.showTable) {
        tblWrap.style.display = "none";
        return;
      }
      tblWrap.style.display = "block";
      var cur = data.finCur || "USD";
      var allRows = data.quarters.map(function (q, i) { return { key: String(i), q: q }; });
      if (data.ttm) allRows.push({ key: "ttm", q: data.ttm });

      var rowsHtml = allRows.map(function (item) {
        var q = item.q;
        var cls = (state.activeKey === item.key) ? "s8q-row-active" : "";
        var yoyCls = q.revYoyPct == null ? "" : (q.revYoyPct >= 0 ? "s8q-pos" : "s8q-neg");
        var qoqCls = q.revQoqPct == null ? "" : (q.revQoqPct >= 0 ? "s8q-pos" : "s8q-neg");
        var niCls = q.niB >= 0 ? "s8q-pos" : "s8q-neg";
        return '<tr class="' + cls + '" data-qkey="' + item.key + '">'
          + '<td>' + esc(q.label) + '</td>'
          + '<td>' + esc(q.date || "") + '</td>'
          + '<td><strong>' + esc(fmtScaleB(q.revB, cur)) + '</strong></td>'
          + '<td class="' + yoyCls + '">' + esc(fmtPct(q.revYoyPct, true)) + '</td>'
          + '<td class="' + qoqCls + '">' + esc(fmtPct(q.revQoqPct, true)) + '</td>'
          + '<td>' + esc(fmtPct(q.gmPct, false)) + '</td>'
          + '<td>' + esc(q.ebitB != null ? fmtScaleB(q.ebitB, cur) : "N/A") + '</td>'
          + '<td>' + esc(fmtPct(q.omPct, false)) + '</td>'
          + '<td class="' + niCls + '">' + esc(fmtScaleB(q.niB, cur)) + '</td>'
          + '<td>' + esc(fmtEps(q.eps, cur)) + '</td>'
          + '<td>' + esc(q.fcfB != null ? fmtScaleB(q.fcfB, cur) : "N/A") + '</td>'
          + '</tr>';
      }).join("");

      tblWrap.innerHTML = '<table class="s8q-table">'
        + '<thead><tr>'
        + '<th>Kỳ BC</th><th>Ngày</th><th>Doanh thu</th><th>YoY %</th><th>QoQ %</th>'
        + '<th>Biên Gộp</th><th>EBIT</th><th>Biên EBIT</th><th>LN Ròng</th><th>EPS</th><th>FCF</th>'
        + '</tr></thead><tbody>' + rowsHtml + '</tbody></table>';

      tblWrap.querySelectorAll("tbody tr[data-qkey]").forEach(function (tr) {
        tr.addEventListener("click", function () {
          state.activeKey = tr.getAttribute("data-qkey");
          renderAll();
        });
      });
    }

    function renderAll() {
      renderPanel();
      if (state.activeKey === "orig" && isFlagship) {
        wrapEl.innerHTML = origHtml;
      } else {
        renderSvg(getActiveRecord());
      }
      renderTable();
    }

    renderAll();

    var obs = new MutationObserver(function () {
      if (state.activeKey !== "orig") {
        renderSvg(getActiveRecord());
      }
    });
    obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  }

  function boot() {
    var embedded = document.getElementById("sankey-8q-data");
    if (embedded && embedded.textContent) {
      try {
        var parsed = JSON.parse(embedded.textContent);
        initWithPayload(parsed);
        return;
      } catch (e) {}
    }
    var sc = document.querySelector('script[src*="sankey_8q.js"]');
    var slug = sc ? (sc.getAttribute("data-slug") || "") : "";
    if (!slug) {
      var parts = window.location.pathname.split("/").filter(Boolean);
      if (parts.length >= 1) slug = parts[parts.length - 1].replace(/\.html$/i, "");
    }
    if (!slug) return;
    if (window.location.protocol === "http:" || window.location.protocol === "https:") {
      fetch("../data/sankey_8q/" + encodeURIComponent(slug) + ".json?t=" + Date.now(), { cache: "no-store" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (d) { if (d) initWithPayload(d); })
        .catch(function () {});
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
