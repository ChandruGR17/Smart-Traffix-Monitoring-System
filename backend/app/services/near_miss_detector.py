"""
Near-Miss Detector
-------------------
Uses Time-to-Collision (TTC) and Post-Encroachment Time (PET) to detect
dangerous interactions between tracked vehicles.

TTC  < threshold  →  imminent collision risk (near-miss)
PET  < threshold  →  sequential near-miss (one vehicle cleared space just in time)
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from .video_processor import TrackedObject, FrameResult

logger = logging.getLogger(__name__)


@dataclass
class NearMissEvent:
    vehicle_id_a: int
    vehicle_id_b: int
    vehicle_class_a: str
    vehicle_class_b: str
    interaction_type: str         # crossing / following / merging / overtaking
    ttc_value: float              # seconds  (lower = more dangerous)
    pet_value: Optional[float]    # seconds
    severity: str                 # low / medium / high / critical
    frame_start: int
    frame_end: int
    timestamp_start: float
    timestamp_end: float
    min_distance_px: float
    bbox_a: Tuple[float, float, float, float]
    bbox_b: Tuple[float, float, float, float]


def _bbox_iou(a: Tuple, b: Tuple) -> float:
    """Intersection-over-Union for two [x1,y1,x2,y2] boxes."""
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1 = max(ax1, bx1); iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2); iy2 = min(ay2, by2)
    iw = max(0, ix2 - ix1); ih = max(0, iy2 - iy1)
    inter = iw * ih
    if inter == 0:
        return 0.0
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    return inter / (area_a + area_b - inter)


def _center_distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _classify_interaction(
    vel_a: Optional[Tuple[float, float]],
    vel_b: Optional[Tuple[float, float]],
    angle_ab: float,
) -> str:
    if vel_a is None or vel_b is None:
        return "unknown"
    da = math.degrees(math.atan2(vel_a[1], vel_a[0])) % 360
    db = math.degrees(math.atan2(vel_b[1], vel_b[0])) % 360
    angle_diff = abs(da - db)
    if angle_diff > 180:
        angle_diff = 360 - angle_diff

    if angle_diff < 30:
        return "following"
    elif angle_diff < 60:
        return "merging"
    elif angle_diff < 150:
        return "crossing"
    else:
        return "overtaking"


class NearMissDetector:
    """
    Stateful near-miss detector.
    Call `update(frame_result, fps)` on each processed frame.
    """

    TTC_CRITICAL = 0.5    # seconds
    TTC_HIGH     = 1.0
    TTC_MEDIUM   = 1.5    # our threshold
    TTC_LOW      = 2.5

    PROXIMITY_PX = 120    # pixels; pairs farther than this are ignored

    def __init__(self, fps: float = 25.0):
        self.fps = fps
        self._history: Dict[int, List[Tuple[float, float]]] = {}  # track_id → centers
        self._velocities: Dict[int, Tuple[float, float]] = {}
        self._active_events: Dict[Tuple[int, int], dict] = {}     # pair → event state
        self.events: List[NearMissEvent] = []

    # ── Public API ────────────────────────────────────────────────────────────

    def update(self, frame_result: FrameResult) -> List[NearMissEvent]:
        """Process one frame; return any newly completed near-miss events."""
        frame_idx = frame_result.frame_number
        ts = frame_result.timestamp_sec
        new_events: List[NearMissEvent] = []

        # Update histories
        present_ids = set()
        obj_map: Dict[int, TrackedObject] = {}
        for obj in frame_result.objects:
            if obj.vehicle_class == "pedestrian":
                continue
            present_ids.add(obj.track_id)
            obj_map[obj.track_id] = obj
            if obj.track_id not in self._history:
                self._history[obj.track_id] = []
            self._history[obj.track_id].append(obj.center)
            if len(self._history[obj.track_id]) > 15:
                self._history[obj.track_id].pop(0)
            if obj.velocity:
                self._velocities[obj.track_id] = obj.velocity

        # Check all pairs
        ids = list(present_ids)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                id_a, id_b = ids[i], ids[j]
                pair = (min(id_a, id_b), max(id_a, id_b))
                obj_a = obj_map[id_a]
                obj_b = obj_map[id_b]

                dist = _center_distance(obj_a.center, obj_b.center)
                if dist > self.PROXIMITY_PX:
                    # Far apart; close any active event for this pair
                    if pair in self._active_events:
                        ev = self._finalize_event(pair, frame_idx, ts, obj_a, obj_b)
                        if ev:
                            new_events.append(ev)
                    continue

                ttc = self._compute_ttc(id_a, id_b, dist)
                if ttc is not None and ttc < self.TTC_MEDIUM:
                    if pair not in self._active_events:
                        self._active_events[pair] = {
                            "frame_start": frame_idx,
                            "ts_start": ts,
                            "min_ttc": ttc,
                            "min_dist": dist,
                            "bbox_a": obj_a.bbox,
                            "bbox_b": obj_b.bbox,
                        }
                    else:
                        st = self._active_events[pair]
                        st["min_ttc"] = min(st["min_ttc"], ttc)
                        st["min_dist"] = min(st["min_dist"], dist)
                else:
                    if pair in self._active_events:
                        ev = self._finalize_event(pair, frame_idx, ts, obj_a, obj_b)
                        if ev:
                            new_events.append(ev)

        self.events.extend(new_events)
        return new_events

    # ── Internal ──────────────────────────────────────────────────────────────

    def _compute_ttc(
        self, id_a: int, id_b: int, current_dist: float
    ) -> Optional[float]:
        """
        Estimate TTC using the closing speed between two tracked objects.
        TTC = current_distance / closing_speed
        """
        hist_a = self._history.get(id_a, [])
        hist_b = self._history.get(id_b, [])
        if len(hist_a) < 3 or len(hist_b) < 3:
            return None

        # Distance 3 frames ago vs now
        old_dist = _center_distance(hist_a[-3], hist_b[-3])
        closing_speed_px_per_frame = (old_dist - current_dist) / 3.0

        if closing_speed_px_per_frame <= 0:
            return None   # vehicles are separating

        closing_speed_px_per_sec = closing_speed_px_per_frame * self.fps
        if closing_speed_px_per_sec < 1e-3:
            return None

        return current_dist / closing_speed_px_per_sec

    def _ttc_to_severity(self, ttc: float) -> str:
        if ttc < self.TTC_CRITICAL:
            return "critical"
        elif ttc < self.TTC_HIGH:
            return "high"
        elif ttc < self.TTC_MEDIUM:
            return "medium"
        else:
            return "low"

    def _finalize_event(
        self,
        pair: Tuple[int, int],
        frame_end: int,
        ts_end: float,
        obj_a: TrackedObject,
        obj_b: TrackedObject,
    ) -> Optional[NearMissEvent]:
        state = self._active_events.pop(pair, None)
        if state is None:
            return None

        # Require the event to last at least 3 frames
        if (frame_end - state["frame_start"]) < 3:
            return None

        vel_a = self._velocities.get(obj_a.track_id)
        vel_b = self._velocities.get(obj_b.track_id)
        angle = math.degrees(
            math.atan2(
                obj_b.center[1] - obj_a.center[1],
                obj_b.center[0] - obj_a.center[0],
            )
        )
        interaction = _classify_interaction(vel_a, vel_b, angle)
        severity = self._ttc_to_severity(state["min_ttc"])

        return NearMissEvent(
            vehicle_id_a=pair[0],
            vehicle_id_b=pair[1],
            vehicle_class_a=obj_a.class_name,
            vehicle_class_b=obj_b.class_name,
            interaction_type=interaction,
            ttc_value=round(state["min_ttc"], 3),
            pet_value=None,   # PET computed separately for sequential conflicts
            severity=severity,
            frame_start=state["frame_start"],
            frame_end=frame_end,
            timestamp_start=state["ts_start"],
            timestamp_end=ts_end,
            min_distance_px=round(state["min_dist"], 1),
            bbox_a=state["bbox_a"],
            bbox_b=state["bbox_b"],
        )
