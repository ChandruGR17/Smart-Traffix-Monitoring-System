"""
Violation Detector
-------------------
Analyses tracked objects to identify:
  1. Wrong-way driving  – vehicle moving against expected traffic flow
  2. Stop-line crossing – vehicle crosses a configured stop-line while in "red" phase
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from .video_processor import TrackedObject, FrameResult

logger = logging.getLogger(__name__)


@dataclass
class DetectedViolation:
    violation_type: str           # "wrong_way" | "red_light" | "stop_line"
    vehicle_id: int
    vehicle_class: str
    frame_number: int
    timestamp_sec: float
    confidence: float
    bbox: Tuple[float, float, float, float]
    severity: str                 # "low" | "medium" | "high"
    details: str


class ViolationDetector:
    """
    Stateful violation detector.  Call `update(frame_result)` on each processed
    frame to accumulate violation events.
    """

    def __init__(
        self,
        expected_flow_direction: float = 0.0,   # degrees; 0 = right, 90 = down
        flow_tolerance_deg: float = 60.0,
        stop_line_y: Optional[float] = None,     # pixel y-coordinate
        fps: float = 25.0,
    ):
        """
        Parameters
        ----------
        expected_flow_direction : float
            Dominant traffic direction in degrees (0 = →, 90 = ↓).
        flow_tolerance_deg : float
            Angular tolerance; vehicles outside ±tolerance are flagged.
        stop_line_y : float or None
            Horizontal stop-line y-pixel.  Set per junction/video.
        fps : float
            Frames per second of the source video.
        """
        self.expected_dir = expected_flow_direction
        self.tolerance = flow_tolerance_deg
        self.stop_line_y = stop_line_y
        self.fps = fps

        # Track history: track_id → list of recent centers
        self._history: Dict[int, List[Tuple[float, float]]] = {}
        # Track IDs already flagged for wrong-way (avoid duplicate events)
        self._flagged_wrong_way: set = set()
        # Track IDs already flagged for stop-line crossing
        self._flagged_stop_line: set = set()

        self.violations: List[DetectedViolation] = []

    # ── Public API ────────────────────────────────────────────────────────────

    def update(self, frame_result: FrameResult) -> List[DetectedViolation]:
        """Process one frame and return any new violations detected."""
        new_violations: List[DetectedViolation] = []

        for obj in frame_result.objects:
            # Update center history
            if obj.track_id not in self._history:
                self._history[obj.track_id] = []
            self._history[obj.track_id].append(obj.center)
            if len(self._history[obj.track_id]) > 10:
                self._history[obj.track_id].pop(0)

            # 1. Wrong-way check
            v = self._check_wrong_way(obj)
            if v:
                new_violations.append(v)

            # 2. Stop-line check
            v = self._check_stop_line(obj, frame_result)
            if v:
                new_violations.append(v)

        self.violations.extend(new_violations)
        return new_violations

    # ── Detection Logic ───────────────────────────────────────────────────────

    def _check_wrong_way(self, obj: TrackedObject) -> Optional[DetectedViolation]:
        if obj.track_id in self._flagged_wrong_way:
            return None
        if obj.vehicle_class == "pedestrian":
            return None

        history = self._history.get(obj.track_id, [])
        if len(history) < 5:
            return None

        # Compute mean displacement over last 5 frames
        dx = history[-1][0] - history[-5][0]
        dy = history[-1][1] - history[-5][1]
        speed = math.hypot(dx, dy)
        if speed < 3.0:   # too slow / stationary
            return None

        actual_deg = math.degrees(math.atan2(dy, dx)) % 360
        expected_deg = self.expected_dir % 360
        diff = abs(actual_deg - expected_deg)
        if diff > 180:
            diff = 360 - diff

        # Vehicle is going roughly opposite direction
        if diff > (180 - self.tolerance):
            self._flagged_wrong_way.add(obj.track_id)
            return DetectedViolation(
                violation_type="wrong_way",
                vehicle_id=obj.track_id,
                vehicle_class=obj.class_name,
                frame_number=obj.frame_number,
                timestamp_sec=obj.timestamp_sec,
                confidence=min(0.95, diff / 180),
                bbox=obj.bbox,
                severity="high",
                details=f"Vehicle moving at {actual_deg:.0f}°; expected ~{expected_deg:.0f}°",
            )
        return None

    def _check_stop_line(
        self, obj: TrackedObject, frame_result: FrameResult
    ) -> Optional[DetectedViolation]:
        if self.stop_line_y is None:
            return None
        if obj.track_id in self._flagged_stop_line:
            return None
        if obj.vehicle_class == "pedestrian":
            return None

        history = self._history.get(obj.track_id, [])
        if len(history) < 2:
            return None

        prev_y = history[-2][1]
        curr_y = history[-1][1]

        # Vehicle crossed the line downward (entering intersection)
        if prev_y < self.stop_line_y <= curr_y:
            self._flagged_stop_line.add(obj.track_id)
            return DetectedViolation(
                violation_type="stop_line",
                vehicle_id=obj.track_id,
                vehicle_class=obj.class_name,
                frame_number=obj.frame_number,
                timestamp_sec=obj.timestamp_sec,
                confidence=0.82,
                bbox=obj.bbox,
                severity="medium",
                details=f"Vehicle crossed stop-line at y={self.stop_line_y:.0f}px",
            )
        return None
