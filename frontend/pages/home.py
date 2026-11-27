"""
Home Dashboard Page
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

from frontend.utils.data import (
    get_overview_stats, get_junctions, get_risk_snapshots,
    get_near_misses, get_violations
)

RISK_COLORS = {"Low": "#10b981", "Medium": "#f59e0b", "High": "#ef4444", "Unknown": "#6b7280"}
SEVERITY_COLORS = {
    "critical": "#ef4444", "high": "#f97316",
    "medium": "#f59e0b", "low": "#10b981"
}


def _risk_badge(level: str) -> str:
    colors = {"Low": "#10b981", "Medium": "#f59e0b", "High": "#ef4444"}
    bg = colors.get(level, "#6b7280")
    return (
        f'<span style="background:{bg}22; color:{bg}; border:1px solid {bg}55; '
        f'padding:2px 10px; border-radius:20px; font-size:0.75rem; font-weight:600;">'
        f'{level}</span>'
    )


def show():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown("""
    <div style="margin-bottom:1.5rem;">
        <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin:0; letter-spacing:-0.03em;">
            🚦 Traffic Safety Dashboard
        </h1>
        <p style="color:#64748b; margin:0.25rem 0 0; font-size:0.9rem;">
            Real-time insights · Near-miss detection · 15-minute risk forecasting
        </p>
    </div>
    """, unsafe_allow_html=True)

    stats = get_overview_stats()
    junctions_df = get_junctions()

    # ── KPI Cards ─────────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        st.metric("🏙️ Junctions", stats["junctions"])
    with c2:
        st.metric("🎥 Videos Analysed", stats["videos"])
    with c3:
        st.metric("🚫 Violations", stats["violations"], delta=None)
    with c4:
        st.metric("⚡ Near Misses", stats["near_misses"])
    with c5:
        st.metric("🔴 Critical Events", stats["critical_nm"])
    with c6:
        st.metric("⚠️ High Risk Sessions", stats["high_risk"])

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Junction Status Cards ─────────────────────────────────────────────────
    st.markdown("""
    <h2 style="font-size:1.1rem; font-weight:700; color:#94a3b8; 
               text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
        Junction Status
    </h2>
    """, unsafe_allow_html=True)

    if not junctions_df.empty:
        cols = st.columns(len(junctions_df))
        for idx, (_, j) in enumerate(junctions_df.iterrows()):
            risk_df = get_risk_snapshots(junction_id=int(j["id"]), limit=1)
            risk_level = risk_df.iloc[0]["risk_level"] if not risk_df.empty else "Unknown"
            risk_score = risk_df.iloc[0]["risk_score"] if not risk_df.empty else 0.0
            nm_count = len(get_near_misses(junction_id=int(j["id"])))
            v_count = len(get_violations(junction_id=int(j["id"])))
            risk_color = RISK_COLORS.get(risk_level, "#6b7280")

            with cols[idx]:
                st.markdown(f"""
                <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                            border-left:4px solid {risk_color}; border-radius:12px;
                            padding:1.25rem; margin-bottom:0.5rem; transition:all 0.2s;">
                    <div style="font-weight:700; color:#f1f5f9; font-size:0.95rem; margin-bottom:0.25rem;">
                        {j['name']}
                    </div>
                    <div style="color:#64748b; font-size:0.75rem; margin-bottom:0.75rem;">
                        📍 {j['location'] or '—'}
                    </div>
                    <div style="margin-bottom:0.5rem;">
                        {_risk_badge(risk_level)}
                    </div>
                    <div style="background:rgba(255,255,255,0.05); border-radius:6px;
                                padding:0.5rem; margin-top:0.75rem;">
                        <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                            <span style="color:#94a3b8; font-size:0.75rem;">Near Misses</span>
                            <span style="color:#f1f5f9; font-weight:600; font-size:0.75rem;">{nm_count}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between;">
                            <span style="color:#94a3b8; font-size:0.75rem;">Violations</span>
                            <span style="color:#f1f5f9; font-weight:600; font-size:0.75rem;">{v_count}</span>
                        </div>
                    </div>
                    <div style="margin-top:0.75rem;">
                        <div style="color:#64748b; font-size:0.7rem; margin-bottom:3px;">Risk Score</div>
                        <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:6px;">
                            <div style="background:{risk_color}; width:{int(risk_score*100)}%;
                                        height:100%; border-radius:4px; transition:width 0.5s;"></div>
                        </div>
                        <div style="color:{risk_color}; font-size:0.75rem; font-weight:600; margin-top:3px;">
                            {risk_score:.2f}
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No junctions found. Run the seed script first: `python data/seed_data.py`")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row ────────────────────────────────────────────────────────────
    col_left, col_right = st.columns([1.6, 1])

    with col_left:
        st.markdown("""
        <h2 style="font-size:1.1rem; font-weight:700; color:#94a3b8;
                   text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
            Risk Timeline (Last 7 Days)
        </h2>
        """, unsafe_allow_html=True)

        all_risk = []
        if not junctions_df.empty:
            for _, j in junctions_df.iterrows():
                df = get_risk_snapshots(junction_id=int(j["id"]), limit=200)
                if not df.empty:
                    df = df[df["timestamp"] >= datetime.utcnow() - timedelta(days=7)]
                    df["junction"] = j["name"]
                    all_risk.append(df)

        if all_risk:
            combined = pd.concat(all_risk)
            combined = combined.sort_values("timestamp")
            fig = px.line(
                combined, x="timestamp", y="risk_score",
                color="junction",
                color_discrete_sequence=["#3b82f6", "#10b981", "#f59e0b"],
                template="plotly_dark",
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#94a3b8", legend_title_text="Junction",
                margin=dict(l=0, r=0, t=10, b=0), height=280,
                xaxis=dict(gridcolor="rgba(255,255,255,0.05)", showgrid=True),
                yaxis=dict(gridcolor="rgba(255,255,255,0.05)", showgrid=True,
                           range=[0, 1], title="Risk Score"),
                legend=dict(bgcolor="rgba(0,0,0,0)"),
            )
            # Add rush hour band
            fig.add_hrect(y0=0.65, y1=1.0, fillcolor="#ef444420",
                          layer="below", line_width=0, annotation_text="High Risk Zone",
                          annotation_font_color="#ef4444", annotation_font_size=10)
            fig.add_hrect(y0=0.4, y1=0.65, fillcolor="#f59e0b15",
                          layer="below", line_width=0)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No risk data available.")

    with col_right:
        st.markdown("""
        <h2 style="font-size:1.1rem; font-weight:700; color:#94a3b8;
                   text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
            Near-Miss Severity Distribution
        </h2>
        """, unsafe_allow_html=True)

        nm_df = get_near_misses()
        if not nm_df.empty:
            sev_counts = nm_df["severity"].value_counts()
            fig2 = go.Figure(go.Pie(
                labels=sev_counts.index,
                values=sev_counts.values,
                hole=0.6,
                marker=dict(colors=[
                    SEVERITY_COLORS.get(s, "#6b7280") for s in sev_counts.index
                ]),
                textinfo="label+percent",
                textfont_color="#f1f5f9",
            ))
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#94a3b8", showlegend=False,
                margin=dict(l=0, r=0, t=10, b=0), height=280,
                annotations=[dict(
                    text=f"<b>{len(nm_df)}</b><br><span style='font-size:10'>events</span>",
                    x=0.5, y=0.5, font_size=18, showarrow=False,
                    font_color="#f1f5f9",
                )],
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No near-miss data yet.")

    # ── Violation Type Bar Chart ───────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <h2 style="font-size:1.1rem; font-weight:700; color:#94a3b8;
               text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
        Violations by Type × Junction
    </h2>
    """, unsafe_allow_html=True)

    v_df = get_violations()
    if not v_df.empty and not junctions_df.empty:
        jname_map = dict(zip(junctions_df["id"], junctions_df["name"]))
        v_df["junction_name"] = v_df["junction_id"].map(jname_map)
        grouped = v_df.groupby(["junction_name", "violation_type"]).size().reset_index(name="count")
        fig3 = px.bar(
            grouped, x="junction_name", y="count", color="violation_type",
            barmode="group",
            color_discrete_map={
                "wrong_way": "#ef4444",
                "stop_line": "#f59e0b",
                "red_light": "#8b5cf6",
            },
            template="plotly_dark",
            labels={"junction_name": "Junction", "count": "Violations", "violation_type": "Type"},
        )
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8", margin=dict(l=0, r=0, t=10, b=0), height=260,
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig3, use_container_width=True)
