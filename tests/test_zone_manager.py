import numpy as np

from src.threat_analysis.zone_manager import SecurityZone, ZoneManager


def test_zone_contains_point():
    zone = SecurityZone(
        name="Test",
        zone_id="z1",
        polygon_points=[(0, 0), (100, 0), (100, 100), (0, 100)],
        zone_type="restricted",
    )
    assert zone.contains_point(50, 50)
    assert not zone.contains_point(200, 200)


def test_zone_manager_add_remove():
    manager = ZoneManager()
    zone = SecurityZone(
        name="Test",
        zone_id="z1",
        polygon_points=[(0, 0), (100, 0), (100, 100), (0, 100)],
        zone_type="restricted",
    )
    manager.add_zone(zone)
    assert len(manager.zones) == 1
    assert manager.get_zone_for_point(50, 50) is not None
    assert manager.get_zone_for_point(200, 200) is None

    manager.remove_zone("z1")
    assert len(manager.zones) == 0


def test_restricted_zones():
    manager = ZoneManager()
    manager.add_zone(
        SecurityZone("A", "z1", [(0, 0), (50, 0), (50, 50), (0, 50)], "restricted")
    )
    manager.add_zone(
        SecurityZone("B", "z2", [(100, 100), (200, 100), (200, 200), (100, 200)], "safe")
    )
    restricted = manager.get_restricted_zones()
    assert len(restricted) == 1
    assert restricted[0].name == "A"


def test_draw_zones_no_crash():
    manager = ZoneManager()
    manager.create_default_zones(1280, 720)
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    result = manager.draw_zones(frame)
    assert result.shape == frame.shape
