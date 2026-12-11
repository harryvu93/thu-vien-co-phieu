import html
import math

def sanitize(text):
    if text is None:
        return ""
    return str(text).replace("\u2014", "-").replace("\u2013", "-").replace("\xa0", " ")


def esc(text):
    return html.escape(sanitize(text), quote=True)


def fmt_vi(num, dec=2):
    if num is None or (isinstance(num, float) and (math.isnan(num) or math.isinf(num))):
        return "N/A"
    s = f"{float(num):,.{dec}f}"
    return s.replace(",", "_TMP_").replace(".", ",").replace("_TMP_", ".")


def fmt_price(val, cur="USD"):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return "N/A"
    cur = sanitize(cur or "USD")
    v = float(val)
    neg = "-" if v < 0 else ""
    av = abs(v)
    if cur in ("KRW", "JPY"):
        dec = 0
    elif cur == "GBp":
        dec = 1 if av >= 100 else 2
    else:
        dec = 2 if av >= 1 else 3
    num_s = fmt_vi(av, dec)
    if cur == "USD":
        return f"{neg}${num_s}"
    if cur == "EUR":
        return f"{neg}€{num_s}"
    if cur == "GBP":
        return f"{neg}£{num_s}"
    return f"{neg}{num_s} {cur}"


def fmt_scale_b(val_b, cur="USD"):
    if val_b is None or (isinstance(val_b, float) and (math.isnan(val_b) or math.isinf(val_b))):
        return "N/A"
    v = float(val_b) * 1e9
    sign = "-" if v < 0 else ""
    av = abs(v)
    cur = sanitize(cur or "USD")
    prefix = "$" if cur == "USD" else ""
    suffix = "" if cur == "USD" else f" {cur}"
    if av >= 1e12:
        return f"{sign}{prefix}{fmt_vi(av / 1e12, 2)}T{suffix}"
    if av >= 1e9:
        return f"{sign}{prefix}{fmt_vi(av / 1e9, 2)}B{suffix}"
    if av >= 1e6:
        return f"{sign}{prefix}{fmt_vi(av / 1e6, 1)}M{suffix}"
    return f"{sign}{prefix}{fmt_vi(av, 1)}{suffix}"


def fmt_signed_pct(val, dec=1):
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return "N/A"
    v = float(val)
    sg = "+" if v > 0 else ("-" if v < 0 else "")
    return f"{sg}{fmt_vi(abs(v), dec)}%"


def fmt_shares_b(shares_m):
    v = float(shares_m or 0.0)
    if v >= 1000.0:
        return f"{fmt_vi(v / 1000.0, 2)}B"
    return f"{fmt_vi(v, 1)}M"


def compute_sankey_payload(symbol, fin_cur, rev_ttm, gross_profit, ebit, net_income, fcf, segments, is_bank=False):
    rev_b = max(0.05, float(rev_ttm or 0.0) / 1e9)
    gp_b = (float(gross_profit) / 1e9) if gross_profit is not None else None
    ebit_b = (float(ebit) / 1e9) if ebit is not None else (rev_b * 0.15)
    ni_b = (float(net_income) / 1e9) if net_income is not None else (ebit_b * 0.8)
    fcf_b = (float(fcf) / 1e9) if fcf is not None else None

    # Determine archetype
    if is_bank or gp_b is None or gp_b >= rev_b * 0.965:
        mode = "bank"
    elif ebit_b <= 0 or ni_b <= 0 or gp_b <= 0:
        mode = "growth_loss"
    else:
        mode = "corporate"

    # Build clean segment slices summing to rev_b
    seg_slices = []
    if segments:
        raw_sh = [max(1.0, float(s.get("share_pct") or 0.0)) for s in segments[:5]]
        tot_sh = sum(raw_sh)
        if tot_sh > 0:
            for s, sh in zip(segments[:5], raw_sh):
                w = sh / tot_sh
                seg_slices.append({
                    "name": (s.get("name") or "Mảng KD")[:26],
                    "valB": round(rev_b * w, 3),
                    "pct": f"{fmt_vi(w * 100.0, 1)}%",
                    "yoy": sanitize(s.get("yoy_growth") or ""),
                    "sub": sanitize(s.get("margin_or_ebit") or s.get("note") or "")[:64],
                })
    if not seg_slices:
        seg_slices = [
            {"name": f"Hoạt động Lõi ({symbol})", "valB": round(rev_b, 3), "pct": "100,0%", "yoy": "", "sub": "Tổng doanh thu hợp nhất TTM"}
        ]

    gm_pct = (gp_b / rev_b * 100.0) if (gp_b is not None and rev_b) else None
    om_pct = (ebit_b / rev_b * 100.0) if rev_b else 0.0
    nm_pct = (ni_b / rev_b * 100.0) if rev_b else 0.0
    fcf_m_pct = (fcf_b / rev_b * 100.0) if (fcf_b is not None and rev_b) else None

    return {
        "symbol": symbol,
        "finCur": fin_cur,
        "mode": mode,
        "revB": round(rev_b, 3),
        "gpB": round(gp_b, 3) if gp_b is not None else None,
        "ebitB": round(ebit_b, 3),
        "niB": round(ni_b, 3),
        "fcfB": round(fcf_b, 3) if fcf_b is not None else None,
        "gmPct": round(gm_pct, 1) if gm_pct is not None else None,
        "omPct": round(om_pct, 1),
        "nmPct": round(nm_pct, 1),
        "fcfPct": round(fcf_m_pct, 1) if fcf_m_pct is not None else None,
        "segments": seg_slices,
    }


def build_pnl_bullets_html(sankey):
    fin_cur = sankey["finCur"]
    rev_b = sankey["revB"]
    gp_b = sankey["gpB"]
    ebit_b = sankey["ebitB"]
    ni_b = sankey["niB"]
    fcf_b = sankey["fcfB"]
    mode = sankey["mode"]

    if mode == "bank":
        b1 = (
            f"<strong>Tổng Thu nhập Hoạt động &amp; Chi phí Vận hành:</strong> Tổng thu nhập TTM đạt "
            f"<strong>{esc(fmt_scale_b(rev_b, fin_cur))}</strong>; chi phí hoạt động (OpEx) và dự phòng rủi ro hấp thụ khoảng "
            f"<strong>{esc(fmt_scale_b(max(0.0, rev_b - ebit_b), fin_cur))}</strong>."
        )
    else:
        cogs_b = max(0.0, rev_b - (gp_b or 0.0))
        gm_s = f"{fmt_vi(sankey['gmPct'], 1)}%" if sankey["gmPct"] is not None else "N/A"
        b1 = (
            f"<strong>Giá vốn &amp; Lợi nhuận Gộp:</strong> Giá vốn hàng bán TTM khoảng "
            f"<strong>{esc(fmt_scale_b(cogs_b, fin_cur))}</strong> ({esc(fmt_vi((cogs_b / rev_b * 100.0) if rev_b else 0, 1))}% doanh thu), "
            f"tạo ra <strong>{esc(fmt_scale_b(gp_b, fin_cur))}</strong> lợi nhuận gộp (biên gộp <strong>{esc(gm_s)}</strong>)."
        )

    opex_v = max(0.0, (gp_b if (gp_b is not None and mode != "bank") else rev_b) - ebit_b)
    b2 = (
        f"<strong>Đòn bẩy Chi phí Hoạt động &amp; EBIT:</strong> Chi phí vận hành (R&amp;D, SG&amp;A) ước tính "
        f"<strong>{esc(fmt_scale_b(opex_v, fin_cur))}</strong>, đưa EBIT hoạt động đạt "
        f"<strong>{esc(fmt_scale_b(ebit_b, fin_cur))}</strong> (biên hoạt động <strong>{esc(fmt_vi(sankey['omPct'], 1))}%</strong>)."
    )
    fcf_part = (
        f"; Dòng tiền Tự do (FCF) TTM đạt <strong>{esc(fmt_scale_b(fcf_b, fin_cur))}</strong> "
        f"(biên FCF <strong>{esc(fmt_vi(sankey['fcfPct'], 1))}%</strong>)."
        if fcf_b is not None else "."
    )
    b3 = (
        f"<strong>Lợi nhuận Ròng &amp; Chuyển hóa Tiền mặt:</strong> Lợi nhuận ròng GAAP TTM đạt "
        f"<strong>{esc(fmt_scale_b(ni_b, fin_cur))}</strong> (biên ròng <strong>{esc(fmt_vi(sankey['nmPct'], 1))}%</strong>)"
        f"{fcf_part}"
    )
    return f"<ul><li>{b1}</li><li>{b2}</li><li>{b3}</li></ul>"


