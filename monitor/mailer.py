"""Zero-dependency SMTP HTML email sender supporting SSL (465) and STARTTLS (587)."""

from __future__ import annotations

import os
import smtplib
import ssl
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path
from typing import Dict, Optional, Tuple

from .utils import write_text_atomic


def load_smtp_config() -> Dict[str, str]:
    return {
        "host": os.environ.get("SMTP_HOST", "").strip(),
        "port": os.environ.get("SMTP_PORT", "465").strip(),
        "user": os.environ.get("SMTP_USER", "").strip(),
        "password": os.environ.get("SMTP_PASS", "").strip(),
        "mail_to": os.environ.get("MAIL_TO", "").strip(),
        "public_site_url": os.environ.get("PUBLIC_SITE_URL", "").strip(),
    }


def is_smtp_configured(cfg: Optional[Dict[str, str]] = None) -> bool:
    cfg = cfg or load_smtp_config()
    return bool(cfg["host"] and cfg["user"] and cfg["password"] and cfg["mail_to"])


def send_html_email(
    subject: str,
    html_body: str,
    text_body: str,
    *,
    dry_run: bool = False,
    preview_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    """Send HTML email via SMTP or write a preview file in dry-run mode."""
    if preview_path is not None:
        write_text_atomic(preview_path, html_body)

    if dry_run:
        return True, f"dry_run_preview_written:{preview_path}" if preview_path else "dry_run_skipped"

    cfg = load_smtp_config()
    if not is_smtp_configured(cfg):
        return False, "smtp_not_configured"

    try:
        port = int(cfg["port"] or "465")
    except ValueError:
        return False, "smtp_error:invalid_port"
    recipients = [addr.strip() for addr in cfg["mail_to"].split(",") if addr.strip()]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = str(Header(subject, "utf-8"))
    msg["From"] = formataddr((str(Header("AI Update Radar", "utf-8")), cfg["user"]))
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    ctx = ssl.create_default_context()
    try:
        if port == 465:
            with smtplib.SMTP_SSL(cfg["host"], port, timeout=25, context=ctx) as server:
                server.login(cfg["user"], cfg["password"])
                server.sendmail(cfg["user"], recipients, msg.as_string())
        else:
            with smtplib.SMTP(cfg["host"], port, timeout=25) as server:
                server.ehlo()
                server.starttls(context=ctx)
                server.ehlo()
                server.login(cfg["user"], cfg["password"])
                server.sendmail(cfg["user"], recipients, msg.as_string())
    except smtplib.SMTPAuthenticationError:
        return False, "smtp_error:auth_failed"
    except smtplib.SMTPException as exc:
        return False, f"smtp_error:{type(exc).__name__}"
    except OSError as exc:
        return False, f"smtp_error:{type(exc).__name__}"

    return True, "sent"
