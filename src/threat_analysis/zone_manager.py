from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np
from shapely.geometry import Point, Polygon


@dataclass
class SecurityZone:
    name: str
    zone_id: str
    polygon_points: list[tuple[int, int]]
    zone_type: str  # "restricted", "monitored", "safe"
    color: tuple[int, int, int] = (0, 0, 255)
    _shapely_polygon: Polygon | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self._shapely_polygon = Polygon(self.polygon_points)
        color_map = {
            "restricted": (0, 0, 255),
            "monitored": (0, 165, 255),
            "safe": (0, 255, 0),
        }
        self.color = color_map.get(self.zone_type, (0, 0, 255))

    def contains_point(self, x: int, y: int) -> bool:
        if self._shapely_polygon is None:
            return False
        return self._shapely_polygon.contains(Point(x, y))


class ZoneManager:
    def __init__(self) -> None:
        self.zones: dict[str, SecurityZone] = {}

    def add_zone(self, zone: SecurityZone) -> None:
        self.zones[zone.zone_id] = zone

    def remove_zone(self, zone_id: str) -> None:
        self.zones.pop(zone_id, None)

    def get_zone_for_point(self, x: int, y: int) -> SecurityZone | None:
        for zone in self.zones.values():
            if zone.contains_point(x, y):
                return zone
        return None

    def get_restricted_zones(self) -> list[SecurityZone]:
        return [z for z in self.zones.values() if z.zone_type == "restricted"]

    def draw_zones(self, frame: np.ndarray) -> np.ndarray:
        overlay = frame.copy()
        for zone in self.zones.values():
            pts = np.array(zone.polygon_points, dtype=np.int32)
            cv2.fillPoly(overlay, [pts], zone.color)
            cv2.polylines(frame, [pts], True, zone.color, 2)
            centroid_x = int(np.mean([p[0] for p in zone.polygon_points]))
            centroid_y = int(np.mean([p[1] for p in zone.polygon_points]))
            label = f"{zone.name} ({zone.zone_type})"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(
                frame,
                (centroid_x - tw // 2 - 2, centroid_y - th - 4),
                (centroid_x + tw // 2 + 2, centroid_y + 2),
                zone.color,
                -1,
            )
            cv2.putText(
                frame,
                label,
                (centroid_x - tw // 2, centroid_y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
            )
        return cv2.addWeighted(overlay, 0.2, frame, 0.8, 0)

    def create_default_zones(self, frame_width: int, frame_height: int) -> None:
        margin = 50
        self.add_zone(
            SecurityZone(
                name="Entry Gate",
                zone_id="zone_entry",
                polygon_points=[
                    (margin, margin),
                    (frame_width // 4, margin),
                    (frame_width // 4, frame_height // 3),
                    (margin, frame_height // 3),
                ],
                zone_type="monitored",
            )
        )
        self.add_zone(
            SecurityZone(
                name="Restricted Area",
                zone_id="zone_restricted",
                polygon_points=[
                    (frame_width * 3 // 4, margin),
                    (frame_width - margin, margin),
                    (frame_width - margin, frame_height // 3),
                    (frame_width * 3 // 4, frame_height // 3),
                ],
                zone_type="restricted",
            )
        )
