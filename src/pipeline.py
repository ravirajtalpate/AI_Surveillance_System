from __future__ import annotations

import time

import cv2
import numpy as np

from src.alerts.alert_manager import AlertManager
from src.detection.yolo_detector import YOLODetector
from src.threat_analysis.threat_detector import ThreatDetector, ThreatEvent
from src.threat_analysis.zone_manager import ZoneManager
from src.tracking.deep_sort_tracker import DeepSORTTracker, TrackedObject
from src.utils.visualizer import draw_info_panel, draw_threats, draw_tracks


class SurveillancePipeline:
    def __init__(self, config: dict) -> None:
        self.config = config
        self.detector = YOLODetector(config)
        self.tracker = DeepSORTTracker(config)
        self.zone_manager = ZoneManager()
        self.threat_detector = ThreatDetector(config, self.zone_manager)
        self.alert_manager = AlertManager(config)

        self._frame_count = 0
        self._fps = 0.0
        self._last_time = time.time()

    def process_frame(
        self, frame: np.ndarray
    ) -> tuple[np.ndarray, list[TrackedObject], list[ThreatEvent]]:
        self._frame_count += 1
        now = time.time()
        elapsed = now - self._last_time
        if elapsed >= 1.0:
            self._fps = self._frame_count / elapsed
            self._frame_count = 0
            self._last_time = now

        detections = self.detector.detect(frame)
        tracked_objects = self.tracker.update(detections, frame)
        threats = self.threat_detector.analyze(tracked_objects)
        triggered_alerts = self.alert_manager.process_threats(threats)

        annotated = frame.copy()
        annotated = self.zone_manager.draw_zones(annotated)
        annotated = draw_tracks(annotated, tracked_objects)
        annotated = draw_threats(annotated, triggered_alerts)
        annotated = draw_info_panel(
            annotated, len(tracked_objects), len(triggered_alerts), self._fps
        )

        return annotated, tracked_objects, threats

    def get_fps(self) -> float:
        return self._fps

    def get_alert_history(self) -> list[dict]:
        return self.alert_manager.get_alert_history()
