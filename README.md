# Traffix 🚦 — AI-Powered Smart Traffic Safety System

> *Don't just monitor traffic. Understand road danger.*

## Overview

Traffix is a full-stack AI system that analyses CCTV footage to:
- **Detect** vehicles and pedestrians using YOLOv8
- **Track** movements frame-by-frame with ByteTrack
- **Identify** traffic violations (wrong-way, stop-line crossing)
- **Detect near-miss incidents** using Time-to-Collision (TTC) analysis
- **Predict** junction risk levels for the **next 15 minutes** using XGBoost

## Project Structure

```
traffix/
├── backend/
│   └── app/
│       ├── main.py                    # FastAPI application
│       ├── api/                       # REST endpoints
│       │   ├── junctions.py
│       │   ├── videos.py
│       │   └── analytics.py
│       ├── core/
│       │   ├── config.py              # Settings
│       │   └── database.py            # SQLite/PostgreSQL ORM
│       ├── models/                    # SQLAlchemy tables
│       │   ├── junction.py
│       │   ├── video.py
│       │   ├── violation.py
│       │   └── near_miss.py
│       └── services/                  # AI pipeline
│           ├── video_processor.py     # YOLOv8 + ByteTrack
│           ├── violation_detector.py  # Traffic violation logic
│           ├── near_miss_detector.py  # TTC-based near-miss detection
│           ├── risk_predictor.py      # XGBoost risk forecasting
│           └── analysis_pipeline.py   # Orchestration
├── frontend/
│   ├── app.py                         # Streamlit entry point
│   ├── pages/
│   │   ├── home.py                    # Dashboard overview
│   │   ├── upload.py                  # Video upload
│   │   ├── live_analysis.py           # Real-time detection view
│   │   ├── violations.py              # Violations table & charts
│   │   ├── near_misses.py             # Near-miss gallery
│   │   ├── junction_comparison.py     # Cross-junction analytics
│   │   └── risk_forecast.py           # 15-min risk prediction
│   └── utils/data.py                  # DB query helpers
├── data/
│   └── seed_data.py                   # Synthetic data seeder
├── ml/
│   └── models/                        # Saved model artifacts
├── requirements.txt
├── start.py                           # Quick-start script
└── docker-compose.yml
```

## Quick Start

### 1. Install Dependencies

```bash
cd traffix
pip install -r requirements.txt
```

### 2. Seed the Database

```bash
python -m data.seed_data
```

This creates 3 Bengaluru junctions with ~30 days of synthetic data.

### 3. Run Everything

**Option A – Quick Start Script:**
```bash
python start.py
```

**Option B – Manual:**
```bash
# Terminal 1 – API
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2 – Dashboard
streamlit run frontend/app.py --theme.base dark \
  --theme.primaryColor "#3b82f6" \
  --theme.backgroundColor "#0a0d14" \
  --theme.secondaryBackgroundColor "#111827" \
  --theme.textColor "#f1f5f9"
```

### 4. Open

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:8501 |
| API | http://localhost:8000 |
| API Docs | http://localhost:8000/docs |

## Features

### 🎥 Video Processing
- Upload any CCTV footage (MP4/AVI/MOV)
- YOLOv8 detects cars, bikes, buses, trucks, pedestrians
- ByteTrack assigns persistent track IDs across frames

### 🚫 Violation Detection
- **Wrong-way driving** – vehicle moving against expected traffic flow
- **Stop-line crossing** – vehicle crosses stop-line during red phase

### ⚡ Near-Miss Detection
- **Time-to-Collision (TTC)** < 1.5s flags a near-miss
- **Post-Encroachment Time (PET)** for sequential conflicts
- Interaction types: crossing, following, merging, overtaking
- Severity: critical (<0.5s), high (<1.0s), medium (<1.5s)

### 🔮 15-Minute Risk Forecast
XGBoost model trained on these features:
| Feature | Description |
|---------|-------------|
| `near_miss_count` | Near misses in current window |
| `critical_nm_count` | TTC < 0.5s events |
| `avg_ttc` | Average TTC of near misses |
| `violation_count` | Violations detected |
| `vehicle_count` | Total vehicle detections |
| `is_rush_hour` | Peak hour (7-9am, 5-7pm) |
| `historical_avg_risk` | Historical average risk score |

### 🏙️ Danger Fingerprint
Per-junction profile showing:
- Dominant interaction type (crossing vs. merging vs. following)
- Risky time windows (heatmap)
- TTC distribution
- Risk score history

## The Core Research Question

> Does near-miss information improve traffic-risk forecasting beyond ordinary violation counts and traffic volume?

**Traffix's hypothesis:** Yes. A junction with frequent near-misses but few actual violations is MORE dangerous than one with many violations but rare near-misses.

## Technology Stack

| Component | Technology |
|-----------|-----------|
| Detection | YOLOv8 (ultralytics) |
| Tracking | ByteTrack (via ultralytics) |
| Near-miss | TTC + PET metrics |
| Prediction | XGBoost + scikit-learn |
| Backend | FastAPI + SQLAlchemy |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Dashboard | Streamlit + Plotly |
| Video | OpenCV |

## API Endpoints

```
GET  /api/v1/junctions/              List all junctions
POST /api/v1/junctions/              Create junction
GET  /api/v1/junctions/{id}/risk-history  Risk snapshots
GET  /api/v1/junctions/{id}/danger-fingerprint

POST /api/v1/videos/upload           Upload & process video
GET  /api/v1/videos/{id}/violations
GET  /api/v1/videos/{id}/near-misses

GET  /api/v1/analytics/overview
GET  /api/v1/analytics/junction-summary
GET  /api/v1/analytics/risk-timeline/{junction_id}
POST /api/v1/analytics/predict-risk
GET  /api/v1/analytics/danger-fingerprint/{junction_id}
```

## Team & Timeline

- 3-person team, 12-week project
- Week 1–3: Detection & tracking pipeline
- Week 4–6: Violation & near-miss modules
- Week 7–9: Risk prediction model
- Week 10–11: Dashboard & API
- Week 12: Testing, evaluation, presentation

---

*Final Year Project — AI-Powered Traffic Safety Research*
