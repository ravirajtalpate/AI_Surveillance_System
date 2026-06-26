from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np
from deep_sort_realtime.deepsort_tracker import DeepSort

from src.detection.yolo_detector import Detection


@dataclass
class TrackedObject:
    track_id: int
    bbox: tuple[int, int, int, int]
    class_name: str
    centroid: tuple[int, int]
    velocity: tuple[float, float]
    timestamp: float
    trajectory: list[tuple[int, int]] = field(default_factory=list)


class DeepSORTTracker:
    def __init__(self, config: dict) -> None:
        trk_cfg = config["tracking"]
        self.tracker = DeepSort(
            max_age=trk_cfg["max_age"],
            n_init=trk_cfg["n_init"],
            max_iou_distance=trk_cfg["max_iou_distance"],
            max_cosine_distance=trk_cfg["max_cosine_distance"],
            nn_budget=trk_cfg["nn_budget"],
        )
        self._previous_centroids: dict[int, tuple[int, int, float]] = {}
        self._trajectories: dict[int, list[tuple[int, int]]] = {}

    def update(
        self, detections: list[Detection], frame: np.ndarray
    ) -> list[TrackedObject]:
        if not detections:
            self.tracker.update_tracks([], frame=frame)
            return []

        raw_detections = []
        for det in detections:
            x1, y1, x2, y2 = det.bbox
            w = x2 - x1
            h = y2 - y1
            raw_detections.append(([x1, y1, w, h], det.confidence, det.class_name))

        tracks = self.tracker.update_tracks(raw_detections, frame=frame)
        now = time.time()
        tracked_objects: list[TrackedObject] = []

        for track in tracks:
            if not track.is_confirmed():
                continue
            track_id = track.track_id
            ltrb = track.to_ltrb()
            x1, y1, x2, y2 = map(int, ltrb)
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2

            vx, vy = 0.0, 0.0
            if track_id in self._previous_centroids:
                px, py, pt = self._previous_centroids[track_id]
                dt = now - pt
                if dt > 0:
                    vx = (cx - px) / dt
                    vy = (cy - py) / dt

            self._previous_centroids[track_id] = (cx, cy, now)

            if track_id not in self._trajectories:
                self._trajectories[track_id] = []
            self._trajectories[track_id].append((cx, cy))
            if len(self._trajectories[track_id]) > 300:
                self._trajectories[track_id] = self._trajectories[track_id][-300:]

            det_class = track.det_class if track.det_class else "person"
            tracked_objects.append(
                TrackedObject(
                    track_id=track_id,
                    bbox=(x1, y1, x2, y2),
                    class_name=det_class,
                    centroid=(cx, cy),
                    velocity=(vx, vy),
                    timestamp=now,
                    trajectory=list(self._trajectories[track_id]),
                )
            )

        active_ids = {t.track_id for t in tracked_objects}
        stale = [tid for tid in self._previous_centroids if tid not in active_ids]
        for tid in stale:
            self._previous_centroids.pop(tid, None)
            self._trajectories.pop(tid, None)

        return tracked_objects
