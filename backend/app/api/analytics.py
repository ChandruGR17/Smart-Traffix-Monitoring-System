"""
Analytics API routes - aggregated statistics, comparisons and predictions
"""
from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models.junction import Junction, RiskSnapshot
from ..models.violation import Violation
from ..models.near_miss import NearMiss
from ..models.video import Video
from ..services.risk_predictor import RiskPredictor, FEATURES
from ..core.config import settings

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _get_predictor() -> RiskPredictor:
    from ..services.analysis_pipeline import get_risk_predictor
    return get_risk_predictor()


@router.get("/overview")
def system_overview(db: Session = Depends(get_db)):
    """High-level KPIs for the home dashboard."""
    junctions = db.query(Junction).count()
    videos = db.query(Video).filter(Video.status == "done").count()
    violations = db.query(Violation).count()
    near_misses = db.query(NearMiss).count()
    critical_nm = db.query(NearMiss).filter(NearMiss.severity == "critical").count()

    latest_risks = (
        db.query(RiskSnapshot)
        .order_by(RiskSnapshot.timestamp.desc())
        .limit(50)
        .all()
    )
    high_risk = sum(1 for r in latest_risks if r.risk_level == "High")

    return {
        "total_junctions": junctions,
        "videos_analyzed": videos,
        "total_violations": violations,
        "total_near_misses": near_misses,
        "critical_near_misses": critical_nm,
        "high_risk_assessments": high_risk,
    }


@router.get("/junction-summary")
def junction_summary(db: Session = Depends(get_db)):
    """Per-junction summary stats for comparison view."""
    junctions = db.query(Junction).all()
    result = []
    for j in junctions:
        nm_count = db.query(NearMiss).filter(NearMiss.junction_id == j.id).count()
        v_count = db.query(Violation).filter(Violation.junction_id == j.id).count()
        critical = db.query(NearMiss).filter(
            NearMiss.junction_id == j.id,
            NearMiss.severity == "critical",
        ).count()
        latest_risk = (
            db.query(RiskSnapshot)
            .filter(RiskSnapshot.junction_id == j.id)
            .order_by(RiskSnapshot.timestamp.desc())
            .first()
        )
        result.append({
            "id": j.id,
            "name": j.name,
            "location": j.location,
            "near_misses": nm_count,
            "violations": v_count,
            "critical_near_misses": critical,
            "latest_risk_level": latest_risk.risk_level if latest_risk else "Unknown",
            "latest_risk_score": latest_risk.risk_score if latest_risk else 0.0,
        })
    return result


@router.get("/risk-timeline/{junction_id}")
def risk_timeline(
    junction_id: int,
    hours: int = 24,
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours)
    snaps = (
        db.query(RiskSnapshot)
        .filter(
            RiskSnapshot.junction_id == junction_id,
            RiskSnapshot.timestamp >= since,
        )
        .order_by(RiskSnapshot.timestamp.asc())
        .all()
    )
    return [
        {
            "timestamp": s.timestamp.isoformat(),
            "risk_level": s.risk_level,
            "risk_score": s.risk_score,
            "near_miss_count": s.near_miss_count,
            "violation_count": s.violation_count,
        }
        for s in snaps
    ]


@router.post("/predict-risk")
def predict_risk(payload: dict, db: Session = Depends(get_db)):
    """
    Predict risk for the next 15 minutes given a feature vector.
    Payload keys: near_miss_count, violation_count, vehicle_count,
                  avg_ttc, critical_nm_count, hour_of_day, day_of_week,
                  is_rush_hour, historical_avg_risk
    """
    predictor = _get_predictor()
    return predictor.predict(payload)


@router.get("/near-miss-heatmap/{junction_id}")
def near_miss_heatmap(junction_id: int, db: Session = Depends(get_db)):
    """Returns hour-of-day near-miss counts for heatmap visualization."""
    nms = db.query(NearMiss).filter(NearMiss.junction_id == junction_id).all()
    hourly = [0] * 24
    for nm in nms:
        hour = int(nm.timestamp_start // 3600) % 24
        hourly[hour] += 1
    return {"hours": list(range(24)), "counts": hourly}


@router.get("/violation-breakdown/{junction_id}")
def violation_breakdown(junction_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Violation.violation_type, func.count(Violation.id).label("count"))
        .filter(Violation.junction_id == junction_id)
        .group_by(Violation.violation_type)
        .all()
    )
    return [{"type": r[0], "count": r[1]} for r in rows]


@router.get("/danger-fingerprint/{junction_id}")
def compute_danger_fingerprint(junction_id: int, db: Session = Depends(get_db)):
    """Compute and return the danger fingerprint for a junction."""
    j = db.query(Junction).get(junction_id)
    if not j:
        raise HTTPException(404, "Junction not found")

    nms = db.query(NearMiss).filter(NearMiss.junction_id == junction_id).all()
    violations = db.query(Violation).filter(Violation.junction_id == junction_id).all()
    risk_snaps = db.query(RiskSnapshot).filter(RiskSnapshot.junction_id == junction_id).all()

    # Conflict type distribution
    interaction_counts: dict = {}
    for nm in nms:
        t = nm.interaction_type or "unknown"
        interaction_counts[t] = interaction_counts.get(t, 0) + 1

    # Peak hours
    hourly_nm = [0] * 24
    for nm in nms:
        h = int(nm.timestamp_start // 3600) % 24
        hourly_nm[h] += 1
    peak_hours = sorted(range(24), key=lambda h: -hourly_nm[h])[:3]

    # Risk distribution
    risk_dist = {"Low": 0, "Medium": 0, "High": 0}
    for s in risk_snaps:
        risk_dist[s.risk_level] = risk_dist.get(s.risk_level, 0) + 1

    # Severity breakdown
    severity_dist: dict = {}
    for nm in nms:
        s = nm.severity
        severity_dist[s] = severity_dist.get(s, 0) + 1

    fingerprint = {
        "junction_id": junction_id,
        "junction_name": j.name,
        "total_near_misses": len(nms),
        "total_violations": len(violations),
        "interaction_types": interaction_counts,
        "peak_hours": peak_hours,
        "risk_distribution": risk_dist,
        "severity_distribution": severity_dist,
        "avg_ttc": (
            sum(nm.ttc_value for nm in nms) / len(nms) if nms else None
        ),
        "dominant_violation": (
            max(
                set(v.violation_type for v in violations),
                key=lambda t: sum(1 for v in violations if v.violation_type == t),
            ) if violations else None
        ),
    }

    # Persist
    j.danger_fingerprint = fingerprint
    db.commit()

    return fingerprint
