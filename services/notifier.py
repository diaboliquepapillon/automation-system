from __future__ import annotations

import smtplib
from email.mime.text import MIMEText
from typing import Any

import httpx

from utils.logging import get_logger


class Notifier:
    def __init__(self, config: dict[str, Any]) -> None:
        self.logger = get_logger("notifier")
        self.config = config

    def notify_success(self, subject: str, message: str) -> None:
        self._notify("success", subject, message)

    def notify_failure(self, subject: str, message: str) -> None:
        self._notify("failure", subject, message)

    def notify_threshold(self, subject: str, message: str) -> None:
        self._notify("threshold", subject, message)

    def _notify(self, event_type: str, subject: str, message: str) -> None:
        channels = self.config.get("channels", {})
        enabled = self.config.get("enabled_events", [])
        if event_type not in enabled:
            return

        if channels.get("webhook", {}).get("enabled", False):
            self._send_webhook(subject, message)
        if channels.get("email", {}).get("enabled", False):
            self._send_email(subject, message)

    def _send_webhook(self, subject: str, message: str) -> None:
        webhook_cfg = self.config["channels"]["webhook"]
        url = webhook_cfg["url"]
        try:
            response = httpx.post(url, json={"text": f"{subject}\n{message}"}, timeout=15)
            response.raise_for_status()
            self.logger.info("webhook_sent", extra={"url": url})
        except Exception:
            self.logger.exception("webhook_failed", extra={"url": url})

    def _send_email(self, subject: str, message: str) -> None:
        email_cfg = self.config["channels"]["email"]
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = email_cfg["from"]
        msg["To"] = ", ".join(email_cfg["to"])
        try:
            with smtplib.SMTP(email_cfg["host"], email_cfg["port"]) as smtp:
                if email_cfg.get("starttls", False):
                    smtp.starttls()
                username = email_cfg.get("username")
                password = email_cfg.get("password")
                if username and password:
                    smtp.login(username, password)
                smtp.sendmail(email_cfg["from"], email_cfg["to"], msg.as_string())
            self.logger.info("email_sent", extra={"to": email_cfg["to"]})
        except Exception:
            self.logger.exception("email_failed", extra={"to": email_cfg.get("to", [])})