def compute_future_model_2026_2030(
    rev_b, rev_growth, ebit_margin, tax_rate, target_pe, term_g,
    shares_m, net_cash_b, fx_ratio, price, cur, fin_cur,
    p_bear, p_base, p_bull, w_bear, w_base, w_bull,
    fcf_ttm=None, week52_low=None
):
    rev0 = max(0.05, float(rev_b or 1.0))
    g0 = max(-10.0, min(42.0, float(rev_growth or 6.0)))
    tg = max(1.5, min(4.5, float(term_g or 2.8)))
    ebit0 = max(-15.0, min(70.0, float(ebit_margin or 12.0)))
    tax_dec = max(0.0, min(0.40, float(tax_rate or 18.0) / 100.0))
    sh0 = max(1.0, float(shares_m or 100.0))
    fx = float(fx_ratio or 1.0)
    cur_p = max(0.01, float(price or 1.0))

    # Share count drift: buyback if cash-generative, mild dilution if FCF <= 0
    if (fcf_ttm or 0.0) > 0 and ebit0 >= 10.0:
        sh_drift = -0.015
    elif (fcf_ttm or 0.0) <= 0:
        sh_drift = 0.015
    else:
        sh_drift = 0.0

    # Target mature EBIT margin fades gently toward healthy operating band
    if ebit0 < 5.0:
        ebit_2030 = min(14.0, ebit0 + 10.0)
    elif ebit0 > 45.0:
        ebit_2030 = max(38.0, ebit0 - 4.0)
    else:
        ebit_2030 = ebit0

    fade_weights = [1.0, 0.80, 0.60, 0.40, 0.22]
    year_labels = ["FY2026E", "FY2027E", "FY2028E", "FY2029E", "FY2030E"]
    years = []
    curr_rev = rev0
    curr_sh = sh0
    for idx, (yl, fw) in enumerate(zip(year_labels, fade_weights)):
        g_y = g0 * fw + tg * (1.0 - fw)
        if idx > 0:
            curr_rev = curr_rev * (1.0 + g_y / 100.0)
            curr_sh = max(1.0, curr_sh * (1.0 + sh_drift))
        m_y = ebit0 + (ebit_2030 - ebit0) * (idx / 4.0)
        ni_y = curr_rev * (m_y / 100.0) * (1.0 - tax_dec)
        eps_y = ((ni_y * 1000.0) / curr_sh) * fx
        fcf_ps_y = eps_y * 0.90
        years.append({
            "year": yl,
            "rev_b": curr_rev,
            "rev_s": fmt_scale_b(curr_rev, fin_cur),
            "growth_s": fmt_signed_pct(g_y, 1),
            "growth_pos": g_y >= 0,
            "margin_pct": m_y,
            "margin_s": f"{fmt_vi(m_y, 1)}%",
            "ni_b": ni_y,
            "ni_s": fmt_scale_b(ni_y, fin_cur),
            "sh_m": curr_sh,
            "sh_s": fmt_shares_b(curr_sh),
            "eps": eps_y,
            "eps_s": fmt_price(eps_y, cur),
            "fcf_ps": fcf_ps_y,
            "fcf_ps_s": fmt_price(fcf_ps_y, cur),
        })

    fy27 = years[1]
    fy30 = years[4]
    eps_27 = fy27["eps"]
    ni_30_base = fy30["ni_b"]
    sh_30 = fy30["sh_m"]
    exit_pe_base = max(8.0, min(35.0, float(target_pe or 18.0) * 0.92))

    # Anchor 2030 target prices cleanly to verified 12M scenario targets & long-term earnings
    pe_implied_base_30 = ((max(0.05, ni_30_base) * exit_pe_base + max(0.0, float(net_cash_b or 0.0))) * 1000.0 / sh_30) * fx if ni_30_base > 0 else p_base * 1.45
    # Blend verified p_base trajectory (1.28x 4-yr) with fundamentals so 2030 matches scenario logic cleanly
    price_30_base = round(max(p_base * 1.18, min(p_base * 1.85, 0.5 * pe_implied_base_30 + 0.5 * (p_base * 1.40))), 2)
    ratio_bear = p_bear / max(0.01, p_base)
    ratio_bull = p_bull / max(0.01, p_base)
    price_30_bear = round(min(price_30_base * 0.82, max(p_bear * 0.85, price_30_base * ratio_bear * 0.92)), 2)
    price_30_bull = round(max(price_30_base * 1.22, p_bull * 1.18, price_30_base * ratio_bull * 1.08), 2)

    eps_27_bear = eps_27 * (0.82 if eps_27 > 0 else 1.20)
    eps_27_base = eps_27
    eps_27_bull = eps_27 * (1.18 if eps_27 > 0 else 0.75)

    ni_30_bear = ni_30_base * (0.62 if ni_30_base > 0 else 1.25)
    ni_30_bull = ni_30_base * (1.38 if ni_30_base > 0 else 0.60)

    ev_12m = w_bear * p_bear + w_base * p_base + w_bull * p_bull
    ev_30 = w_bear * price_30_bear + w_base * price_30_base + w_bull * price_30_bull
    ni_30_ev = w_bear * ni_30_bear + w_base * ni_30_base + w_bull * ni_30_bull

    disc = 1.10 ** 4  # 4 years from end-2026 to end-2030 at 10%/yr hurdle
    pv_bear = price_30_bear / disc
    pv_base = price_30_base / disc
    pv_bull = price_30_bull / disc
    pv_ev = ev_30 / disc

    def make_scen_row(lbl, prob_pct, e27, p12, ni30, p30, pv, is_base=False, is_ev=False):
        pe_12_s = f"{fmt_vi(p12 / e27, 1)}x" if (not is_ev and e27 > 0.05) else ("-" if is_ev else "N/A (Âm)")
        d12 = ((p12 / cur_p) - 1.0) * 100.0
        dpv = ((pv / cur_p) - 1.0) * 100.0
        return {
            "label": lbl,
            "prob": prob_pct,
            "eps_27_s": "-" if is_ev else fmt_price(e27, cur),
            "pe_12m_s": pe_12_s,
            "target_12m": p12,
            "target_12m_s": fmt_price(p12, cur),
            "delta_12m_s": fmt_signed_pct(d12, 1),
            "cls_12m": "text-pos" if d12 >= 0 else "text-neg",
            "ni_30_s": fmt_scale_b(ni30, fin_cur),
            "price_30": p30,
            "price_30_s": "-" if is_ev else fmt_price(p30, cur),
            "pv_today": pv,
            "pv_today_s": fmt_price(pv, cur),
            "pv_delta_s": fmt_signed_pct(dpv, 1),
            "cls_pv": "text-pos" if dpv >= 0 else "text-neg",
            "is_base": is_base,
            "is_ev": is_ev,
        }

    scenarios_2030 = [
        make_scen_row(f"Bear ({int(round(w_bear * 100))}%)", int(round(w_bear * 100)), eps_27_bear, p_bear, ni_30_bear, price_30_bear, pv_bear),
        make_scen_row(f"Base ({int(round(w_base * 100))}%)", int(round(w_base * 100)), eps_27_base, p_base, ni_30_base, price_30_base, pv_base, is_base=True),
        make_scen_row(f"Bull ({int(round(w_bull * 100))}%)", int(round(w_bull * 100)), eps_27_bull, p_bull, ni_30_bull, price_30_bull, pv_bull),
        make_scen_row("Kỳ vọng Xác suất (100%)", 100, 0.0, ev_12m, ni_30_ev, ev_30, pv_ev, is_ev=True),
    ]

    # Reverse valuation at current price assuming 10%/yr target return to end-2030
    req_price_30 = cur_p * disc
    req_eps_30 = req_price_30 / exit_pe_base
    req_ni_30_b = ((req_eps_30 * sh_30) / 1000.0) / max(1e-6, fx)
    if ni_30_base > 0:
        rev_diff_pct = ((req_ni_30_b / ni_30_base) - 1.0) * 100.0
        if rev_diff_pct < -10.0:
            rev_verdict = (
                f"Thị trường đang chiết khấu khá thận trọng: lợi nhuận ròng 2030E hàm ý chỉ bằng "
                f"{fmt_vi(100.0 + rev_diff_pct, 0)}% mức dự phóng Base Case ({fmt_scale_b(ni_30_base, fin_cur)}), "
                f"tạo biên đệm kỳ vọng nếu doanh nghiệp giữ đúng lộ trình."
            )
        elif rev_diff_pct > 15.0:
            rev_verdict = (
                f"Thị giá hiện tại đã phản ánh kỳ vọng cao: doanh nghiệp cần đạt lợi nhuận 2030E vượt "
                f"{fmt_signed_pct(rev_diff_pct, 0)} so với Base Case mới mang lại tỷ suất 10%/năm, "
                f"nhà đầu tư cần biên an toàn chặt hơn trước rủi ro hụt tăng trưởng."
            )
        else:
            rev_verdict = (
                f"Thị giá hiện tại đang phản ánh tương đối cân bằng quanh kịch bản Base Case 2030 "
                f"(chênh lệch {fmt_signed_pct(rev_diff_pct, 0)}), lợi nhuận tương lai phụ thuộc vào khả năng bảo vệ biên EBIT."
            )
    else:
        rev_verdict = (
            f"Do nền lợi nhuận hiện tại còn mỏng/âm, để đạt sinh lời 10%/năm đến 2030 tại P/E {fmt_vi(exit_pe_base, 1)}x, "
            f"doanh nghiệp bắt buộc chuyển hóa sang lãi ròng tối thiểu {fmt_scale_b(req_ni_30_b, fin_cur)}."
        )

    reverse_val = {
        "price_s": fmt_price(cur_p, cur),
        "req_price_30_s": fmt_price(req_price_30, cur),
        "exit_pe_s": f"{fmt_vi(exit_pe_base, 1)}x",
        "req_eps_30_s": fmt_price(req_eps_30, cur),
        "req_ni_30_s": fmt_scale_b(req_ni_30_b, fin_cur),
        "base_ni_30_s": fmt_scale_b(ni_30_base, fin_cur),
        "verdict": rev_verdict,
    }

    # Stress Test Waterfall (Right panel of SVG): use EPS if eps_27 > 0.25 else Fair Value per share
    if eps_27 > 0.25:
        s0 = eps_27
        s1 = s0 * 0.94
        s2 = s0 * 0.74
        s3 = s0 * 0.54
        stress_mode = "eps"
        stress_title = f"2. Thác Kiểm tra Sức chịu đựng 3 Lớp (EPS {fy27['year']})"
        stress_steps = [
            {"label": "Base 27E", "v0": 0.0, "v1": round(s0, 2), "valStr": fmt_price(s0, cur), "sub": f"P/E {fmt_vi(cur_p / s0, 1)}x", "kind": "base"},
            {"label": "A. Chậm Cầu", "v0": round(s1, 2), "v1": round(s0, 2), "valStr": "-" + fmt_price(s0 - s1, cur), "sub": "-6% DT", "kind": "warn"},
            {"label": "B. Nén Biên", "v0": round(s2, 2), "v1": round(s1, 2), "valStr": "-" + fmt_price(s1 - s2, cur), "sub": "-25% EBIT", "kind": "neg"},
            {"label": "C. Sốc Vĩ mô", "v0": round(s3, 2), "v1": round(s2, 2), "valStr": "-" + fmt_price(s2 - s3, cur), "sub": "-45% EBIT", "kind": "neg"},
            {"label": "EPS Sạch", "v0": 0.0, "v1": round(s3, 2), "valStr": fmt_price(s3, cur), "sub": f"P/E {fmt_vi(cur_p / max(0.01, s3), 1)}x", "kind": "pos"},
        ]
        floor_p = s3 * max(8.0, float(target_pe or 15.0) * 0.72)
        floor_label = f"{fmt_price(floor_p, cur)} ({fmt_signed_pct(((floor_p / cur_p) - 1.0) * 100.0, 0)})"
        floor_sub = f"EPS sạch {fmt_price(s3, cur)} | Nén bội số phòng thủ"
    else:
        s0 = p_base
        s1 = p_base * 0.88
        s2 = p_base * 0.72
        s3 = max(p_bear * 0.90, p_base * 0.58)
        stress_mode = "val"
        stress_title = "2. Thác Kiểm tra Sức chịu đựng 3 Lớp (Giá trị Hợp lý)"
        stress_steps = [
            {"label": "Base 12T", "v0": 0.0, "v1": round(s0, 2), "valStr": fmt_price(s0, cur), "sub": "Kịch bản nền", "kind": "base"},
            {"label": "A. Chậm DT", "v0": round(s1, 2), "v1": round(s0, 2), "valStr": "-" + fmt_price(s0 - s1, cur), "sub": "Cầu yếu", "kind": "warn"},
            {"label": "B. Nén Biên", "v0": round(s2, 2), "v1": round(s1, 2), "valStr": "-" + fmt_price(s1 - s2, cur), "sub": "Áp lực OpEx", "kind": "neg"},
            {"label": "C. Sốc WACC", "v0": round(s3, 2), "v1": round(s2, 2), "valStr": "-" + fmt_price(s2 - s3, cur), "sub": "Chiết khấu cao", "kind": "neg"},
            {"label": "Giá Sàn", "v0": 0.0, "v1": round(s3, 2), "valStr": fmt_price(s3, cur), "sub": "Vùng phòng thủ", "kind": "pos"},
        ]
        floor_p = s3
        floor_label = f"{fmt_price(floor_p, cur)} ({fmt_signed_pct(((floor_p / cur_p) - 1.0) * 100.0, 0)})"
        floor_sub = "Ước tính vùng sàn khi nén định giá & WACC"

    ev_upside = ((ev_12m / cur_p) - 1.0) * 100.0
    base30_upside = ((price_30_base / cur_p) - 1.0) * 100.0
    w52_l = float(week52_low) if week52_low and float(week52_low) > 0 else round(cur_p * 0.72, 2)

    svg_payload = {
        "symbol": "",
        "currency": cur,
        "curPrice": round(cur_p, 2),
        "w52Low": round(w52_l, 2),
        "ev12m": round(ev_12m, 2),
        "pBear12m": round(p_bear, 2),
        "pBase12m": round(p_base, 2),
        "pBull12m": round(p_bull, 2),
        "pBase30": round(price_30_base, 2),
        "pBull30": round(price_30_bull, 2),
        "stressFloor": round(floor_p, 2),
        "stressTitle": stress_title,
        "stressMode": stress_mode,
        "stressSteps": stress_steps,
        "bottomKpis": [
            {"k": f"Kỳ vọng Xác suất ({int(round(w_bear*100))}/{int(round(w_base*100))}/{int(round(w_bull*100))})", "v": f"{fmt_price(ev_12m, cur)} ({fmt_signed_pct(ev_upside, 1)})", "s": f"LN 2030 xác suất {fmt_scale_b(ni_30_ev, fin_cur)} | PV {fmt_price(pv_ev, cur)}", "tone": "pos" if ev_upside >= 0 else "neg"},
            {"k": "Mục tiêu Base Case 2030E", "v": f"{fmt_price(price_30_base, cur)} ({fmt_signed_pct(base30_upside, 0)})", "s": f"LN 2030E {fmt_scale_b(ni_30_base, fin_cur)} · Exit P/E {fmt_vi(exit_pe_base, 1)}x", "tone": "primary"},
            {"k": f"Định giá Ngược tại {fmt_price(cur_p, cur)}", "v": f"EPS 30E {fmt_price(req_eps_30, cur)}", "s": f"Đòi hỏi LN 2030 {fmt_scale_b(req_ni_30_b, fin_cur)} (10%/năm)", "tone": "warn"},
            {"k": "Vùng Sàn Stress Test Tầng 3", "v": floor_label, "s": floor_sub, "tone": "neg"},
        ],
    }

    return {
        "years": years,
        "scenarios_2030": scenarios_2030,
        "reverse_val": reverse_val,
        "svg_payload": svg_payload,
    }


