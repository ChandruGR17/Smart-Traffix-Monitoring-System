"""
Near Misses Page
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from frontend.utils.data import get_junctions, get_near_misses

SEVERITY_COLORS = {
    "critical": "#ef4444", "high": "#f97316",
    "medium": "#f59e0b", "low": "#10b981"
}
SEVERITY_ORDER = ["critical", "high", "medium", "low"]
INTERACTION_ICONS = {
    "crossing": "✖️", "following": "➡️", "merging": "↗️",
    "overtaking": "⬆️", "unknown": "❓"
}


def _ttc_gauge(ttc: float) -> go.Figure:
    """Mini TTC gauge chart."""
    color = "#ef4444" if ttc < 0.5 else ("#f97316" if ttc < 1.0 else ("#f59e0b" if ttc < 1.5 else "#10b981"))
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=ttc,
        number=dict(suffix="s", font=dict(size=18, color=color)),
        gauge=dict(
            axis=dict(range=[0, 3], tickwidth=1, tickcolor="#374151",
                      nticks=4, tickfont=dict(size=8, color="#6b7280")),
            bar=dict(color=color, thickness=0.3),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            steps=[
                dict(range=[0, 0.5], color="#ef444420"),
                dict(range=[0.5, 1.0], color="#f9731620"),
                dict(range=[1.0, 1.5], color="#f59e0b20"),
                dict(range=[1.5, 3.0], color="#10b98120"),
            ],
            threshold=dict(line=dict(color="#ef4444", width=2), thickness=0.75, value=1.5),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=10, r=10, t=10, b=5),
        height=100, font=dict(color="#94a3b8"),
    )
    return fig


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        ⚡ Near-Miss Incidents
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        Situations where vehicles almost collided — identified using Time-to-Collision (TTC) analysis.
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()
    if junctions_df.empty:
        st.info("No data. Run seed script.")
        return

    # ── Filters ───────────────────────────────────────────────────────────────
    fc1, fc2, fc3, fc4 = st.columns([2, 1.5, 1.5, 1.5])
    with fc1:
        all_opt = "All Junctions"
        sel_j = st.selectbox("Junction", [all_opt] + junctions_df["name"].tolist())
    with fc2:
        sev_filter = st.multiselect("Severity", SEVERITY_ORDER, default=SEVERITY_ORDER)
    with fc3:
        int_filter = st.multiselect(
            "Interaction Type",
            ["crossing", "following", "merging", "overtaking"],
            default=["crossing", "following", "merging", "overtaking"],
        )
    with fc4:
        max_ttc = st.slider("Max TTC (s)", 0.3, 1.5, 1.5, 0.1)

    jid = None
    if sel_j != all_opt:
        jid = int(junctions_df[junctions_df["name"] == sel_j]["id"].values[0])

    df = get_near_misses(junction_id=jid)
    if df.empty:
        st.info("No near-miss data found.")
        return

    df = df[df["severity"].isin(sev_filter)]
    df = df[df["interaction_type"].isin(int_filter)]
    df = df[df["ttc_value"] <= max_ttc]

    if df.empty:
        st.info("No events match current filters.")
        return

    jname_map = dict(zip(junctions_df["id"], junctions_df["name"]))
    df["junction_name"] = df["junction_id"].map(jname_map)

    # ── KPIs ──────────────────────────────────────────────────────────────────
    total = len(df)
    critical = len(df[df["severity"] == "critical"])
    min_ttc = df["ttc_value"].min()
    avg_ttc = df["ttc_value"].mean()
    crossing = len(df[df["interaction_type"] == "crossing"])

    kpi_items = [
        ("Total Events", str(total), "#3b82f6"),
        ("🔴 Critical", str(critical), "#ef4444"),
        ("Min TTC", f"{min_ttc:.2f}s", "#f59e0b"),
        ("Avg TTC", f"{avg_ttc:.2f}s", "#10b981"),
        ("✖️ Crossing", str(crossing), "#8b5cf6"),
    ]
    kpi_cols = st.columns(5)
    for col, (label, value, color) in zip(kpi_cols, kpi_items):
        with col:
            st.markdown(f"""
            <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                        border-radius:10px; padding:0.9rem 1rem; min-height:72px;">
                <div style="color:#64748b; font-size:0.72rem; font-weight:600;
                            text-transform:uppercase; letter-spacing:0.06em; margin-bottom:0.35rem;">
                    {label}
                </div>
                <div style="color:{color}; font-size:1.6rem; font-weight:800; line-height:1;">
                    {value}
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── TTC Distribution ──────────────────────────────────────────────────────
    ch1, ch2, ch3 = st.columns(3)

    with ch1:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    TTC Distribution</div>""", unsafe_allow_html=True)
        fig = px.histogram(
            df, x="ttc_value", nbins=25, color="severity",
            color_discrete_map=SEVERITY_COLORS,
            template="plotly_dark",
            labels={"ttc_value": "TTC (seconds)"},
        )
        fig.add_vline(x=1.5, line_dash="dash", line_color="#ef4444",
                      annotation_text="Threshold 1.5s", annotation_font_color="#ef4444",
                      annotation_position="top left")
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=250, font_color="#94a3b8",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            legend=dict(
                bgcolor="rgba(22,29,46,0.9)",
                bordercolor="rgba(255,255,255,0.08)",
                borderwidth=1,
                font=dict(size=10),
                x=0.98, xanchor="right", y=0.98, yanchor="top",
            ),
            showlegend=True, barmode="stack",
        )
        st.plotly_chart(fig, use_container_width=True)

    with ch2:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Interaction Types</div>""", unsafe_allow_html=True)
        it_counts = df["interaction_type"].value_counts()
        fig2 = px.pie(
            values=it_counts.values,
            names=[f"{INTERACTION_ICONS.get(n, '')} {n.title()}" for n in it_counts.index],
            hole=0.55,
            color_discrete_sequence=["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6"],
            template="plotly_dark",
        )
        fig2.update_traces(textposition="outside", textfont_size=10)
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=10, b=0),
            height=250, font_color="#94a3b8",
            legend=dict(
                bgcolor="rgba(0,0,0,0)", font=dict(size=9),
                orientation="v", x=1.0, xanchor="left", y=0.5, yanchor="middle",
            ),
        )
        st.plotly_chart(fig2, use_container_width=True)

    with ch3:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Severity Breakdown</div>""", unsafe_allow_html=True)
        sev_counts = df["severity"].value_counts().reindex(SEVERITY_ORDER, fill_value=0)
        fig3 = go.Figure(go.Bar(
            x=sev_counts.values,
            y=[s.title() for s in sev_counts.index],
            orientation="h",
            marker=dict(color=[SEVERITY_COLORS.get(s, "#6b7280") for s in sev_counts.index]),
        ))
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=250, font_color="#94a3b8",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ── Near-Miss Gallery ─────────────────────────────────────────────────────
    st.markdown("""
    <h2 style="font-size:1rem; font-weight:700; color:#94a3b8; text-transform:uppercase;
               letter-spacing:0.08em; margin:0.5rem 0 0.75rem;">
        ⚡ Event Gallery
    </h2>
    """, unsafe_allow_html=True)

    top_events = df.sort_values("ttc_value").head(12)
    rows = [top_events.iloc[i:i+3] for i in range(0, min(12, len(top_events)), 3)]

    for row_df in rows:
        cols = st.columns(3)
        for col, (_, ev) in zip(cols, row_df.iterrows()):
            sev = ev["severity"]
            sc = SEVERITY_COLORS.get(sev, "#6b7280")
            icon = INTERACTION_ICONS.get(ev["interaction_type"], "❓")
            with col:
                st.markdown(f"""
                <div style="background:#161d2e; border:1px solid {sc}44;
                            border-top:3px solid {sc}; border-radius:10px;
                            padding:1rem; margin-bottom:0.75rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                        <span style="font-size:0.8rem; font-weight:700; color:{sc};">
                            {sev.upper()}
                        </span>
                        <span style="color:#475569; font-size:0.75rem;">#{int(ev['id'])}</span>
                    </div>
                    <div style="font-size:1.6rem; font-weight:800; color:{sc}; margin:0.25rem 0;">
                        TTC: {ev['ttc_value']:.2f}s
                    </div>
                    <div style="color:#94a3b8; font-size:0.78rem; margin-bottom:0.5rem;">
                        {icon} {ev['interaction_type'].title()} interaction
                    </div>
                    <div style="background:rgba(255,255,255,0.04); border-radius:6px;
                                padding:0.5rem; font-size:0.75rem; color:#64748b;">
                        <div>🚗 {ev['vehicle_class_a'] or '—'} #{int(ev['vehicle_id_a'])}</div>
                        <div>🏍️ {ev['vehicle_class_b'] or '—'} #{int(ev['vehicle_id_b'])}</div>
                        <div style="margin-top:3px;">📍 {ev['junction_name']}</div>
                        <div>⏱ {ev['timestamp_start']:.1f}s — {ev['timestamp_end']:.1f}s</div>
                        <div>📏 Min dist: {ev['min_distance_px']:.0f}px</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

    # ── Full Table ─────────────────────────────────────────────────────────────
    with st.expander("📋 Full Near-Miss Records"):
        display = df[[
            "id", "junction_name", "interaction_type", "ttc_value", "pet_value",
            "vehicle_class_a", "vehicle_class_b", "severity", "timestamp_start", "created_at"
        ]].copy()
        display["ttc_value"] = display["ttc_value"].map(lambda x: f"{x:.3f}s")
        display["pet_value"] = display["pet_value"].map(lambda x: f"{x:.3f}s" if x else "—")
        display.columns = [
            "ID", "Junction", "Interaction", "TTC", "PET",
            "Vehicle A", "Vehicle B", "Severity", "Timestamp (s)", "Detected At"
        ]
        st.dataframe(display, use_container_width=True, hide_index=True)
