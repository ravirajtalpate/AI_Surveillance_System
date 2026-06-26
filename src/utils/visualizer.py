from __future__ import annotations

import cv2
import numpy as np

from src.threat_analysis.threat_detector import ThreatEvent, ThreatSeverity, ThreatType
from src.tracking.deep_sort_tracker import TrackedObject

_SEVERITY_COLORS = {
    ThreatSeverity.LOW: (0, 255, 0),
    ThreatSeverity.MEDIUM: (0, 255, 255),
    ThreatSeverity.HIGH: (0, 128, 255),
    ThreatSeverity.CRITICAL: (0, 0, 255),
}

_TRACK_COLORS = [
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (255, 255, 0),
    (255, 0, 255),
    (0, 255, 255),
    (128, 0, 255),
    (255, 128, 0),
    (0, 128, 255),
    (128, 255, 0),
]


def _track_color(track_id: int) -> tuple[int, int, int]:
    return _TRACK_COLORS[track_id % len(_TRACK_COLORS)]


def draw_tracks(
    frame: np.ndarray,
    tracked_objects: list[TrackedObject],
    draw_trajectory: bool = True,
) -> np.ndarray:
    for obj in tracked_objects:
        color = _track_color(obj.track_id)
        x1, y1, x2, y2 = obj.bbox
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        label = f"ID:{obj.track_id} {obj.class_name}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(frame, (x1, y1 - th - 8), (x1 + tw + 4, y1), color, -1)
        cv2.putText(
            frame, label, (x1 + 2, y1 - 4),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1,
        )

        if draw_trajectory and len(obj.trajectory) > 1:
            pts = np.array(obj.trajectory, dtype=np.int32).reshape(-1, 1, 2)
            cv2.polylines(frame, [pts], False, color, 2)

    return frame


def draw_threats(
    frame: np.ndarray, threats: list[ThreatEvent]
) -> np.ndarray:
    for threat in threats:
        color = _SEVERITY_COLORS.get(threat.severity, (0, 0, 255))
        cx, cy = threat.location

        if threat.threat_type == ThreatType.ALTERCATION:
            cv2.circle(frame, (cx, cy), 60, color, 3)
        elif threat.threat_type == ThreatType.INTRUSION:
            cv2.drawMarker(
                frame, (cx, cy), color,
                cv2.MARKER_TILTED_CROSS, 40, 3,
            )
        else:
            cv2.circle(frame, (cx, cy), 40, color, 2)

        label = f"{threat.threat_type.value} [{threat.severity.value}]"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        cv2.rectangle(
            frame, (cx - tw // 2 - 2, cy - 50 - th - 4),
            (cx + tw // 2 + 2, cy - 46), color, -1,
        )
        cv2.putText(
            frame, label, (cx - tw // 2, cy - 50),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2,
        )

    return frame


def draw_info_panel(
    frame: np.ndarray,
    num_tracked: int,
    num_threats: int,
    fps: float,
) -> np.ndarray:
    h, w = frame.shape[:2]
    panel_h = 40
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, panel_h), (0, 0, 0), -1)
    frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

    info = (
        f"Tracked: {num_tracked}  |  "
        f"Threats: {num_threats}  |  "
        f"FPS: {fps:.1f}"
    )
    cv2.putText(
        frame, info, (10, 28),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2,
    )
    return frame
