"""
Live Analysis Page - Simulates real-time vehicle detection output
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np
import time
import random

from frontend.utils.data import get_junctions, get_videos


def _draw_fake_frame(frame_num: int, width=640, height=360):
    """Generate a synthetic annotated frame visualization using Plotly."""
    rng = np.random.default_rng(frame_num % 100)
    n_vehicles = rng.integers(3, 9)

    colors_map = {
        "car": "#3b82f6", "motorbike": "#f59e0b",
        "bus": "#10b981", "truck": "#8b5cf6"
    }
    classes = ["car", "motorbike", "bus", "truck"]
    class_probs = [0.5, 0.25, 0.15, 0.1]

    fig = go.Figure()

    # Dark background
    fig.add_shape(type="rect", x0=0, y0=0, x1=width, y1=height,
                  fillcolor="#0d1117", line_color="#30363d", line_width=2)

    # Road markings
    for x in range(0, width, 60):
        fig.add_shape(type="rect", x0=x, y0=height//2-3, x1=x+35, y1=height//2+3,
                      fillcolor="#f1f5f920", line_width=0)
    # Stop line
    fig.add_shape(type="line", x0=0, y0=height*0.65, x1=width, y1=height*0.65,
                  line=dict(color="#ef4444", width=2, dash="dash"))
    fig.add_annotation(x=width-60, y=height*0.65-10, text="STOP LINE",
                       font=dict(color="#ef4444", size=9), showarrow=False)

    # Grid overlay
    for y in range(0, height, 80):
        fig.add_shape(type="line", x0=0, y0=y, x1=width, y1=y,
                      line=dict(color="rgba(255,255,255,0.03)", width=1))

    vehicles = []
    for i in range(n_vehicles):
        cls = rng.choice(classes, p=class_probs)
        x1 = float(rng.integers(20, width - 180))
        y1 = float(rng.integers(20, height - 100))
        bw = float(rng.integers(80, 160)) if cls in ("bus", "truck") else float(rng.integers(50, 100))
        bh = float(rng.integers(50, 90)) if cls in ("bus", "truck") else float(rng.integers(35, 65))
        x2, y2 = min(x1 + bw, width - 10), min(y1 + bh, height - 10)
        track_id = i + 1 + frame_num % 5
        color = colors_map[cls]
        conf = round(rng.uniform(0.65, 0.97), 2)

        fig.add_shape(type="rect", x0=x1, y0=y1, x1=x2, y1=y2,
                      line=dict(color=color, width=2),
                      fillcolor=f"{color}18")
        # Label
        fig.add_shape(type="rect", x0=x1, y0=y1-18, x1=x1+90, y1=y1,
                      fillcolor=color, line_width=0)
        fig.add_annotation(
            x=x1+45, y=y1-9,
            text=f"#{track_id} {cls} {conf}",
            font=dict(color="white", size=8), showarrow=False,
        )
        cx, cy = (x1+x2)/2, (y1+y2)/2
        fig.add_trace(go.Scatter(
            x=[cx], y=[cy], mode="markers",
            marker=dict(color=color, size=5), showlegend=False,
        ))
        vehicles.append({"id": track_id, "class": cls, "conf": conf, "x": cx, "y": cy})

    # Near-miss indicator
    if n_vehicles >= 2 and frame_num % 7 == 0:
        v1, v2 = vehicles[0], vehicles[1]
        fig.add_shape(type="line", x0=v1["x"], y0=v1["y"], x1=v2["x"], y1=v2["y"],
                      line=dict(color="#ef4444", width=1, dash="dot"))
        mx, my = (v1["x"]+v2["x"])/2, (v1["y"]+v2["y"])/2
        fig.add_annotation(x=mx, y=my, text="⚡ TTC: 0.8s",
                           font=dict(color="#ef4444", size=10, family="JetBrains Mono"),
                           bgcolor="#ef444430", bordercolor="#ef4444",
                           borderwidth=1, borderpad=4, showarrow=False)

    # Overlay text
    fig.add_annotation(
        x=10, y=height-10,
        xanchor="left", yanchor="bottom",
        text=f"🚦 TRAFFIX | Frame {frame_num:04d} | {n_vehicles} objects",
        font=dict(color="#10b981", size=11, family="JetBrains Mono"),
        showarrow=False,
    )
    fig.add_annotation(
        x=width-10, y=height-10,
        xanchor="right", yanchor="bottom",
        text=f"{frame_num/25:.1f}s",
        font=dict(color="#94a3b8", size=10, family="JetBrains Mono"),
        showarrow=False,
    )

    fig.update_layout(
        width=width, height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0d1117",
        xaxis=dict(range=[0, width], showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(range=[0, height], showgrid=False, zeroline=False,
                   showticklabels=False, scaleanchor="x", scaleratio=1),
        showlegend=False,
    )
    return fig, vehicles


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        🎥 Live Analysis
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        Real-time YOLO detection · ByteTrack tracking · Live near-miss overlay
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()
    if junctions_df.empty:
        st.info("No junctions found. Run seed script first.")
        return

    col_ctrl, col_vid = st.columns([1, 2.5])

    with col_ctrl:
        st.markdown("""
        <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:1.25rem;">
        <h3 style="color:#f1f5f9; font-size:0.95rem; font-weight:700; margin:0 0 1rem;">
            ⚙️ Playback Settings
        </h3>
        """, unsafe_allow_html=True)

        junction = st.selectbox("Junction", junctions_df["name"].tolist())
        playback_speed = st.slider("Playback Speed", 0.5, 3.0, 1.0, 0.5, key="pb_speed")
        show_ttc = st.checkbox("Show TTC overlay", value=True)
        show_tracks = st.checkbox("Show tracking lines", value=True)
        frame_skip = st.slider("Frame skip", 1, 10, 3)

        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Live stats panel
        st.markdown("""
        <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:1.25rem;">
        <h3 style="color:#f1f5f9; font-size:0.95rem; font-weight:700; margin:0 0 0.75rem;">
            📊 Live Counts
        </h3>
        """, unsafe_allow_html=True)

        metric_holders = {
            "vehicles": st.empty(),
            "near_misses": st.empty(),
            "violations": st.empty(),
            "risk": st.empty(),
        }
        st.markdown("</div>", unsafe_allow_html=True)

        play = st.button("▶ Play / Resume", key="play_btn")
        stop = st.button("⏹ Stop", key="stop_btn")

    with col_vid:
        frame_placeholder = st.empty()
        progress_placeholder = st.empty()

        st.markdown("""
        <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:1rem; margin-top:0.75rem;">
        <h3 style="color:#f1f5f9; font-size:0.9rem; font-weight:600; margin:0 0 0.5rem;">
            🗒️ Detection Log
        </h3>
        """, unsafe_allow_html=True)
        log_placeholder = st.empty()
        st.markdown("</div>", unsafe_allow_html=True)

    if play:
        total_frames = 150
        nm_count = 0
        v_count = 0
        log_entries = []

        for frame_idx in range(0, total_frames, frame_skip):
            fig, vehicles = _draw_fake_frame(frame_idx)
            frame_placeholder.plotly_chart(fig, use_container_width=True, key=f"frame_{frame_idx}")
            progress_placeholder.progress(frame_idx / total_frames)

            # Update live stats
            is_nm_frame = (frame_idx % 7 == 0 and len(vehicles) >= 2)
            is_v_frame = (frame_idx % 15 == 0)

            if is_nm_frame:
                nm_count += 1
                log_entries.append(
                    f"⚡ Frame {frame_idx:04d} · Near-miss #{nm_count} detected (TTC=0.8s)"
                )
            if is_v_frame and frame_idx > 0:
                v_count += 1
                log_entries.append(
                    f"🚫 Frame {frame_idx:04d} · Violation #{v_count} — stop_line"
                )

            metric_holders["vehicles"].metric("🚗 Vehicles", len(vehicles))
            metric_holders["near_misses"].metric("⚡ Near Misses", nm_count)
            metric_holders["violations"].metric("🚫 Violations", v_count)

            risk = "🔴 High" if nm_count > 5 else ("🟡 Medium" if nm_count > 2 else "🟢 Low")
            metric_holders["risk"].metric("🔮 Risk", risk)

            log_placeholder.code(
                "\n".join(log_entries[-15:]) if log_entries else "Waiting…",
                language="",
            )

            time.sleep(0.08 / playback_speed)

        st.success(f"✅ Playback complete — {nm_count} near-misses, {v_count} violations detected")
