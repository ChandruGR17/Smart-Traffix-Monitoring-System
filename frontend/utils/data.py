"""
Shared data-access helpers for the Streamlit frontend.
Reads directly from the SQLite database (no HTTP round-trip needed).
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent.parent / "traffix.db"
DATABASE_URL = f"sqlite:///{DB_PATH}"

_engine = None
_Session = None


def _get_session():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
        _Session = sessionmaker(bind=_engine)
    return _Session()


def get_junctions() -> pd.DataFrame:
    db = _get_session()
    try:
        from backend.app.models.junction import Junction
        rows = db.query(Junction).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([{
            "id": j.id, "name": j.name, "location": j.location,
            "latitude": j.latitude, "longitude": j.longitude,
            "description": j.description,
        } for j in rows])
    finally:
        db.close()


def get_videos(junction_id=None) -> pd.DataFrame:
    db = _get_session()
    try:
        from backend.app.models.video import Video
        q = db.query(Video)
        if junction_id:
            q = q.filter(Video.junction_id == junction_id)
        rows = q.order_by(Video.created_at.desc()).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([{
            "id": v.id, "junction_id": v.junction_id, "filename": v.filename,
            "status": v.status, "duration_seconds": v.duration_seconds,
            "fps": v.fps, "resolution": v.resolution,
            "processing_progress": v.processing_progress,
            "analysis_summary": v.analysis_summary,
            "created_at": v.created_at, "processed_at": v.processed_at,
        } for v in rows])
    finally:
        db.close()


def get_violations(junction_id=None, video_id=None) -> pd.DataFrame:
    db = _get_session()
    try:
        from backend.app.models.violation import Violation
        q = db.query(Violation)
        if junction_id:
            q = q.filter(Violation.junction_id == junction_id)
        if video_id:
            q = q.filter(Violation.video_id == video_id)
        rows = q.all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([{
            "id": v.id, "junction_id": v.junction_id, "video_id": v.video_id,
            "violation_type": v.violation_type, "vehicle_class": v.vehicle_class,
            "vehicle_id": v.vehicle_id, "timestamp_seconds": v.timestamp_seconds,
            "confidence": v.confidence, "severity": v.severity,
            "created_at": v.created_at,
        } for v in rows])
    finally:
        db.close()


def get_near_misses(junction_id=None, video_id=None) -> pd.DataFrame:
    db = _get_session()
    try:
        from backend.app.models.near_miss import NearMiss
        q = db.query(NearMiss)
        if junction_id:
            q = q.filter(NearMiss.junction_id == junction_id)
        if video_id:
            q = q.filter(NearMiss.video_id == video_id)
        rows = q.all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([{
            "id": nm.id, "junction_id": nm.junction_id, "video_id": nm.video_id,
            "vehicle_id_a": nm.vehicle_id_a, "vehicle_id_b": nm.vehicle_id_b,
            "vehicle_class_a": nm.vehicle_class_a, "vehicle_class_b": nm.vehicle_class_b,
            "interaction_type": nm.interaction_type, "ttc_value": nm.ttc_value,
            "pet_value": nm.pet_value, "severity": nm.severity,
            "frame_start": nm.frame_start, "frame_end": nm.frame_end,
            "timestamp_start": nm.timestamp_start, "timestamp_end": nm.timestamp_end,
            "min_distance_px": nm.min_distance_px, "created_at": nm.created_at,
        } for nm in rows])
    finally:
        db.close()


def get_risk_snapshots(junction_id=None, limit=200) -> pd.DataFrame:
    db = _get_session()
    try:
        from backend.app.models.junction import RiskSnapshot
        q = db.query(RiskSnapshot)
        if junction_id:
            q = q.filter(RiskSnapshot.junction_id == junction_id)
        rows = q.order_by(RiskSnapshot.timestamp.desc()).limit(limit).all()
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([{
            "id": r.id, "junction_id": r.junction_id,
            "timestamp": r.timestamp, "risk_level": r.risk_level,
            "risk_score": r.risk_score, "near_miss_count": r.near_miss_count,
            "violation_count": r.violation_count, "vehicle_count": r.vehicle_count,
            "avg_speed": r.avg_speed,
        } for r in rows])
    finally:
        db.close()


def get_overview_stats() -> dict:
    db = _get_session()
    try:
        from backend.app.models.junction import Junction, RiskSnapshot
        from backend.app.models.video import Video
        from backend.app.models.violation import Violation
        from backend.app.models.near_miss import NearMiss
        return {
            "junctions": db.query(Junction).count(),
            "videos": db.query(Video).filter(Video.status == "done").count(),
            "violations": db.query(Violation).count(),
            "near_misses": db.query(NearMiss).count(),
            "critical_nm": db.query(NearMiss).filter(NearMiss.severity == "critical").count(),
            "high_risk": db.query(RiskSnapshot).filter(RiskSnapshot.risk_level == "High").count(),
        }
    finally:
        db.close()
