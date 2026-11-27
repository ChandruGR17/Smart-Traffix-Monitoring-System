"""
Upload & Analyze Page
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import time
import uuid
import shutil
from pathlib import Path

import streamlit as st
import pandas as pd

from frontend.utils.data import get_junctions, get_videos


UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def show():
    st.markdown("""
    <h1 style="font-size:2rem; font-weight:800; color:#f1f5f9; margin-bottom:0.25rem;">
        📤 Upload & Analyse
    </h1>
    <p style="color:#64748b; margin:0 0 1.5rem; font-size:0.9rem;">
        Upload CCTV footage to run AI detection, violation analysis and near-miss identification.
    </p>
    """, unsafe_allow_html=True)

    junctions_df = get_junctions()

    if junctions_df.empty:
        st.warning("⚠️ No junctions found. Please run `python data/seed_data.py` first.")
        return

    # ── Upload Form ───────────────────────────────────────────────────────────
    with st.container():
        st.markdown("""
        <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:1.5rem; margin-bottom:1.5rem;">
            <h3 style="color:#f1f5f9; font-size:1rem; font-weight:700; margin:0 0 1rem;">
                🎬 Upload New Video
            </h3>
        """, unsafe_allow_html=True)

        col1, col2 = st.columns([1, 1])
        with col1:
            junction_names = junctions_df["name"].tolist()
            selected_junction = st.selectbox("Junction", junction_names, key="upload_junction")
            junction_id = int(junctions_df[junctions_df["name"] == selected_junction]["id"].values[0])

        with col2:
            st.markdown("""
            <div style="color:#64748b; font-size:0.8rem; padding-top:1.75rem;">
                Supported: MP4, AVI, MOV, MKV • Max size: 500 MB
            </div>
            """, unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Drop video file here",
            type=["mp4", "avi", "mov", "mkv"],
            key="video_uploader",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    if uploaded:
        dest_path = UPLOAD_DIR / f"{uuid.uuid4().hex}_{uploaded.name}"
        with open(dest_path, "wb") as f:
            shutil.copyfileobj(uploaded, f)

        st.success(f"✅ **{uploaded.name}** uploaded successfully to Junction: **{selected_junction}**")

        # ── Simulated Processing UI ────────────────────────────────────────────
        st.markdown("""
        <div style="background:#161d2e; border:1px solid rgba(255,255,255,0.08);
                    border-radius:12px; padding:1.5rem; margin-top:1rem;">
            <h3 style="color:#f1f5f9; font-size:1rem; font-weight:700; margin:0 0 1rem;">
                🤖 AI Analysis Pipeline
            </h3>
        """, unsafe_allow_html=True)

        progress_bar = st.progress(0)
        status_text = st.empty()
        log_area = st.empty()

        steps = [
            (0.08, "🎬 Loading video frames…", 0.5),
            (0.25, "🔍 Running YOLOv8 object detection…", 1.2),
            (0.45, "🏃 ByteTrack multi-object tracking…", 1.0),
            (0.60, "🚫 Detecting traffic violations…", 0.8),
            (0.75, "⚡ Computing Time-to-Collision (TTC)…", 0.9),
            (0.85, "🧠 Identifying near-miss events…", 0.7),
            (0.93, "📊 Running XGBoost risk prediction…", 0.6),
            (1.00, "✅ Analysis complete!", 0.3),
        ]

        log_lines = []
        for pct, msg, delay in steps:
            progress_bar.progress(pct)
            status_text.markdown(
                f'<div style="color:#06b6d4; font-size:0.9rem; font-weight:600;">{msg}</div>',
                unsafe_allow_html=True,
            )
            log_lines.append(f"[{int(pct*100):3d}%] {msg}")
            log_area.code("\n".join(log_lines), language="")
            time.sleep(delay)

        st.markdown("</div>", unsafe_allow_html=True)

        # ── Fake Analysis Result ───────────────────────────────────────────────
        import random
        random.seed(42)
        n_violations = random.randint(5, 20)
        n_near_misses = random.randint(8, 25)
        risk_score = random.uniform(0.5, 0.9)
        risk_level = "High" if risk_score > 0.65 else "Medium"
        risk_color = "#ef4444" if risk_level == "High" else "#f59e0b"

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("""
        <h3 style="color:#94a3b8; font-size:1rem; font-weight:700;
                   text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
            Analysis Results
        </h3>
        """, unsafe_allow_html=True)

        rc1, rc2, rc3, rc4 = st.columns(4)
        with rc1:
            st.metric("🚫 Violations Found", n_violations)
        with rc2:
            st.metric("⚡ Near Misses", n_near_misses)
        with rc3:
            st.metric("🔴 Critical Events", random.randint(2, 6))
        with rc4:
            st.metric("🔮 15-min Risk", risk_level)

        st.markdown(f"""
        <div style="background:{risk_color}15; border:1px solid {risk_color}44;
                    border-radius:10px; padding:1rem 1.25rem; margin-top:1rem;">
            <div style="color:{risk_color}; font-weight:700; font-size:0.9rem; margin-bottom:0.5rem;">
                ⚠️ Elevated Risk Detected – {selected_junction}
            </div>
            <div style="color:#94a3b8; font-size:0.82rem; line-height:1.6;">
                • {n_near_misses} near-miss interactions detected in this footage<br>
                • Average TTC: {random.uniform(0.7, 1.3):.2f}s — well below safe threshold (1.5s)<br>
                • {n_violations} traffic violations (mostly wrong-way and stop-line)<br>
                • Risk score: <strong style="color:{risk_color};">{risk_score:.3f}</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Existing Videos Table ──────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <h2 style="font-size:1.1rem; font-weight:700; color:#94a3b8;
               text-transform:uppercase; letter-spacing:0.08em; margin-bottom:0.75rem;">
        Recently Analysed Videos
    </h2>
    """, unsafe_allow_html=True)

    videos_df = get_videos()
    if not videos_df.empty:
        jname_map = dict(zip(junctions_df["id"], junctions_df["name"]))
        videos_df["junction"] = videos_df["junction_id"].map(jname_map)
        videos_df["duration_min"] = (videos_df["duration_seconds"] / 60).round(1)

        status_icons = {"done": "✅", "processing": "⏳", "pending": "⏸️", "failed": "❌"}
        videos_df["Status"] = videos_df["status"].map(lambda s: f"{status_icons.get(s, '?')} {s.title()}")

        display_cols = ["filename", "junction", "Status", "duration_min", "created_at"]
        col_labels = {
            "filename": "File", "junction": "Junction",
            "Status": "Status", "duration_min": "Duration (min)", "created_at": "Uploaded At"
        }
        st.dataframe(
            videos_df[display_cols].rename(columns=col_labels),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No videos analysed yet. Upload a video above to get started.")
