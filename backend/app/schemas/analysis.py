"""
Pydantic schemas for Video, Violation, and NearMiss
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


# ── Video ──────────────────────────────────────────────────────────────────────

class VideoOut(BaseModel):
    id: int
    junction_id: int
    filename: str
    status: str
    duration_seconds: Optional[float] = None
    frame_count: Optional[int] = None
    fps: Optional[float] = None
    resolution: Optional[str] = None
    processing_progress: float
    analysis_summary: Optional[Dict[str, Any]] = None
    created_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── Violation ─────────────────────────────────────────────────────────────────

class ViolationOut(BaseModel):
    id: int
    junction_id: int
    video_id: int
    violation_type: str
    vehicle_id: Optional[int] = None
    vehicle_class: Optional[str] = None
    frame_number: int
    timestamp_seconds: float
    confidence: float
    severity: str
    clip_path: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Near Miss ─────────────────────────────────────────────────────────────────

class NearMissOut(BaseModel):
    id: int
    junction_id: int
    video_id: int
    vehicle_id_a: int
    vehicle_id_b: int
    vehicle_class_a: Optional[str] = None
    vehicle_class_b: Optional[str] = None
    interaction_type: str
    ttc_value: float
    pet_value: Optional[float] = None
    severity: str
    frame_start: int
    frame_end: int
    timestamp_start: float
    timestamp_end: float
    min_distance_px: Optional[float] = None
    clip_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
