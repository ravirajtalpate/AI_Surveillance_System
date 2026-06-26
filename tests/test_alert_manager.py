import time

from src.alerts.alert_manager import AlertManager
from src.threat_analysis.threat_detector import ThreatEvent, ThreatSeverity, ThreatType


def _make_config():
    return {
        "alerts": {
            "log_to_file": False,
            "log_dir": "logs",
            "cooldown_seconds": 2,
            "email": {
                "enabled": False,
                "smtp_server": "",
                "smtp_port": 587,
                "sender": "",
                "password": "",
                "recipients": [],
            },
        }
    }


def _make_threat(threat_type=ThreatType.INTRUSION, tracks=None):
    return ThreatEvent(
        threat_type=threat_type,
        severity=ThreatSeverity.HIGH,
        description="Test threat",
        involved_tracks=tracks or [1],
        location=(100, 100),
        timestamp=time.time(),
        zone_name="Test Zone",
    )


def test_process_threat():
    am = AlertManager(_make_config())
    triggered = am.process_threats([_make_threat()])
    assert len(triggered) == 1
    assert len(am.get_alert_history()) == 1


def test_cooldown_suppresses():
    am = AlertManager(_make_config())
    threat = _make_threat()
    am.process_threats([threat])
    triggered = am.process_threats([threat])
    assert len(triggered) == 0


def test_clear_history():
    am = AlertManager(_make_config())
    am.process_threats([_make_threat()])
    am.clear_history()
    assert len(am.get_alert_history()) == 0
