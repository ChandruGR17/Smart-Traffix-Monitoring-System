"""
Junction Comparison Page
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from frontend.utils.data import (
    get_junctions, get_violations, get_near_misses,
    get_risk_snapshots, get_videos
)

RISK_COLORS = {"Low": "#10b981", "Medium": "#f59e0b", "High": "#ef4444", "Unknown": "#6b7280"}


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        🏙️ Junction Comparison
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        Side-by-side comparison of traffic-conflict patterns across junctions. 
        Understand which junctions are truly dangerous — not just which have the most violations.
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()
    if junctions_df.empty:
        st.info("No junctions. Run seed script.")
        return

    # Build per-junction summary
    rows = []
    for _, j in junctions_df.iterrows():
        jid = int(j["id"])
        nm_df = get_near_misses(junction_id=jid)
        v_df = get_violations(junction_id=jid)
        risk_df = get_risk_snapshots(junction_id=jid, limit=200)

        nm_total = len(nm_df)
        nm_critical = len(nm_df[nm_df["severity"] == "critical"]) if not nm_df.empty else 0
        nm_high = len(nm_df[nm_df["severity"] == "high"]) if not nm_df.empty else 0
        v_total = len(v_df)
        avg_ttc = nm_df["ttc_value"].mean() if not nm_df.empty else None
        min_ttc = nm_df["ttc_value"].min() if not nm_df.empty else None
        crossing_nm = len(nm_df[nm_df["interaction_type"] == "crossing"]) if not nm_df.empty else 0
        avg_risk = risk_df["risk_score"].mean() if not risk_df.empty else 0
        latest_risk = risk_df.iloc[0]["risk_level"] if not risk_df.empty else "Unknown"

        rows.append({
            "id": jid, "name": j["name"], "location": j["location"],
            "near_misses": nm_total, "critical_nm": nm_critical, "high_nm": nm_high,
            "violations": v_total, "avg_ttc": avg_ttc, "min_ttc": min_ttc,
            "crossing_nm": crossing_nm, "avg_risk_score": avg_risk,
            "latest_risk": latest_risk,
        })

    summary = pd.DataFrame(rows)

    # ── Insight Banner ────────────────────────────────────────────────────────
    # Find junction with most near-misses but fewest violations (hidden danger)
    if len(summary) > 1:
        summary["danger_ratio"] = summary["near_misses"] / (summary["violations"] + 1)
        hidden_danger = summary.loc[summary["danger_ratio"].idxmax()]
        st.markdown(f"""
        <div style="background:#ef444415; border:1px solid #ef444440;
                    border-left:4px solid #ef4444; border-radius:10px;
                    padding:1rem 1.25rem; margin-bottom:1.5rem;">
            <div style="font-weight:700; color:#ef4444; font-size:0.9rem; margin-bottom:0.4rem;">
                🔍 Traffix Insight: Hidden Danger Junction
            </div>
            <div style="color:#fca5a5; font-size:0.85rem; line-height:1.6;">
                <strong>{hidden_danger['name']}</strong> has the highest near-miss-to-violation ratio 
                ({hidden_danger['danger_ratio']:.1f}:1). It may appear safer based on violations alone, 
                but the near-miss data reveals elevated conflict risk. This is exactly what Traffix detects.
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Comparison Cards ──────────────────────────────────────────────────────
    cols = st.columns(len(summary))
    for col, (_, row) in zip(cols, summary.iterrows()):
        risk_color = RISK_COLORS.get(row["latest_risk"], "#6b7280")
        with col:
            st.markdown(f"""
            <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                        border-radius:12px; padding:1.25rem; margin-bottom:0.75rem;">
                <div style="font-weight:800; color:#f1f5f9; font-size:0.95rem;">{row['name']}</div>
                <div style="color:#64748b; font-size:0.75rem; margin-bottom:0.75rem;">{row['location'] or ''}</div>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.5rem; font-size:0.82rem;">
                    <div style="background:rgba(255,255,255,0.04); border-radius:6px; padding:0.5rem;">
                        <div style="color:#94a3b8;">Near Misses</div>
                        <div style="color:#f1f5f9; font-weight:700; font-size:1.2rem;">{row['near_misses']}</div>
                    </div>
                    <div style="background:rgba(255,255,255,0.04); border-radius:6px; padding:0.5rem;">
                        <div style="color:#94a3b8;">Violations</div>
                        <div style="color:#f1f5f9; font-weight:700; font-size:1.2rem;">{row['violations']}</div>
                    </div>
                    <div style="background:rgba(239,68,68,0.1); border-radius:6px; padding:0.5rem;">
                        <div style="color:#ef4444;">Critical NM</div>
                        <div style="color:#ef4444; font-weight:700; font-size:1.1rem;">{row['critical_nm']}</div>
                    </div>
                    <div style="background:rgba(255,255,255,0.04); border-radius:6px; padding:0.5rem;">
                        <div style="color:#94a3b8;">Avg TTC</div>
                        <div style="color:#f1f5f9; font-weight:700; font-size:1.1rem;">
                            {f"{row['avg_ttc']:.2f}s" if row['avg_ttc'] else '—'}
                        </div>
                    </div>
                </div>
                <div style="margin-top:0.75rem; padding-top:0.75rem; border-top:1px solid rgba(255,255,255,0.06);">
                    <div style="color:#64748b; font-size:0.72rem;">Current Risk</div>
                    <div style="color:{risk_color}; font-weight:700; font-size:0.9rem;">{row['latest_risk']}</div>
                    <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:5px; margin-top:4px;">
                        <div style="background:{risk_color}; width:{int(row['avg_risk_score']*100)}%;
                                    height:100%; border-radius:4px;"></div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Radar Chart ───────────────────────────────────────────────────────────
    st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
                Danger Profile Radar</div>""", unsafe_allow_html=True)

    categories = ["Near Misses", "Critical NM", "Violations", "Avg Risk Score", "Crossing NM"]
    colors = ["#3b82f6", "#10b981", "#f59e0b"]
    fig_radar = go.Figure()

    for idx, (_, row) in enumerate(summary.iterrows()):
        nm_max = max(summary["near_misses"].max(), 1)
        v_max = max(summary["violations"].max(), 1)
        c_max = max(summary["critical_nm"].max(), 1)
        cr_max = max(summary["crossing_nm"].max(), 1)
        values_norm = [
            row["near_misses"] / nm_max,
            row["critical_nm"] / c_max,
            row["violations"] / v_max,
            row["avg_risk_score"],
            row["crossing_nm"] / cr_max,
        ]
        values_norm.append(values_norm[0])
        cats_closed = categories + [categories[0]]

        fig_radar.add_trace(go.Scatterpolar(
            r=values_norm, theta=cats_closed,
            fill="toself", name=row["name"],
            line=dict(color=colors[idx % len(colors)], width=2),
            fillcolor=f"{colors[idx % len(colors)]}22",
        ))

    fig_radar.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(visible=True, range=[0, 1], gridcolor="rgba(255,255,255,0.08)",
                            tickfont=dict(size=8, color="#6b7280"), showticklabels=False),
            angularaxis=dict(tickfont=dict(size=11, color="#94a3b8"),
                             gridcolor="rgba(255,255,255,0.08)"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#94a3b8")),
        margin=dict(l=50, r=50, t=20, b=20), height=380,
        font=dict(color="#94a3b8"),
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    # ── Near-Misses vs Violations Scatter ─────────────────────────────────────
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Near Misses vs Violations (The Core Insight)</div>""", unsafe_allow_html=True)
        fig_scatter = px.scatter(
            summary, x="violations", y="near_misses",
            color="latest_risk", size="critical_nm",
            text="name",
            color_discrete_map=RISK_COLORS,
            template="plotly_dark",
            labels={
                "violations": "Number of Violations",
                "near_misses": "Number of Near Misses",
                "latest_risk": "Risk Level",
            },
            size_max=50,
        )
        fig_scatter.update_traces(textposition="top center", textfont=dict(color="#f1f5f9", size=10))
        fig_scatter.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=300, font_color="#94a3b8",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        # Quadrant annotation
        fig_scatter.add_annotation(
            x=summary["violations"].max() * 0.1,
            y=summary["near_misses"].max() * 0.9,
            text="⚠️ Hidden Danger Zone<br>(Few violations, many near-misses)",
            font=dict(color="#ef4444", size=9),
            showarrow=False, bgcolor="#ef444415", bordercolor="#ef444440", borderpad=6,
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    with col_b:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Risk Score by Junction</div>""", unsafe_allow_html=True)
        fig_bar = go.Figure()
        for _, row in summary.iterrows():
            risk_df = get_risk_snapshots(junction_id=int(row["id"]), limit=100)
            if risk_df.empty:
                continue
            risk_df = risk_df.sort_values("timestamp")
            fig_bar.add_trace(go.Box(
                y=risk_df["risk_score"],
                name=row["name"].split(" ")[0],
                marker_color=RISK_COLORS.get(row["latest_risk"], "#6b7280"),
                boxmean=True,
            ))
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=300, font_color="#94a3b8",
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Risk Score", range=[0, 1]),
            xaxis=dict(gridcolor="rgba(0,0,0,0)"),
            showlegend=False,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Danger Fingerprint Table ───────────────────────────────────────────────
    st.markdown("""
    <h2 style="font-size:1rem; font-weight:700; color:#94a3b8; text-transform:uppercase;
               letter-spacing:0.08em; margin:1rem 0 0.75rem;">
        🔍 Danger Fingerprints
    </h2>
    """, unsafe_allow_html=True)

    summary_display = summary[[
        "name", "near_misses", "critical_nm", "violations",
        "avg_ttc", "min_ttc", "avg_risk_score", "latest_risk"
    ]].copy()
    summary_display["avg_ttc"] = summary_display["avg_ttc"].map(
        lambda x: f"{x:.2f}s" if x else "—"
    )
    summary_display["min_ttc"] = summary_display["min_ttc"].map(
        lambda x: f"{x:.2f}s" if x else "—"
    )
    summary_display["avg_risk_score"] = summary_display["avg_risk_score"].map(
        lambda x: f"{x:.3f}"
    )
    summary_display.columns = [
        "Junction", "Near Misses", "Critical NM", "Violations",
        "Avg TTC", "Min TTC", "Avg Risk", "Current Risk"
    ]
    st.dataframe(summary_display, use_container_width=True, hide_index=True)