def build_future_val_html(fm, symbol, fin_cur, cur, slug):
    yr_headers = "".join(f"<th>{esc(y['year'])}</th>" for y in fm["years"])
    rev_cells = "".join(
        f"<td>{'<strong>' + esc(y['rev_s']) + '</strong>' if i in (1, 4) else esc(y['rev_s'])}</td>"
        for i, y in enumerate(fm["years"])
    )
    gr_cells = "".join(
        f"<td class=\"{'text-pos' if y['growth_pos'] else 'text-neg'}\">{esc(y['growth_s'])}</td>"
        for y in fm["years"]
    )
    mg_cells = "".join(f"<td>{esc(y['margin_s'])}</td>" for y in fm["years"])
    ni_cells = "".join(
        f"<td>{'<strong>' + esc(y['ni_s']) + '</strong>' if i in (1, 4) else esc(y['ni_s'])}</td>"
        for i, y in enumerate(fm["years"])
    )
    sh_cells = "".join(f"<td>{esc(y['sh_s'])}</td>" for y in fm["years"])
    eps_cells = "".join(f"<td><strong>{esc(y['eps_s'])}</strong></td>" for y in fm["years"])
    fcf_cells = "".join(f"<td>{esc(y['fcf_ps_s'])}</td>" for y in fm["years"])

    scen_rows_html = []
    for r in fm["scenarios_2030"]:
        rc = ' class="row-highlight"' if r["is_base"] else ""
        scen_rows_html.append(
            f"<tr{rc}><td><strong>{esc(r['label'])}</strong></td>"
            f"<td>{esc(r['eps_27_s'])}</td>"
            f"<td>{esc(r['pe_12m_s'])}</td>"
            f"<td class=\"{r['cls_12m']}\"><strong>{esc(r['target_12m_s'])} ({esc(r['delta_12m_s'])})</strong></td>"
            f"<td>{esc(r['ni_30_s'])}</td>"
            f"<td>{esc(r['price_30_s'])}</td>"
            f"<td class=\"{r['cls_pv']}\"><strong>{esc(r['pv_today_s'])} ({esc(r['pv_delta_s'])})</strong></td></tr>"
        )

    rv = fm["reverse_val"]
    return f"""
        <h3>9.1. Dự phóng Kịch bản Cơ sở 5 Năm (FY2026E - FY2030E)</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Chỉ tiêu Dự phóng ({esc(fin_cur)} / {esc(cur)})</th>{yr_headers}</tr>
            </thead>
            <tbody>
              <tr><td><strong>Doanh thu Hợp nhất</strong></td>{rev_cells}</tr>
              <tr><td><strong>Tăng trưởng Doanh thu</strong></td>{gr_cells}</tr>
              <tr><td><strong>Biên EBIT Dự phóng</strong></td>{mg_cells}</tr>
              <tr><td><strong>Lợi nhuận Ròng (NOPAT / Chuẩn hóa)</strong></td>{ni_cells}</tr>
              <tr><td><strong>Số Cổ phiếu Pha loãng Ước tính</strong></td>{sh_cells}</tr>
              <tr class="row-highlight"><td>EPS Dự phóng ({esc(cur)})</td>{eps_cells}</tr>
              <tr><td><strong>Dòng tiền Tự do (FCF / cp)</strong></td>{fcf_cells}</tr>
            </tbody>
          </table>
        </div>

        <h3>9.2. Phân bổ 3 Kịch bản Xác suất &amp; Định giá Ngược đến Năm 2030</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>Kịch bản (Trọng số)</th><th>EPS FY27E</th><th>P/E 12T</th><th>Mục tiêu 12 Tháng</th><th>LN Ròng 2030E</th><th>Giá cuối 2030E</th><th>Giá trị Hợp lý Hôm nay (Chiết khấu 10%/năm)</th></tr>
            </thead>
            <tbody>{''.join(scen_rows_html)}</tbody>
          </table>
        </div>
        <div class="callout callout-warn">
          <strong>Góc nhìn Định giá Ngược tại {esc(rv['price_s'])}:</strong> Để đạt tỷ suất sinh lời 10%/năm tới cuối 2030 (giá cần đạt <strong>{esc(rv['req_price_30_s'])}</strong> tại P/E cuối kỳ <strong>{esc(rv['exit_pe_s'])}</strong>), thị giá hiện tại đang ngầm định EPS năm 2030 ở mức <strong>{esc(rv['req_eps_30_s'])}</strong> (tương đương <strong>{esc(rv['req_ni_30_s'])}</strong> lợi nhuận ròng, so với Base Case <strong>{esc(rv['base_ni_30_s'])}</strong>). {esc(rv['verdict'])}
        </div>
        <div class="diagram-box">
          <div class="diagram-head">
            <div>
              <div class="diagram-tag">Biểu đồ Định giá Tương lai 2026-2030</div>
              <h4 class="diagram-title">Quỹ đạo Giá 2026-2030 &amp; Thác Kiểm tra Sức chịu đựng 3 Lớp ({esc(symbol)})</h4>
            </div>
            <div class="actions">
              <button class="btn" onclick="exportSVG('svg-future-val','{esc(slug)}-future-valuation.svg')" type="button">Tải SVG</button>
              <button class="btn btn-primary" onclick="exportPNG('svg-future-val','{esc(slug)}-future-valuation.png')" type="button">Xuất PNG 2x</button>
            </div>
          </div>
          <div class="svg-container" id="wrap-future-val"></div>
        </div>
    """


