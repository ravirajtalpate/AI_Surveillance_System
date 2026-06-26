from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from ultralytics import YOLO


@dataclass
class Detection:
    bbox: tuple[int, int, int, int]  # x1, y1, x2, y2
    confidence: float
    class_id: int
    class_name: str


class YOLODetector:
    def __init__(self, config: dict) -> None:
        det_cfg = config["detection"]
        self.model = YOLO(det_cfg["model"])
        self.confidence_threshold = det_cfg["confidence_threshold"]
        self.iou_threshold = det_cfg["iou_threshold"]
        self.device = det_cfg["device"]
        self.target_classes = set(det_cfg["target_classes"])

    def detect(self, frame: np.ndarray) -> list[Detection]:
        results = self.model.predict(
            frame,
            conf=self.confidence_threshold,
            iou=self.iou_threshold,
            device=self.device,
            verbose=False,
        )
        detections: list[Detection] = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue
            for box in boxes:
                class_id = int(box.cls[0])
                if class_id not in self.target_classes:
                    continue
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                confidence = float(box.conf[0])
                class_name = self.model.names[class_id]
                detections.append(
                    Detection(
                        bbox=(x1, y1, x2, y2),
                        confidence=confidence,
                        class_id=class_id,
                        class_name=class_name,
                    )
                )
        return detections
