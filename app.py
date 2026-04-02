"""Streamlit entrypoint for Rappi Ops Intelligence."""
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import EXCEL_PATH, DB_PATH, GEMINI_MODEL
from data.etl import run_etl
from agent.cost_tracker import init_tracker, get_session

st.set_page_config(
    page_title="Rappi Ops Intelligence",
    page_icon="🟠",
    layout="wide",
)

RAPPI_CSS = """
<style>
/* ── Imports ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ══════════════════════════════════════════════════════════
   TOKEN PALETTE  (light mode — default)
   ══════════════════════════════════════════════════════════ */
:root {
    /* Brand — invariant */
    --rappi-orange:       #ff5931;
    --rappi-red:          #ff433c;
    --rappi-orange-light: #ff7a5c;

    /* Backgrounds */
    --bg-app:             #fff0dd;
    --bg-card:            #ffffff;
    --bg-card-alt:        #fffaf5;
    --bg-user-msg:        #f5e5ce;
    --bg-assistant-msg:   #ffffff;
    --bg-expander:        #fffaf5;

    /* Accent fills */
    --bg-kpi-blue:        #d9f1ff;
    --bg-kpi-pink:        #f4dff6;
    --bg-kpi-purple:      #e5dcff;
    --bg-download-btn:    #e5dcff;
    --bg-download-hover:  #d0c4ff;

    /* Text */
    --text-primary:       #333333;
    --text-secondary:     #444444;
    --text-muted:         #888888;
    --text-heading:       #ff5931;
    --text-download-btn:  #4a3080;

    /* Borders */
    --border-soft:        #f5e5ce;

    /* Shadows */
    --shadow-card:        0 2px 8px rgba(0,0,0,0.05);
    --shadow-msg:         0 1px 8px rgba(0,0,0,0.06);
    --shadow-card-lg:     0 2px 12px rgba(0,0,0,0.06);

    /* Misc */
    --scrollbar-track:    #fff0dd;

    /* Cost sidebar */
    --cost-box-bg:        rgba(255,255,255,0.18);
    --cost-box-text:      #ffffff;
    --cost-box-sub:       rgba(255,255,255,0.72);
}

/* ══════════════════════════════════════════════════════════
   TOKEN OVERRIDES — DARK MODE
   Streamlit sets data-theme="dark" on .stApp.
   @media is the fallback for OS-level dark preference.
   ══════════════════════════════════════════════════════════ */
[data-theme="dark"],
@media (prefers-color-scheme: dark) {
    :root {
        --bg-app:             #1a1410;
        --bg-card:            #2a221c;
        --bg-card-alt:        #231d17;
        --bg-user-msg:        #3d2c20;
        --bg-assistant-msg:   #221c18;
        --bg-expander:        #231d17;

        --bg-kpi-blue:        #14202e;
        --bg-kpi-pink:        #261530;
        --bg-kpi-purple:      #1c1828;
        --bg-download-btn:    #26203a;
        --bg-download-hover:  #342c50;

        --text-primary:       #f0e8de;
        --text-secondary:     #d4c8b8;
        --text-muted:         #9a8878;
        --text-heading:       #ff7a5c;
        --text-download-btn:  #c4aef0;

        --border-soft:        #4a3828;

        --shadow-card:        0 2px 8px rgba(0,0,0,0.35);
        --shadow-msg:         0 1px 8px rgba(0,0,0,0.30);
        --shadow-card-lg:     0 2px 12px rgba(0,0,0,0.40);

        --scrollbar-track:    #1a1410;

        --cost-box-bg:        rgba(0,0,0,0.25);
        --cost-box-text:      #f0e8de;
        --cost-box-sub:       rgba(240,232,222,0.65);
    }
}

/* Streamlit dark-mode class (belt-and-suspenders) */
.stApp[data-theme="dark"] {
    --bg-app:             #1a1410;
    --bg-card:            #2a221c;
    --bg-card-alt:        #231d17;
    --bg-user-msg:        #3d2c20;
    --bg-assistant-msg:   #221c18;
    --bg-expander:        #231d17;
    --bg-kpi-blue:        #14202e;
    --bg-kpi-pink:        #261530;
    --bg-kpi-purple:      #1c1828;
    --bg-download-btn:    #26203a;
    --bg-download-hover:  #342c50;
    --text-primary:       #f0e8de;
    --text-secondary:     #d4c8b8;
    --text-muted:         #9a8878;
    --text-heading:       #ff7a5c;
    --text-download-btn:  #c4aef0;
    --border-soft:        #4a3828;
    --shadow-card:        0 2px 8px rgba(0,0,0,0.35);
    --shadow-msg:         0 1px 8px rgba(0,0,0,0.30);
    --shadow-card-lg:     0 2px 12px rgba(0,0,0,0.40);
    --scrollbar-track:    #1a1410;
    --cost-box-bg:        rgba(0,0,0,0.25);
    --cost-box-text:      #f0e8de;
    --cost-box-sub:       rgba(240,232,222,0.65);
}

/* ══════════════════════════════════════════════════════════
   GLOBAL
   ══════════════════════════════════════════════════════════ */
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: var(--bg-app) !important;
}

/* ── Sidebar ──────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #ff5931 0%, #ff433c 100%) !important;
}
[data-testid="stSidebar"] * {
    color: #ffffff !important;
}
[data-testid="stSidebar"] .stRadio label {
    font-weight: 500;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: rgba(255,255,255,0.78) !important;
    font-size: 0.8rem;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.3) !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] div[data-checked="true"] label {
    background-color: rgba(255,255,255,0.2);
    border-radius: 8px;
    padding: 4px 8px;
}

/* ── Top header bar ───────────────────────────────────────── */
.rappi-header {
    background: linear-gradient(90deg, #ff5931 0%, #ff433c 100%);
    padding: 1.2rem 2rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    display: flex;
    align-items: center;
    gap: 1rem;
    box-shadow: 0 4px 20px rgba(255, 89, 49, 0.3);
}
.rappi-header h1 {
    color: #ffffff !important;
    margin: 0 !important;
    font-size: 1.8rem !important;
    font-weight: 700 !important;
}
.rappi-header p {
    color: rgba(255,255,255,0.85) !important;
    margin: 0 !important;
    font-size: 0.9rem !important;
}
.rappi-logo { font-size: 2.2rem; }

/* ── Section titles ───────────────────────────────────────── */
h2, h3 {
    color: var(--text-heading) !important;
    font-weight: 700 !important;
}

/* ── Primary buttons ──────────────────────────────────────── */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"] {
    background: linear-gradient(90deg, #ff5931, #ff433c) !important;
    border: none !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
    padding: 0.5rem 1.5rem !important;
    box-shadow: 0 2px 10px rgba(255, 89, 49, 0.35) !important;
    transition: transform 0.15s, box-shadow 0.15s !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 16px rgba(255, 89, 49, 0.45) !important;
}

/* ── Secondary / suggestion buttons ──────────────────────── */
.stButton > button[kind="secondary"],
.stButton > button[data-testid="baseButton-secondary"] {
    background-color: var(--bg-card) !important;
    border: 1.5px solid var(--rappi-orange) !important;
    color: var(--rappi-orange) !important;
    font-weight: 500 !important;
    border-radius: 20px !important;
    padding: 0.3rem 1rem !important;
    transition: background 0.15s, color 0.15s !important;
}
.stButton > button[kind="secondary"]:hover {
    background-color: var(--rappi-orange) !important;
    color: #ffffff !important;
}

/* ── Chat messages ────────────────────────────────────────── */
[data-testid="stChatMessage"] {
    border-radius: 14px !important;
    margin-bottom: 0.75rem !important;
    padding: 0.75rem 1rem !important;
}
.stChatMessage:has([data-testid="chatAvatarIcon-user"]) {
    background-color: var(--bg-user-msg) !important;
    border-left: 4px solid var(--rappi-orange) !important;
}
.stChatMessage:has([data-testid="chatAvatarIcon-assistant"]) {
    background-color: var(--bg-assistant-msg) !important;
    border-left: 4px solid var(--rappi-red) !important;
    box-shadow: var(--shadow-msg) !important;
}

/* ── Chat input ───────────────────────────────────────────── */
[data-testid="stChatInput"] {
    border-color: var(--rappi-orange) !important;
    border-radius: 12px !important;
}
[data-testid="stChatInput"]:focus-within {
    box-shadow: 0 0 0 2px rgba(255, 89, 49, 0.25) !important;
}

/* ── Alerts ───────────────────────────────────────────────── */
[data-testid="stAlert"] {
    border-radius: 10px !important;
}

/* ── Metrics / KPI cards ──────────────────────────────────── */
[data-testid="stMetric"] {
    background-color: var(--bg-card) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
    border: 1px solid var(--border-soft) !important;
    box-shadow: var(--shadow-card) !important;
}
[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
[data-testid="stMetricValue"] {
    color: var(--rappi-orange) !important;
    font-size: 2rem !important;
    font-weight: 700 !important;
}

/* ── Expanders (SQL preview) ──────────────────────────────── */
[data-testid="stExpander"] {
    border: 1px solid var(--border-soft) !important;
    border-radius: 10px !important;
    background-color: var(--bg-expander) !important;
}
[data-testid="stExpander"] summary {
    color: var(--rappi-orange) !important;
    font-weight: 500 !important;
}

/* ── Code blocks ──────────────────────────────────────────── */
pre {
    background-color: #1e1e2e !important;
    border-radius: 10px !important;
    border-left: 4px solid var(--rappi-orange) !important;
}

/* ── Download button ──────────────────────────────────────── */
[data-testid="stDownloadButton"] button {
    background-color: var(--bg-download-btn) !important;
    color: var(--text-download-btn) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
}
[data-testid="stDownloadButton"] button:hover {
    background-color: var(--bg-download-hover) !important;
}

/* ── Spinner ──────────────────────────────────────────────── */
[data-testid="stSpinner"] {
    color: var(--rappi-orange) !important;
}

/* ── Dividers ─────────────────────────────────────────────── */
hr {
    border-color: var(--border-soft) !important;
}

/* ── Scrollbar ────────────────────────────────────────────── */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--scrollbar-track); }
::-webkit-scrollbar-thumb { background: var(--rappi-orange); border-radius: 3px; }

/* ── Cost metadata box (sidebar) ──────────────────────────── */
.cost-meta-box {
    background: var(--cost-box-bg);
    border-radius: 10px;
    padding: 0.8rem 1rem;
    margin-top: 0.5rem;
}
.cost-meta-box .cost-label {
    font-size: 0.7rem;
    opacity: 0.82;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--cost-box-sub);
}
.cost-meta-box .cost-value {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--cost-box-text);
}
.cost-meta-box .cost-sub {
    font-size: 0.72rem;
    color: var(--cost-box-sub);
}
.cost-stat {
    text-align: center;
}
.cost-stat .stat-num {
    font-size: 1.1rem;
    font-weight: 700;
    color: #ffffff;
}
.cost-stat .stat-lbl {
    font-size: 0.65rem;
    opacity: 0.8;
    color: rgba(255,255,255,0.8);
}
.cost-last {
    font-size: 0.68rem;
    opacity: 0.7;
    margin-top: 0.5rem;
    color: rgba(255,255,255,0.75);
}
</style>
"""


