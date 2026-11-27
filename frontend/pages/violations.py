"""
Violations Page
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from frontend.utils.data import get_junctions, get_violations

SEVERITY_COLORS = {"high": "#ef4444", "medium": "#f59e0b", "low": "#10b981"}
TYPE_ICONS = {"wrong_way": "↩️", "stop_line": "🛑", "red_light": "🔴"}
TYPE_LABELS = {"wrong_way": "Wrong-Way Driving", "stop_line": "Stop-Line Crossing", "red_light": "Red-Light Running"}


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        🚫 Traffic Violations
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        Detected violations with timestamps, vehicle class, confidence and severity.
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()
    if junctions_df.empty:
        st.info("No data. Run seed script.")
        return

    # ── Filters ───────────────────────────────────────────────────────────────
    fc1, fc2, fc3 = st.columns([2, 1.5, 1.5])
    with fc1:
        all_option = "All Junctions"
        junction_names = [all_option] + junctions_df["name"].tolist()
        selected_j = st.selectbox("Junction", junction_names)
    with fc2:
        v_type_filter = st.multiselect(
            "Violation Type",
            ["wrong_way", "stop_line", "red_light"],
            default=["wrong_way", "stop_line", "red_light"],
        )
    with fc3:
        severity_filter = st.multiselect(
            "Severity", ["high", "medium", "low"],
            default=["high", "medium", "low"],
        )

    jid = None
    if selected_j != all_option:
        jid = int(junctions_df[junctions_df["name"] == selected_j]["id"].values[0])

    df = get_violations(junction_id=jid)

    if df.empty:
        st.info("No violations found with current filters.")
        return

    # Apply filters
    if v_type_filter:
        df = df[df["violation_type"].isin(v_type_filter)]
    if severity_filter:
        df = df[df["severity"].isin(severity_filter)]

    if df.empty:
        st.info("No violations match selected filters.")
        return

    jname_map = dict(zip(junctions_df["id"], junctions_df["name"]))
    df["junction_name"] = df["junction_id"].map(jname_map)

    # ── KPI Row ───────────────────────────────────────────────────────────────
    total = len(df)
    high = len(df[df["severity"] == "high"])
    wrong_way = len(df[df["violation_type"] == "wrong_way"])
    stop = len(df[df["violation_type"] == "stop_line"])
    avg_conf = df["confidence"].mean()

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Violations", total)
    k2.metric("🔴 High Severity", high)
    k3.metric("↩️ Wrong-Way", wrong_way)
    k4.metric("🛑 Stop-Line", stop)
    k5.metric("Avg. Confidence", f"{avg_conf:.1%}")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts Row ────────────────────────────────────────────────────────────
    ch1, ch2 = st.columns(2)

    with ch1:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Violation Types</div>""", unsafe_allow_html=True)
        type_counts = df["violation_type"].value_counts()
        fig = px.bar(
            x=type_counts.values,
            y=[TYPE_LABELS.get(t, t) for t in type_counts.index],
            orientation="h",
            color=type_counts.index,
            color_discrete_map={
                "wrong_way": "#ef4444",
                "stop_line": "#f59e0b",
                "red_light": "#8b5cf6",
            },
            template="plotly_dark",
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=220,
            showlegend=False, font_color="#94a3b8",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(gridcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig, use_container_width=True)

    with ch2:
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                    Vehicle Class Breakdown</div>""", unsafe_allow_html=True)
        cls_counts = df["vehicle_class"].value_counts()
        fig2 = px.pie(
            values=cls_counts.values,
            names=cls_counts.index,
            hole=0.55,
            color_discrete_sequence=["#3b82f6", "#f59e0b", "#10b981", "#8b5cf6", "#ef4444"],
            template="plotly_dark",
        )
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=0, r=0, t=10, b=0),
            height=220, showlegend=True, font_color="#94a3b8",
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig2, use_container_width=True)

    # ── Timeline ──────────────────────────────────────────────────────────────
    st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem; margin-top:0.5rem;">
                Violations Over Time</div>""", unsafe_allow_html=True)
    df["created_at"] = pd.to_datetime(df["created_at"])
    daily = df.groupby([df["created_at"].dt.date, "violation_type"]).size().reset_index(name="count")
    daily.columns = ["date", "violation_type", "count"]
    fig3 = px.area(
        daily, x="date", y="count", color="violation_type",
        color_discrete_map={
            "wrong_way": "#ef4444", "stop_line": "#f59e0b", "red_light": "#8b5cf6"
        },
        template="plotly_dark",
    )
    fig3.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=10, b=0), height=220, font_color="#94a3b8",
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig3, use_container_width=True)

    # ── Data Table ────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                Violation Records</div>""", unsafe_allow_html=True)

    display = df[[
        "id", "junction_name", "violation_type", "vehicle_class",
        "vehicle_id", "timestamp_seconds", "confidence", "severity", "created_at"
    ]].copy()
    display["confidence"] = display["confidence"].map(lambda x: f"{x:.1%}")
    display["timestamp_seconds"] = display["timestamp_seconds"].map(lambda x: f"{x:.1f}s")
    display["violation_type"] = display["violation_type"].map(
        lambda t: f"{TYPE_ICONS.get(t, '')} {TYPE_LABELS.get(t, t)}"
    )
    display.columns = [
        "ID", "Junction", "Type", "Vehicle Class", "Track ID",
        "Timestamp", "Confidence", "Severity", "Detected At"
    ]
    st.dataframe(display, use_container_width=True, hide_index=True)
