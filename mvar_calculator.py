import math
import streamlit as st
import plotly.graph_objects as go


def render_mvar_calculator():
    st.set_page_config(
        page_title="Kalkulator Segitiga Daya (MVAr)",
        page_icon="⚡",
        layout="wide",
    )

    st.title("⚡ Kalkulator Segitiga Daya (MVAr)")
    st.caption("Perhitungan Daya Reaktif (MVAr), Daya Semu (MVA), & Sisa Kapasitas Trafo Daya")
    st.divider()

    # --- INPUT PARAMETER ---
    col_input, col_result = st.columns([1, 1.3], gap="large")

    with col_input:
        st.subheader("1. Parameter Operasi")

        c1, c2 = st.columns(2)
        with c1:
            s_nom = st.number_input(
                "Kapasitas Trafo (MVA)",
                min_value=1.0,
                max_value=500.0,
                value=30.0,
                step=5.0,
            )
        with c2:
            v_kv = st.number_input(
                "Tegangan Operasi (kV)",
                min_value=1.0,
                max_value=500.0,
                value=150.0,
                step=0.5,
            )

        p_mw = st.number_input(
            "Daya Aktif / Beban (MW)",
            min_value=0.0,
            max_value=500.0,
            value=20.0,
            step=0.5,
        )

        metode = st.radio(
            "Parameter Tambahan yang Diketahui:",
            options=["Arus Sisi Tegangan Tinggi (Ampere)", "Power Factor (cos φ)"],
            horizontal=False,
        )

        s_mva = 0.0
        q_mvar = 0.0
        pf = 1.0
        i_amp = 0.0
        sifat_beban = "Induktif (Lagging)"
        valid = True
        error_msg = ""

        if metode == "Arus Sisi Tegangan Tinggi (Ampere)":
            i_amp = st.number_input(
                "Arus Terukur (Ampere)",
                min_value=0.0,
                max_value=5000.0,
                value=85.0,
                step=1.0,
            )
            sifat_beban = st.selectbox(
                "Sifat Beban / Arah MVAr:",
                ["Induktif (Lagging / +MVAr)", "Kapasitif (Leading / -MVAr)"],
            )

            # Hitung S aktual
            s_mva = (math.sqrt(3) * v_kv * i_amp) / 1000.0

            if s_mva < p_mw:
                valid = False
                error_msg = (
                    f"Nilai Daya Semu terukur ({s_mva:.2f} MVA) lebih kecil dari "
                    f"Daya Aktif ({p_mw:.2f} MW). Periksa kembali input Arus atau MW."
                )
            else:
                q_mvar = math.sqrt(max(0.0, s_mva**2 - p_mw**2))
                pf = (p_mw / s_mva) if s_mva > 0 else 1.0
                if "Leading" in sifat_beban:
                    q_mvar = -q_mvar

        else:
            c_pf1, c_pf2 = st.columns([1.2, 1])
            with c_pf1:
                pf = st.number_input(
                    "Power Factor (cos φ)",
                    min_value=0.01,
                    max_value=1.00,
                    value=0.90,
                    step=0.01,
                    format="%.2f",
                )
            with c_pf2:
                sifat_beban = st.selectbox(
                    "Sifat Beban:",
                    ["Lagging (+MVAr)", "Leading (-MVAr)"],
                )

            s_mva = p_mw / pf if pf > 0 else 0.0
            q_mvar = p_mw * math.tan(math.acos(pf))
            i_amp = (s_mva * 1000.0) / (math.sqrt(3) * v_kv) if v_kv > 0 else 0.0

            if "Leading" in sifat_beban:
                q_mvar = -q_mvar

    # --- HASIL & VISUALISASI ---
    with col_result:
        st.subheader("2. Hasil Perhitungan & Status Trafo")

        if not valid:
            st.error(f"⚠️ **Input Tidak Valid:** {error_msg}")
            return

        # Batas maksimal MVAr sebelum overload MVA nominal
        if p_mw <= s_nom:
            q_max = math.sqrt(s_nom**2 - p_mw**2)
            sisa_q = q_max - abs(q_mvar)
        else:
            q_max = 0.0
            sisa_q = -abs(q_mvar)

        persen_beban = (s_mva / s_nom) * 100.0 if s_nom > 0 else 0.0
        sudut_phi = math.degrees(math.acos(min(1.0, max(-1.0, pf))))

        # Metrics Utama
        m1, m2, m3 = st.columns(3)
        m1.metric("Daya Reaktif (Q)", f"{q_mvar:.2f} MVAr")
        m2.metric("Daya Semu Aktual (S)", f"{s_mva:.2f} MVA", f"{persen_beban:.1f}% Kapasitas")
        m3.metric("Batas Maks MVAr", f"±{q_max:.2f} MVAr", f"Sisa: {sisa_q:.2f} MVAr")

        # Detail Sekunder
        d1, d2, d3 = st.columns(3)
        d1.metric("Power Factor (cos φ)", f"{pf:.3f}")
        d2.metric("Sudut Fasa (φ)", f"{sudut_phi:.1f}°")
        d3.metric("Arus Estimasi/Terukur", f"{i_amp:.1f} A")

        # Indikator Peringatan Pembebanan
        if persen_beban > 100.0:
            st.error(
                f"🚨 **OVERLOAD TRAFO!** Beban aktual **{s_mva:.2f} MVA** ({persen_beban:.1f}%) "
                f"melebihi kapasitas nominal **{s_nom:.0f} MVA**."
            )
        elif persen_beban >= 85.0:
            st.warning(
                f"⚠️ **BEBAN TINGGI:** Pembebanan trafo mencapai **{persen_beban:.1f}%**. "
                f"Sisa margin daya reaktif hanya **{max(0.0, sisa_q):.2f} MVAr**."
            )
        else:
            st.success(
                f"✅ **OPERASI NORMAL:** Pembebanan trafo **{persen_beban:.1f}%** "
                f"(Margin aman tersisa **{sisa_q:.2f} MVAr** sebelum mencapai {s_nom:.0f} MVA)."
            )

        # --- VISUALISASI SEGITIGA DAYA ---
        fig = go.Figure()

        # Vektor P (MW)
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

        # Vektor Q (MVAr)
        fig.add_trace(
            go.Scatter(
                x=[p_mw, p_mw],
                y=[0, q_mvar],
                mode="lines+markers+text",
                name=f"Q = {q_mvar:.2f} MVAr",
                text=["", f"Q = {q_mvar:.2f} MVAr"],
                textposition="middle right",
                line=dict(color="#F59E0B", width=4),
            )
        )

        # Vektor S (MVA)
        fig.add_trace(
            go.Scatter(
                x=[0, p_mw],
                y=[0, q_mvar],
                mode="lines+markers+text",
                name=f"S = {s_mva:.2f} MVA",
                text=["", f"S = {s_mva:.2f} MVA"],
                textposition="top left" if q_mvar >= 0 else "bottom left",
                line=dict(color="#EF4444", width=4, dash="dash"),
            )
        )

        max_axis = max(s_nom, s_mva, p_mw, abs(q_mvar), 10.0) * 1.2
        y_range = [-max_axis * 0.25, max_axis] if q_mvar >= 0 else [-max_axis, max_axis * 0.25]

        fig.update_layout(
            title="Diagram Segitiga Daya Real-Time",
            xaxis_title="Daya Aktif P (MW)",
            yaxis_title="Daya Reaktif Q (MVAr)",
            xaxis=dict(range=[-max_axis * 0.1, max_axis], zeroline=True),
            yaxis=dict(range=y_range, zeroline=True),
            height=340,
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )

        st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    render_mvar_calculator()
