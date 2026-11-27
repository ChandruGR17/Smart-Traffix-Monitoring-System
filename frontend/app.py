"""
Traffix – Streamlit Dashboard
Main entry point
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st

st.set_page_config(
    page_title="Traffix – Smart Traffic Safety",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Hide Streamlit auto-generated multipage nav ── */
[data-testid="stSidebarNav"] { display: none !important; }

/* ── Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Dark theme tokens ── */
:root {
    --bg-primary:    #0a0d14;
    --bg-secondary:  #111827;
    --bg-card:       #161d2e;
    --bg-glass:      rgba(255,255,255,0.04);
    --accent-blue:   #3b82f6;
    --accent-cyan:   #06b6d4;
    --accent-green:  #10b981;
    --accent-amber:  #f59e0b;
    --accent-red:    #ef4444;
    --accent-purple: #8b5cf6;
    --text-primary:  #f1f5f9;
    --text-secondary:#94a3b8;
    --border:        rgba(255,255,255,0.08);
    --radius:        12px;
}

/* ── App background ── */
.stApp { background: var(--bg-primary); }
.block-container { padding: 1.5rem 2rem !important; }

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--bg-secondary) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--text-primary) !important;
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: var(--bg-card) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    padding: 1rem 1.25rem !important;
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    color: var(--text-secondary) !important;
    font-size: 0.75rem !important;
    font-weight: 500 !important;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: var(--text-primary) !important;
    font-size: 1.75rem !important;
    font-weight: 700 !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent-blue), var(--accent-cyan)) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.5rem !important;
    transition: opacity 0.2s ease !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg-secondary) !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: var(--text-secondary) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
}
.stTabs [aria-selected="true"] {
    background: var(--accent-blue) !important;
    color: white !important;
}

/* ── DataFrames ── */
[data-testid="stDataFrame"] {
    border-radius: var(--radius) !important;
    overflow: hidden !important;
}

/* ── Expanders ── */
.streamlit-expanderHeader {
    background: var(--bg-card) !important;
    border-radius: var(--radius) !important;
    border: 1px solid var(--border) !important;
    color: var(--text-primary) !important;
}

/* ── File uploader ── */
[data-testid="stFileUploadDropzone"] {
    background: var(--bg-glass) !important;
    border: 2px dashed var(--accent-blue) !important;
    border-radius: var(--radius) !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.15); border-radius: 3px; }

/* ── Progress bar ── */
.stProgress > div > div { background: linear-gradient(90deg, var(--accent-blue), var(--accent-cyan)) !important; }

/* ── Info / Warning ── */
.stAlert { border-radius: var(--radius) !important; border-left-width: 4px !important; }

/* ── Select / Multiselect ── */
[data-baseweb="select"] > div:first-child {
    background: var(--bg-card) !important;
    border-color: var(--border) !important;
    border-radius: 8px !important;
    color: var(--text-primary) !important;
}

/* ── Glass card ── */
.glass-card { backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); }

/* ── TRAFFIX logo glow animation ── */
@keyframes traffix-glow {
    0%,100%{filter:drop-shadow(0 0 8px #3b82f680)}
    50%{filter:drop-shadow(0 0 20px #06b6d480)}
}
.traffix-logo { animation: traffix-glow 3s ease-in-out infinite; }

/* ── Metric card hover lift ── */
[data-testid="metric-container"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(59,130,246,0.15);
    transition: all 0.3s ease;
}

/* ── Dot-grid background ── */
.stApp::before {
    content:""; position:fixed; inset:0;
    background-image: radial-gradient(rgba(59,130,246,0.03) 1px, transparent 1px);
    background-size:32px 32px; pointer-events:none; z-index:0;
}
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="traffix-logo" style="text-align:center; padding: 1rem 0 0.5rem;">
        <div style="font-size:2.5rem;">🚦</div>
        <div style="font-size:1.4rem; font-weight:800; 
                    background:linear-gradient(135deg,#3b82f6,#06b6d4);
                    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                    letter-spacing:-0.03em;">
            TRAFFIX
        </div>
        <div style="font-size:0.7rem; color:#64748b; font-weight:500; 
                    text-transform:uppercase; letter-spacing:0.1em; margin-top:2px;">
            AI Traffic Safety System
        </div>
    </div>
    <hr style="border-color:rgba(255,255,255,0.08); margin:0.75rem 0;">
    """, unsafe_allow_html=True)

    # ── Quick Stats ───────────────────────────────────────────────────────────
    from frontend.utils.data import get_overview_stats as _get_stats
    _qs = _get_stats()
    st.markdown(f"""
    <div style="margin-bottom:0.75rem;">
        <div style="font-size:0.65rem; color:#475569; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.1em; margin-bottom:0.4rem;">
            Quick Stats
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
            <span style="background:#3b82f622; color:#3b82f6; border:1px solid #3b82f655;
                         padding:3px 8px; border-radius:20px; font-size:0.7rem; font-weight:600;">
                🏙️ {_qs['junctions']} Junctions
            </span>
            <span style="background:#06b6d422; color:#06b6d4; border:1px solid #06b6d455;
                         padding:3px 8px; border-radius:20px; font-size:0.7rem; font-weight:600;">
                🎥 {_qs['videos']} Videos
            </span>
            <span style="background:#ef444422; color:#ef4444; border:1px solid #ef444455;
                         padding:3px 8px; border-radius:20px; font-size:0.7rem; font-weight:600;">
                🚫 {_qs['violations']} Violations
            </span>
            <span style="background:#f59e0b22; color:#f59e0b; border:1px solid #f59e0b55;
                         padding:3px 8px; border-radius:20px; font-size:0.7rem; font-weight:600;">
                ⚡ {_qs['near_misses']} Near Misses
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Navigation")
    page = st.radio(
        "",
        options=[
            "🏠  Dashboard",
            "📤  Upload & Analyze",
            "🎥  Live Analysis",
            "🚫  Violations",
            "⚡  Near Misses",
            "🏙️  Junction Comparison",
            "🔮  Risk Forecast",
            "🗺️  Map View",
            "📄  Report",
        ],
        label_visibility="collapsed",
    )

    st.markdown("<hr style='border-color:rgba(255,255,255,0.08);'>", unsafe_allow_html=True)

    # ── System Status ─────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:0.75rem;">
        <div style="font-size:0.65rem; color:#475569; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.1em; margin-bottom:0.4rem;">
            System Status
        </div>
        <div style="display:flex; flex-direction:column; gap:4px; font-size:0.75rem; color:#94a3b8;">
            <div>🟢 Dashboard Active</div>
            <div>🟢 Database Connected</div>
            <div>🟢 ML Model Loaded</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr style='border-color:rgba(255,255,255,0.08);'>", unsafe_allow_html=True)
    st.markdown("""
    <div style="color:#475569; font-size:0.72rem; text-align:center; padding-bottom:0.5rem;">
        v1.0 · Final Year Project<br>
        AI-Powered Road Safety
    </div>
    """, unsafe_allow_html=True)


# ── Route to pages ────────────────────────────────────────────────────────────
if "🏠" in page:
    from frontend.pages.home import show
    show()
elif "📤" in page:
    from frontend.pages.upload import show
    show()
elif "🎥" in page:
    from frontend.pages.live_analysis import show
    show()
elif "🚫" in page:
    from frontend.pages.violations import show
    show()
elif "⚡" in page:
    from frontend.pages.near_misses import show
    show()
elif "🏙️" in page:
    from frontend.pages.junction_comparison import show
    show()
elif "🔮" in page:
    from frontend.pages.risk_forecast import show
    show()
