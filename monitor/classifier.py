"""Three-tier rule-based classifier with optional zero-dependency Gemini AI hook."""

from __future__ import annotations

import json
import os
import re
import ssl
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .fetcher import RawEntry, resolve_source_category
from .utils import clean_text, parse_semver, truncate_text


PRERELEASE_RE = re.compile(r"-(?:preview|alpha|beta|rc|nightly)\b", flags=re.IGNORECASE)


def _matches_any(patterns: List[str], text: str) -> bool:
    for pat in patterns:
        if re.search(pat, text, flags=re.IGNORECASE):
            return True
    return False


def extract_tags(text: str, rules: Dict[str, Any], extra_tags: Optional[List[str]] = None) -> List[str]:
    tags: List[str] = []
    for tag in (extra_tags or []):
        if tag and tag not in tags:
            tags.append(tag)
    for rule in rules.get("tag_rules", []):
        tag = rule.get("tag", "")
        pats = rule.get("patterns", [])
        if tag and tag not in tags and _matches_any(pats, text):
            tags.append(tag)
        if len(tags) >= 4:
            break
    return tags[:4]


def _classify_semver_source(
    entry: RawEntry,
    previous_version: Optional[str],
) -> Tuple[str, str]:
    if PRERELEASE_RE.search(entry.title or "") or PRERELEASE_RE.search(entry.version or ""):
        return "minor", "semver_prerelease"
    cur = parse_semver(entry.version or entry.title)
    if cur is None:
        return "major", "semver_unparsed_default_major"
    prev = parse_semver(previous_version) if previous_version else None
    if prev is not None:
        # Pure patch bump on same major.minor -> minor
        if cur[0] == prev[0] and cur[1] == prev[1] and cur[2] != prev[2]:
            return "minor", "semver_patch_bump"
        if cur[0] > prev[0] or cur[1] > prev[1]:
            return "major", "semver_minor_or_major_bump"
    # Without previous version context (e.g., baseline): x.y.0 is major/minor release, x.y.z (z>0) is patch
    if cur[2] == 0:
        return "major", "semver_zero_patch_release"
    return "minor", "semver_patch_release"


def _maybe_ai_enhance(
    entry: RawEntry,
    severity: str,
    summary: str,
    bullets: List[str],
    rules: Dict[str, Any],
) -> Tuple[str, str, List[str]]:
    """Optional free AI hook: inactive unless GEMINI_API_KEY is explicitly configured."""
    ai_cfg = rules.get("ai_enhancement", {})
    env_var = ai_cfg.get("enabled_env_var", "GEMINI_API_KEY")
    api_key = os.environ.get(env_var, "").strip()
    if not api_key:
        return severity, summary, bullets

    model = ai_cfg.get("model", "gemini-2.5-flash")
    timeout = int(ai_cfg.get("timeout_seconds", 15))
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    prompt = (
        "你是 AI 技术更新分类助手。请基于以下更新内容返回严格 JSON，不要输出多余文字：\n"
        '{"severity":"major|minor","summary":"1-2句中文摘要","bullets":["最多4条中文要点"]}\n\n'
        f"产品: {entry.product}\n来源: {entry.source_name}\n标题: {entry.title}\n"
        f"正文: {truncate_text(entry.raw_text, 1200)}"
    )
    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        ai_sev = parsed.get("severity")
        if ai_sev in ("major", "minor"):
            # Never downgrade hard-rule major sources
            if entry.source_id not in set(rules.get("major_hard_sources", [])):
                severity = ai_sev
        ai_summary = clean_text(str(parsed.get("summary") or ""))
        if ai_summary:
            summary = truncate_text(ai_summary, 240)
        ai_bullets = parsed.get("bullets")
        if isinstance(ai_bullets, list):
            cleaned_b = [truncate_text(clean_text(str(b)), 200) for b in ai_bullets if clean_text(str(b))]
            if cleaned_b:
                bullets = cleaned_b[:5]
    except Exception:  # noqa: BLE001
        # Seamless fallback to local rules
        pass

    return severity, summary, bullets


def classify_entry(
    entry: RawEntry,
    rules: Dict[str, Any],
    previous_version: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Classify a RawEntry into the unified item contract, or return None if filtered as X noise."""
    combined = f"{entry.title}\n{entry.summary}\n{' '.join(entry.bullets)}\n{entry.raw_text}"
    title_stripped = entry.title.strip()
    category = entry.category or resolve_source_category({"id": entry.source_id, "product": entry.product})

    # Tier 3: X noise filtering & strict major gating
    if category == "X" or entry.product == "X 动态" or entry.source_id.startswith("x-"):
        x_noise = rules.get("x_noise", {})
        for prefix in x_noise.get("drop_prefixes", []):
            if title_stripped.startswith(prefix):
                return None
        low_text = combined.lower()
        for kw in x_noise.get("drop_keywords", []):
            if kw.lower() in low_text:
                return None

        has_model = _matches_any(rules.get("model_product_patterns", []), combined)
        has_launch = _matches_any(rules.get("strong_launch_patterns", []), combined)
        severity = "major" if (has_model and has_launch) else "minor"
        extra_tags = ["X"]
    # Tier 1: Hard rules for core Antigravity sources
    elif entry.source_id in set(rules.get("major_hard_sources", [])):
        severity = "major"
        extra_tags = ["Desktop", "官方更新"] if entry.source_id == "antigravity-changelog" else ["官方更新"]
    elif entry.source_id in set(rules.get("semver_sources", [])):
        severity, _ = _classify_semver_source(entry, previous_version)
        extra_tags = ["CLI"]
    # Tier 2: Model & capability keyword scoring (Gemini / Claude / OpenAI / others)
    else:
        has_model = _matches_any(rules.get("model_product_patterns", []), combined)
        has_launch = _matches_any(rules.get("strong_launch_patterns", []), combined)
        has_high = _matches_any(rules.get("high_impact_patterns", []), combined)
        has_low = _matches_any(rules.get("low_impact_patterns", []), combined)

        if (has_model and has_launch) or has_high:
            severity = "major"
        elif has_low:
            severity = "minor"
        else:
            severity = "minor"
        extra_tags = []

    summary = entry.summary or truncate_text(entry.title, 320)
    bullets = list(entry.bullets)
    content = entry.content or summary

    severity, summary, bullets = _maybe_ai_enhance(entry, severity, summary, bullets, rules)
    tags = extract_tags(combined, rules, extra_tags=extra_tags + list(entry.extra_tags))

    return {
        "id": entry.id,
        "category": category,
        "product": entry.product,
        "source_id": entry.source_id,
        "source_name": entry.source_name,
        "version": entry.version,
        "severity": severity,
        "title": entry.title,
        "summary": summary,
        "bullets": bullets,
        "content": content,
        "tags": tags,
        "published_at": entry.published_at,
        "url": entry.url,
        "doc_path": f"data/docs/{entry.id}.md",
    }
