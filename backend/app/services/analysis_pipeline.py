"""
Analysis Orchestrator
----------------------
Ties together VideoProcessor → ViolationDetector → NearMissDetector → RiskPredictor
into a single pipeline for a given uploaded video.
"""
from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from sqlalchemy.orm import Session

from ..core.config import settings
from ..models.junction import Junction, RiskSnapshot
from ..models.video import Video
from ..models.violation import Violation
from ..models.near_miss import NearMiss
from .video_processor import VideoProcessor, FrameResult
from .violation_detector import ViolationDetector, DetectedViolation
from .near_miss_detector import NearMissDetector, NearMissEvent
from .risk_predictor import RiskPredictor

logger = logging.getLogger(__name__)

_risk_predictor: Optional[RiskPredictor] = None


def get_risk_predictor() -> RiskPredictor:
    global _risk_predictor
    if _risk_predictor is None:
        model_path = settings.MODEL_DIR / "risk_model.pkl"
        _risk_predictor = RiskPredictor(model_path=model_path)
    return _risk_predictor


class AnalysisPipeline:
    def __init__(self, db: Session):
        self.db = db
        self.processor = VideoProcessor(
            model_name=settings.YOLO_MODEL,
            conf=settings.CONF_THRESHOLD,
        )

    def run(
        self,
        video_id: int,
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ) -> Dict:
        """Run the full analysis pipeline for a video record."""
        db = self.db
        video: Video = db.query(Video).get(video_id)
        if not video:
            raise ValueError(f"Video {video_id} not found")

        def _prog(pct: float, msg: str = ""):
            video.processing_progress = pct
            if msg:
                video.processing_log = (video.processing_log or "") + f"\n{msg}"
            db.commit()
            if progress_callback:
                progress_callback(pct, msg)

        try:
            video.status = "processing"
            db.commit()

            _prog(0.02, "Starting video processing…")

            # ── 1. Video Processing ───────────────────────────────────────────
            output_path = str(
                settings.PROCESSED_DIR / f"{uuid.uuid4().hex}_annotated.mp4"
            )

            frame_results: List[FrameResult] = self.processor.process_video(
                input_path=video.original_path,
                output_path=output_path,
                progress_callback=lambda p: _prog(p * 0.6, ""),
            )
            video.processed_path = output_path
            fps = self.processor._model.predictor.dataset.fps if (
                not self.processor._use_mock and
                hasattr(self.processor._model, "predictor") and
                self.processor._model.predictor is not None and
                hasattr(self.processor._model.predictor, "dataset")
            ) else 25.0

            _prog(0.6, f"Detected objects in {len(frame_results)} frames")

            # ── 2. Violation Detection ────────────────────────────────────────
            vd = ViolationDetector(
                expected_flow_direction=0.0,
                flow_tolerance_deg=55.0,
                stop_line_y=None,
                fps=fps,
            )
            all_violations: List[DetectedViolation] = []
            for fr in frame_results:
                new_v = vd.update(fr)
                all_violations.extend(new_v)

            _prog(0.72, f"Found {len(all_violations)} violations")

            # ── 3. Near-Miss Detection ────────────────────────────────────────
            nmd = NearMissDetector(fps=fps)
            for fr in frame_results:
                nmd.update(fr)
            all_near_misses: List[NearMissEvent] = nmd.events

            _prog(0.84, f"Found {len(all_near_misses)} near-miss events")

            # ── 4. Persist to DB ──────────────────────────────────────────────
            for v in all_violations:
                db.add(Violation(
                    junction_id=video.junction_id,
                    video_id=video.id,
                    violation_type=v.violation_type,
                    vehicle_id=v.vehicle_id,
                    vehicle_class=v.vehicle_class,
                    frame_number=v.frame_number,
                    timestamp_seconds=v.timestamp_sec,
                    confidence=v.confidence,
                    bbox_json=list(v.bbox),
                    severity=v.severity,
                ))

            for nm in all_near_misses:
                db.add(NearMiss(
                    junction_id=video.junction_id,
                    video_id=video.id,
                    vehicle_id_a=nm.vehicle_id_a,
                    vehicle_id_b=nm.vehicle_id_b,
                    vehicle_class_a=nm.vehicle_class_a,
                    vehicle_class_b=nm.vehicle_class_b,
                    interaction_type=nm.interaction_type,
                    ttc_value=nm.ttc_value,
                    pet_value=nm.pet_value,
                    severity=nm.severity,
                    frame_start=nm.frame_start,
                    frame_end=nm.frame_end,
                    timestamp_start=nm.timestamp_start,
                    timestamp_end=nm.timestamp_end,
                    min_distance_px=nm.min_distance_px,
                    bbox_a_json=list(nm.bbox_a),
                    bbox_b_json=list(nm.bbox_b),
                ))

            # ── 5. Risk Prediction ────────────────────────────────────────────
            critical_nm = sum(1 for nm in all_near_misses if nm.severity == "critical")
            avg_ttc = (
                sum(nm.ttc_value for nm in all_near_misses) / len(all_near_misses)
                if all_near_misses else 3.0
            )
            total_vehicles = sum(len(fr.objects) for fr in frame_results)
            now = datetime.utcnow()
            features = {
                "near_miss_count": len(all_near_misses),
                "violation_count": len(all_violations),
                "vehicle_count": total_vehicles,
                "avg_ttc": avg_ttc,
                "critical_nm_count": critical_nm,
                "hour_of_day": now.hour,
                "day_of_week": now.weekday(),
                "is_rush_hour": 1 if now.hour in (7, 8, 9, 17, 18, 19) else 0,
                "historical_avg_risk": 0.5,  # default; updated after multiple analyses
            }
            predictor = get_risk_predictor()
            prediction = predictor.predict(features)

            risk_snap = RiskSnapshot(
                junction_id=video.junction_id,
                risk_level=prediction["risk_level"],
                risk_score=prediction["risk_score"],
                near_miss_count=len(all_near_misses),
                violation_count=len(all_violations),
                vehicle_count=total_vehicles,
                avg_speed=0.0,
                features_json=features,
            )
            db.add(risk_snap)

            # ── 6. Update Video Record ────────────────────────────────────────
            summary = {
                "total_frames": len(frame_results),
                "violations": len(all_violations),
                "near_misses": len(all_near_misses),
                "risk_level": prediction["risk_level"],
                "risk_score": prediction["risk_score"],
                "contributing_factors": prediction["contributing_factors"],
                "feature_importance": prediction["feature_importance"],
                "probabilities": prediction["probabilities"],
            }
            video.analysis_summary = summary
            video.status = "done"
            video.processing_progress = 1.0
            video.processed_at = datetime.utcnow()
            db.commit()

            _prog(1.0, "Analysis complete")
            return summary

        except Exception as exc:
            logger.exception("Pipeline error")
            video.status = "failed"
            video.processing_log = (video.processing_log or "") + f"\nERROR: {exc}"
            db.commit()
            raise
