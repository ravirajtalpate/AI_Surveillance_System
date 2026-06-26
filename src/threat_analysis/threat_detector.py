from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from enum import Enum

from src.threat_analysis.zone_manager import ZoneManager
from src.tracking.deep_sort_tracker import TrackedObject


class ThreatType(Enum):
    LOITERING = "Loitering"
    ALTERCATION = "Altercation"
    INTRUSION = "Intrusion"


class ThreatSeverity(Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


@dataclass
class ThreatEvent:
    threat_type: ThreatType
    severity: ThreatSeverity
    description: str
    involved_tracks: list[int]
    location: tuple[int, int]
    timestamp: float
    zone_name: str | None = None


@dataclass
class _LoiterRecord:
    first_seen: float = 0.0
    positions: list[tuple[int, int]] = field(default_factory=list)


class ThreatDetector:
    def __init__(self, config: dict, zone_manager: ZoneManager) -> None:
        self.zone_manager = zone_manager
        ta_cfg = config["threat_analysis"]

        self.loitering_enabled = ta_cfg["loitering"]["enabled"]
        self.loiter_time = ta_cfg["loitering"]["time_threshold_seconds"]
        self.loiter_displacement = ta_cfg["loitering"]["min_displacement_pixels"]

        self.altercation_enabled = ta_cfg["altercation"]["enabled"]
        self.proximity_threshold = ta_cfg["altercation"]["proximity_threshold_pixels"]
        self.velocity_threshold = ta_cfg["altercation"]["velocity_threshold"]
        self.min_people_altercation = ta_cfg["altercation"]["min_people"]

        self.intrusion_enabled = ta_cfg["intrusion"]["enabled"]

        self._loiter_records: dict[int, _LoiterRecord] = {}
        self._active_threats: list[ThreatEvent] = []

    def analyze(self, tracked_objects: list[TrackedObject]) -> list[ThreatEvent]:
        self._active_threats = []

        if self.loitering_enabled:
            self._detect_loitering(tracked_objects)
        if self.altercation_enabled:
            self._detect_altercation(tracked_objects)
        if self.intrusion_enabled:
            self._detect_intrusion(tracked_objects)

        active_ids = {t.track_id for t in tracked_objects}
        stale = [tid for tid in self._loiter_records if tid not in active_ids]
        for tid in stale:
            del self._loiter_records[tid]

        return self._active_threats

    def _detect_loitering(self, tracked_objects: list[TrackedObject]) -> None:
        now = time.time()
        for obj in tracked_objects:
            tid = obj.track_id
            if tid not in self._loiter_records:
                self._loiter_records[tid] = _LoiterRecord(
                    first_seen=now, positions=[obj.centroid]
                )
                continue

            record = self._loiter_records[tid]
            record.positions.append(obj.centroid)
            if len(record.positions) > 500:
                record.positions = record.positions[-500:]

            elapsed = now - record.first_seen
            if elapsed < self.loiter_time:
                continue

            first = record.positions[0]
            last = record.positions[-1]
            displacement = math.sqrt(
                (last[0] - first[0]) ** 2 + (last[1] - first[1]) ** 2
            )
            if displacement < self.loiter_displacement:
                zone = self.zone_manager.get_zone_for_point(*obj.centroid)
                zone_name = zone.name if zone else None
                severity = ThreatSeverity.HIGH if zone and zone.zone_type == "restricted" else ThreatSeverity.MEDIUM
                self._active_threats.append(
                    ThreatEvent(
                        threat_type=ThreatType.LOITERING,
                        severity=severity,
                        description=(
                            f"Person (ID: {tid}) loitering for {elapsed:.0f}s "
                            f"with {displacement:.0f}px displacement"
                        ),
                        involved_tracks=[tid],
                        location=obj.centroid,
                        timestamp=now,
                        zone_name=zone_name,
                    )
                )

    def _detect_altercation(self, tracked_objects: list[TrackedObject]) -> None:
        if len(tracked_objects) < self.min_people_altercation:
            return

        now = time.time()
        people = [o for o in tracked_objects if o.class_name == "person"]

        for i in range(len(people)):
            for j in range(i + 1, len(people)):
                a, b = people[i], people[j]
                dist = math.sqrt(
                    (a.centroid[0] - b.centroid[0]) ** 2
                    + (a.centroid[1] - b.centroid[1]) ** 2
                )
                if dist > self.proximity_threshold:
                    continue

                vel_a = math.sqrt(a.velocity[0] ** 2 + a.velocity[1] ** 2)
                vel_b = math.sqrt(b.velocity[0] ** 2 + b.velocity[1] ** 2)
                if vel_a < self.velocity_threshold and vel_b < self.velocity_threshold:
                    continue

                mid_x = (a.centroid[0] + b.centroid[0]) // 2
                mid_y = (a.centroid[1] + b.centroid[1]) // 2
                zone = self.zone_manager.get_zone_for_point(mid_x, mid_y)
                self._active_threats.append(
                    ThreatEvent(
                        threat_type=ThreatType.ALTERCATION,
                        severity=ThreatSeverity.CRITICAL,
                        description=(
                            f"Potential altercation between persons "
                            f"(IDs: {a.track_id}, {b.track_id}), "
                            f"distance: {dist:.0f}px, "
                            f"velocities: {vel_a:.1f}, {vel_b:.1f}"
                        ),
                        involved_tracks=[a.track_id, b.track_id],
                        location=(mid_x, mid_y),
                        timestamp=now,
                        zone_name=zone.name if zone else None,
                    )
                )

    def _detect_intrusion(self, tracked_objects: list[TrackedObject]) -> None:
        restricted_zones = self.zone_manager.get_restricted_zones()
        if not restricted_zones:
            return

        now = time.time()
        for obj in tracked_objects:
            for zone in restricted_zones:
                if zone.contains_point(*obj.centroid):
                    self._active_threats.append(
                        ThreatEvent(
                            threat_type=ThreatType.INTRUSION,
                            severity=ThreatSeverity.HIGH,
                            description=(
                                f"Person (ID: {obj.track_id}) intruded "
                                f"into restricted zone '{zone.name}'"
                            ),
                            involved_tracks=[obj.track_id],
                            location=obj.centroid,
                            timestamp=now,
                            zone_name=zone.name,
                        )
                    )
