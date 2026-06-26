from __future__ import annotations

import json
import logging
import os
import smtplib
import time
from email.mime.text import MIMEText
from pathlib import Path

from src.threat_analysis.threat_detector import ThreatEvent, ThreatSeverity


class AlertManager:
    def __init__(self, config: dict) -> None:
        alert_cfg = config["alerts"]
        self.cooldown = alert_cfg["cooldown_seconds"]
        self.log_to_file = alert_cfg["log_to_file"]
        self.log_dir = Path(alert_cfg["log_dir"])

        self.email_enabled = alert_cfg["email"]["enabled"]
        self.smtp_server = alert_cfg["email"]["smtp_server"]
        self.smtp_port = alert_cfg["email"]["smtp_port"]
        self.email_sender = alert_cfg["email"]["sender"]
        self.email_password = alert_cfg["email"]["password"]
        self.email_recipients = alert_cfg["email"]["recipients"]

        self._last_alert_time: dict[str, float] = {}
        self._alert_history: list[dict] = []

        if self.log_to_file:
            self.log_dir.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger("AlertManager")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(
                logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
            )
            self.logger.addHandler(handler)

    def process_threats(self, threats: list[ThreatEvent]) -> list[ThreatEvent]:
        triggered: list[ThreatEvent] = []
        now = time.time()

        for threat in threats:
            key = f"{threat.threat_type.value}_{'-'.join(map(str, threat.involved_tracks))}"
            last = self._last_alert_time.get(key, 0)
            if now - last < self.cooldown:
                continue

            self._last_alert_time[key] = now
            triggered.append(threat)

            alert_record = {
                "type": threat.threat_type.value,
                "severity": threat.severity.value,
                "description": threat.description,
                "tracks": threat.involved_tracks,
                "location": threat.location,
                "timestamp": threat.timestamp,
                "zone": threat.zone_name,
            }
            self._alert_history.append(alert_record)

            severity_tag = f"[{threat.severity.value.upper()}]"
            self.logger.warning(f"{severity_tag} {threat.description}")

            if self.log_to_file:
                self._write_log(alert_record)

            if self.email_enabled and threat.severity in (
                ThreatSeverity.HIGH,
                ThreatSeverity.CRITICAL,
            ):
                self._send_email(threat)

        return triggered

    def _write_log(self, record: dict) -> None:
        log_file = self.log_dir / "alerts.jsonl"
        with open(log_file, "a") as f:
            f.write(json.dumps(record, default=str) + "\n")

    def _send_email(self, threat: ThreatEvent) -> None:
        if not self.email_recipients:
            return
        try:
            subject = f"[ALERT] {threat.severity.value}: {threat.threat_type.value}"
            body = (
                f"Threat Detected\n"
                f"Type: {threat.threat_type.value}\n"
                f"Severity: {threat.severity.value}\n"
                f"Description: {threat.description}\n"
                f"Zone: {threat.zone_name or 'N/A'}\n"
                f"Location: {threat.location}\n"
                f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(threat.timestamp))}\n"
            )
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = self.email_sender
            msg["To"] = ", ".join(self.email_recipients)

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_sender, self.email_password)
                server.sendmail(self.email_sender, self.email_recipients, msg.as_string())
            self.logger.info(f"Email alert sent for {threat.threat_type.value}")
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")

    def get_alert_history(self) -> list[dict]:
        return list(self._alert_history)

    def clear_history(self) -> None:
        self._alert_history.clear()
