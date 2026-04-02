"""Insights dashboard component."""
import streamlit as st
from insights.report import generate_report
from insights.engine import run_insights


DASHBOARD_CSS = """
<style>
.kpi-card {
    background: var(--bg-card, #ffffff);
    border-radius: 14px;
    padding: 1.2rem 1.5rem;
    border-top: 4px solid;
    box-shadow: var(--shadow-card-lg, 0 2px 12px rgba(0,0,0,0.06));
    text-align: center;
}
.kpi-card.orange { border-color: #ff5931; }
.kpi-card.red    { border-color: #ff433c; }
.kpi-card.blue   { border-color: #5aa8d0; background: var(--bg-kpi-blue, #d9f1ff); }
.kpi-card.pink   { border-color: #c07abb; background: var(--bg-kpi-pink, #f4dff6); }
.kpi-card.purple { border-color: #9070cc; background: var(--bg-kpi-purple, #e5dcff); }

.kpi-card .kpi-number {
    font-size: 2.2rem;
    font-weight: 700;
    color: var(--rappi-orange, #ff5931);
    line-height: 1;
}
.kpi-card .kpi-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted, #888888);
    margin-top: 0.3rem;
}
.report-container {
    background: var(--bg-card, #ffffff);
    border-radius: 16px;
    padding: 2rem;
    margin-top: 1rem;
    box-shadow: var(--shadow-card-lg, 0 2px 12px rgba(0,0,0,0.06));
    border: 1px solid var(--border-soft, #f5e5ce);
    color: var(--text-primary, #333333);
}
.info-banner {
    background: linear-gradient(90deg, var(--bg-kpi-blue, #d9f1ff) 0%, var(--bg-kpi-pink, #f4dff6) 100%);
    border-radius: 12px;
    padding: 1rem 1.5rem;
    border-left: 4px solid var(--rappi-orange, #ff5931);
    color: var(--text-primary, #333333);
    font-size: 0.9rem;
}
</style>
"""

KPI_COLORS = ["orange", "red", "blue", "pink", "purple"]
KPI_ICONS  = ["⚡", "📉", "🏆", "🔗", "🚀"]
KPI_KEYS   = ["anomalies", "trends", "benchmarks", "correlations", "opportunities"]
KPI_LABELS = ["Anomalías", "Tendencias", "Benchmarks", "Correlaciones", "Oportunidades"]


def render_dashboard():
    st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)
    st.subheader("Reporte Ejecutivo de Operaciones")

    # Top bar
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown(
            '<div class="info-banner">'
            "El reporte analiza <strong>anomalías</strong>, <strong>tendencias</strong>, "
            "<strong>benchmarking</strong>, <strong>correlaciones</strong> y <strong>oportunidades</strong> "
            "en tiempo real sobre la base de datos operacional."
            "</div>",
            unsafe_allow_html=True,
        )
    with col2:
        generate_btn = st.button("⚙️ Generar Reporte", type="primary", use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if generate_btn or "insights_report" not in st.session_state:
        with st.spinner("Ejecutando motor de insights..."):
            try:
                insights = run_insights()
                report_md = generate_report(insights)
                st.session_state.insights_report = report_md
                st.session_state.insights_data = insights
            except Exception as e:
                st.error(f"Error generando reporte: {e}")
                return

    if "insights_report" not in st.session_state:
        return

    data = st.session_state.insights_data

    # KPI cards
    cols = st.columns(5)
    for i, col in enumerate(cols):
        key   = KPI_KEYS[i]
        color = KPI_COLORS[i]
        icon  = KPI_ICONS[i]
        label = KPI_LABELS[i]
        count = len(data.get(key, []))
        col.markdown(
            f'<div class="kpi-card {color}">'
            f'<div class="kpi-number">{icon} {count}</div>'
            f'<div class="kpi-label">{label}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Download + report
    st.download_button(
        label="⬇️ Descargar Reporte (Markdown)",
        data=st.session_state.insights_report,
        file_name="rappi_ops_report.md",
        mime="text/markdown",
    )

    st.markdown('<div class="report-container">', unsafe_allow_html=True)
    st.markdown(st.session_state.insights_report)
    st.markdown("</div>", unsafe_allow_html=True)
