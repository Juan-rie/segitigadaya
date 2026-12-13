import math
import plotly.graph_objects as go
import streamlit as st

DEFAULT_V_KV = 150.0
DEFAULT_I_AMP = 20.0
DEFAULT_PF = 0.85
DEFAULT_S_NOM = 30.0
DEFAULT_S_MVA = round((math.sqrt(3) * DEFAULT_V_KV * DEFAULT_I_AMP) / 1000.0, 2)  # ~5.20 MVA
DEFAULT_P_MW = round(DEFAULT_S_MVA * DEFAULT_PF, 2)  # ~4.42 MW
DEFAULT_Q_MVAR = round(math.sqrt(max(0.0, DEFAULT_S_MVA**2 - DEFAULT_P_MW**2)), 2)  # ~2.74 MVAr


def _calc_from_pf(p_mw: float, pf: float, q_sign: int) -> tuple[float, float]:
    """Menghitung (s_mva, q_mvar) dari P (MW, bisa +/-), Power Factor, dan tanda Q (+1 / -1)."""
    pf_clamped = min(1.0, max(0.0001, pf))
    p_mag = abs(p_mw)
    s_mva = p_mag / pf_clamped
    q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
    q_mvar = q_mag if q_sign >= 0 else -q_mag
    return s_mva, q_mvar


def _q_sign_from_scada(pilihan_q: str) -> int:
    return 1 if pilihan_q.startswith("Positif") else -1


