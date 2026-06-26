import time

from src.threat_analysis.threat_detector import ThreatDetector, ThreatType
from src.threat_analysis.zone_manager import SecurityZone, ZoneManager
from src.tracking.deep_sort_tracker import TrackedObject


def _make_config():
    return {
        "threat_analysis": {
            "loitering": {
                "enabled": True,
                "time_threshold_seconds": 1,
                "min_displacement_pixels": 20,
            },
            "altercation": {
                "enabled": True,
                "proximity_threshold_pixels": 100,
                "velocity_threshold": 5.0,
                "min_people": 2,
            },
            "intrusion": {"enabled": True},
        }
    }


def _make_tracked(track_id, cx, cy, vx=0.0, vy=0.0):
    return TrackedObject(
        track_id=track_id,
        bbox=(cx - 25, cy - 60, cx + 25, cy + 60),
        class_name="person",
        centroid=(cx, cy),
        velocity=(vx, vy),
        timestamp=time.time(),
        trajectory=[(cx, cy)],
    )


def test_intrusion_detection():
    zm = ZoneManager()
    zm.add_zone(
        SecurityZone("Restricted", "r1", [(0, 0), (200, 0), (200, 200), (0, 200)], "restricted")
    )
    detector = ThreatDetector(_make_config(), zm)
    tracked = [_make_tracked(1, 100, 100)]
    threats = detector.analyze(tracked)
    intrusions = [t for t in threats if t.threat_type == ThreatType.INTRUSION]
    assert len(intrusions) == 1


def test_no_intrusion_outside_zone():
    zm = ZoneManager()
    zm.add_zone(
        SecurityZone("Restricted", "r1", [(0, 0), (50, 0), (50, 50), (0, 50)], "restricted")
    )
    detector = ThreatDetector(_make_config(), zm)
    tracked = [_make_tracked(1, 500, 500)]
    threats = detector.analyze(tracked)
    intrusions = [t for t in threats if t.threat_type == ThreatType.INTRUSION]
    assert len(intrusions) == 0


def test_altercation_detection():
    zm = ZoneManager()
    detector = ThreatDetector(_make_config(), zm)
    tracked = [
        _make_tracked(1, 100, 100, vx=20.0, vy=10.0),
        _make_tracked(2, 130, 110, vx=-15.0, vy=8.0),
    ]
    threats = detector.analyze(tracked)
    altercations = [t for t in threats if t.threat_type == ThreatType.ALTERCATION]
    assert len(altercations) >= 1