NVDA_JS_HELPERS = r"""
    function ribbonPath(x1, y1a, y1b, x2, y2a, y2b) {
      const mx = (x1 + x2) / 2;
      return `M ${x1} ${y1a} C ${mx} ${y1a}, ${mx} ${y2a}, ${x2} ${y2a} L ${x2} ${y2b} C ${mx} ${y2b}, ${mx} ${y1b}, ${x1} ${y1b} Z`;
    }

    function fmtSankeyB(b, cur) {
      if (b === null || b === undefined) return "N/A";
      const av = Math.abs(b);
      const sg = b < 0 ? "-" : "";
      const pre = cur === "USD" ? "$" : (cur === "EUR" ? "€" : (cur === "GBP" ? "£" : ""));
      const suf = (cur === "USD" || cur === "EUR" || cur === "GBP") ? "" : (" " + cur);
      if (av >= 1000) return sg + pre + fmtNum(av / 1000, 2) + "T" + suf;
      if (av >= 1) return sg + pre + fmtNum(av, 2) + "B" + suf;
      return sg + pre + fmtNum(av * 1000, 1) + "M" + suf;
    }

    function renderNvdaSankey(wrapId, svgId, S, T) {
      const W = 1080, H = 530;
      const rev = Math.max(0.05, S.revB || 1);
      const scale = 290 / rev;
      const topY = 86;
      const wBar = 16;
      const segs = S.segments && S.segments.length ? S.segments : [{ name: S.symbol, valB: rev, pct: "100%", yoy: "", sub: "" }];
      const segCols = [T.c1, T.c2, T.c3, T.c4, T.c5];

      let out = `<text x="28" y="34" fill="${T.fg}" font-size="16" font-weight="700">${svgEsc(S.symbol)} - DÒNG CHẢY BÁO CÁO THU NHẬP HỢP NHẤT SANKEY (${svgEsc(S.finCur)})</text>`;
      out += `<text x="28" y="53" fill="${T.muted}" font-size="11.5">Tổng Doanh thu TTM ${svgEsc(fmtSankeyB(rev, S.finCur))} · Biên EBIT ${fmtNum(S.omPct, 1)}% · Biên Ròng ${fmtNum(S.nmPct, 1)}%${S.fcfB !== null ? " · FCF " + svgEsc(fmtSankeyB(S.fcfB, S.finCur)) : ""}</text>`;

      const x1 = 235, x2 = 425;
      let curY1 = topY + 10, curY2 = topY + 22;
      const gap = Math.max(6, Math.min(12, 42 / segs.length));
      segs.forEach((sg, idx) => {
        const h = Math.max(6, (sg.valB / rev) * 290);
        const y1a = curY1, y1b = curY1 + h;
        const y2a = curY2, y2b = curY2 + h;
        const col = segCols[idx % segCols.length];
        const tip = `${sg.name}: ${fmtSankeyB(sg.valB, S.finCur)} (${sg.pct}${sg.yoy ? " | " + sg.yoy : ""})${sg.sub ? " - " + sg.sub : ""}`;
        out += `<path d="${ribbonPath(x1 + wBar, y1a, y1b, x2, y2a, y2b)}" fill="${col}" fill-opacity="0.26" class="interactive-node" data-tip="${svgEsc(tip)}"/>`;
        out += `<rect x="${x1}" y="${y1a}" width="${wBar}" height="${h}" rx="3" fill="${col}" class="interactive-node" data-tip="${svgEsc(tip)}"/>`;
        const midY = (y1a + y1b) / 2;
        out += `<text x="${x1 - 8}" y="${midY - 2}" text-anchor="end" fill="${T.fg}" font-size="11" font-weight="600">${svgEsc(sg.name)}</text>`;
        out += `<text x="${x1 - 8}" y="${midY + 11}" text-anchor="end" fill="${T.muted}" font-size="10">${svgEsc(fmtSankeyB(sg.valB, S.finCur))} (${svgEsc(sg.pct)})${sg.yoy ? " · " + svgEsc(sg.yoy) : ""}</text>`;
        curY1 += h + gap;
        curY2 = y2b;
      });

      const revTop = topY + 22;
      const revH = Math.max(24, curY2 - revTop);
      out += `<rect x="${x2}" y="${revTop}" width="${wBar}" height="${revH}" rx="3" fill="${T.fg}" class="interactive-node" data-tip="Tổng Doanh thu Hợp nhất: ${svgEsc(fmtSankeyB(rev, S.finCur))}"/>`;
      out += `<text x="${x2 + 8}" y="${revTop - 20}" text-anchor="middle" fill="${T.fg}" font-size="12" font-weight="700">Tổng Doanh thu</text>`;
      out += `<text x="${x2 + 8}" y="${revTop - 6}" text-anchor="middle" fill="${T.c2}" font-size="12" font-weight="700">${svgEsc(fmtSankeyB(rev, S.finCur))}</text>`;

      if (S.mode === "corporate") {
        const x3 = 620, x4 = 815, x5 = 985;
        const gp = Math.max(0.01, Math.min(rev, S.gpB));
        const cogs = Math.max(0.0, rev - gp);
        const gpH = Math.max(12, (gp / rev) * revH);
        const cogsH = Math.max(8, revH - gpH);
        const gpTop = topY + 6;
        const cogsTop = gpTop + gpH + 34;

        out += `<path d="${ribbonPath(x2 + wBar, revTop, revTop + gpH, x3, gpTop, gpTop + gpH)}" fill="${T.c2}" fill-opacity="0.28" class="interactive-node" data-tip="Lợi nhuận Gộp: ${svgEsc(fmtSankeyB(gp, S.finCur))} (Biên ${fmtNum(S.gmPct || 0, 1)}%)"/>`;
        if (cogs > 0.001) {
          out += `<path d="${ribbonPath(x2 + wBar, revTop + gpH, revTop + revH, x3, cogsTop, cogsTop + cogsH)}" fill="${T.neg}" fill-opacity="0.26" class="interactive-node" data-tip="Giá vốn Hàng bán: ${svgEsc(fmtSankeyB(cogs, S.finCur))}"/>`;
          out += `<rect x="${x3}" y="${cogsTop}" width="${wBar}" height="${cogsH}" rx="3" fill="${T.neg}"/>`;
          out += `<text x="${x3 + 8}" y="${cogsTop + cogsH + 15}" text-anchor="middle" fill="${T.neg}" font-size="11" font-weight="700">Giá vốn (${svgEsc(fmtSankeyB(cogs, S.finCur))})</text>`;
        }
        out += `<rect x="${x3}" y="${gpTop}" width="${wBar}" height="${gpH}" rx="3" fill="${T.c2}"/>`;
        out += `<text x="${x3 + 8}" y="${gpTop - 20}" text-anchor="middle" fill="${T.c2}" font-size="12" font-weight="700">Lợi nhuận Gộp</text>`;
        out += `<text x="${x3 + 8}" y="${gpTop - 6}" text-anchor="middle" fill="${T.fg}" font-size="11">${svgEsc(fmtSankeyB(gp, S.finCur))} (${fmtNum(S.gmPct || 0, 1)}%)</text>`;

        const ebit = Math.max(0.01, S.ebitB);
        const ebitH = Math.max(10, Math.min(gpH, (ebit / gp) * gpH));
        const opexH = Math.max(8, gpH - ebitH);
        const opexV = Math.max(0, gp - ebit);
        const ebitTop = topY;
        const opexTop = ebitTop + ebitH + 34;

        out += `<path d="${ribbonPath(x3 + wBar, gpTop, gpTop + ebitH, x4, ebitTop, ebitTop + ebitH)}" fill="${T.c2}" fill-opacity="0.34" class="interactive-node" data-tip="EBIT Hoạt động: ${svgEsc(fmtSankeyB(ebit, S.finCur))} (Biên ${fmtNum(S.omPct, 1)}%)"/>`;
        if (opexV > 0.001) {
          out += `<path d="${ribbonPath(x3 + wBar, gpTop + ebitH, gpTop + gpH, x4, opexTop, opexTop + opexH)}" fill="${T.c3}" fill-opacity="0.28" class="interactive-node" data-tip="Chi phí Vận hành (R&amp;D, SG&amp;A): ${svgEsc(fmtSankeyB(opexV, S.finCur))}"/>`;
          out += `<rect x="${x4}" y="${opexTop}" width="${wBar}" height="${opexH}" rx="3" fill="${T.c3}"/>`;
          out += `<text x="${x4 + 8}" y="${opexTop + opexH + 15}" text-anchor="middle" fill="${T.c3}" font-size="11" font-weight="700">OpEx (${svgEsc(fmtSankeyB(opexV, S.finCur))})</text>`;
        }
        out += `<rect x="${x4}" y="${ebitTop}" width="${wBar}" height="${ebitH}" rx="3" fill="${T.c2}"/>`;
        out += `<text x="${x4 + 8}" y="${ebitTop - 20}" text-anchor="middle" fill="${T.c2}" font-size="12" font-weight="700">EBIT Hoạt động</text>`;
        out += `<text x="${x4 + 8}" y="${ebitTop - 6}" text-anchor="middle" fill="${T.fg}" font-size="11">${svgEsc(fmtSankeyB(ebit, S.finCur))} (${fmtNum(S.omPct, 1)}%)</text>`;

        const ni = Math.max(0.01, S.niB);
        const niH = Math.max(10, Math.min(ebitH * 1.15, (ni / ebit) * ebitH));
        const taxH = Math.max(6, Math.abs(ebitH - niH));
        const netTop = topY;
        const taxTop = netTop + Math.min(ebitH, niH) + 28;
        out += `<path d="${ribbonPath(x4 + wBar, ebitTop, ebitTop + Math.min(ebitH, niH), x5, netTop, netTop + niH)}" fill="${T.c1}" fill-opacity="0.34" class="interactive-node" data-tip="Lợi nhuận Ròng: ${svgEsc(fmtSankeyB(ni, S.finCur))} (Biên ${fmtNum(S.nmPct, 1)}%)"/>`;
        out += `<rect x="${x5}" y="${netTop}" width="${wBar}" height="${niH}" rx="3" fill="${T.c1}"/>`;
        out += `<text x="${x5 - 8}" y="${netTop + niH / 2 - 4}" text-anchor="end" fill="${T.c1}" font-size="12" font-weight="700">Lợi nhuận Ròng</text>`;
        out += `<text x="${x5 - 8}" y="${netTop + niH / 2 + 10}" text-anchor="end" fill="${T.fg}" font-size="10.5">${svgEsc(fmtSankeyB(ni, S.finCur))} (${fmtNum(S.nmPct, 1)}%)</text>`;

        const taxDiff = ebit - ni;
        const taxCol = taxDiff >= 0 ? T.neg : T.c2;
        const taxLbl = taxDiff >= 0 ? `Thuế &amp; Khác: -${fmtSankeyB(taxDiff, S.finCur)}` : `Thuế/TC Ròng: +${fmtSankeyB(-taxDiff, S.finCur)}`;
        if (Math.abs(taxDiff) > 0.001) {
          out += `<path d="${ribbonPath(x4 + wBar, ebitTop + Math.min(ebitH, niH), ebitTop + ebitH, x5, taxTop, taxTop + taxH)}" fill="${taxCol}" fill-opacity="0.22"/>`;
          out += `<rect x="${x5}" y="${taxTop}" width="${wBar}" height="${taxH}" rx="3" fill="${taxCol}"/>`;
          out += `<text x="${x5 - 8}" y="${taxTop + taxH / 2 + 4}" text-anchor="end" fill="${taxCol}" font-size="10.5" font-weight="600">${taxLbl}</text>`;
        }
      } else if (S.mode === "bank") {
        const x3 = 685, x4 = 960;
        const ebit = Math.max(0.01, S.ebitB);
        const ebitH = Math.max(18, Math.min(revH, (ebit / rev) * revH));
        const opexH = Math.max(12, revH - ebitH);
        const opexV = Math.max(0, rev - ebit);
        const ebitTop = topY + 4;
        const opexTop = ebitTop + ebitH + 34;

        out += `<path d="${ribbonPath(x2 + wBar, revTop, revTop + ebitH, x3, ebitTop, ebitTop + ebitH)}" fill="${T.c2}" fill-opacity="0.32" class="interactive-node" data-tip="Lợi nhuận Trước Thuế / EBIT: ${svgEsc(fmtSankeyB(ebit, S.finCur))} (${fmtNum(S.omPct, 1)}%)"/>`;
        out += `<path d="${ribbonPath(x2 + wBar, revTop + ebitH, revTop + revH, x3, opexTop, opexTop + opexH)}" fill="${T.c3}" fill-opacity="0.28" class="interactive-node" data-tip="Chi phí Hoạt động &amp; Dự phòng Tín dụng: ${svgEsc(fmtSankeyB(opexV, S.finCur))}"/>`;
        out += `<rect x="${x3}" y="${ebitTop}" width="${wBar}" height="${ebitH}" rx="3" fill="${T.c2}"/>`;
        out += `<text x="${x3 + 8}" y="${ebitTop - 20}" text-anchor="middle" fill="${T.c2}" font-size="12" font-weight="700">Lợi nhuận Hoạt động / EBT</text>`;
        out += `<text x="${x3 + 8}" y="${ebitTop - 6}" text-anchor="middle" fill="${T.fg}" font-size="11">${svgEsc(fmtSankeyB(ebit, S.finCur))} (${fmtNum(S.omPct, 1)}%)</text>`;
        out += `<rect x="${x3}" y="${opexTop}" width="${wBar}" height="${opexH}" rx="3" fill="${T.c3}"/>`;
        out += `<text x="${x3 + 8}" y="${opexTop + opexH + 15}" text-anchor="middle" fill="${T.c3}" font-size="11" font-weight="700">OpEx &amp; Dự phòng (${svgEsc(fmtSankeyB(opexV, S.finCur))})</text>`;

        const ni = Math.max(0.01, S.niB);
        const niH = Math.max(14, Math.min(ebitH, (ni / ebit) * ebitH));
        const taxH = Math.max(8, ebitH - niH);
        const netTop = topY + 4;
        const taxTop = netTop + niH + 28;
        out += `<path d="${ribbonPath(x3 + wBar, ebitTop, ebitTop + niH, x4, netTop, netTop + niH)}" fill="${T.c1}" fill-opacity="0.34"/>`;
        out += `<rect x="${x4}" y="${netTop}" width="${wBar}" height="${niH}" rx="3" fill="${T.c1}"/>`;
        out += `<text x="${x4 - 8}" y="${netTop + niH / 2 - 4}" text-anchor="end" fill="${T.c1}" font-size="12" font-weight="700">Lợi nhuận Ròng</text>`;
        out += `<text x="${x4 - 8}" y="${netTop + niH / 2 + 10}" text-anchor="end" fill="${T.fg}" font-size="10.5">${svgEsc(fmtSankeyB(ni, S.finCur))} (${fmtNum(S.nmPct, 1)}%)</text>`;
        if (ebit - ni > 0.001) {
          out += `<path d="${ribbonPath(x3 + wBar, ebitTop + niH, ebitTop + ebitH, x4, taxTop, taxTop + taxH)}" fill="${T.neg}" fill-opacity="0.24"/>`;
          out += `<rect x="${x4}" y="${taxTop}" width="${wBar}" height="${taxH}" rx="3" fill="${T.neg}"/>`;
          out += `<text x="${x4 - 8}" y="${taxTop + taxH / 2 + 4}" text-anchor="end" fill="${T.neg}" font-size="10.5" font-weight="600">Thuế &amp; Khác: -${svgEsc(fmtSankeyB(ebit - ni, S.finCur))}</text>`;
        }
      } else {
        // Growth / Loss or Margin Compression mode
        const x3 = 685, x4 = 960;
        const gp = Math.max(0.01, Math.min(rev, S.gpB !== null && S.gpB > 0 ? S.gpB : rev * 0.5));
        const cogs = Math.max(0, rev - gp);
        const gpH = Math.max(18, (gp / rev) * revH);
        const cogsH = Math.max(8, revH - gpH);
        const gpTop = topY + 6;
        const cogsTop = gpTop + gpH + 34;

        out += `<path d="${ribbonPath(x2 + wBar, revTop, revTop + gpH, x3, gpTop, gpTop + gpH)}" fill="${T.c2}" fill-opacity="0.28"/>`;
        if (cogs > 0.001) {
          out += `<path d="${ribbonPath(x2 + wBar, revTop + gpH, revTop + revH, x3, cogsTop, cogsTop + cogsH)}" fill="${T.neg}" fill-opacity="0.24"/>`;
          out += `<rect x="${x3}" y="${cogsTop}" width="${wBar}" height="${cogsH}" rx="3" fill="${T.neg}"/>`;
          out += `<text x="${x3 + 8}" y="${cogsTop + cogsH + 15}" text-anchor="middle" fill="${T.neg}" font-size="11" font-weight="700">Giá vốn (${svgEsc(fmtSankeyB(cogs, S.finCur))})</text>`;
        }
        out += `<rect x="${x3}" y="${gpTop}" width="${wBar}" height="${gpH}" rx="3" fill="${T.c2}"/>`;
        out += `<text x="${x3 + 8}" y="${gpTop - 20}" text-anchor="middle" fill="${T.c2}" font-size="12" font-weight="700">Lợi nhuận Gộp</text>`;
        out += `<text x="${x3 + 8}" y="${gpTop - 6}" text-anchor="middle" fill="${T.fg}" font-size="11">${svgEsc(fmtSankeyB(gp, S.finCur))} (${fmtNum(S.gmPct || 50, 1)}%)</text>`;

        const opexTot = Math.max(gp, gp - S.ebitB);
        const opH = Math.min(250, Math.max(24, gpH * 1.15));
        out += `<path d="${ribbonPath(x3 + wBar, gpTop, gpTop + gpH, x4, topY + 6, topY + 6 + opH)}" fill="${T.c3}" fill-opacity="0.28"/>`;
        out += `<rect x="${x4}" y="${topY + 6}" width="${wBar}" height="${opH}" rx="3" fill="${T.c3}"/>`;
        out += `<text x="${x4 - 8}" y="${topY + 34}" text-anchor="end" fill="${T.c3}" font-size="12" font-weight="700">OpEx Tái đầu tư: ${svgEsc(fmtSankeyB(opexTot, S.finCur))}</text>`;
        out += `<text x="${x4 - 8}" y="${topY + 54}" text-anchor="end" fill="${T.neg}" font-size="11.5" font-weight="700">EBIT: ${svgEsc(fmtSankeyB(S.ebitB, S.finCur))} | LN Ròng: ${svgEsc(fmtSankeyB(S.niB, S.finCur))}</text>`;
      }

      const sy = 472;
      out += `<rect x="28" y="${sy}" width="1024" height="40" rx="6" fill="${T.subtle}" stroke="${T.border}"/>`;
      out += `<text x="44" y="${sy + 24}" fill="${T.fg}" font-size="11.5" font-weight="700">Điểm nhấn ${svgEsc(S.symbol)}:</text>`;
      out += `<text x="190" y="${sy + 24}" fill="${T.c1}" font-size="11.5" font-weight="600">Doanh thu ${svgEsc(fmtSankeyB(rev, S.finCur))}</text>`;
      out += `<text x="410" y="${sy + 24}" fill="${T.c2}" font-size="11.5" font-weight="600">EBIT ${svgEsc(fmtSankeyB(S.ebitB, S.finCur))} (${fmtNum(S.omPct, 1)}%)</text>`;
      out += `<text x="655" y="${sy + 24}" fill="${S.niB >= 0 ? T.c4 : T.neg}" font-size="11.5" font-weight="600">LN Ròng ${svgEsc(fmtSankeyB(S.niB, S.finCur))} (${fmtNum(S.nmPct, 1)}%)</text>`;
      out += `<text x="900" y="${sy + 24}" fill="${T.muted}" font-size="11.5">FCF: ${S.fcfB !== null ? svgEsc(fmtSankeyB(S.fcfB, S.finCur)) : "N/A"}</text>`;

      const wrap = document.getElementById(wrapId);
      if (wrap) wrap.innerHTML = svgWrap(svgId, W, H, out, T);
    }

    function renderNvdaFuture(wrapId, svgId, F, T) {
      const W = 1080, H = 968;
      const pctVsCur = p => {
        if (!isFinite(p) || !isFinite(F.curPrice) || F.curPrice <= 0) return "";
        const d = ((p / F.curPrice) - 1) * 100;
        const absS = Math.abs(d).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return (d >= 0 ? "+" : "-") + absS + "%";
      };
      const cagr4 = p => {
        if (!isFinite(p) || p <= 0 || !isFinite(F.curPrice) || F.curPrice <= 0) return "";
        const c = (Math.pow(p / F.curPrice, 0.25) - 1) * 100;
        const absS = Math.abs(c).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return (c >= 0 ? "+" : "-") + absS + "%/năm (4Y CAGR)";
      };

      let out = `<text x="28" y="36" fill="${T.fg}" font-size="19" font-weight="800">ĐỊNH GIÁ TƯƠNG LAI 2026-2030, ĐỊNH GIÁ NGƯỢC &amp; STRESS TEST 3 LỚP (${svgEsc(F.symbol)})</text>`;
      out += `<text x="28" y="60" fill="${T.muted}" font-size="13.5">Trên: Quỹ đạo từ Đáy 52W (${svgEsc(fmtCurVal(F.w52Low, F.currency))}) -&gt; Thị giá (${svgEsc(fmtCurVal(F.curPrice, F.currency))}) -&gt; Đích 2027-2030 | Giữa: Thác Stress Test 3 lớp | Dưới: Tóm tắt 4 kịch bản</text>`;

      // Panel 1: Full-width Trajectory
      const tx = 28, ty = 80, tw = 1024, th = 342;
      out += `<rect x="${tx}" y="${ty}" width="${tw}" height="${th}" rx="10" fill="${T.subtle}" stroke="${T.border}"/>`;
      out += `<text x="${tx + 20}" y="${ty + 28}" fill="${T.fg}" font-size="15.5" font-weight="800">1. Quỹ đạo 52W -&gt; Thị giá Hiện tại -&gt; Vùng Đích 2027-2030</text>`;

      const pricesAll = [F.w52Low, F.curPrice, F.ev12m, F.pBear12m, F.pBase12m, F.pBase30, F.pBull30, F.stressFloor].filter(v => isFinite(v) && v > 0);
      const minP = Math.max(0, Math.min(...pricesAll) * 0.85);
      const maxP = Math.max(...pricesAll) * 1.12;
      const py = p => ty + 66 + (th - 112) * (1 - (Math.max(minP, Math.min(maxP, p)) - minP) / Math.max(0.01, maxP - minP));

      const pts = [
        { x: tx + 105, p: F.w52Low, lbl: "Đáy 52W", col: T.muted, desc: "Mức giá thấp nhất trong 52 tuần gần nhất, làm điểm tham chiếu vùng hỗ trợ lịch sử." },
        { x: tx + 285, p: (F.w52Low + F.curPrice) / 2, lbl: "Tích lũy", col: T.c4, desc: "Vùng cân bằng trung bình giữa đáy 52 tuần và thị giá hiện tại." },
        { x: tx + 470, p: F.curPrice, lbl: "Hiện tại", col: T.c1, desc: "Thị giá tham chiếu hiện tại trên sàn giao dịch để đo biên an toàn và tỷ suất sinh lời." }
      ];
      const splitX = tx + 470;
      for (let i = 0; i < pts.length - 1; i++) {
        out += `<line x1="${pts[i].x}" y1="${py(pts[i].p)}" x2="${pts[i + 1].x}" y2="${py(pts[i + 1].p)}" stroke="${T.c1}" stroke-width="3.2"/>`;
      }
      pts.forEach((pt, idx) => {
        const yPt = py(pt.p);
        const valS = fmtCurVal(pt.p, F.currency);
        const deltaS = idx < 2 ? pctVsCur(pt.p) : "Điểm neo hiện tại";
        out += `<g class="interactive-node fv-item" data-fv-title="${svgEsc(pt.lbl)}" data-fv-val="${svgEsc(valS + ' (' + deltaS + ')')}" data-fv-detail="${svgEsc(pt.desc)}">`;
        out += `<circle cx="${pt.x}" cy="${yPt}" r="18" fill="transparent"/>`;
        out += `<circle cx="${pt.x}" cy="${yPt}" r="7.5" fill="${pt.col}" stroke="${T.bg}" stroke-width="2"/>`;
        out += `<text x="${pt.x}" y="${yPt - 14}" text-anchor="middle" fill="${pt.col}" font-size="13.5" font-weight="800">${svgEsc(pt.lbl)}</text>`;
        out += `<text x="${pt.x}" y="${yPt + 24}" text-anchor="middle" fill="${T.fg}" font-size="12.5" font-weight="700">${svgEsc(valS)}</text>`;
        out += `</g>`;
      });

      out += `<line x1="${splitX}" y1="${ty + 42}" x2="${splitX}" y2="${ty + th - 18}" stroke="${T.muted}" stroke-dasharray="5,5" stroke-width="1.5"/>`;
      const endX = tx + tw - 318;
      let targets = [
        { p: F.pBull30, name: "Bull 2030", col: T.c2, detail: "Kịch bản tích cực đến cuối năm 2030: tăng trưởng vượt trội và mở rộng bội số định giá. Tỷ suất hàm ý: " + cagr4(F.pBull30) + "." },
        { p: F.pBase30, name: "Base 2030", col: T.c1, detail: "Kịch bản cơ sở đến cuối năm 2030 theo mô hình DCF/EPS bình thường hóa. Tỷ suất hàm ý: " + cagr4(F.pBase30) + "." },
        { p: F.ev12m, name: "EV 12T", col: T.c4, detail: "Giá trị kỳ vọng gia quyền 12 tháng tới từ 3 kịch bản Bear / Base / Bull theo xác suất trọng số." },
        { p: F.pBear12m, name: "Bear 12T", col: T.c3, detail: "Kịch bản thận trọng 12 tháng tới khi tăng trưởng chững lại hoặc biên lợi nhuận bị nén." },
        { p: F.stressFloor, name: "Stress T3", col: T.neg, detail: "Vùng sàn kiểm tra sức chịu đựng Tầng 3 (sốc vĩ mô, nén mạnh biên EBIT và bội số P/E phòng thủ)." }
      ].sort((a, b) => py(a.p) - py(b.p));

      const minY = ty + 48, maxY = ty + th - 48;
      for (let i = 0; i < targets.length; i++) {
        let yRaw = Math.max(minY, Math.min(maxY, py(targets[i].p) - 18));
        if (i > 0 && yRaw < targets[i - 1].pillY + 46) yRaw = targets[i - 1].pillY + 46;
        targets[i].pillY = yRaw;
      }
      for (let i = targets.length - 1; i >= 0; i--) {
        if (i === targets.length - 1 && targets[i].pillY > maxY) targets[i].pillY = maxY;
        if (i < targets.length - 1 && targets[i].pillY > targets[i + 1].pillY - 46) targets[i].pillY = targets[i + 1].pillY - 46;
      }

      targets.forEach(tg => {
        const yEnd = tg.pillY + 18;
        const pStr = fmtCurVal(tg.p, F.currency);
        const pctS = pctVsCur(tg.p);
        const fullLbl = `${tg.name}: ${pStr} (${pctS})`;
        out += `<g class="interactive-node fv-item fv-target" data-fv-title="${svgEsc(tg.name)}" data-fv-val="${svgEsc(pStr + ' (' + pctS + ' vs hiện tại)')}" data-fv-detail="${svgEsc(tg.detail)}">`;
        out += `<line x1="${splitX}" y1="${py(F.curPrice)}" x2="${endX}" y2="${yEnd}" stroke="${tg.col}" stroke-width="2.4" stroke-dasharray="6,4"/>`;
        out += `<circle cx="${endX}" cy="${yEnd}" r="5" fill="${tg.col}"/>`;
        out += `<rect x="${endX + 8}" y="${tg.pillY}" width="294" height="36" rx="7" fill="${tg.col}"/>`;
        out += `<text x="${endX + 20}" y="${tg.pillY + 23}" fill="#ffffff" font-size="13.5" font-weight="800">${svgEsc(fullLbl)}</text>`;
        out += `</g>`;
      });

      // Panel 2: Full-width 3-Layer Stress Test Waterfall
      const sx = 28, sy = 438, sw = 1024, sh = 328;
      out += `<rect x="${sx}" y="${sy}" width="${sw}" height="${sh}" rx="10" fill="${T.subtle}" stroke="${T.border}"/>`;
      out += `<text x="${sx + 20}" y="${sy + 28}" fill="${T.fg}" font-size="15.5" font-weight="800">${svgEsc(F.stressTitle)}</text>`;

      const baseS = sy + sh - 56;
      const plotH = 190;
      const maxBar = Math.max(0.01, ...F.stressSteps.map(st => Math.max(st.v0, st.v1)));
      const scS = plotH / maxBar;
      for (let g = 1; g <= 3; g++) {
        const gy = baseS - (plotH * g) / 3;
        out += `<line x1="${sx + 48}" y1="${gy}" x2="${sx + sw - 36}" y2="${gy}" stroke="${T.border}" stroke-dasharray="3,4" stroke-width="1"/>`;
      }
      out += `<line x1="${sx + 48}" y1="${baseS}" x2="${sx + sw - 36}" y2="${baseS}" stroke="${T.muted}" stroke-width="1.4"/>`;

      const barW = 116;
      const colStep = 192;
      const startBx = sx + 70;
      F.stressSteps.forEach((st, i) => {
        const bx = startBx + i * colStep;
        const top = baseS - Math.max(st.v0, st.v1) * scS;
        const h = Math.max(14, Math.abs(st.v1 - st.v0) * scS);
        const col = st.kind === "pos" ? T.c2 : (st.kind === "neg" ? T.neg : (st.kind === "warn" ? T.c3 : T.c1));
        if (i < F.stressSteps.length - 1) {
          const nextY = baseS - st.v1 * scS;
          out += `<line x1="${bx + barW}" y1="${nextY}" x2="${bx + colStep}" y2="${nextY}" stroke="${T.muted}" stroke-dasharray="4,4" stroke-width="1.3"/>`;
        }
        const detail = `${st.label} (${st.sub}): Tác động ${st.valStr} trong thác kiểm tra sức chịu đựng 3 lớp từ mức cơ sở xuống mức EPS sạch phòng thủ.`;
        out += `<g class="interactive-node fv-item" data-fv-title="${svgEsc('Stress Test: ' + st.label)}" data-fv-val="${svgEsc(st.valStr + ' | ' + st.sub)}" data-fv-detail="${svgEsc(detail)}">`;
        out += `<rect x="${bx - 14}" y="${top - 24}" width="${barW + 28}" height="${h + 74}" fill="transparent"/>`;
        out += `<rect x="${bx}" y="${top}" width="${barW}" height="${h}" rx="6" fill="${col}"/>`;
        out += `<text x="${bx + barW / 2}" y="${top - 9}" text-anchor="middle" fill="${col}" font-size="15" font-weight="800">${svgEsc(st.valStr)}</text>`;
        out += `<text x="${bx + barW / 2}" y="${baseS + 20}" text-anchor="middle" fill="${T.fg}" font-size="13.5" font-weight="700">${svgEsc(st.label)}</text>`;
        out += `<text x="${bx + barW / 2}" y="${baseS + 39}" text-anchor="middle" fill="${T.muted}" font-size="12.5">${svgEsc(st.sub)}</text>`;
        out += `</g>`;
      });

      // Bottom 4 KPI cards in spacious 2x2 grid
      const kpiStartY = 782;
      (F.bottomKpis || []).forEach((c, i) => {
        const row = Math.floor(i / 2);
        const colIdx = i % 2;
        const cx = 28 + colIdx * 520;
        const cy = kpiStartY + row * 90;
        const col = c.tone === "pos" ? T.c2 : (c.tone === "neg" ? T.neg : (c.tone === "warn" ? T.c3 : T.c1));
        out += `<g class="interactive-node fv-item" data-fv-title="${svgEsc(c.k)}" data-fv-val="${svgEsc(c.v)}" data-fv-detail="${svgEsc(c.s)}">`;
        out += `<rect x="${cx}" y="${cy}" width="504" height="78" rx="9" fill="${T.subtle}" stroke="${T.border}"/>`;
        out += `<text x="${cx + 18}" y="${cy + 23}" fill="${T.muted}" font-size="13" font-weight="700">${svgEsc(c.k)}</text>`;
        out += `<text x="${cx + 18}" y="${cy + 50}" fill="${col}" font-size="21" font-weight="800">${svgEsc(c.v)}</text>`;
        out += `<text x="${cx + 18}" y="${cy + 69}" fill="${T.muted}" font-size="12.5">${svgEsc(c.s)}</text>`;
        out += `</g>`;
      });

      const wrap = document.getElementById(wrapId);
      if (!wrap) return;

      const bannerStyle = `margin-bottom:10px;padding:10px 14px;border-radius:8px;border:1px solid ${T.border};background:${T.subtle};color:${T.fg};font-size:13px;line-height:1.45;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;`;
      const bannerHtml = `<div id="${wrapId}-livebar" class="fv-live-bar" style="${bannerStyle}"><span>Di chuột hoặc nhấp vào từng kịch bản, cột Stress Test hoặc thẻ bên dưới để xem giải thích chi tiết.</span><span style="color:${T.muted};font-size:12px;font-weight:600;">Phóng to 2x (1080x968)</span></div>`;
      wrap.innerHTML = bannerHtml + svgWrap(svgId, W, H, out, T);

      let richTip = document.getElementById("fv-rich-tip");
      if (!richTip) {
        richTip = document.createElement("div");
        richTip.id = "fv-rich-tip";
        richTip.style.cssText = "position:fixed;z-index:9999;pointer-events:none;display:none;max-width:390px;background:#0f172a;color:#f8fafc;border:1px solid #38bdf8;border-radius:10px;padding:11px 14px;font-size:13px;line-height:1.45;box-shadow:0 12px 28px rgba(0,0,0,0.55);";
        document.body.appendChild(richTip);
      }
      const liveBar = document.getElementById(wrapId + "-livebar");
      const allTargets = wrap.querySelectorAll(".fv-target");
      wrap.querySelectorAll(".fv-item").forEach(item => {
        const showInfo = ev => {
          const title = item.getAttribute("data-fv-title") || "";
          const val = item.getAttribute("data-fv-val") || "";
          const detail = item.getAttribute("data-fv-detail") || "";
          if (liveBar) {
            liveBar.innerHTML = `<span><strong style="color:${T.c1};">${svgEsc(title)}:</strong> <strong>${svgEsc(val)}</strong> - ${svgEsc(detail)}</span>`;
          }
          if (item.classList.contains("fv-target")) {
            allTargets.forEach(t => { t.style.opacity = (t === item) ? "1" : "0.25"; });
          }
          if (ev) {
            richTip.innerHTML = `<div style="font-weight:800;color:#38bdf8;margin-bottom:3px;">${svgEsc(title)}</div><div style="font-weight:700;font-size:14px;margin-bottom:4px;">${svgEsc(val)}</div><div style="color:#cbd5e1;font-size:12.5px;">${svgEsc(detail)}</div>`;
            richTip.style.display = "block";
            richTip.style.left = Math.min(window.innerWidth - 405, ev.clientX + 16) + "px";
            richTip.style.top = Math.min(window.innerHeight - 135, ev.clientY + 16) + "px";
          }
        };
        item.addEventListener("mouseenter", showInfo);
        item.addEventListener("mousemove", showInfo);
        item.addEventListener("click", ev => { ev.stopPropagation(); showInfo(null); });
        item.addEventListener("mouseleave", () => {
          richTip.style.display = "none";
          allTargets.forEach(t => { t.style.opacity = "1"; });
        });
      });
    }
"""
