(function () {
  "use strict";

  var scriptEl = document.currentScript || document.querySelector('script[src*="chatbot.js"]');
  var ROOT_PATH = (scriptEl && scriptEl.getAttribute("data-root")) || ".";
  var ACTIVE_SLUG = (scriptEl && scriptEl.getAttribute("data-slug")) || "";
  var KEY_STORE = "tvcp_gemini_key";
  var MODEL_STORE = "tvcp_gemini_model";
  var DEFAULT_MODEL = "gemini-3.8-flash";

  var state = {
    open: false,
    wide: false,
    loading: false,
    stocks: null,
    bySlug: {},
    bySym: {},
    lastTargets: [],
    lastUserQuery: ""
  };

  function normVi(s) {
    return String(s || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/\u0111/g, "d")
      .replace(/\u0110/g, "d")
      .toLowerCase();
  }

  function escHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function cleanOut(s) {
    return String(s || "").replace(/\u2014/g, "-").replace(/\u2013/g, "-");
  }

  function fmtVi(n, dec) {
    if (n === null || n === undefined || isNaN(Number(n))) return "N/A";
    return Number(n).toLocaleString("vi-VN", {
      minimumFractionDigits: dec,
      maximumFractionDigits: dec
    });
  }

  function fmtMoney(val, cur) {
    if (val === null || val === undefined || isNaN(Number(val))) return "N/A";
    var v = Number(val);
    var av = Math.abs(v);
    var dec = (cur === "KRW" || cur === "JPY") ? 0 : (cur === "GBp" ? (av >= 100 ? 1 : 2) : (av >= 1 ? 2 : 3));
    var num = fmtVi(av, dec);
    var sg = v < 0 ? "-" : "";
    if (cur === "USD") return sg + "$" + num;
    if (cur === "EUR") return sg + "€" + num;
    if (cur === "GBP") return sg + "£" + num;
    return sg + num + " " + (cur || "");
  }

  function fmtScale(val, cur) {
    if (val === null || val === undefined || isNaN(Number(val))) return "N/A";
    var v = Number(val);
    var av = Math.abs(v);
    var sg = v < 0 ? "-" : "";
    var pre = cur === "USD" ? "$" : "";
    var suf = cur === "USD" ? "" : (" " + (cur || ""));
    if (av >= 1e12) return sg + pre + fmtVi(av / 1e12, 2) + "T" + suf;
    if (av >= 1e9) return sg + pre + fmtVi(av / 1e9, 2) + "B" + suf;
    if (av >= 1e6) return sg + pre + fmtVi(av / 1e6, 1) + "M" + suf;
    return sg + pre + fmtVi(av, 1) + suf;
  }

  function fmtSignedPct(v, dec) {
    if (v === null || v === undefined || isNaN(Number(v))) return "N/A";
    var n = Number(v);
    return (n > 0 ? "+" : (n < 0 ? "-" : "")) + fmtVi(Math.abs(n), dec) + "%";
  }

  function reportLink(slug) {
    return ROOT_PATH === "." ? ("./" + slug + "/index.html") : ("../" + slug + "/index.html");
  }

  function formatInlineMd(rawEscaped) {
    return rawEscaped
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, function (_, lbl, url) {
        if (/^(\.\/|\.\.\/)[a-z0-9_-]+\/index\.html$/i.test(url)) {
          return '<a href="' + url + '">' + lbl + "</a>";
        }
        return lbl;
      })
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  function renderMd(mdText) {
    var lines = cleanOut(mdText).split(/\r?\n/);
    var html = [];
    var inUl = false;
    var tableRows = [];

    function flushUl() {
      if (inUl) {
        html.push("</ul>");
        inUl = false;
      }
    }

    function flushTable() {
      if (!tableRows.length) return;
      var out = ['<div class="tvcp-tbl-wrap"><table><thead><tr>'];
      var hdr = tableRows[0];
      hdr.forEach(function (c) {
        out.push("<th>" + formatInlineMd(escHtml(c)) + "</th>");
      });
      out.push("</tr></thead><tbody>");
      for (var i = 1; i < tableRows.length; i++) {
        var r = tableRows[i];
        var isSep = r.every(function (c) { return /^:?-{2,}:?$/.test(c.trim()); });
        if (isSep) continue;
        out.push("<tr>");
        r.forEach(function (c) {
          out.push("<td>" + formatInlineMd(escHtml(c)) + "</td>");
        });
        out.push("</tr>");
      }
      out.push("</tbody></table></div>");
      html.push(out.join(""));
      tableRows = [];
    }

    lines.forEach(function (line) {
      var trimmed = line.trim();
      if (!trimmed) {
        flushUl();
        flushTable();
        return;
      }
      if (trimmed.indexOf("|") === 0 && trimmed.lastIndexOf("|") > 0) {
        flushUl();
        var cells = trimmed.slice(1, trimmed.endsWith("|") ? -1 : trimmed.length).split("|").map(function (c) { return c.trim(); });
        tableRows.push(cells);
        return;
      }
      flushTable();
      if (/^#{1,4}\s+/.test(trimmed)) {
        flushUl();
        html.push("<h4>" + formatInlineMd(escHtml(trimmed.replace(/^#{1,4}\s+/, ""))) + "</h4>");
      } else if (/^[-*]\s+/.test(trimmed)) {
        if (!inUl) {
          html.push("<ul>");
          inUl = true;
        }
        html.push("<li>" + formatInlineMd(escHtml(trimmed.replace(/^[-*]\s+/, ""))) + "</li>");
      } else {
        flushUl();
        html.push("<p>" + formatInlineMd(escHtml(trimmed)) + "</p>");
      }
    });
    flushUl();
    flushTable();
    return html.join("");
  }

  function ensureData() {
    if (state.stocks) return Promise.resolve(state.stocks);
    var t = Date.now();
    return Promise.all([
      fetch(ROOT_PATH + "/data/chat_index.json?t=" + t).then(function (r) {
        if (!r.ok) throw new Error("Khong tai duoc chat_index.json");
        return r.json();
      }),
      fetch(ROOT_PATH + "/data/prices.json?t=" + t).then(function (r) {
        return r.ok ? r.json() : null;
      }).catch(function () { return null; })
    ]).then(function (pair) {
      var idxData = pair[0];
      var liveData = pair[1];
      var quotes = (liveData && liveData.quotes) || {};
      state.stocks = idxData.stocks || [];
      state.bySlug = {};
      state.bySym = {};
      state.stocks.forEach(function (s) {
        var q = quotes[s.slug];
        if (q && q.price !== undefined && q.price !== null) {
          s.price = Number(q.price);
          s.prev_close = q.prevClose;
          s.change_pct = q.changePct;
          s.base_price = q.basePrice;
          s.base_date = q.baseDate;
          s.vs_base_pct = q.vsBasePct;
          if (s.ev && s.price) {
            s.ev_upside = Math.round(((s.ev / s.price) - 1) * 10000) / 100;
          }
        }
        state.bySlug[s.slug] = s;
        state.bySym[normVi(s.symbol)] = s;
        state.bySym[normVi(s.slug)] = s;
      });
      return state.stocks;
    });
  }

  var ALIASES = {
    saab: "saab", saabb: "saab", lug: "lug", lung: "lug", lumi: "lumi", lun: "lumi",
    volv: "volvb", atco: "atcob", ssab: "ssabb", clas: "clasb", evo: "evos",
    dbk: "dbk", dbkgn: "dbk", enr: "enr1n", hag: "hagg", rhm: "rhmg", ldo: "ldof",
    tcfp: "tcfp", thales: "tcfp", dassault: "dast", spacex: "spcx", figma: "fig",
    anthropic: "ant", klarna: "klar", nvidia: "nvda", apple: "aapl", google: "goog",
    alphabet: "goog", amazon: "amzn", microsoft: "msft", tesla: "tsla", oracle: "orcl",
    palantir: "pltr", broadcom: "avgo", micron: "mu", oscar: "oscr", barrick: "b",
    shell: "sheli", norwegian: "nas", finnair: "fia1s", ryanair: "ryaay", nordea: "ndase",
    swedbank: "sweda", avanza: "avanz", danske: "danske", handelsbanken: "shba",
    loreal: "orep", boeing: "ba", airbus: "air", costco: "cost", walmart: "wmt",
    cocacola: "ko", pepsi: "pep", mcdonald: "mcd", starbucks: "ko"
  };

  function findMentionedStocks(query) {
    var qn = normVi(query);
    var found = [];
    var seen = {};
    function add(st) {
      if (st && !seen[st.slug]) {
        seen[st.slug] = true;
        found.push(st);
      }
    }
    // Check explicit tokens (preserve order)
    var tokens = qn.split(/[^a-z0-9]+/).filter(Boolean);
    tokens.forEach(function (tok) {
      // Avoid matching common short words like "co", "ma", "v", "c", "f", "b" unless uppercase in original or explicitly paired
      if (tok.length === 1 || tok === "co" || tok === "ma" || tok === "now" || tok === "hd") {
        var upperRe = new RegExp("\\b" + tok.toUpperCase() + "\\b");
        if (!upperRe.test(query)) return;
      }
      if (state.bySym[tok]) {
        add(state.bySym[tok]);
      } else if (ALIASES[tok] && state.bySlug[ALIASES[tok]]) {
        add(state.bySlug[ALIASES[tok]]);
      }
    });
    // Also match 2-char symbols if typed in uppercase explicitly
    ["V", "C", "F", "B", "MA", "MU", "KO", "GE", "GD", "DE", "GM", "HD", "CI", "ZM", "MP"].forEach(function (sym) {
      if (new RegExp("\\b" + sym + "\\b").test(query)) {
        add(state.bySym[sym.toLowerCase()]);
      }
    });
    if (!found.length && ACTIVE_SLUG && state.bySlug[ACTIVE_SLUG]) {
      add(state.bySlug[ACTIVE_SLUG]);
    }
    return found;
  }

  function flagLabel(f) {
    if (f.indexOf("cross_currency:") === 0) return "Lech tien te GD/BCTC (" + f.split(":")[1] + ")";
    if (f === "dual_class_adjusted") return "Dual-class (da dung impliedShares)";
    if (f === "dual_class_gap") return "Canh bao chenh so CP dual-class";
    if (f === "yf_ev_distortion") return "YF EV/EBITDA meo ty gia";
    if (f === "price_drift") return "Gia thi truong lech >=5% vs gia nen";
    if (f === "neg_ev") return "EV am (thi gia > gia ky vong)";
    if (f === "low_score") return "Diem 8HT < 5,5 (rui ro cao)";
    if (f === "neg_fcf") return "FCF TTM am";
    if (f === "recent_ipo_no_13f") return "Moi IPO (chua co 13F, dung so S-1)";
    if (f === "adr_premium") return "ADR premium ~38% vs KRX";
    if (f === "scen_math_err") return "SAI LECH TOAN KICH BAN";
    return f;
  }

  function auditSingleStock(st) {
    var lines = [];
    var link = reportLink(st.slug);
    lines.push("### Kiem toan 6 Diem: **" + st.symbol + "** - " + st.name);
    lines.push("- **Nganh / Phan loai:** " + st.category + " | `" + (st.sub_sector || "") + "` | Lynch: **" + (st.lynch_type || "Stalwart") + "** | [Mo bao cao](" + link + ")");
    lines.push("- **Thi gia & Nen:** **" + fmtMoney(st.price, st.currency) + "** (" + fmtSignedPct(st.change_pct, 2) + " ngay) | Gia nen `" + (st.base_date || "03/12") + "`: " + fmtMoney(st.base_price, st.currency) + " (lech `" + fmtSignedPct(st.vs_base_pct, 1) + "`)");
    lines.push("- **52T & Muc tieu PW:** 52W `" + fmtMoney(st.w52_low, st.currency) + " - " + fmtMoney(st.w52_high, st.currency) + "` | Target Mean: `" + fmtMoney(st.target_mean, st.currency) + "`");

    // Verify Weighted EV math cleanly
    var calcEv = (st.bear != null && st.base != null && st.bull != null)
      ? Math.round(((st.bear_prob * st.bear + st.base_prob * st.base + st.bull_prob * st.bull) / 100) * 100) / 100
      : st.ev;
    var mathOk = (st.bear_prob + st.base_prob + st.bull_prob === 100) && (st.bear <= st.base && st.base <= st.bull);
    lines.push("- **Kiem tra Toan kich ban:** " + st.bear_prob + "% x " + fmtMoney(st.bear, st.currency) + " + " + st.base_prob + "% x " + fmtMoney(st.base, st.currency) + " + " + st.bull_prob + "% x " + fmtMoney(st.bull, st.currency) + " = **" + fmtMoney(calcEv, st.currency) + "** (Upside **" + fmtSignedPct(st.ev_upside, 1) + "**) -> `" + (mathOk ? "CHUAN 100%" : "CAN KIEM TRA") + "`");

    lines.push("- **Chi so & BCTC (`" + (st.fin_currency || st.currency) + "`):** Trail P/E `" + fmtVi(st.pe_trail, 1) + "x` | Fwd P/E `" + fmtVi(st.pe_fwd, 1) + "x` | P/B `" + fmtVi(st.pb, 2) + "x` | ROE `" + fmtSignedPct((st.roe || 0) * 100, 1) + "` | EBIT Margin `" + fmtSignedPct((st.ebit_margin || 0) * 100, 1) + "` | FCF `" + fmtScale(st.fcf, st.fin_currency) + "`");
    lines.push("- **8 Huyen thoai (`" + fmtVi(st.score_avg, 1) + "/10`):** Graham `" + st.legends.graham.score + "` | I.Fisher `" + st.legends.irving_fisher.score + "` | P.Fisher `" + st.legends.philip_fisher.score + "` | Buffett `" + st.legends.buffett.score + "` | Munger `" + st.legends.munger.score + "` | Lynch `" + st.legends.lynch.score + "` | Dalio `" + st.legends.dalio.score + "` | Housel `" + st.legends.housel.score + "`");
    lines.push("- **So huu To chuc / 13F:** `" + (st.inst_pct || "N/A") + "` | Noi bo: `" + (st.insider_pct || "N/A") + "` | " + (st.top2_summary || ""));
    if (st.audit_flags && st.audit_flags.length) {
      lines.push("- **Co kiem toan can luu y:** " + st.audit_flags.map(function (f) { return "`" + flagLabel(f) + "`"; }).join(", "));
    } else {
      lines.push("- **Co kiem toan:** Khong phat hien bat thuong ty gia, dual-class hay EV am.");
    }
    if (st.reasons_not_to_buy && st.reasons_not_to_buy.length) {
      lines.push("#### Phan de Munger (Khong nen mua / Rui ro cot loi)");
      st.reasons_not_to_buy.forEach(function (r) { lines.push("- " + r); });
    }
    return lines.join("\n");
  }

  function compareStocks(list) {
    var top = list.slice(0, 4);
    var lines = ["### So sanh Nhanh " + top.map(function (s) { return "**" + s.symbol + "**"; }).join(" vs ")];
    var hdr = "| Chi tieu | " + top.map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ")"; }).join(" | ") + " |";
    var sep = "|---|" + top.map(function () { return "---"; }).join("|") + "|";
    lines.push(hdr, sep);
    function row(lbl, fn) {
      lines.push("| **" + lbl + "** | " + top.map(fn).join(" | ") + " |");
    }
    row("Thi gia", function (s) { return fmtMoney(s.price, s.currency) + " (" + fmtSignedPct(s.change_pct, 1) + ")"; });
    row("Bear / Base / Bull", function (s) { return fmtMoney(s.bear, s.currency) + " / " + fmtMoney(s.base, s.currency) + " / " + fmtMoney(s.bull, s.currency); });
    row("Weighted EV (Upside)", function (s) { return fmtMoney(s.ev, s.currency) + " (**" + fmtSignedPct(s.ev_upside, 1) + "**)"; });
    row("Diem 8HT (TB)", function (s) { return "**" + fmtVi(s.score_avg, 1) + "/10** (" + (s.lynch_type || "") + ")"; });
    row("Graham / Buffett / Munger", function (s) { return s.legends.graham.score + " / " + s.legends.buffett.score + " / " + s.legends.munger.score; });
    row("Fwd P/E / P/B", function (s) { return (s.pe_fwd ? fmtVi(s.pe_fwd, 1) + "x" : "N/A") + " / " + (s.pb ? fmtVi(s.pb, 2) + "x" : "N/A"); });
    row("EBIT Margin / ROE", function (s) { return (s.ebit_margin != null ? fmtSignedPct(s.ebit_margin * 100, 1) : "N/A") + " / " + (s.roe != null ? fmtSignedPct(s.roe * 100, 1) : "N/A"); });
    row("FCF TTM", function (s) { return fmtScale(s.fcf, s.fin_currency); });
    row("Co kiem toan", function (s) { return s.audit_flags && s.audit_flags.length ? s.audit_flags.map(flagLabel).join("; ") : "Sach"; });
    return lines.join("\n");
  }

  function scanWholeLibrary(stocks) {
    var mathErrs = stocks.filter(function (s) { return s.audit_flags.indexOf("scen_math_err") !== -1; });
    var crossCur = stocks.filter(function (s) { return s.currency !== s.fin_currency; });
    var yfDist = stocks.filter(function (s) { return s.audit_flags.indexOf("yf_ev_distortion") !== -1; });
    var drifted = stocks.filter(function (s) { return s.audit_flags.indexOf("price_drift") !== -1; }).sort(function (a, b) { return Math.abs(b.vs_base_pct) - Math.abs(a.vs_base_pct); });
    var negEv = stocks.filter(function (s) { return s.ev_upside < 0; }).sort(function (a, b) { return a.ev_upside - b.ev_upside; });
    var lowSc = stocks.filter(function (s) { return s.score_avg < 5.5; }).sort(function (a, b) { return a.score_avg - b.score_avg; });
    var negFcf = stocks.filter(function (s) { return s.fcf !== null && s.fcf < 0; });
    var dualAdj = stocks.filter(function (s) { return s.audit_flags.indexOf("dual_class_adjusted") !== -1 || s.audit_flags.indexOf("dual_class_gap") !== -1; });

    var lines = ["### Ket qua Quet Loi & Kiem tra Cheo " + stocks.length + " Co phieu"];
    lines.push("- **Toan kich ban (Bear+Base+Bull = 100%, EV dung cong thuc):** `" + mathErrs.length + " loi` (`" + (mathErrs.length === 0 ? "DAT 100%" : mathErrs.map(function (s) { return s.symbol; }).join(", ")) + "`)");
    lines.push("- **Lech tien te Giao dich vs BCTC (" + crossCur.length + " ma):** " + crossCur.map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ") (`" + s.currency + "/" + s.fin_currency + "`)"; }).join(", "));
    lines.push("- **Luu y Dual-class Shares (" + dualAdj.length + " ma da chuan hoa `impliedShares`):** " + dualAdj.map(function (s) { return s.symbol; }).join(", "));
    lines.push("- **Canh bao YF EV/EBITDA < 0 do khac ty gia (" + yfDist.length + " ma):** " + (yfDist.length ? yfDist.map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ")"; }).join(", ") : "Khong co"));
    lines.push("- **Thi gia chay lech >=5% so voi ngay lap BCTC (" + drifted.length + " ma):** " + (drifted.length ? drifted.slice(0, 8).map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ") (`" + fmtSignedPct(s.vs_base_pct, 1) + "`)"; }).join(", ") : "Chua lech"));
    lines.push("- **Ma co EV am / Dinh gia cang (" + negEv.length + " ma):** " + negEv.map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ") (`" + fmtSignedPct(s.ev_upside, 1) + "`)"; }).join(", "));
    lines.push("- **Ma diem 8HT < 5,5 (" + lowSc.length + " ma):** " + lowSc.map(function (s) { return "[" + s.symbol + "](" + reportLink(s.slug) + ") (`" + s.score_avg + "`)"; }).join(", "));
    lines.push("- **Ma FCF TTM am (" + negFcf.length + " ma):** " + negFcf.map(function (s) { return s.symbol; }).join(", "));
    return lines.join("\n");
  }

  function portfolioOverview(stocks) {
    var secMap = {};
    stocks.forEach(function (s) {
      if (!secMap[s.category]) secMap[s.category] = [];
      secMap[s.category].push(s);
    });
    var lines = ["### Tong quan Toan Danh muc (" + stocks.length + " Doanh nghiep · 11 Nganh)"];
    var buyCnt = stocks.filter(function (s) { return s.ev_upside >= 15; }).length;
    var holdCnt = stocks.filter(function (s) { return s.ev_upside >= 0 && s.ev_upside < 15; }).length;
    var trimCnt = stocks.filter(function (s) { return s.ev_upside < 0; }).length;
    lines.push("- **Phan bo Vung dinh gia EV:** Hap dan (`EV >= +15%`): **" + buyCnt + " ma** | Trung tinh (`0%..+15%`): **" + holdCnt + " ma** | Dinh gia cang (`EV < 0%`): **" + trimCnt + " ma**");
    lines.push("");
    lines.push("| Nhom Nganh | SL | Diem 8HT TB | EV Upside TB | Top EV trong nganh |");
    lines.push("|---|---|---|---|---|");
    Object.keys(secMap).sort().forEach(function (cat) {
      var arr = secMap[cat];
      var avgS = arr.reduce(function (a, x) { return a + x.score_avg; }, 0) / arr.length;
      var avgEv = arr.reduce(function (a, x) { return a + x.ev_upside; }, 0) / arr.length;
      var top = arr.slice().sort(function (a, b) { return b.ev_upside - a.ev_upside; })[0];
      lines.push("| " + cat + " | " + arr.length + " | " + fmtVi(avgS, 1) + "/10 | " + fmtSignedPct(avgEv, 1) + " | [" + top.symbol + "](" + reportLink(top.slug) + ") (" + fmtSignedPct(top.ev_upside, 1) + ") |");
    });
    return lines.join("\n");
  }

  function formatStockTable(title, arr, limit) {
    var list = arr.slice(0, limit || 12);
    if (!list.length) return "Khong tim thay ma nao khop dieu kien loc.";
    var lines = ["### " + title + " (" + list.length + "/" + arr.length + " ma)"];
    lines.push("| Ma | Nganh | Thi gia | EV Upside | 8HT | Graham / Buffett | Fwd P/E |");
    lines.push("|---|---|---|---|---|---|---|");
    list.forEach(function (s) {
      lines.push("| [" + s.symbol + "](" + reportLink(s.slug) + ") | " + s.category + " | " + fmtMoney(s.price, s.currency) + " | **" + fmtSignedPct(s.ev_upside, 1) + "** | **" + fmtVi(s.score_avg, 1) + "** | " + s.legends.graham.score + " / " + s.legends.buffett.score + " | " + (s.pe_fwd ? fmtVi(s.pe_fwd, 1) + "x" : "N/A") + " |");
    });
    return lines.join("\n");
  }

  function offlineAnswer(query) {
    var qn = normVi(query);
    var stocks = state.stocks || [];
    var mentioned = findMentionedStocks(query);
    state.lastTargets = mentioned;

    // 1. Library-wide audit / error scan
    if (/quet loi|audit toan bo|kiem tra toan bo|canh bao|sai lech/.test(qn)) {
      return scanWholeLibrary(stocks);
    }

    // 2. Portfolio overview
    if (/tong quan|phan bo nganh|toan danh muc|vung giai ngan/.test(qn) && mentioned.length <= 1 && !ACTIVE_SLUG) {
      return portfolioOverview(stocks);
    }

    // 3. Multi-stock comparison
    if (mentioned.length >= 2 || /so sanh|doi chieu|\bvs\b/.test(qn)) {
      if (mentioned.length >= 2) return compareStocks(mentioned);
    }

    // 4. Explicit Top N / numeric / sector / Lynch queries
    var limitM = qn.match(/top\s+(\d+)/);
    var topN = limitM ? Math.min(25, Math.max(3, parseInt(limitM[1], 10))) : 12;

    if (/top|xep hang|cao nhat|thap nhat|loc|tim ma|ev\s*[><=]|score\s*[><=]|diem\s*[><=]|pe\s*[><=]|ev am|fcf am|diem thap/.test(qn)) {
      var filtered = stocks.slice();
      var secRules = [
        [/an ninh mang|bao mat|cyber|security/, "An ninh mạng"],
        [/ban dan|chip|semicon/, "Bán dẫn & Phần cứng"],
        [/cong nghe|ai\b/, "Công nghệ & AI"],
        [/phan mem|saas|cloud/, "Phần mềm & Nền tảng"],
        [/y te|duoc|bao hiem/, "Y tế & Dược phẩm"],
        [/tai chinh|ngan hang|fintech|bank/, "Tài chính & Ngân hàng"],
        [/nang luong|dau khi|oil/, "Năng lượng & Dầu khí"],
        [/quoc phong|an ninh|vu khi/, "Quốc phòng & An ninh"],
        [/cong nghiep|o to|xe dien/, "Công nghiệp & Ô tô"],
        [/khai khoang|kim loai|vang|dong|thep/, "Khai khoáng & Kim loại"],
        [/tieu dung|ban le|du lich/, "Tiêu dùng & Bán lẻ"],
        [/hang khong|bay|airline/, "Hàng không"]
      ];
      secRules.forEach(function (rule) {
        if (rule[0].test(qn)) filtered = filtered.filter(function (s) { return s.category === rule[1]; });
      });

      var evGt = qn.match(/ev\s*>\s*(-?\d+(?:\.\d+)?)/);
      if (evGt) filtered = filtered.filter(function (s) { return s.ev_upside > parseFloat(evGt[1]); });
      var evLt = qn.match(/ev\s*<\s*(-?\d+(?:\.\d+)?)/);
      if (evLt) filtered = filtered.filter(function (s) { return s.ev_upside < parseFloat(evLt[1]); });
      var scGt = qn.match(/(?:score|diem|8ht)\s*>=\s*(\d+(?:\.\d+)?)/);
      if (scGt) filtered = filtered.filter(function (s) { return s.score_avg >= parseFloat(scGt[1]); });
      var peLt = qn.match(/(?:pe|p\/e)\s*<\s*(\d+(?:\.\d+)?)/);
      if (peLt) filtered = filtered.filter(function (s) { return s.pe_fwd && s.pe_fwd < parseFloat(peLt[1]); });

      if (/ev am|dat nhat|overvalue/.test(qn)) {
        filtered = filtered.filter(function (s) { return s.ev_upside < 0; }).sort(function (a, b) { return a.ev_upside - b.ev_upside; });
        return formatStockTable("Cac ma EV am (Thi gia vuot gia ky vong)", filtered, topN);
      }
      if (/fcf am/.test(qn)) {
        filtered = filtered.filter(function (s) { return s.fcf !== null && s.fcf < 0; }).sort(function (a, b) { return a.fcf - b.fcf; });
        return formatStockTable("Cac ma FCF TTM am", filtered, topN);
      }
      if (/diem thap|yeu nhat/.test(qn)) {
        filtered.sort(function (a, b) { return a.score_avg - b.score_avg; });
        return formatStockTable("Cac ma diem 8 Huyen thoai thap nhat", filtered, topN);
      }
      if (/graham/.test(qn)) {
        filtered.sort(function (a, b) { return b.legends.graham.score - a.legends.graham.score || b.ev_upside - a.ev_upside; });
        return formatStockTable("Top diem Benjamin Graham", filtered, topN);
      }
      if (/buffett/.test(qn)) {
        filtered.sort(function (a, b) { return b.legends.buffett.score - a.legends.buffett.score || b.ev_upside - a.ev_upside; });
        return formatStockTable("Top diem Warren Buffett", filtered, topN);
      }
      if (/8ht|huyen thoai|chat luong|diem/.test(qn)) {
        filtered.sort(function (a, b) { return b.score_avg - a.score_avg || b.ev_upside - a.ev_upside; });
        return formatStockTable("Top Diem 8 Huyen thoai", filtered, topN);
      }
      if (/tang manh|tang gia/.test(qn)) {
        filtered.sort(function (a, b) { return (b.change_pct || -999) - (a.change_pct || -999); });
        return formatStockTable("Top Tang gia phien gan nhat", filtered, topN);
      }
      if (/giam manh|giam sau/.test(qn)) {
        filtered.sort(function (a, b) { return (a.change_pct || 999) - (b.change_pct || 999); });
        return formatStockTable("Top Giam manh phien gan nhat", filtered, topN);
      }
      filtered.sort(function (a, b) { return b.ev_upside - a.ev_upside; });
      return formatStockTable("Top Weighted EV Upside", filtered, topN);
    }

    // 5. Targeted single-stock queries
    if (mentioned.length === 1) {
      var st = mentioned[0];
      if (/phan bien|khong nen mua|munger|bac bo|rui ro/.test(qn)) {
        var out = ["### Phan bien Munger & Dieu kien Bac bo: **" + st.symbol + "** (" + st.name + ")"];
        out.push("- **Diem 8HT:** `" + fmtVi(st.score_avg, 1) + "/10` | Munger: `" + st.legends.munger.score + "/10`");
        if (st.legends.munger.verdict) out.push("- **Nhan dinh Munger:** " + st.legends.munger.verdict);
        out.push("#### Ly do KHONG NEN MUA / Than trong");
        (st.reasons_not_to_buy || []).forEach(function (r) { out.push("- " + r); });
        if (st.falsification_triggers && st.falsification_triggers.length) {
          out.push("#### Dieu kien Bac bo (Falsification Triggers)");
          st.falsification_triggers.forEach(function (t) { out.push("- " + t); });
        }
        return out.join("\n");
      }
      if (/8 huyen thoai|diem|graham|buffett|lynch|dalio|housel|fisher/.test(qn)) {
        var o2 = ["### Bang diem 8 Huyen thoai: **" + st.symbol + "** (`" + fmtVi(st.score_avg, 1) + "/10`)"];
        [
          ["graham", "Benjamin Graham"], ["irving_fisher", "Irving Fisher"],
          ["philip_fisher", "Philip Fisher"], ["buffett", "Warren Buffett"],
          ["munger", "Charlie Munger"], ["lynch", "Peter Lynch"],
          ["dalio", "Ray Dalio"], ["housel", "Morgan Housel"]
        ].forEach(function (p) {
          var item = st.legends[p[0]];
          o2.push("- **" + p[1] + " (" + item.score + "/10):** " + (item.verdict || "Xem chi tiet trong bao cao."));
        });
        return o2.join("\n");
      }
      if (/13f|to chuc|quy|co dong/.test(qn)) {
        return [
          "### So huu To chuc & Form 13F: **" + st.symbol + "**",
          "- **Ty le To chuc:** `" + (st.inst_pct || "N/A") + "` | **Noi bo / Chien luoc:** `" + (st.insider_pct || "N/A") + "`",
          "- **Tin hieu dong tien:** `" + (st.hf_signal || "N/A") + "`",
          "- **Co dong hang dau:** " + (st.top2_summary || "Xem trong trang bao cao"),
          "- [Mo muc 13F trong bao cao](" + reportLink(st.slug) + "#sec-13f)"
        ].join("\n");
      }
      if (/scuttlebutt|thuc dia/.test(qn) && st.scuttlebutt_questions && st.scuttlebutt_questions.length) {
        return ["### Cau hoi Scuttlebutt (Philip Fisher): **" + st.symbol + "**"].concat(
          st.scuttlebutt_questions.map(function (q) { return "- " + q; })
        ).join("\n");
      }
      return auditSingleStock(st);
    }

    return [
      "### Huong dan Chatbot Kiem toan 145 Co phieu",
      "Ban co the hoi ngay (khong can API key) cac lenh sau:",
      "- **Kiem tra 1 ma:** `check NVDA`, `kiem tra SKHY`, `check CRWD`, `8 huyen thoai PANW`, `13f FTNT`, `scuttlebutt ZS`",
      "- **So sanh nhieu ma:** `so sanh NVDA AVGO TSM` hoac `so sanh PANW vs CRWD vs FTNT`",
      "- **Quet loi toan he thong:** `quet loi 145 ma` (kiem tra toan kich ban, lech ty gia, dual-class, EV am, FCF am)",
      "- **Loc & Xep hang:** `top 10 ev`, `top 10 8ht`, `top graham an ninh mang`, `ev > 20 ngan hang`, `ev am`, `fcf am`",
      "- **Tong quan:** `tong quan 12 nganh`",
      "- **Gemini AI (tuy chon):** bam nut **⚙️** phia tren de dan Gemini API key cua rieng ban va hoi tu do sau theo tung BCTC."
    ].join("\n");
  }

  function buildCopyContextPrompt(query) {
    var targets = state.lastTargets && state.lastTargets.length ? state.lastTargets : findMentionedStocks(query || "");
    var lines = [
      "Ban la chuyen gia kiem toan co phieu theo khung 8 Huyen thoai (Graham, I. Fisher, P. Fisher, Buffett, Munger, Lynch, Dalio, Housel). Hay kiem tra cheo so lieu, bat loi gia dinh va phan bien du lieu duoi day (tieng Viet, KHONG dung dau gach ngang dai):"
    ];
    if (targets.length) {
      targets.slice(0, 4).forEach(function (st) {
        lines.push("\n--- " + st.symbol + " (" + st.name + ") ---");
        lines.push(JSON.stringify(st));
      });
    } else {
      lines.push("\n--- TOM TAT 145 MA TRONG THU VIEN ---");
      (state.stocks || []).forEach(function (s) {
        lines.push([s.symbol, s.category, s.currency, s.price, "EV:" + s.ev + "(" + s.ev_upside + "%)", "8HT:" + s.score_avg, "Gr:" + s.legends.graham.score, "Bf:" + s.legends.buffett.score, "Flags:" + s.audit_flags.join(";")].join(" | "));
      });
    }
    return cleanOut(lines.join("\n"));
  }

  function extractGeminiText(data) {
    if (!data) return "";
    if (data.output_text) return data.output_text;
    if (Array.isArray(data.steps)) {
      for (var i = data.steps.length - 1; i >= 0; i--) {
        var step = data.steps[i];
        if (step && step.type === "model_output" && step.content && Array.isArray(step.content.parts)) {
          var txt = step.content.parts.map(function (p) { return p.text || ""; }).join("");
          if (txt) return txt;
        }
      }
    }
    if (Array.isArray(data.outputs)) {
      for (var j = data.outputs.length - 1; j >= 0; j--) {
        if (data.outputs[j] && data.outputs[j].text) return data.outputs[j].text;
      }
    }
    return "";
  }

  function askGemini(query, apiKey, model) {
    var targets = findMentionedStocks(query);
    state.lastTargets = targets;
    var fetches = targets.slice(0, 3).map(function (st) {
      if (!st.is_original) {
        return fetch(ROOT_PATH + "/data/research/" + st.slug + ".json").then(function (r) {
          return r.ok ? r.json() : st;
        }).catch(function () { return st; });
      }
      return Promise.resolve(st);
    });
    return Promise.all(fetches).then(function (docs) {
      var ctxStr = "";
      if (docs.length) {
        ctxStr = docs.map(function (d) { return JSON.stringify(d); }).join("\n\n");
      } else {
        ctxStr = (state.stocks || []).map(function (s) {
          return [s.symbol, s.category, s.currency, s.price, "EV:" + s.ev + "(" + s.ev_upside + "%)", "8HT:" + s.score_avg, "Flags:" + s.audit_flags.join(",")].join("|");
        }).join("\n");
      }
      var sys = "Ban la Chuyen gia Kiem toan Co phieu chuyen sau cua Thu vien Co phieu (145 doanh nghiep). Tra loi bang tieng Viet ro rang, sach se, dung dinh dang Markdown, TUYET DOI KHONG dung dau em-dash hay en-dash (chi dung dau gach noi -). Chi su dung so lieu trong DU LIEU CUNG CAP ben duoi; neu phat hien mau thuan ty gia, dual-class, EV/EBITDA meo hoac gia dinh qua lac quan thi chi ro thang than theo tinh than Graham, Buffett va Munger.";
      var body = {
        model: model || DEFAULT_MODEL,
        system_instruction: sys,
        input: "DU LIEU CUNG CAP:\n" + ctxStr.slice(0, 65000) + "\n\nCAU HOI CUA NHA DAU TU:\n" + query,
        store: false
      };
      return fetch("https://generativelanguage.googleapis.com/v1beta/interactions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-goog-api-key": apiKey
        },
        body: JSON.stringify(body)
      }).then(function (resp) {
        return resp.json().then(function (json) {
          if (!resp.ok) {
            var errMsg = (json && json.error && json.error.message) || ("HTTP " + resp.status);
            throw new Error(errMsg);
          }
          var txt = extractGeminiText(json);
          if (!txt) throw new Error("Gemini khong tra ve noi dung output_text.");
          return txt;
        });
      });
    });
  }

  function mountUI() {
    if (document.getElementById("tvcp-chat-root")) return;
    var root = document.createElement("div");
    root.id = "tvcp-chat-root";
    var savedKey = "";
    var savedModel = DEFAULT_MODEL;
    try {
      savedKey = localStorage.getItem(KEY_STORE) || "";
      savedModel = localStorage.getItem(MODEL_STORE) || DEFAULT_MODEL;
    } catch (e) {}

    var chipsHtml = ACTIVE_SLUG
      ? '<button class="tvcp-chip" data-q="kiem tra ma nay">Kiem tra ma nay</button>' +
        '<button class="tvcp-chip" data-q="phan bien Munger ma nay">Phan bien Munger</button>' +
        '<button class="tvcp-chip" data-q="8 huyen thoai ma nay">8 Huyen thoai</button>' +
        '<button class="tvcp-chip" data-q="13F ma nay">13F &amp; Quỹ</button>' +
        '<button class="tvcp-chip" data-q="quet loi 145 ma">Quet loi 145 ma</button>'
      : '<button class="tvcp-chip" data-q="quet loi 145 ma">Quet loi 145 ma</button>' +
        '<button class="tvcp-chip" data-q="tong quan 12 nganh">Tong quan 12 nganh</button>' +
        '<button class="tvcp-chip" data-q="top 10 ev">Top 10 EV</button>' +
        '<button class="tvcp-chip" data-q="top 10 8ht">Top 10 8HT</button>' +
        '<button class="tvcp-chip" data-q="kiem tra SKHY">Check SKHY</button>' +
        '<button class="tvcp-chip" data-q="so sanh NVDA AVGO TSM">So sanh NVDA/AVGO/TSM</button>';

    root.innerHTML =
      '<div id="tvcp-chat-panel">' +
        '<div class="tvcp-head">' +
          '<div class="tvcp-head-left">' +
            '<span class="tvcp-title">Chatbot Kiem toan 145 Ma</span>' +
            '<span id="tvcp-mode-badge" class="tvcp-mode-pill' + (savedKey ? ' ai' : '') + '">' + (savedKey ? 'Gemini AI' : 'Offline 145 ma') + '</span>' +
          '</div>' +
          '<div class="tvcp-head-btns">' +
            '<button class="tvcp-icon-btn" id="tvcp-copy-btn" title="Copy du lieu de dan sang ChatGPT/Claude/NotebookLM" type="button">Copy Prompt</button>' +
            '<button class="tvcp-icon-btn" id="tvcp-wide-btn" title="Mo rong khung chat" type="button">Mo rong</button>' +
            '<button class="tvcp-icon-btn" id="tvcp-set-btn" title="Cau hinh Gemini API Key" type="button">Cai dat AI</button>' +
            '<button class="tvcp-icon-btn" id="tvcp-close-btn" title="Dong" type="button">X</button>' +
          '</div>' +
        '</div>' +
        '<div class="tvcp-settings" id="tvcp-chat-settings">' +
          '<div style="color:var(--muted,#94a3b8);">Nhap Gemini API key cua rieng ban (luu cuc bo tren trinh duyet trong <code>localStorage</code>, goi truc tiep Google API). Bo trong de dung che do Offline sieu toc.</div>' +
          '<div class="tvcp-set-row">' +
            '<input type="password" class="tvcp-input" id="tvcp-api-key" placeholder="Dan Gemini API key (AIza...) hoac bo trong" value="' + escHtml(savedKey) + '" />' +
            '<select class="tvcp-select" id="tvcp-model-sel">' +
              '<option value="gemini-3.8-flash"' + (savedModel === "gemini-3.8-flash" ? " selected" : "") + '>gemini-3.8-flash</option>' +
              '<option value="gemini-4-argon"' + (savedModel === "gemini-4-argon" ? " selected" : "") + '>gemini-4-argon</option>' +
              '<option value="gemini-3.5-flash-lite"' + (savedModel === "gemini-3.5-flash-lite" ? " selected" : "") + '>gemini-3.5-flash-lite</option>' +
            '</select>' +
          '</div>' +
          '<div class="tvcp-set-row">' +
            '<button class="tvcp-icon-btn" id="tvcp-save-key" type="button">Luu Key &amp; Bat AI</button>' +
            '<button class="tvcp-icon-btn" id="tvcp-clear-key" type="button">Xoa Key (Dung Offline)</button>' +
          '</div>' +
        '</div>' +
        '<div class="tvcp-chips" id="tvcp-chips">' + chipsHtml + '</div>' +
        '<div class="tvcp-msgs" id="tvcp-msgs"></div>' +
        '<div class="tvcp-foot">' +
          '<textarea id="tvcp-chat-input" rows="1" placeholder="VD: quet loi 145 ma, check CRWD, so sanh NVDA AVGO TSM..."></textarea>' +
          '<button id="tvcp-chat-send" type="button">Gui</button>' +
        '</div>' +
      '</div>' +
      '<button id="tvcp-chat-fab" type="button">Hoi AI / Kiem tra 145 ma</button>';

    document.body.appendChild(root);

    var panel = document.getElementById("tvcp-chat-panel");
    var fab = document.getElementById("tvcp-chat-fab");
    var msgs = document.getElementById("tvcp-msgs");
    var input = document.getElementById("tvcp-chat-input");
    var sendBtn = document.getElementById("tvcp-chat-send");
    var settings = document.getElementById("tvcp-chat-settings");
    var badge = document.getElementById("tvcp-mode-badge");

    function appendMsg(role, md, rawQueryForFallback) {
      var div = document.createElement("div");
      div.className = "tvcp-msg " + role;
      if (role === "user") {
        div.textContent = cleanOut(md);
      } else {
        div.innerHTML = renderMd(md);
        if (rawQueryForFallback) {
          var act = document.createElement("div");
          act.className = "tvcp-msg-actions";
          var bOff = document.createElement("button");
          bOff.className = "tvcp-icon-btn";
          bOff.type = "button";
          bOff.textContent = "Tra loi bang che do Offline ngay";
          bOff.addEventListener("click", function () {
            appendMsg("bot", offlineAnswer(rawQueryForFallback));
          });
          act.appendChild(bOff);
          div.appendChild(act);
        }
      }
      msgs.appendChild(div);
      msgs.scrollTop = msgs.scrollHeight;
    }

    function refreshBadge() {
      var k = "";
      try { k = localStorage.getItem(KEY_STORE) || ""; } catch (e) {}
      if (k) {
        badge.textContent = "Gemini AI";
        badge.className = "tvcp-mode-pill ai";
      } else {
        badge.textContent = "Offline 145 ma";
        badge.className = "tvcp-mode-pill";
      }
    }

    function sendQuery(text) {
      var q = String(text || input.value || "").trim();
      if (!q || state.loading) return;
      input.value = "";
      state.lastUserQuery = q;
      appendMsg("user", q);
      state.loading = true;
      sendBtn.disabled = true;

      ensureData().then(function () {
        var apiKey = "";
        var model = DEFAULT_MODEL;
        try {
          apiKey = (localStorage.getItem(KEY_STORE) || "").trim();
          model = localStorage.getItem(MODEL_STORE) || DEFAULT_MODEL;
        } catch (e) {}
        if (apiKey) {
          return askGemini(q, apiKey, model).then(function (ans) {
            appendMsg("bot", ans);
          }).catch(function (err) {
            appendMsg("bot", "Loi goi Gemini API: `" + (err && err.message ? err.message : "Network/Auth") + "`. Ban co the kiem tra lai API key hoac bam nut duoi de chay Offline:", q);
          });
        } else {
          appendMsg("bot", offlineAnswer(q));
        }
      }).catch(function (err) {
        appendMsg("bot", "Loi tai du lieu: `" + (err && err.message ? err.message : "Unknown") + "`");
      }).finally(function () {
        state.loading = false;
        sendBtn.disabled = false;
      });
    }

    fab.addEventListener("click", function () {
      state.open = !state.open;
      panel.classList.toggle("open", state.open);
      if (state.open && !msgs.children.length) {
        ensureData().then(function () {
          var intro = ACTIVE_SLUG && state.bySlug[ACTIVE_SLUG]
            ? "Dang mo boi canh ma **" + state.bySlug[ACTIVE_SLUG].symbol + "** (" + fmtMoney(state.bySlug[ACTIVE_SLUG].price, state.bySlug[ACTIVE_SLUG].currency) + " | EV **" + fmtSignedPct(state.bySlug[ACTIVE_SLUG].ev_upside, 1) + "** | 8HT `" + fmtVi(state.bySlug[ACTIVE_SLUG].score_avg, 1) + "/10`). Bam chip goi y phia tren hoac hoi truc tiep!"
            : "San sang kiem toan **145 doanh nghiep** (che do Offline tuc thi + ho tro Gemini AI tuy chon trong **Cai dat AI**). Thu ngay: `quet loi 145 ma`, `check CRWD`, hoac `so sanh PANW CRWD FTNT`.";
          appendMsg("bot", intro);
        });
      }
    });

    document.getElementById("tvcp-close-btn").addEventListener("click", function () {
      state.open = false;
      panel.classList.remove("open");
    });

    document.getElementById("tvcp-wide-btn").addEventListener("click", function () {
      state.wide = !state.wide;
      panel.classList.toggle("wide", state.wide);
    });

    document.getElementById("tvcp-set-btn").addEventListener("click", function () {
      settings.classList.toggle("open");
    });

    document.getElementById("tvcp-save-key").addEventListener("click", function () {
      var k = document.getElementById("tvcp-api-key").value.trim();
      var m = document.getElementById("tvcp-model-sel").value;
      try {
        if (k) localStorage.setItem(KEY_STORE, k); else localStorage.removeItem(KEY_STORE);
        localStorage.setItem(MODEL_STORE, m);
      } catch (e) {}
      refreshBadge();
      settings.classList.remove("open");
      appendMsg("bot", k ? ("Da bat **Gemini AI** (`" + m + "`). Moi cau hoi se tu dong bom du lieu BCTC/8HT that tu thu vien.") : "Da chuyen ve che do **Offline 145 ma**.");
    });

    document.getElementById("tvcp-clear-key").addEventListener("click", function () {
      document.getElementById("tvcp-api-key").value = "";
      try { localStorage.removeItem(KEY_STORE); } catch (e) {}
      refreshBadge();
      settings.classList.remove("open");
      appendMsg("bot", "Da xoa API key va chuyen ve che do **Offline 145 ma**.");
    });

    document.getElementById("tvcp-copy-btn").addEventListener("click", function () {
      ensureData().then(function () {
        var promptTxt = buildCopyContextPrompt(state.lastUserQuery);
        if (navigator.clipboard && navigator.clipboard.writeText) {
          return navigator.clipboard.writeText(promptTxt).then(function () {
            appendMsg("bot", "Da copy Prompt kiem toan (" + Math.round(promptTxt.length / 1024) + " KB) vao clipboard. Ban co the dan thang sang ChatGPT, Claude hoac NotebookLM.");
          });
        }
        appendMsg("bot", "Trinh duyet khong ho tro Clipboard API tu dong.");
      });
    });

    document.getElementById("tvcp-chips").addEventListener("click", function (e) {
      var btn = e.target.closest(".tvcp-chip");
      if (btn) sendQuery(btn.getAttribute("data-q"));
    });

    sendBtn.addEventListener("click", function () { sendQuery(); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendQuery();
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountUI);
  } else {
    mountUI();
  }
})();