@st.cache_resource
def initialize_database():
    """Run ETL once per session."""
    if not DB_PATH.exists():
        run_etl()
    return True


def _render_cost_sidebar():
    """Show live cost/token metadata in the sidebar."""
    stats = get_session()
    st.divider()
    st.markdown("### 📡 Metadata de sesión")
    st.markdown(f"**Modelo:** `{GEMINI_MODEL}`")

    st.markdown(
        f"""
        <div class="cost-meta-box">
            <div class="cost-label">Costo acumulado</div>
            <div class="cost-value">${stats.total_cost_usd:.5f}</div>
            <div class="cost-sub">≈ USD {stats.total_cost_usd:.4f}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    col1.markdown(
        f'<div class="cost-stat">'
        f'<div class="stat-num">{stats.num_calls}</div>'
        f'<div class="stat-lbl">llamadas</div>'
        f"</div>",
        unsafe_allow_html=True,
    )
    col2.markdown(
        f'<div class="cost-stat">'
        f'<div class="stat-num">{stats.total_tokens:,}</div>'
        f'<div class="stat-lbl">tokens</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    if stats.calls:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.expander("Detalle por nodo", expanded=False):
            for node, data in stats.by_node().items():
                st.markdown(
                    f"**{node}** — {data['calls']} llamadas · "
                    f"{data['tokens']:,} tokens · "
                    f"${data['cost_usd']:.5f}"
                )

        last = stats.calls[-1]
        st.markdown(
            f'<div class="cost-last">'
            f"Última llamada: {last.latency_ms:.0f} ms · "
            f"↑{last.input_tokens} / ↓{last.output_tokens} tok"
            f"</div>",
            unsafe_allow_html=True,
        )


def main():
    st.markdown(RAPPI_CSS, unsafe_allow_html=True)

    initialize_database()

    # Header
    st.markdown(
        """
        <div class="rappi-header">
            <span class="rappi-logo">🛵</span>
            <div>
                <h1>Rappi Ops Intelligence</h1>
                <p>Sistema de Análisis Inteligente para Operaciones · 9 países · 964 zonas</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Sidebar
    with st.sidebar:
        st.markdown("### Navegación")
        tab_selection = st.radio("Sección", ["💬 Chat", "📊 Insights"], label_visibility="collapsed")
        st.divider()

        db_status = "✅ Conectada" if DB_PATH.exists() else "⚠️ No encontrada"
        st.markdown(f"**Base de datos:** {DB_PATH.name}")
        st.markdown(f"**Estado:** {db_status}")
        if DB_PATH.exists():
            import os
            size_mb = os.path.getsize(DB_PATH) / 1024 / 1024
            st.markdown(f"**Tamaño:** {size_mb:.1f} MB")

        _render_cost_sidebar()

    # Main content
    section = tab_selection.split(" ", 1)[1]  # strip emoji prefix
    if section == "Chat":
        from ui.chat import render_chat
        render_chat()
    else:
        from ui.dashboard import render_dashboard
        render_dashboard()


if __name__ == "__main__":
    main()
