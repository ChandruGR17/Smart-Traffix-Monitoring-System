"""
Risk Forecast Page - 15-minute traffic risk prediction
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import numpy as np
from datetime import datetime

from frontend.utils.data import get_junctions, get_near_misses, get_violations, get_risk_snapshots


RISK_COLORS = {"Low": "#10b981", "Medium": "#f59e0b", "High": "#ef4444"}
RISK_BG = {"Low": "#10b98115", "Medium": "#f59e0b15", "High": "#ef444415"}
RISK_BORDER = {"Low": "#10b98140", "Medium": "#f59e0b40", "High": "#ef444440"}

FEATURES_INFO = {
    "near_miss_count": ("⚡ Near-Miss Count", "Number of near-miss events in the analysis window"),
    "violation_count": ("🚫 Violation Count", "Traffic violations detected"),
    "vehicle_count": ("🚗 Vehicle Count", "Total vehicles in the footage"),
    "avg_ttc": ("⏱ Avg TTC (s)", "Average Time-to-Collision (lower = riskier)"),
    "critical_nm_count": ("🔴 Critical Near Misses", "Events with TTC < 0.5s"),
    "hour_of_day": ("🕐 Hour of Day", "0–23"),
    "day_of_week": ("📅 Day of Week", "0=Mon … 6=Sun"),
    "is_rush_hour": ("🚦 Rush Hour", "1 = peak hours (7-9am, 5-7pm)"),
    "historical_avg_risk": ("📊 Historical Avg Risk", "Junction's average risk score at this hour"),
}


def _make_gauge(risk_level: str, risk_score: float) -> go.Figure:
    color = RISK_COLORS.get(risk_level, "#6b7280")
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=risk_score * 100,
        number=dict(suffix="%", font=dict(size=36, color=color, family="Inter")),
        delta=dict(reference=50, valueformat=".1f"),
        title=dict(text=f"<b>{risk_level} Risk</b>", font=dict(size=18, color=color)),
        gauge=dict(
            axis=dict(range=[0, 100], tickwidth=1, tickcolor="#374151",
                      nticks=6, tickfont=dict(size=10, color="#6b7280")),
            bar=dict(color=color, thickness=0.3),
            bgcolor="rgba(0,0,0,0)",
            borderwidth=0,
            steps=[
                dict(range=[0, 40], color="#10b98115"),
                dict(range=[40, 65], color="#f59e0b15"),
                dict(range=[65, 100], color="#ef444415"),
            ],
            threshold=dict(line=dict(color="#ef4444", width=3), thickness=0.75, value=65),
        ),
    ))
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=50, b=20),
        height=250, font=dict(color="#94a3b8", family="Inter"),
    )
    return fig


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        🔮 15-Minute Risk Forecast
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        XGBoost model predicts traffic-conflict risk for the next 15 minutes using near-miss patterns,
        violation history and temporal features.
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()
    if junctions_df.empty:
        st.info("No data. Run seed script.")
        return

    # ── Junction selector ─────────────────────────────────────────────────────
    fc1, fc2 = st.columns([2, 3])
    with fc1:
        sel_j = st.selectbox("Select Junction", junctions_df["name"].tolist(), key="rf_junction")
        jid = int(junctions_df[junctions_df["name"] == sel_j]["id"].values[0])

    # Load data for selected junction
    nm_df = get_near_misses(junction_id=jid)
    v_df = get_violations(junction_id=jid)
    risk_df = get_risk_snapshots(junction_id=jid, limit=200)

    now = datetime.utcnow()
    nm_count = len(nm_df)
    v_count = len(v_df)
    critical_nm = len(nm_df[nm_df["severity"] == "critical"]) if not nm_df.empty else 0
    avg_ttc = nm_df["ttc_value"].mean() if not nm_df.empty else 3.0
    vehicle_count = risk_df["vehicle_count"].mean() if not risk_df.empty else 100
    hist_avg = risk_df["risk_score"].mean() if not risk_df.empty else 0.5
    is_rush = 1 if now.hour in (7, 8, 9, 17, 18, 19) else 0

    # ── Manual Feature Tuning ─────────────────────────────────────────────────
    st.markdown("""
    <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                border-radius:12px; padding:1.25rem; margin-bottom:1.5rem;">
    <h3 style="color:#f1f5f9; font-size:0.95rem; font-weight:700; margin:0 0 0.75rem;">
        🎛️ Feature Input (auto-populated from latest analysis)
    </h3>
    """, unsafe_allow_html=True)

    r1c1, r1c2, r1c3 = st.columns(3)
    r2c1, r2c2, r2c3 = st.columns(3)
    r3c1, r3c2, r3c3 = st.columns(3)

    with r1c1:
        nm_input = st.number_input("⚡ Near-Miss Count", 0, 100, int(nm_count), key="nm_input")
    with r1c2:
        v_input = st.number_input("🚫 Violation Count", 0, 100, int(v_count), key="v_input")
    with r1c3:
        veh_input = st.number_input("🚗 Vehicle Count", 0, 500, int(vehicle_count), key="veh_input")
    with r2c1:
        ttc_input = st.slider("⏱ Avg TTC (s)", 0.3, 3.0, float(min(avg_ttc, 3.0)), 0.1, key="ttc_input")
    with r2c2:
        crit_input = st.number_input("🔴 Critical NM", 0, 50, int(critical_nm), key="crit_input")
    with r2c3:
        hour_input = st.slider("🕐 Hour of Day", 0, 23, now.hour, key="hour_input")
    with r3c1:
        dow_input = st.slider("📅 Day of Week (0=Mon)", 0, 6, now.weekday(), key="dow_input")
    with r3c2:
        rush_input = st.selectbox("🚦 Rush Hour", [0, 1], index=is_rush, format_func=lambda x: "Yes" if x else "No")
    with r3c3:
        hist_input = st.slider("📊 Historical Avg Risk", 0.0, 1.0, float(round(hist_avg, 2)), 0.01, key="hist_input")

    st.markdown("</div>", unsafe_allow_html=True)

    # ── Run Prediction ─────────────────────────────────────────────────────────
    predict_btn = st.button("🔮 Predict Risk (Next 15 Minutes)", key="predict_btn")

    if predict_btn or True:  # always show prediction
        try:
            from backend.app.services.risk_predictor import RiskPredictor
            from pathlib import Path
            model_path = Path(__file__).resolve().parent.parent.parent / "ml" / "models" / "risk_model.pkl"
            predictor = RiskPredictor(model_path=model_path)
            features = {
                "near_miss_count": nm_input,
                "violation_count": v_input,
                "vehicle_count": veh_input,
                "avg_ttc": ttc_input,
                "critical_nm_count": crit_input,
                "hour_of_day": hour_input,
                "day_of_week": dow_input,
                "is_rush_hour": rush_input,
                "historical_avg_risk": hist_input,
            }
            result = predictor.predict(features)
            risk_level = result["risk_level"]
            risk_score = result["risk_score"]
            probs = result["probabilities"]
            feat_imp = result.get("feature_importance", {})
            contributing = result.get("contributing_factors", [])
        except Exception as e:
            # Fallback: rule-based
            score_raw = (
                nm_input * 0.4 + v_input * 0.2 +
                (3.0 - ttc_input) * 0.5 + crit_input * 1.2 +
                rush_input * 2.0 + hist_input * 3.0
            )
            risk_score = min(1.0, score_raw / 15.0)
            risk_level = "High" if risk_score > 0.65 else ("Medium" if risk_score > 0.4 else "Low")
            probs = {
                "Low": max(0, 1-risk_score-0.1),
                "Medium": 0.2,
                "High": min(1, risk_score),
            }
            feat_imp = {}
            contributing = ["Computed with rule-based fallback"]

        risk_color = RISK_COLORS[risk_level]

        # ── Result Display ────────────────────────────────────────────────────
        col_gauge, col_probs, col_factors = st.columns([1.2, 1, 1.5])

        with col_gauge:
            fig_g = _make_gauge(risk_level, risk_score)
            st.plotly_chart(fig_g, use_container_width=True, key="risk_gauge")

            st.markdown(f"""
            <div style="text-align:center; margin-top:-0.5rem;">
                <div style="color:#64748b; font-size:0.75rem; margin-bottom:0.4rem;">
                    Forecast window: next 15 minutes
                </div>
                <div style="background:{RISK_BG[risk_level]}; border:1px solid {RISK_BORDER[risk_level]};
                            border-radius:8px; padding:0.75rem;">
                    <div style="color:{risk_color}; font-weight:800; font-size:1.1rem;">
                        ⚠️ {risk_level.upper()} RISK
                    </div>
                    <div style="color:#94a3b8; font-size:0.78rem; margin-top:0.25rem;">
                        Score: {risk_score:.4f}
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_probs:
            st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                        text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
                        Class Probabilities</div>""", unsafe_allow_html=True)
            for label, prob in probs.items():
                bar_color = RISK_COLORS.get(label, "#6b7280")
                pct = int(prob * 100)
                st.markdown(f"""
                <div style="margin-bottom:0.6rem;">
                    <div style="display:flex; justify-content:space-between; margin-bottom:3px;">
                        <span style="color:#94a3b8; font-size:0.82rem; font-weight:600;">{label}</span>
                        <span style="color:{bar_color}; font-weight:700; font-size:0.82rem;">{prob:.1%}</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.05); border-radius:4px; height:8px;">
                        <div style="background:{bar_color}; width:{pct}%; height:100%;
                                    border-radius:4px; transition:width 0.5s;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

        with col_factors:
            st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                        text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
                        Contributing Factors</div>""", unsafe_allow_html=True)
            for factor in contributing:
                st.markdown(f"""
                <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                            border-left:3px solid {risk_color}; border-radius:6px;
                            padding:0.6rem 0.75rem; margin-bottom:0.4rem;
                            color:#cbd5e1; font-size:0.82rem;">
                    {factor}
                </div>
                """, unsafe_allow_html=True)

        # ── Feature Importance ─────────────────────────────────────────────────
        if feat_imp:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                        text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                        Model Feature Importance (XGBoost)</div>""", unsafe_allow_html=True)
            fi_df = pd.DataFrame([
                {"Feature": FEATURES_INFO.get(k, (k,))[0], "Importance": v}
                for k, v in sorted(feat_imp.items(), key=lambda x: -x[1])
            ])
            fig_fi = px.bar(
                fi_df, x="Importance", y="Feature", orientation="h",
                color="Importance",
                color_continuous_scale=["#3b82f6", "#8b5cf6", "#ef4444"],
                template="plotly_dark",
            )
            fig_fi.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=10, b=0), height=280, font_color="#94a3b8",
                xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
                yaxis=dict(gridcolor="rgba(0,0,0,0)"),
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_fi, use_container_width=True)

    # ── Historical Risk Timeline ───────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem;">
                Historical Risk — Last 7 Days</div>""", unsafe_allow_html=True)

    if not risk_df.empty:
        risk_df = risk_df.sort_values("timestamp")
        risk_df["hour"] = pd.to_datetime(risk_df["timestamp"]).dt.hour
        risk_df["date"] = pd.to_datetime(risk_df["timestamp"]).dt.date

        fig_hist = go.Figure()
        fig_hist.add_trace(go.Scatter(
            x=risk_df["timestamp"], y=risk_df["risk_score"],
            mode="lines", line=dict(color="#3b82f6", width=1.5),
            fill="tozeroy", fillcolor="#3b82f620",
            name="Risk Score",
        ))
        # Threshold lines
        fig_hist.add_hline(y=0.65, line_dash="dash", line_color="#ef4444",
                           annotation_text="High threshold", annotation_font_color="#ef4444",
                           annotation_font_size=10)
        fig_hist.add_hline(y=0.4, line_dash="dash", line_color="#f59e0b",
                           annotation_text="Medium threshold", annotation_font_color="#f59e0b",
                           annotation_font_size=10)

        # Rush-hour bands (approximate)
        for h in [7, 8, 9, 17, 18, 19]:
            pass  # Would add vertical bands in a real implementation

        fig_hist.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=240, font_color="#94a3b8",
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Time"),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Risk Score", range=[0, 1]),
            showlegend=False,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

        # ── Heatmap: Hour × Day ───────────────────────────────────────────────
        st.markdown("""<div style="color:#94a3b8; font-size:0.8rem; font-weight:600;
                    text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.5rem; margin-top:0.5rem;">
                    Risk Heatmap: Hour × Day of Week</div>""", unsafe_allow_html=True)

        risk_df["dow"] = pd.to_datetime(risk_df["timestamp"]).dt.dayofweek
        heatmap_data = risk_df.groupby(["dow", "hour"])["risk_score"].mean().reset_index()
        pivot = heatmap_data.pivot(index="dow", columns="hour", values="risk_score").fillna(0)

        dow_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        fig_hm = go.Figure(go.Heatmap(
            z=pivot.values,
            x=list(range(24)),
            y=[dow_labels[i] for i in pivot.index],
            colorscale=[[0, "#10b98120"], [0.5, "#f59e0b80"], [1, "#ef4444"]],
            showscale=True,
            colorbar=dict(
                title=dict(text="Risk", font=dict(color="#94a3b8")),
                tickfont=dict(color="#94a3b8"),
            ),
            hovertemplate="Day: %{y}<br>Hour: %{x}:00<br>Risk: %{z:.3f}<extra></extra>",
        ))
        fig_hm.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=220, font_color="#94a3b8",
            xaxis=dict(title="Hour of Day", tickmode="linear", dtick=2,
                       gridcolor="rgba(255,255,255,0.03)"),
            yaxis=dict(gridcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig_hm, use_container_width=True)
    else:
        st.info("No historical risk data available.")