def render_mvar_calculator():
    st.set_page_config(
        page_title="Kalkulator Segitiga Daya",
        page_icon="⚡",
        layout="wide",
    )

    st.title("⚡ Kalkulator Segitiga Daya")
    st.caption("Kalkulator 3-Fasa (Konvensi Tanda SCADA): MW, MVAr, MVA, Arus (A), & Tegangan (kV)")
    st.divider()

    col_input, col_result = st.columns([1, 1.3], gap="large")

    p_mw = DEFAULT_P_MW
    q_mvar = DEFAULT_Q_MVAR
    s_mva = DEFAULT_S_MVA
    i_amp = DEFAULT_I_AMP
    v_kv = DEFAULT_V_KV
    pf = DEFAULT_PF
    s_nom = DEFAULT_S_NOM
    valid = True
    error_msg = ""

    scada_q_options = ["Positif (+MVAr)", "Negatif (-MVAr)"]

    with col_input:
        st.subheader("1. Target & Parameter Input")

        target = st.selectbox(
            "Parameter Target Perhitungan",
            options=[
                "MVAr (Daya Reaktif)",
                "MW (Daya Aktif)",
                "MVA (Daya Semu)",
                "Arus (Ampere)",
                "Tegangan (kV)",
            ],
        )

        s_nom = st.number_input(
            "Kapasitas Nominal Trafo (MVA)",
            min_value=1.0,
            max_value=1000.0,
            value=DEFAULT_S_NOM,
            step=5.0,
        )

        st.markdown("---")

        # =========================================================
        # 1. MENCARI MVAR
        # =========================================================
        if target == "MVAr (Daya Reaktif)":
            c1, c2 = st.columns(2)
            with c1:
                p_mw = st.number_input(
                    "Daya Aktif P (MW) [SCADA +/-]",
                    min_value=-1000.0,
                    max_value=1000.0,
                    value=DEFAULT_P_MW,
                    step=0.1,
                )
            with c2:
                v_kv = st.number_input(
                    "Tegangan V (kV)",
                    min_value=0.1,
                    max_value=1000.0,
                    value=DEFAULT_V_KV,
                    step=0.5,
                )

            mode_q = st.radio(
                "Parameter Tambahan:",
                ["Arus Terukur (A)", "Power Factor (cos φ)"],
                horizontal=True,
            )

            p_mag = abs(p_mw)

            if mode_q == "Arus Terukur (A)":
                c3, c4 = st.columns(2)
                with c3:
                    i_amp = st.number_input(
                        "Arus I (Ampere)",
                        min_value=0.0,
                        max_value=10000.0,
                        value=DEFAULT_I_AMP,
                        step=1.0,
                    )
                with c4:
                    arah_q = st.selectbox("Tanda MVAr (SCADA):", scada_q_options)

                s_mva = (math.sqrt(3) * v_kv * i_amp) / 1000.0
                if s_mva < p_mag:
                    valid = False
                    error_msg = (
                        f"S terukur ({s_mva:.2f} MVA) < |P| ({p_mag:.2f} MW). "
                        f"Periksa kembali nilai Arus atau MW di SCADA."
                    )
                else:
                    q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                    q_mvar = q_mag * _q_sign_from_scada(arah_q)
                    pf = (p_mag / s_mva) if s_mva > 0 else 1.0
            else:
                c3, c4 = st.columns(2)
                with c3:
                    pf = st.number_input(
                        "Power Factor (cos φ)",
                        min_value=0.01,
                        max_value=1.00,
                        value=DEFAULT_PF,
                        step=0.01,
                        format="%.2f",
                    )
                with c4:
                    arah_q = st.selectbox("Tanda MVAr (SCADA):", scada_q_options)

                s_mva, q_mvar = _calc_from_pf(p_mw, pf, _q_sign_from_scada(arah_q))
                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)

        # =========================================================
        # 2. MENCARI MW
        # =========================================================
        elif target == "MW (Daya Aktif)":
            mode_p = st.radio(
                "Metode Perhitungan MW:",
                ["Dari MVA & MVAr", "Dari MVA & Power Factor (cos φ)", "Dari Tegangan, Arus & cos φ"],
            )

            if mode_p == "Dari MVA & MVAr":
                c1, c2 = st.columns(2)
                with c1:
                    s_mva = st.number_input("Daya Semu S (MVA)", min_value=0.0, max_value=1000.0, value=DEFAULT_S_MVA, step=0.1)
                with c2:
                    q_mvar = st.number_input("Daya Reaktif Q (MVAr) [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_Q_MVAR, step=0.1)
                c3, c4 = st.columns(2)
                with c3:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                with c4:
                    arah_p = st.selectbox("Tanda MW (SCADA):", ["Positif (+MW)", "Negatif (-MW)"])

                if abs(q_mvar) > s_mva:
                    valid = False
                    error_msg = f"|Q| ({abs(q_mvar):.2f} MVAr) tidak boleh melebihi S ({s_mva:.2f} MVA)."
                else:
                    p_mag = math.sqrt(max(0.0, s_mva**2 - q_mvar**2))
                    p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                    pf = (p_mag / s_mva) if s_mva > 0 else 1.0
                    i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)

            elif mode_p == "Dari MVA & Power Factor (cos φ)":
                c1, c2 = st.columns(2)
                with c1:
                    s_mva = st.number_input("Daya Semu S (MVA)", min_value=0.0, max_value=1000.0, value=DEFAULT_S_MVA, step=0.1)
                with c2:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                c3, c4, c5 = st.columns(3)
                with c3:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                with c4:
                    arah_p = st.selectbox("Tanda MW:", ["Positif (+MW)", "Negatif (-MW)"])
                with c5:
                    arah_q = st.selectbox("Tanda MVAr:", scada_q_options)

                p_mag = s_mva * pf
                p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                q_mvar = q_mag * _q_sign_from_scada(arah_q)
                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)

            else:
                c1, c2 = st.columns(2)
                with c1:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                with c2:
                    i_amp = st.number_input("Arus I (Ampere)", min_value=0.0, max_value=10000.0, value=DEFAULT_I_AMP, step=1.0)
                c3, c4, c5 = st.columns(3)
                with c3:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                with c4:
                    arah_p = st.selectbox("Tanda MW:", ["Positif (+MW)", "Negatif (-MW)"])
                with c5:
                    arah_q = st.selectbox("Tanda MVAr:", scada_q_options)

                s_mva = (math.sqrt(3) * v_kv * i_amp) / 1000.0
                p_mag = s_mva * pf
                p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                q_mvar = q_mag * _q_sign_from_scada(arah_q)

        # =========================================================
        # 3. MENCARI MVA
        # =========================================================
        elif target == "MVA (Daya Semu)":
            mode_s = st.radio(
                "Metode Perhitungan MVA:",
                ["Dari Tegangan & Arus (3-Fasa)", "Dari MW & MVAr", "Dari MW & Power Factor (cos φ)"],
            )

            if mode_s == "Dari Tegangan & Arus (3-Fasa)":
                c1, c2 = st.columns(2)
                with c1:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                with c2:
                    i_amp = st.number_input("Arus I (Ampere)", min_value=0.0, max_value=10000.0, value=DEFAULT_I_AMP, step=1.0)
                c3, c4, c5 = st.columns(3)
                with c3:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                with c4:
                    arah_p = st.selectbox("Tanda MW:", ["Positif (+MW)", "Negatif (-MW)"])
                with c5:
                    arah_q = st.selectbox("Tanda MVAr:", scada_q_options)

                s_mva = (math.sqrt(3) * v_kv * i_amp) / 1000.0
                p_mag = s_mva * pf
                p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                q_mvar = q_mag * _q_sign_from_scada(arah_q)

            elif mode_s == "Dari MW & MVAr":
                c1, c2 = st.columns(2)
                with c1:
                    p_mw = st.number_input("Daya Aktif P (MW) [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_P_MW, step=0.1)
                with c2:
                    q_mvar = st.number_input("Daya Reaktif Q (MVAr) [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_Q_MVAR, step=0.1)
                v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)

                s_mva = math.sqrt(p_mw**2 + q_mvar**2)
                pf = (abs(p_mw) / s_mva) if s_mva > 0 else 1.0
                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)

            else:
                c1, c2 = st.columns(2)
                with c1:
                    p_mw = st.number_input("Daya Aktif P (MW) [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_P_MW, step=0.1)
                with c2:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                c3, c4 = st.columns(2)
                with c3:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                with c4:
                    arah_q = st.selectbox("Tanda MVAr (SCADA):", scada_q_options)

                s_mva, q_mvar = _calc_from_pf(p_mw, pf, _q_sign_from_scada(arah_q))
                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)

        # =========================================================
        # 4. MENCARI ARUS (AMPERE)
        # =========================================================
        elif target == "Arus (Ampere)":
            mode_i = st.radio(
                "Metode Perhitungan Arus:",
                ["Dari MVA & Tegangan (kV)", "Dari MW, MVAr & Tegangan (kV)"],
            )

            if mode_i == "Dari MVA & Tegangan (kV)":
                c1, c2 = st.columns(2)
                with c1:
                    s_mva = st.number_input("Daya Semu S (MVA)", min_value=0.0, max_value=1000.0, value=DEFAULT_S_MVA, step=0.1)
                with c2:
                    v_kv = st.number_input("Tegangan V (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)
                c3, c4, c5 = st.columns(3)
                with c3:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                with c4:
                    arah_p = st.selectbox("Tanda MW:", ["Positif (+MW)", "Negatif (-MW)"])
                with c5:
                    arah_q = st.selectbox("Tanda MVAr:", scada_q_options)

                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)
                p_mag = s_mva * pf
                p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                q_mvar = q_mag * _q_sign_from_scada(arah_q)

            else:
                c1, c2, c3 = st.columns(3)
                with c1:
                    p_mw = st.number_input("MW [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_P_MW, step=0.1)
                with c2:
                    q_mvar = st.number_input("MVAr [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_Q_MVAR, step=0.1)
                with c3:
                    v_kv = st.number_input("Tegangan (kV)", min_value=0.1, max_value=1000.0, value=DEFAULT_V_KV, step=0.5)

                s_mva = math.sqrt(p_mw**2 + q_mvar**2)
                i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv)
                pf = (abs(p_mw) / s_mva) if s_mva > 0 else 1.0

        # =========================================================
        # 5. MENCARI TEGANGAN (kV)
        # =========================================================
        elif target == "Tegangan (kV)":
            mode_v = st.radio(
                "Metode Perhitungan Tegangan:",
                ["Dari MVA & Arus (A)", "Dari MW, MVAr & Arus (A)"],
            )

            if mode_v == "Dari MVA & Arus (A)":
                c1, c2 = st.columns(2)
                with c1:
                    s_mva = st.number_input("Daya Semu S (MVA)", min_value=0.0, max_value=1000.0, value=DEFAULT_S_MVA, step=0.1)
                with c2:
                    i_amp = st.number_input("Arus I (Ampere)", min_value=0.1, max_value=10000.0, value=DEFAULT_I_AMP, step=1.0)
                c3, c4, c5 = st.columns(3)
                with c3:
                    pf = st.number_input("Power Factor (cos φ)", min_value=0.01, max_value=1.00, value=DEFAULT_PF, step=0.01, format="%.2f")
                with c4:
                    arah_p = st.selectbox("Tanda MW:", ["Positif (+MW)", "Negatif (-MW)"])
                with c5:
                    arah_q = st.selectbox("Tanda MVAr:", scada_q_options)

                v_kv = (s_mva * 1000.0) / (math.sqrt(3) * i_amp)
                p_mag = s_mva * pf
                p_mw = p_mag if arah_p.startswith("Positif") else -p_mag
                q_mag = math.sqrt(max(0.0, s_mva**2 - p_mag**2))
                q_mvar = q_mag * _q_sign_from_scada(arah_q)

            else:
                c1, c2, c3 = st.columns(3)
                with c1:
                    p_mw = st.number_input("MW [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_P_MW, step=0.1)
                with c2:
                    q_mvar = st.number_input("MVAr [SCADA +/-]", min_value=-1000.0, max_value=1000.0, value=DEFAULT_Q_MVAR, step=0.1)
                with c3:
                    i_amp = st.number_input("Arus (A)", min_value=0.1, max_value=10000.0, value=DEFAULT_I_AMP, step=1.0)

                s_mva = math.sqrt(p_mw**2 + q_mvar**2)
                v_kv = (s_mva * 1000.0) / (math.sqrt(3) * i_amp)
                pf = (abs(p_mw) / s_mva) if s_mva > 0 else 1.0

    # =========================================================
    # OUTPUT & VISUALISASI
    # =========================================================
    with col_result:
        st.subheader(f"2. Hasil Perhitungan — Target: {target}")

        if not valid:
            st.error(f"⚠️ **Input Tidak Valid:** {error_msg}")
            return

        p_mag = abs(p_mw)
        q_mag = abs(q_mvar)

        sisa_mva = s_nom - s_mva
        q_max = math.sqrt(max(0.0, s_nom**2 - p_mag**2)) if p_mag <= s_nom else 0.0
        sisa_q = q_max - q_mag if p_mag <= s_nom else -q_mag

        persen_beban = (s_mva / s_nom) * 100.0 if s_nom > 0 else 0.0
        persen_margin_mva = (sisa_mva / s_nom) * 100.0 if s_nom > 0 else 0.0
        persen_margin_mvar = (sisa_q / q_max) * 100.0 if q_max > 0 else 0.0
        sudut_phi = math.degrees(math.acos(min(1.0, max(-1.0, pf))))

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("MW", f"{p_mw:.2f}", delta="Target" if "MW" in target else None)
        k2.metric("MVAr", f"{q_mvar:.2f}", delta="Target" if "MVAr" in target else None)
        k3.metric("MVA", f"{s_mva:.2f}", delta="Target" if "MVA" in target else f"{persen_beban:.1f}%")
        k4.metric("Arus (A)", f"{i_amp:.1f}", delta="Target" if "Arus" in target else None)
        k5.metric("Tegangan (kV)", f"{v_kv:.2f}", delta="Target" if "Tegangan" in target else None)

        st.markdown("")

        b1, b2, b3 = st.columns(3)
        b1.metric(
            "Sisa Margin MVA",
            f"{sisa_mva:.2f} MVA",
            delta=f"{persen_margin_mva:.1f}% dari {s_nom:.0f} MVA",
            delta_color="normal" if sisa_mva >= 0 else "inverse",
        )
        b2.metric(
            "Sisa Margin MVAr",
            f"{sisa_q:.2f} MVAr",
            delta=f"Batas: ±{q_max:.2f} MVAr",
            delta_color="normal" if sisa_q >= 0 else "inverse",
        )
        b3.metric(
            "Power Factor (cos φ)",
            f"{pf:.3f}",
            delta=f"Sudut φ: {sudut_phi:.1f}°",
            delta_color="off",
        )

        if sisa_mva < 0:
            st.error(
                f"🚨 **ALERT OVERLOAD MVA:** Beban **{s_mva:.2f} MVA** ({persen_beban:.1f}%) "
                f"melebihi kapasitas **{s_nom:.0f} MVA** — Sisa Margin MVA **{sisa_mva:.2f} MVA**."
            )
        elif persen_margin_mva <= 15.0:
            st.warning(
                f"⚠️ **ALERT MARGIN MVA MENIPIS:** Sisa Margin MVA hanya **{sisa_mva:.2f} MVA** "
                f"({persen_margin_mva:.1f}% dari kapasitas **{s_nom:.0f} MVA**)."
            )
        else:
            st.success(
                f"✅ **MARGIN MVA AMAN:** Sisa Margin MVA **{sisa_mva:.2f} MVA** "
                f"({persen_margin_mva:.1f}% tersisa dari kapasitas **{s_nom:.0f} MVA**)."
            )

        if sisa_q < 0:
            st.error(
                f"🚨 **ALERT MARGIN MVAR TERLAMPAUI:** |MVAr| **{q_mag:.2f} MVAr** "
                f"melebihi batas **±{q_max:.2f} MVAr** pada |MW| **{p_mag:.2f} MW** — Sisa Margin MVAr **{sisa_q:.2f} MVAr**."
            )
        elif q_max > 0 and persen_margin_mvar <= 15.0:
            st.warning(
                f"⚠️ **ALERT MARGIN MVAR MENIPIS:** Sisa Margin MVAr hanya **{sisa_q:.2f} MVAr** "
                f"({persen_margin_mvar:.1f}% dari batas **±{q_max:.2f} MVAr**)."
            )
        else:
            st.info(
                f"ℹ️ **MARGIN MVAR:** Sisa Margin MVAr **{sisa_q:.2f} MVAr** "
                f"(Batas aman reaktif saat ini: **±{q_max:.2f} MVAr**)."
            )

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=[0, p_mw],
                y=[0, 0],
                mode="lines+markers+text",
                name=f"P = {p_mw:.2f} MW",
                text=["", f"P = {p_mw:.2f} MW"],
                textposition="bottom center" if q_mvar >= 0 else "top center",
                line=dict(color="#00A2B9", width=4),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[p_mw, p_mw],
                y=[0, q_mvar],
                mode="lines+markers+text",
                name=f"Q = {q_mvar:.2f} MVAr",
                text=["", f"Q = {q_mvar:.2f} MVAr"],
                textposition="middle right" if p_mw >= 0 else "middle left",
                line=dict(color="#F59E0B", width=4),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[0, p_mw],
                y=[0, q_mvar],
                mode="lines+markers+text",
                name=f"S = {s_mva:.2f} MVA",
                text=["", f"S = {s_mva:.2f} MVA"],
                textposition="top left" if (p_mw >= 0 and q_mvar >= 0) else "bottom right",
                line=dict(color="#EF4444", width=4, dash="dash"),
            )
        )

        span = max(s_nom, s_mva, p_mag, q_mag, 10.0) * 1.2
        x_min = -span if p_mw < 0 else -span * 0.15
        x_max = span if p_mw >= 0 else span * 0.15
        y_min = -span if q_mvar < 0 else -span * 0.25
        y_max = span if q_mvar >= 0 else span * 0.25

        fig.update_layout(
            title="Diagram Segitiga Daya Real-Time (Tanda SCADA)",
            xaxis_title="Daya Aktif P (MW) [SCADA +/-]",
            yaxis_title="Daya Reaktif Q (MVAr) [SCADA +/-]",
            xaxis=dict(range=[x_min, x_max], zeroline=True),
            yaxis=dict(range=[y_min, y_max], zeroline=True),
            height=330,
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )

        st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    render_mvar_calculator()
