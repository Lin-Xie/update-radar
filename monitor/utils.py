"""Utility helpers for timezones, hashing, text cleaning, semver, and atomic I/O."""

from __future__ import annotations

import email.utils
import hashlib
import html
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional, Tuple
from urllib.parse import urljoin, urlparse

SHANGHAI_TZ = timezone(timedelta(hours=8), name="Asia/Shanghai")

SEMVER_RE = re.compile(r"(?<![\$€£¥\d])\bv?(\d+)\.(\d+)(?:\.(\d+))?(?:[-+][0-9A-Za-z.-]+)?\b(?![xX%])")

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

DATE_PATTERNS = [
    # ISO YYYY-MM-DD
    re.compile(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b"),
    # Month DD, YYYY
    re.compile(
        r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|Nov(?:ember)?|"
        r"Dec(?:ember)?)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})\b",
        re.IGNORECASE,
    ),
    # DD Month YYYY
    re.compile(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t|tember)?|Oct(?:ober)?|"
        r"Nov(?:ember)?|Dec(?:ember)?),?\s+(20\d{2})\b",
        re.IGNORECASE,
    ),
]


def now_shanghai() -> datetime:
    return datetime.now(SHANGHAI_TZ)


def format_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=SHANGHAI_TZ)
    return dt.astimezone(SHANGHAI_TZ).replace(microsecond=0).isoformat()


def parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=SHANGHAI_TZ)
        return dt.astimezone(SHANGHAI_TZ)
    except ValueError:
        pass
    try:
        dt = email.utils.parsedate_to_datetime(text)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(SHANGHAI_TZ)
    except (TypeError, ValueError):
        pass
    return extract_date_from_text(text)


def extract_date_from_text(text: str) -> Optional[datetime]:
    if not text:
        return None
    m = DATE_PATTERNS[0].search(text)
    if m:
        try:
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return datetime(y, mo, d, 9, 0, 0, tzinfo=SHANGHAI_TZ)
        except ValueError:
            pass
    m = DATE_PATTERNS[1].search(text)
    if m:
        try:
            mo = MONTH_MAP[m.group(1).lower()]
            d, y = int(m.group(2)), int(m.group(3))
            return datetime(y, mo, d, 9, 0, 0, tzinfo=SHANGHAI_TZ)
        except (KeyError, ValueError):
            pass
    m = DATE_PATTERNS[2].search(text)
    if m:
        try:
            d = int(m.group(1))
            mo = MONTH_MAP[m.group(2).lower()]
            y = int(m.group(3))
            return datetime(y, mo, d, 9, 0, 0, tzinfo=SHANGHAI_TZ)
        except (KeyError, ValueError):
            pass
    return None


def make_item_id(source_id: str, canonical_key: str) -> str:
    raw = f"{source_id}|{canonical_key.strip()}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def truncate_text(text: str, max_len: int = 240) -> str:
    text = clean_text(text)
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1].rsplit(" ", 1)[0]
    if len(cut) < max_len * 0.6:
        cut = text[: max_len - 1]
    return cut.rstrip(".,;: ") + "…"


def extract_version(text: str) -> str:
    if not text:
        return ""
    m = SEMVER_RE.search(text)
    if not m:
        return ""
    major, minor, patch = m.group(1), m.group(2), m.group(3)
    # Avoid treating dates like 2026.12 as versions
    if int(major) >= 1900:
        return ""
    if patch is not None:
        return f"v{major}.{minor}.{patch}"
    return f"v{major}.{minor}"


def parse_semver(version: str) -> Optional[Tuple[int, int, int]]:
    if not version:
        return None
    m = SEMVER_RE.search(version)
    if not m:
        return None
    major = int(m.group(1))
    if major >= 1900:
        return None
    minor = int(m.group(2))
    patch = int(m.group(3)) if m.group(3) is not None else 0
    return (major, minor, patch)


def sanitize_http_url(url: str, fallback: str = "") -> str:
    """Allow only http:// and https:// URLs and strip redundant default ports (:443/:80)."""
    if not url or not isinstance(url, str):
        return fallback
    cleaned = html.unescape(url.strip())
    if not cleaned:
        return fallback
    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if scheme in ("http", "https") and parsed.netloc:
        netloc = parsed.netloc
        if scheme == "https" and netloc.endswith(":443"):
            parsed = parsed._replace(netloc=netloc[:-4])
            return parsed.geturl()
        if scheme == "http" and netloc.endswith(":80"):
            parsed = parsed._replace(netloc=netloc[:-3])
            return parsed.geturl()
        return cleaned
    return fallback


def normalize_url(base_url: str, href: str) -> str:
    safe_base = sanitize_http_url(base_url, fallback="")
    if not href:
        return safe_base
    href = html.unescape(href.strip())
    if href.startswith("#"):
        if not safe_base:
            return ""
        parsed = urlparse(safe_base)
        return parsed._replace(fragment=href[1:]).geturl()
    joined = urljoin(safe_base, href) if safe_base else href
    return sanitize_http_url(joined, fallback=safe_base)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp_path, path)


def write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    os.replace(tmp_path, path)


def load_dotenv(path: Path) -> int:
    """Load KEY=VALUE pairs from a local .env file without overriding existing env vars."""
    if not path.exists():
        return 0
    loaded = 0
    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        if key and key not in os.environ:
            os.environ[key] = val
            loaded += 1
    return loaded
