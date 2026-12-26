"""Source fetchers with full-detail parsers, ETag/Last-Modified caching, and fault isolation."""

from __future__ import annotations

import http.client
import json
import os
import re
import ssl
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlparse

from .utils import (
    clean_text,
    extract_date_from_text,
    extract_version,
    format_iso,
    make_item_id,
    normalize_url,
    now_shanghai,
    parse_iso_datetime,
    truncate_text,
)

MAX_BULLETS_PER_ITEM = 60
MAX_CONTENT_CHARS = 8000


@dataclass
class RawEntry:
    id: str
    source_id: str
    source_name: str
    product: str
    title: str
    summary: str
    bullets: List[str]
    url: str
    published_at: str
    category: str = ""
    version: str = ""
    raw_text: str = ""
    content: str = ""
    extra_tags: List[str] = field(default_factory=list)


def resolve_source_category(source: Dict[str, Any]) -> str:
    explicit = str(source.get("category") or "").strip()
    if explicit:
        return explicit
    sid = str(source.get("id") or "").lower()
    prod = str(source.get("product") or "").lower()
    if sid.startswith("x-") or prod.startswith("x ") or prod in ("x", "x 动态"):
        return "X"
    if "antigravity" in sid or "gemini" in sid or "antigravity" in prod or "gemini" in prod:
        return "Gemini"
    if "claude" in sid or "anthropic" in sid or "claude" in prod:
        return "Claude"
    if "openai" in sid or "codex" in sid or "openai" in prod or "codex" in prod:
        return "OpenAI"
    return str(source.get("product") or "Gemini")


@dataclass
class FetchResult:
    source_id: str
    status: str  # ok | not_modified | skipped | error | silent_error
    entries: List[RawEntry] = field(default_factory=list)
    etag: Optional[str] = None
    last_modified: Optional[str] = None
    error: Optional[str] = None


def _http_get(
    url: str,
    user_agent: str,
    timeout: int,
    etag: Optional[str] = None,
    last_modified: Optional[str] = None,
    extra_headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, str, Dict[str, str], str]:
    headers = {
        "User-Agent": user_agent,
        "Accept": "application/atom+xml, application/rss+xml, application/xml, application/json, text/xml, text/html;q=0.9, */*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified
    if extra_headers:
        headers.update(extra_headers)

    req = urllib.request.Request(url, headers=headers, method="GET")
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status = getattr(resp, "status", 200)
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            raw_bytes = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            try:
                body = raw_bytes.decode(charset, errors="replace")
            except LookupError:
                body = raw_bytes.decode("utf-8", errors="replace")
            return status, body, resp_headers, resp.geturl()
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            resp_headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            return 304, "", resp_headers, url
        raise


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1].lower()
    return tag.lower()


def html_to_lines(fragment: str) -> List[str]:
    if not fragment:
        return []
    text = re.sub(r"</?(?:p|div|br|li|h[1-6]|tr)[^>]*>", "\n", fragment, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    lines = [clean_text(line) for line in text.splitlines()]
    return [line for line in lines if line]


def _parse_bullets_from_html_fragment(fragment: str) -> List[str]:
    if not fragment:
        return []
    bullets: List[str] = []
    for m in re.finditer(r"<li[^>]*>(.*?)</li>", fragment, flags=re.IGNORECASE | re.DOTALL):
        item = clean_text(m.group(1))
        if item and len(item) >= 4:
            bullets.append(item)
        if len(bullets) >= MAX_BULLETS_PER_ITEM:
            break
    if not bullets:
        plain = html_to_lines(fragment)
        for line in plain:
            stripped = re.sub(r"^[\-\*•·]\s+", "", line).strip()
            if stripped and len(stripped) >= 8:
                bullets.append(stripped)
            if len(bullets) >= MAX_BULLETS_PER_ITEM:
                break
    return bullets


def _build_full_content(paragraphs: List[str], bullets: List[str]) -> str:
    parts: List[str] = []
    seen = set()
    for p in paragraphs:
        cp = clean_text(p)
        if cp and cp not in seen:
            seen.add(cp)
            parts.append(cp)
    for b in bullets:
        cb = clean_text(b)
        if cb and cb not in seen:
            seen.add(cb)
            parts.append(f"- {cb}")
    full = "\n\n".join(parts)
    if len(full) > MAX_CONTENT_CHARS:
        full = full[: MAX_CONTENT_CHARS - 1].rstrip() + "…"
    return full


def parse_feed_xml(
    xml_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
    is_x: bool = False,
) -> List[RawEntry]:
    cleaned = xml_text.lstrip("\ufeff \t\r\n")
    root = ET.fromstring(cleaned)
    root_name = _local_tag(root.tag)
    entries: List[RawEntry] = []
    max_items = int(source.get("max_items", 15))
    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    exclude_title_re = re.compile(source["exclude_title_regex"]) if source.get("exclude_title_regex") else None
    include_title_re = re.compile(source["include_title_regex"]) if source.get("include_title_regex") else None

    if root_name == "feed":
        for node in root:
            if _local_tag(node.tag) != "entry":
                continue
            entry_id = ""
            title = ""
            link = base_url
            published = ""
            content = ""
            for child in node:
                cname = _local_tag(child.tag)
                if cname == "id" and child.text:
                    entry_id = child.text.strip()
                elif cname == "title" and child.text:
                    title = clean_text(child.text)
                elif cname == "link":
                    href = child.attrib.get("href", "").strip()
                    rel = child.attrib.get("rel", "alternate")
                    if href and (rel == "alternate" or link == base_url):
                        link = normalize_url(base_url, href)
                elif cname in ("published", "updated") and child.text and not published:
                    published = child.text.strip()
                elif cname in ("content", "summary") and child.text:
                    if len(child.text) > len(content):
                        content = child.text
            if not title:
                continue
            if exclude_title_re and exclude_title_re.search(title):
                continue
            if include_title_re and not include_title_re.search(title):
                continue
            pub_dt = parse_iso_datetime(published) or now_dt
            bullets = _parse_bullets_from_html_fragment(content)
            paragraphs = [
                clean_text(m.group(1))
                for m in re.finditer(r"<p[^>]*>(.*?)</p>", content, flags=re.IGNORECASE | re.DOTALL)
                if clean_text(m.group(1))
            ]
            plain_content = clean_text(content)
            summary = truncate_text(paragraphs[0] if paragraphs else (bullets[0] if bullets else (plain_content or title)), 320)
            full_content = _build_full_content(paragraphs, bullets) or plain_content[:MAX_CONTENT_CHARS]
            canonical = entry_id or link or title
            version = extract_version(title) or extract_version(link)
            entries.append(
                RawEntry(
                    id=make_item_id(source_id, canonical),
                    source_id=source_id,
                    source_name=source_name,
                    product=product,
                    category=category,
                    title=title,
                    summary=summary,
                    bullets=bullets[:MAX_BULLETS_PER_ITEM],
                    url=link,
                    published_at=format_iso(pub_dt),
                    version=version,
                    raw_text=f"{title}\n{plain_content[:3000]}",
                    content=full_content,
                )
            )
            if len(entries) >= max_items:
                break
    else:
        channel = root.find("channel") if root_name == "rss" else root
        if channel is None:
            channel = root
        for node in channel:
            if _local_tag(node.tag) != "item":
                continue
            guid = ""
            title = ""
            link = base_url
            pub_date = ""
            desc = ""
            for child in node:
                cname = _local_tag(child.tag)
                if cname == "guid" and child.text:
                    guid = child.text.strip()
                elif cname == "title" and child.text:
                    title = clean_text(child.text)
                elif cname == "link" and child.text:
                    link = normalize_url(base_url, child.text.strip())
                elif cname in ("pubdate", "date", "published", "updated") and child.text and not pub_date:
                    pub_date = child.text.strip()
                elif cname in ("description", "encoded", "content") and child.text:
                    if len(child.text) > len(desc):
                        desc = child.text
            if is_x and link:
                parsed = urlparse(link)
                if parsed.path and "/status/" in parsed.path:
                    link = f"https://x.com{parsed.path}"
            if not title and desc:
                title = truncate_text(desc, 140)
            if not title:
                continue
            if exclude_title_re and exclude_title_re.search(title):
                continue
            if include_title_re and not include_title_re.search(title):
                continue
            pub_dt = parse_iso_datetime(pub_date) or now_dt
            plain_desc = clean_text(desc)
            bullets = _parse_bullets_from_html_fragment(desc) if not is_x else []
            summary = truncate_text(plain_desc or title, 320)
            full_content = _build_full_content([plain_desc] if plain_desc else [], bullets)
            canonical = guid or link or title
            if is_x and "/status/" in link:
                canonical = link.split("?")[0].rstrip("/")
            version = extract_version(title) or extract_version(plain_desc[:120])
            entries.append(
                RawEntry(
                    id=make_item_id(source_id, canonical),
                    source_id=source_id,
                    source_name=source_name,
                    product=product,
                    category=category,
                    title=truncate_text(title, 200),
                    summary=summary,
                    bullets=bullets[:MAX_BULLETS_PER_ITEM],
                    url=link,
                    published_at=format_iso(pub_dt),
                    version=version,
                    raw_text=f"{title}\n{plain_desc[:3000]}",
                    content=full_content,
                )
            )
            if len(entries) >= max_items:
                break

    return entries


class _SemanticHTMLCollector(HTMLParser):
    """Lightweight semantic HTML parser capturing headings, paragraphs, list items, links, and times."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "header"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.in_main = False
        self.main_depth = 0
        self.blocks: List[Dict[str, Any]] = []
        self._active_tag: Optional[str] = None
        self._active_attrs: Dict[str, str] = {}
        self._buf: List[str] = []
        self._current_href: Optional[str] = None
        self._current_time: Optional[str] = None

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t in self.SKIP_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth > 0:
            return
        if t == "main" or attr_map.get("role") == "main":
            self.in_main = True
            self.main_depth += 1
        if t == "time":
            self._current_time = attr_map.get("datetime") or self._current_time
        if t == "a" and attr_map.get("href"):
            self._current_href = attr_map["href"]
        if t in ("h1", "h2", "h3", "h4", "p", "li", "article"):
            self._flush()
            self._active_tag = t
            self._active_attrs = attr_map
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
            return
        if self.skip_depth > 0:
            return
        if t == "main" and self.main_depth > 0:
            self.main_depth -= 1
            if self.main_depth == 0:
                self.in_main = False
        if t == self._active_tag:
            self._flush()
        if t == "a":
            self._current_href = None
        if t == "time":
            self._current_time = None

    def handle_data(self, data: str) -> None:
        if self.skip_depth > 0:
            return
        if self._active_tag is not None:
            self._buf.append(data)

    def _flush(self) -> None:
        if self._active_tag is None:
            return
        text = clean_text(" ".join(self._buf))
        if text:
            self.blocks.append(
                {
                    "tag": self._active_tag,
                    "text": text,
                    "id": self._active_attrs.get("id", ""),
                    "href": self._active_attrs.get("href") or self._current_href or "",
                    "datetime": self._current_time or "",
                    "in_main": self.in_main,
                }
            )
        self._active_tag = None
        self._active_attrs = {}
        self._buf = []


def _extract_json_ld_articles(html_text: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for m in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    ):
        try:
            payload = json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            continue
        stack = payload if isinstance(payload, list) else [payload]
        while stack:
            obj = stack.pop(0)
            if not isinstance(obj, dict):
                continue
            if "@graph" in obj and isinstance(obj["@graph"], list):
                stack.extend(obj["@graph"])
            item_type = str(obj.get("@type", "")).lower()
            if any(k in item_type for k in ("article", "blogposting", "newsarticle")):
                headline = clean_text(str(obj.get("headline") or obj.get("name") or ""))
                if headline:
                    results.append(
                        {
                            "title": headline,
                            "summary": clean_text(str(obj.get("description") or "")),
                            "url": str(obj.get("url") or obj.get("mainEntityOfPage") or ""),
                            "date": str(obj.get("datePublished") or obj.get("dateModified") or ""),
                        }
                    )
            if "itemListElement" in obj and isinstance(obj["itemListElement"], list):
                stack.extend(obj["itemListElement"])
    return results


def _looks_like_noise_heading(title: str) -> bool:
    low = title.lower().strip()
    if len(low) < 4 or len(low) > 220:
        return True
    noise = {
        "on this page",
        "table of contents",
        "contents",
        "navigation",
        "related resources",
        "was this helpful?",
        "send feedback",
        "search",
        "changelog",
        "release notes",
        "blog",
        "menu",
        "subscribe",
        "footer",
        "products",
        "resources",
        "developers",
        "company",
        "follow us",
        "stay updated",
        "featured",
    }
    if low in noise:
        return True
    if low.startswith(("sign in", "log in", "get started", "download ")):
        return True
    return False


def _fetch_antigravity_detail_map(
    base_url: str,
    products: List[str],
    user_agent: str,
    timeout: int,
) -> Dict[str, Dict[str, Dict[str, List[str]]]]:
    """Fetch public Antigravity /api/changelog-details/<product>.json detail lists."""
    parsed = urlparse(base_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    detail_map: Dict[str, Dict[str, Dict[str, List[str]]]] = {}
    for prod in products:
        if not re.match(r"^[a-z0-9-]+$", prod):
            continue
        url = f"{origin}/api/changelog-details/{prod}.json"
        try:
            _, body, _, _ = _http_get(url=url, user_agent=user_agent, timeout=min(timeout, 12))
            data = json.loads(body)
            releases = data.get("releases")
            if isinstance(releases, dict):
                detail_map[prod] = releases
        except Exception:  # noqa: BLE001
            continue
    return detail_map


def parse_antigravity_changelog(
    html_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
    *,
    user_agent: str = "AI-Update-Radar/1.0",
    timeout: int = 20,
    fetch_details: bool = True,
) -> List[RawEntry]:
    """Dedicated parser for antigravity.google/docs/changelog/ including full per-version detail lists."""
    article_re = re.compile(
        r'<article\b[^>]*class="[^"]*release-entry[^"]*"[^>]*>(.*?)</article>',
        flags=re.IGNORECASE | re.DOTALL,
    )
    matches = list(article_re.finditer(html_text))
    if not matches:
        return []

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 15))
    allowed_sub_prods = {
        str(p).strip().lower()
        for p in (source.get("only_sub_products") or [])
        if str(p).strip()
    }

    parsed_rows: List[Dict[str, Any]] = []
    needed_products: List[str] = []

    for m in matches:
        full_tag = m.group(0)
        inner = m.group(1)
        id_m = re.search(r'\bid="([^"]+)"', full_tag)
        entry_dom_id = id_m.group(1) if id_m else ""

        ver_m = re.search(r'<a[^>]*class="[^"]*rn-version-tag[^"]*"[^>]*href="([^"]*)"[^>]*>(.*?)</a>', inner, re.S)
        if not ver_m:
            ver_m = re.search(r'<a[^>]*href="([^"]*)"[^>]*class="[^"]*rn-version-tag[^"]*"[^>]*>(.*?)</a>', inner, re.S)
        ver_href = ver_m.group(1) if ver_m else ""
        ver_text = clean_text(ver_m.group(2)) if ver_m else ""

        date_m = re.search(r'<time[^>]*class="[^"]*rn-date-text[^"]*"[^>]*>(.*?)</time>', inner, re.S)
        date_text = clean_text(date_m.group(1)) if date_m else ""

        head_m = re.search(r'<h3[^>]*class="[^"]*rn-headline[^"]*"[^>]*>(.*?)</h3>', inner, re.S)
        headline = clean_text(head_m.group(1)) if head_m else ver_text

        sum_m = re.search(r'<div[^>]*class="[^"]*rn-summary[^"]*"[^>]*>(.*?)</div>', inner, re.S)
        summary_paras = (
            [clean_text(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", sum_m.group(1), re.S) if clean_text(p)]
            if sum_m
            else []
        )
        summary = " ".join(summary_paras) if summary_paras else (clean_text(sum_m.group(1)) if sum_m else headline)

        # Extract product/version keys for lazy changelog-details JSON
        prod_m = re.search(r'data-product="([^"]+)"', inner)
        dver_m = re.search(r'data-version="([^"]+)"', inner)
        sub_prod = prod_m.group(1).strip().lower() if prod_m else ""
        raw_ver = dver_m.group(1).strip() if dver_m else ver_text.lstrip("v")
        if not sub_prod and entry_dom_id.startswith("rel-"):
            parts = entry_dom_id.split("-")
            if len(parts) >= 3:
                sub_prod = parts[1].lower()
        if allowed_sub_prods and sub_prod and sub_prod not in allowed_sub_prods:
            continue
        if sub_prod and sub_prod not in needed_products:
            needed_products.append(sub_prod)

        # Capture inline <li> details if already rendered in HTML
        inline_bullets = _parse_bullets_from_html_fragment(inner)

        parsed_rows.append(
            {
                "dom_id": entry_dom_id,
                "sub_prod": sub_prod,
                "raw_ver": raw_ver,
                "version": extract_version(ver_text) or extract_version(raw_ver),
                "date_text": date_text,
                "headline": headline,
                "summary": summary,
                "summary_paras": summary_paras,
                "url": normalize_url(base_url, ver_href) if ver_href else base_url,
                "inline_bullets": inline_bullets,
            }
        )
        if len(parsed_rows) >= max_items:
            break

    detail_map = (
        _fetch_antigravity_detail_map(base_url, needed_products, user_agent, timeout)
        if fetch_details and needed_products
        else {}
    )

    entries: List[RawEntry] = []
    for row in parsed_rows:
        bullets: List[str] = []
        sub_prod = row["sub_prod"]
        raw_ver = row["raw_ver"]
        ver_details = detail_map.get(sub_prod, {}).get(raw_ver) if sub_prod and raw_ver else None
        if isinstance(ver_details, dict):
            for cat_name, items in ver_details.items():
                if not isinstance(items, list):
                    continue
                for item_text in items:
                    cleaned = clean_text(str(item_text))
                    if cleaned:
                        bullets.append(f"[{cat_name}] {cleaned}")
        if not bullets:
            bullets = list(row["inline_bullets"])

        pub_dt = (
            extract_date_from_text(row["date_text"])
            or (extract_date_from_text(bullets[0]) if bullets else None)
            or extract_date_from_text(row["summary"])
            or now_dt
        )
        display_title = f"{row['version']} — {row['headline']}" if row["version"] and row["version"] not in row["headline"] else row["headline"]
        full_content = _build_full_content(row["summary_paras"] or [row["summary"]], bullets)
        canonical = row["dom_id"] or row["url"] or display_title
        extra_tags = [sub_prod.upper()] if sub_prod and sub_prod != "hub" else []

        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=display_title,
                summary=truncate_text(row["summary"], 360),
                bullets=bullets[:MAX_BULLETS_PER_ITEM],
                url=row["url"],
                published_at=format_iso(pub_dt),
                version=row["version"],
                raw_text=f"{display_title}\n{row['summary']}\n" + "\n".join(bullets[:20]),
                content=full_content,
                extra_tags=extra_tags,
            )
        )

    return entries


def parse_openai_changelog(
    html_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
) -> List[RawEntry]:
    """Dedicated parser for developers.openai.com/api/docs/changelog splitting per-event items."""
    if "_ChangelogMarkdown_" not in html_text and "_ChangelogSectionTitle_" not in html_text:
        return []

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 15))

    # Split by month sections: <h3 ... _ChangelogSectionTitle_ ...>December, 2026</h3>
    sec_re = re.compile(
        r'<h3[^>]*_ChangelogSectionTitle_[^>]*>(.*?)</h3>(.*?)(?=<h3[^>]*_ChangelogSectionTitle_|$)',
        flags=re.IGNORECASE | re.DOTALL,
    )
    sections = list(sec_re.finditer(html_text))
    if not sections:
        return []

    entries: List[RawEntry] = []
    seen_keys = set()

    for sm in sections:
        month_heading = clean_text(sm.group(1))
        year_m = re.search(r"(20\d{2})", month_heading)
        section_year = year_m.group(1) if year_m else str(now_dt.year)
        sec_html = sm.group(2)

        # Each changelog item block contains a date badge + badges + _ChangelogMarkdown_
        item_blocks = re.split(r'(?=<div class="mt-5"><div class="grid\b)', sec_html)
        for blk in item_blocks:
            if "_ChangelogMarkdown_" not in blk:
                continue

            date_m = re.search(r'data-variant="outline"[^>]*>(.*?)</div>', blk, re.S)
            short_date = clean_text(date_m.group(1)) if date_m else ""
            pub_dt = (
                extract_date_from_text(f"{short_date}, {section_year}")
                if short_date
                else extract_date_from_text(month_heading)
            ) or now_dt

            soft_badges = [
                clean_text(b)
                for b in re.findall(r'data-variant="soft"[^>]*>(.*?)</div>', blk, re.S)
                if clean_text(b)
            ]

            md_m = re.search(
                r'<div[^>]*_ChangelogMarkdown_[^>]*>(.*?)</div>\s*</div>\s*</div>',
                blk,
                flags=re.IGNORECASE | re.DOTALL,
            )
            if not md_m:
                md_m = re.search(r'<div[^>]*_ChangelogMarkdown_[^>]*>(.*?)</div>', blk, re.S)
            md_html = md_m.group(1) if md_m else ""

            paragraphs = [
                clean_text(p)
                for p in re.findall(r"<p[^>]*>(.*?)</p>", md_html, flags=re.IGNORECASE | re.DOTALL)
                if clean_text(p)
            ]
            bullets = _parse_bullets_from_html_fragment(md_html)
            if not paragraphs and not bullets:
                plain = clean_text(md_html)
                if plain:
                    paragraphs = [plain]
            if not paragraphs and not bullets:
                continue

            lead_sentence = paragraphs[0] if paragraphs else bullets[0]
            # Use first sentence or concise clause for title
            first_sent = re.split(r"(?<=[.!?])\s+", lead_sentence, maxsplit=1)[0]
            badge_prefix = " · ".join(soft_badges[:2])
            date_prefix = f"{short_date}, {section_year}" if short_date else month_heading
            title = (
                f"[{badge_prefix}] {truncate_text(first_sent, 110)}"
                if badge_prefix
                else f"{date_prefix} — {truncate_text(first_sent, 120)}"
            )

            # First doc link inside markdown if present, else changelog URL
            link_m = re.search(r'<a[^>]+href="([^"]+)"', md_html)
            item_url = normalize_url(base_url, link_m.group(1)) if link_m else base_url

            # Keep ALL paragraphs and bullets in full_content and structured bullets
            all_points = list(bullets)
            if not all_points and len(paragraphs) > 1:
                all_points = paragraphs[1:]
            full_content = _build_full_content(paragraphs, bullets)
            summary = truncate_text(" ".join(paragraphs[:2]) if paragraphs else bullets[0], 360)

            canonical = f"{pub_dt.strftime('%Y-%m-%d')}|{badge_prefix}|{first_sent[:90]}"
            if canonical in seen_keys:
                continue
            seen_keys.add(canonical)

            version = extract_version(" ".join(soft_badges)) or extract_version(first_sent)
            entries.append(
                RawEntry(
                    id=make_item_id(source_id, canonical),
                    source_id=source_id,
                    source_name=source_name,
                    product=product,
                    category=category,
                    title=truncate_text(title, 180),
                    summary=summary,
                    bullets=all_points[:MAX_BULLETS_PER_ITEM],
                    url=item_url,
                    published_at=format_iso(pub_dt),
                    version=version,
                    raw_text=f"{title}\n{full_content[:3000]}",
                    content=full_content,
                    extra_tags=soft_badges[:3],
                )
            )
            if len(entries) >= max_items:
                return entries

    return entries


def _extract_article_pub_date(html_text: str) -> Optional[datetime]:
    """Extract real publication date from an article detail page."""
    for art in _extract_json_ld_articles(html_text):
        dt = parse_iso_datetime(art.get("date"))
        if dt is not None:
            return dt
    for pat in (
        r'<meta[^>]+property=["\']article:published_time["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']article:published_time["\']',
        r'<time[^>]+datetime=["\']([^"\']+)["\']',
        r'<time[^>]*>([^<]{6,40})</time>',
        r'<span[^>]*class=["\'][^"\']*caption[^"\']*["\'][^>]*>([^<]*20\d{2}[^<]*)</span>',
    ):
        m = re.search(pat, html_text, flags=re.IGNORECASE)
        if m:
            dt = parse_iso_datetime(clean_text(m.group(1))) or extract_date_from_text(clean_text(m.group(1)))
            if dt is not None:
                return dt
    return None


def _fetch_article_meta_summary(url: str, user_agent: str, timeout: int) -> Tuple[str, str, Optional[datetime]]:
    """Fetch meta description, opening paragraphs, and publication date for a blog article."""
    try:
        _, body, _, _ = _http_get(url=url, user_agent=user_agent, timeout=min(timeout, 10))
    except Exception:  # noqa: BLE001
        return "", "", None
    desc = ""
    for pat in (
        r'<meta[^>]+name="description"[^>]+content="([^"]+)"',
        r"<meta[^>]+name='description'[^>]+content='([^']+)'",
        r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"',
        r'<meta[^>]+content="([^"]+)"[^>]+name="description"',
    ):
        m = re.search(pat, body, flags=re.IGNORECASE)
        if m:
            desc = clean_text(m.group(1))
            if desc:
                break
    pub_dt = _extract_article_pub_date(body)
    parser = _SemanticHTMLCollector()
    parser.feed(body)
    parser._flush()
    paras = [
        b["text"]
        for b in parser.blocks
        if b["tag"] == "p" and len(b["text"]) >= 40 and b["in_main"]
    ][:6]
    if not paras:
        paras = [b["text"] for b in parser.blocks if b["tag"] == "p" and len(b["text"]) >= 40][:5]
    summary = desc or (paras[0] if paras else "")
    content = _build_full_content(([desc] if desc else []) + paras, [])
    return truncate_text(summary, 360), content, pub_dt


def parse_antigravity_blog(
    html_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
    *,
    user_agent: str = "AI-Update-Radar/1.0",
    timeout: int = 20,
    existing_seen: Optional[set] = None,
    fetch_article_bodies: bool = True,
) -> List[RawEntry]:
    """Dedicated parser for antigravity.google/blog/ filtering out category nav chips and banner duplicates."""
    if "/blog/" not in html_text or "antigravity.google" not in base_url:
        return []

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 12))
    existing_seen = existing_seen or set()

    link_re = re.compile(
        r'<a[^>]+href="(/blog/[a-z0-9-]+/?)"[^>]*>(.*?)</a>',
        flags=re.IGNORECASE | re.DOTALL,
    )
    candidates_by_key: Dict[str, Dict[str, Any]] = {}
    ordered_keys: List[str] = []

    for m in link_re.finditer(html_text):
        href = normalize_url(base_url, m.group(1))
        dedup_key = href.rstrip("/")
        if dedup_key == base_url.rstrip("/"):
            continue
        inner = m.group(2)
        h_m = re.search(r"<h[2-4][^>]*>(.*?)</h[2-4]>", inner, re.S)
        title = clean_text(h_m.group(1)) if h_m else clean_text(inner)
        title = re.sub(r"\s+(?:Read post|Read blog|Read more)\s*$", "", title, flags=re.IGNORECASE).strip()
        if not title or len(title) < 8 or title.lower() in ("read blog", "read more", "view all"):
            continue

        # Inspect nearby HTML slice after the link for publication date & reading time
        window = html_text[m.end() : m.end() + 900]
        date_m = re.search(r"<span[^>]*class=\"[^\"]*caption[^\"]*\"[^>]*>([^<]*\d{4}[^<]*)</span>", window)
        parsed_dt = (
            extract_date_from_text(clean_text(date_m.group(1))) if date_m else extract_date_from_text(window[:300])
        )
        tags = [
            clean_text(t)
            for t in re.findall(r'data-tag-chip="([^"]+)"', window[:600])
            if clean_text(t)
        ]

        # Canonical blog article URL ends with '/' (matches main post cards)
        canonical_url = dedup_key + "/"
        entry_cand = {
            "title": title,
            "url": canonical_url,
            "pub_dt": parsed_dt,
            "tags": tags[:3],
        }

        if dedup_key in candidates_by_key:
            prev = candidates_by_key[dedup_key]
            # Prefer the dated list card over an undated hero banner duplicate
            if prev["pub_dt"] is None and parsed_dt is not None:
                candidates_by_key[dedup_key] = entry_cand
            elif not prev["tags"] and tags:
                prev["tags"] = tags[:3]
            continue

        candidates_by_key[dedup_key] = entry_cand
        ordered_keys.append(dedup_key)

    candidates = [candidates_by_key[k] for k in ordered_keys][:max_items]

    entries: List[RawEntry] = []
    meta_results: Dict[str, Tuple[str, str, Optional[datetime]]] = {}
    if fetch_article_bodies:
        import concurrent.futures

        to_fetch = [
            c
            for c in candidates
            if make_item_id(source_id, c["url"]) not in existing_seen or c["pub_dt"] is None
        ]
        if to_fetch:
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(to_fetch))) as pool:
                futs = {
                    pool.submit(_fetch_article_meta_summary, c["url"], user_agent, timeout): c["url"]
                    for c in to_fetch
                }
                for fut in concurrent.futures.as_completed(futs):
                    u = futs[fut]
                    try:
                        meta_results[u] = fut.result()
                    except Exception:  # noqa: BLE001
                        meta_results[u] = ("", "", None)

    for cand in candidates:
        item_id = make_item_id(source_id, cand["url"])
        summary = cand["title"]
        content = ""
        pub_dt = cand["pub_dt"]
        if cand["url"] in meta_results:
            meta_sum, full_body, detail_dt = meta_results[cand["url"]]
            if meta_sum:
                summary = meta_sum
            if full_body:
                content = full_body
            if pub_dt is None and detail_dt is not None:
                pub_dt = detail_dt
        pub_dt = pub_dt or now_dt

        bullets = [p for p in content.split("\n\n") if p and p != summary][:6] if content else []
        entries.append(
            RawEntry(
                id=item_id,
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(cand["title"], 180),
                summary=summary,
                bullets=bullets,
                url=cand["url"],
                published_at=format_iso(pub_dt),
                version=extract_version(cand["title"]),
                raw_text=f"{cand['title']}\n{summary}\n{content[:2000]}",
                content=content or summary,
                extra_tags=cand["tags"],
            )
        )

    return entries


def parse_html_changelog(
    html_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
    *,
    user_agent: str = "AI-Update-Radar/1.0",
    timeout: int = 20,
    existing_seen: Optional[set] = None,
    fetch_details: bool = True,
) -> List[RawEntry]:
    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 15))
    source_type = source.get("type", "html_changelog")

    # Dedicated high-fidelity parsers for key official sites
    if source_id == "antigravity-changelog" or "release-entry" in html_text:
        ag_entries = parse_antigravity_changelog(
            html_text, source, base_url, now_dt, user_agent=user_agent, timeout=timeout, fetch_details=fetch_details
        )
        if ag_entries:
            return ag_entries

    if source_id == "antigravity-blog":
        blog_entries = parse_antigravity_blog(
            html_text,
            source,
            base_url,
            now_dt,
            user_agent=user_agent,
            timeout=timeout,
            existing_seen=existing_seen,
            fetch_article_bodies=fetch_details,
        )
        if blog_entries:
            return blog_entries

    if source_id == "openai-platform-changelog" or "_ChangelogMarkdown_" in html_text:
        oai_entries = parse_openai_changelog(html_text, source, base_url, now_dt)
        if oai_entries:
            return oai_entries

    # Strategy 1: JSON-LD structured blog articles
    if source_type == "html_blog":
        ld_articles = _extract_json_ld_articles(html_text)
        if ld_articles:
            entries: List[RawEntry] = []
            for art in ld_articles[:max_items]:
                link = normalize_url(base_url, art["url"]) if art["url"] else base_url
                pub_dt = parse_iso_datetime(art["date"]) or extract_date_from_text(art["title"]) or now_dt
                title = truncate_text(art["title"], 180)
                summary = truncate_text(art["summary"] or title, 360)
                entries.append(
                    RawEntry(
                        id=make_item_id(source_id, link if link != base_url else title),
                        source_id=source_id,
                        source_name=source_name,
                        product=product,
                        category=category,
                        title=title,
                        summary=summary,
                        bullets=[],
                        url=link,
                        published_at=format_iso(pub_dt),
                        version=extract_version(title),
                        raw_text=f"{title}\n{summary}",
                        content=art["summary"] or title,
                    )
                )
            if entries:
                return entries

    # Strategy 2: Semantic heading-grouped blocks (H2/H3 -> ALL paragraphs + ALL list items)
    parser = _SemanticHTMLCollector()
    parser.feed(html_text)
    parser._flush()

    blocks = [b for b in parser.blocks if b["in_main"]]
    if len(blocks) < 4:
        blocks = parser.blocks

    sections: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    active_date: Optional[datetime] = None

    for blk in blocks:
        tag = blk["tag"]
        text = blk["text"]
        if tag in ("h2", "h3"):
            if _looks_like_noise_heading(text):
                continue
            dt = parse_iso_datetime(blk.get("datetime")) or extract_date_from_text(text)
            if dt is not None and len(text) <= 32:
                active_date = dt
            if current is not None:
                sections.append(current)
            anchor = f"#{blk['id']}" if blk.get("id") else ""
            href = blk.get("href") or anchor
            current = {
                "title": text,
                "date": dt or active_date,
                "url": normalize_url(base_url, href) if href else base_url,
                "paragraphs": [],
                "bullets": [],
            }
        elif current is not None:
            if tag == "li":
                if len(text) >= 6 and len(current["bullets"]) < MAX_BULLETS_PER_ITEM:
                    current["bullets"].append(text)
            elif tag == "p":
                if len(text) >= 10:
                    if current["date"] is None:
                        dt = parse_iso_datetime(blk.get("datetime")) or extract_date_from_text(text[:80])
                        if dt is not None:
                            current["date"] = dt
                    current["paragraphs"].append(text)
                    if current["url"] == base_url and blk.get("href"):
                        candidate = normalize_url(base_url, blk["href"])
                        if urlparse(candidate).netloc == urlparse(base_url).netloc:
                            current["url"] = candidate

    if current is not None:
        sections.append(current)

    entries = []
    seen_keys = set()
    for sec in sections:
        title = sec["title"]
        paragraphs = sec["paragraphs"]
        bullets = sec["bullets"]
        if not paragraphs and not bullets:
            if sec["url"] == base_url or sec["url"].startswith(base_url + "#"):
                continue

        dt_from_title = extract_date_from_text(title)
        display_title = title
        if dt_from_title and len(title) <= 30:
            lead = (bullets[0] if bullets else (paragraphs[0] if paragraphs else "")).strip()
            if lead:
                display_title = f"{title} — {truncate_text(lead, 100)}"

        summary_src = " ".join(paragraphs[:2]) if paragraphs else (bullets[0] if bullets else display_title)
        summary = truncate_text(summary_src, 360)
        full_content = _build_full_content(paragraphs, bullets)
        pub_dt = sec["date"] or now_dt
        canonical = sec["url"] if sec["url"] != base_url else f"{title}|{pub_dt.strftime('%Y-%m-%d')}"
        if canonical in seen_keys:
            continue
        seen_keys.add(canonical)

        raw_text = "\n".join([display_title] + paragraphs[:8] + bullets[:15])
        version = extract_version(display_title) or extract_version(summary)
        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(display_title, 180),
                summary=summary,
                bullets=bullets[:MAX_BULLETS_PER_ITEM],
                url=sec["url"],
                published_at=format_iso(pub_dt),
                version=version,
                raw_text=raw_text,
                content=full_content,
            )
        )
        if len(entries) >= max_items:
            break

    return entries


def _strip_markdown(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[`*_~]+", "", text)
    return clean_text(text)


def parse_markdown_changelog(
    md_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
) -> List[RawEntry]:
    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 15))
    public_base = source.get("public_url") or base_url

    sections: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None
    in_blockquote = False

    for raw_line in md_text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if stripped.startswith(">"):
            in_blockquote = True
            continue
        if in_blockquote and not stripped:
            in_blockquote = False
            continue
        in_blockquote = False

        h_match = re.match(r"^##\s+(.+?)(?:\s+\{#([^}]+)\})?\s*$", stripped)
        if h_match:
            heading = _strip_markdown(h_match.group(1))
            anchor = (h_match.group(2) or "").strip()
            if _looks_like_noise_heading(heading):
                current = None
                continue
            if current is not None:
                sections.append(current)
            current = {
                "heading": heading,
                "anchor": anchor,
                "date": extract_date_from_text(heading),
                "bullets": [],
                "paragraphs": [],
            }
            continue

        if current is None:
            continue

        if re.match(r"^[\*\-\+]\s+", stripped):
            bullet_text = _strip_markdown(re.sub(r"^[\*\-\+]\s+", "", stripped))
            if bullet_text:
                current["bullets"].append(bullet_text)
        elif stripped and current["bullets"] and (line.startswith("  ") or line.startswith("\t")):
            current["bullets"][-1] = clean_text(current["bullets"][-1] + " " + _strip_markdown(stripped))
        elif stripped and not stripped.startswith("#"):
            current["paragraphs"].append(_strip_markdown(stripped))

    if current is not None:
        sections.append(current)

    entries: List[RawEntry] = []
    for sec in sections:
        bullets = [b for b in sec["bullets"] if b][:MAX_BULLETS_PER_ITEM]
        paragraphs = [p for p in sec["paragraphs"] if p]
        if not bullets and not paragraphs:
            continue
        heading = sec["heading"]
        pub_dt = sec["date"] or now_dt
        link = f"{public_base}#{sec['anchor']}" if sec["anchor"] else public_base
        display_title = heading
        if sec["date"] and len(heading) <= 32:
            lead = bullets[0] if bullets else paragraphs[0]
            display_title = f"{heading} — {truncate_text(lead, 100)}"
        summary_src = bullets[0] if bullets else " ".join(paragraphs[:2])
        summary = truncate_text(summary_src, 360)
        full_content = _build_full_content(paragraphs, bullets)
        canonical = link if sec["anchor"] else f"{heading}|{pub_dt.strftime('%Y-%m-%d')}"
        raw_text = "\n".join([display_title] + paragraphs[:8] + bullets[:15])
        version = extract_version(display_title) or extract_version(summary)
        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(display_title, 180),
                summary=summary,
                bullets=bullets,
                url=link,
                published_at=format_iso(pub_dt),
                version=version,
                raw_text=raw_text,
                content=full_content,
            )
        )
        if len(entries) >= max_items:
            break

    return entries


def _parse_sectioned_html_or_markdown(raw_body: str) -> Tuple[List[str], List[str]]:
    """Extract paragraphs and categorized bullets from either HTML or Markdown RSS content."""
    if not raw_body or not raw_body.strip():
        return [], []
    if re.search(r"<(?:ul|li|h[2-4]|p)\b", raw_body, flags=re.IGNORECASE):
        paragraphs = [
            clean_text(m.group(1))
            for m in re.finditer(r"<p[^>]*>(.*?)</p>", raw_body, flags=re.IGNORECASE | re.DOTALL)
            if clean_text(m.group(1))
        ]
        bullets: List[str] = []
        sec_chunks = re.split(r"(<h[2-4][^>]*>.*?</h[2-4]>)", raw_body, flags=re.IGNORECASE | re.DOTALL)
        cur_sec = ""
        for chunk in sec_chunks:
            hm = re.match(r"^<h[2-4][^>]*>(.*?)</h[2-4]>$", chunk.strip(), flags=re.IGNORECASE | re.DOTALL)
            if hm:
                heading = clean_text(hm.group(1))
                if heading and len(heading) <= 32:
                    cur_sec = heading
                continue
            for lm in re.finditer(r"<li[^>]*>(.*?)</li>", chunk, flags=re.IGNORECASE | re.DOTALL):
                txt = clean_text(lm.group(1))
                if txt and len(txt) >= 4:
                    bullets.append(f"[{cur_sec}] {txt}" if cur_sec else txt)
                if len(bullets) >= MAX_BULLETS_PER_ITEM:
                    break
            if len(bullets) >= MAX_BULLETS_PER_ITEM:
                break
        if not bullets:
            bullets = _parse_bullets_from_html_fragment(raw_body)
        return paragraphs, bullets[:MAX_BULLETS_PER_ITEM]

    paragraphs = []
    bullets = []
    cur_sec = ""
    for raw_line in raw_body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        hm = re.match(r"^#{1,4}\s+(.+?)\s*$", line)
        if hm:
            heading = _strip_markdown(hm.group(1))
            if line.startswith("##") and heading and len(heading) <= 32:
                cur_sec = heading
            continue
        bm = re.match(r"^[\-\*\+]\s+(.+)$", line)
        if bm:
            txt = _strip_markdown(bm.group(1))
            if txt and len(txt) >= 4 and len(bullets) < MAX_BULLETS_PER_ITEM:
                bullets.append(f"[{cur_sec}] {txt}" if cur_sec else txt)
            continue
        plain = _strip_markdown(line)
        if plain and len(plain) >= 12:
            paragraphs.append(plain)
    return paragraphs, bullets[:MAX_BULLETS_PER_ITEM]


def parse_codex_rss(
    xml_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
) -> List[RawEntry]:
    """Dedicated parser for developers.openai.com/codex/changelog/rss.xml separating Codex App vs Codex CLI."""
    cleaned = xml_text.lstrip("\ufeff \t\r\n")
    root = ET.fromstring(cleaned)
    channel = root.find("channel") if _local_tag(root.tag) == "rss" else root
    if channel is None:
        channel = root

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    variant = str(source.get("codex_variant") or "app").lower()
    max_items = int(source.get("max_items", 12))

    entries: List[RawEntry] = []
    for node in channel:
        if _local_tag(node.tag) != "item":
            continue
        guid = ""
        title = ""
        link = base_url
        pub_date = ""
        desc = ""
        encoded = ""
        for child in node:
            cname = _local_tag(child.tag)
            if cname == "guid" and child.text:
                guid = child.text.strip()
            elif cname == "title" and child.text:
                title = clean_text(child.text)
            elif cname == "link" and child.text:
                link = normalize_url(base_url, child.text.strip())
            elif cname in ("pubdate", "date", "published", "updated") and child.text and not pub_date:
                pub_date = child.text.strip()
            elif cname == "encoded" and child.text:
                encoded = child.text
            elif cname == "description" and child.text:
                desc = child.text
        if not title:
            continue

        is_cli = bool(re.match(r"^Codex\s+CLI\s+Release\b", title, flags=re.IGNORECASE))
        is_mobile = bool(
            re.search(r"\b(?:for\s+iOS|for\s+Android|mobile)\b", title, flags=re.IGNORECASE)
            or "-mobile" in link.lower()
        )
        if variant == "cli":
            if not is_cli:
                continue
        elif variant == "app":
            if is_cli or is_mobile:
                continue

        pub_dt = parse_iso_datetime(pub_date) or now_dt
        body_raw = encoded if len(encoded) >= len(desc) else desc
        paragraphs, bullets = _parse_sectioned_html_or_markdown(body_raw)
        plain_body = _strip_markdown(body_raw) if not re.search(r"<[a-z]+", body_raw, re.I) else clean_text(body_raw)

        display_title = title
        if variant == "app" and title.strip().lower() in ("codex app", "codex desktop"):
            lead_raw = bullets[0] if bullets else (paragraphs[0] if paragraphs else "")
            lead_clean = re.sub(r"^\[[^\]]+\]\s*", "", lead_raw).strip()
            date_tag = pub_dt.strftime("%Y-%m-%d")
            if lead_clean:
                display_title = f"Codex App ({date_tag}) — {truncate_text(lead_clean, 96)}"
            else:
                display_title = f"Codex App ({date_tag})"

        summary_src = paragraphs[0] if paragraphs else (
            re.sub(r"^\[[^\]]+\]\s*", "", bullets[0]) if bullets else (plain_body or display_title)
        )
        summary = truncate_text(summary_src, 340)
        full_content = _build_full_content(paragraphs, bullets) or plain_body[:MAX_CONTENT_CHARS]
        canonical = guid or link or f"{display_title}|{pub_dt.strftime('%Y-%m-%d')}"
        version = extract_version(title) or (extract_version(desc) if variant == "cli" else "")
        extra_tags = ["CLI"] if variant == "cli" else ["Desktop"]

        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(display_title, 180),
                summary=summary,
                bullets=bullets[:MAX_BULLETS_PER_ITEM],
                url=link,
                published_at=format_iso(pub_dt),
                version=version,
                raw_text=f"{display_title}\n{plain_body[:3000]}",
                content=full_content,
                extra_tags=extra_tags,
            )
        )
        if len(entries) >= max_items:
            break

    return entries


def parse_claude_changelog(
    html_text: str,
    source: Dict[str, Any],
    base_url: str,
    now_dt: datetime,
) -> List[RawEntry]:
    """Dedicated parser for claude.com/changelog (e.g., ?surface=desktop)."""
    articles = re.findall(r'<article\b[^>]*data-post=[^>]*>(.*?)</article>', html_text, flags=re.IGNORECASE | re.DOTALL)
    if not articles:
        return []

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 12))
    skip_tag_labels = {"claude", "generally available", "desktop"}

    entries: List[RawEntry] = []
    seen_keys = set()
    for inner in articles:
        date_m = re.search(r'postDate[^>]*>([^<]+)<', inner, flags=re.IGNORECASE)
        date_text = clean_text(date_m.group(1)) if date_m else ""

        h_m = re.search(r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', inner, flags=re.IGNORECASE | re.DOTALL)
        if not h_m:
            continue
        href = normalize_url("https://claude.com/changelog", h_m.group(1))
        title = clean_text(h_m.group(2))
        if not title:
            continue

        sum_m = re.search(r'<div[^>]*summary[^>]*>(.*?)</div>', inner, flags=re.IGNORECASE | re.DOTALL)
        paras = (
            [clean_text(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", sum_m.group(1), flags=re.IGNORECASE | re.DOTALL) if clean_text(p)]
            if sum_m
            else []
        )
        summary = truncate_text(" ".join(paras) if paras else title, 360)
        bullets = _parse_bullets_from_html_fragment(sum_m.group(1)) if sum_m and "<li" in sum_m.group(1).lower() else []

        raw_tags = re.findall(r'href="/changelog\?([^"]+)"[^>]*>([^<]+)<', inner, flags=re.IGNORECASE)
        extra_tags = ["Desktop"]
        for _, label in raw_tags:
            cleaned_label = clean_text(label)
            if cleaned_label and cleaned_label.lower() not in skip_tag_labels and cleaned_label not in extra_tags:
                extra_tags.append(cleaned_label)
            if len(extra_tags) >= 3:
                break

        pub_dt = extract_date_from_text(date_text) or now_dt
        canonical = href or f"{title}|{pub_dt.strftime('%Y-%m-%d')}"
        if canonical in seen_keys:
            continue
        seen_keys.add(canonical)

        full_content = _build_full_content(paras or [summary], bullets)
        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(title, 180),
                summary=summary,
                bullets=bullets[:MAX_BULLETS_PER_ITEM],
                url=href,
                published_at=format_iso(pub_dt),
                version=extract_version(title),
                raw_text=f"{title}\n{full_content[:2500]}",
                content=full_content,
                extra_tags=extra_tags,
            )
        )
        if len(entries) >= max_items:
            break

    return entries


def _fetch_x_via_sorsa(
    handle: str,
    api_key: str,
    source: Dict[str, Any],
    user_agent: str,
    timeout: int,
    now_dt: datetime,
) -> FetchResult:
    """Read one public page per poll, preserving the existing item IDs."""
    req = urllib.request.Request(
        "https://api.sorsa.io/v3/user-tweets",
        data=json.dumps({"username": handle, "with_replies": False}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": user_agent},
    )
    req.add_unredirected_header("ApiKey", api_key)
    with urllib.request.urlopen(req, timeout=min(timeout, 15)) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("tweets"), list):
        raise ValueError("Unexpected Sorsa timeline payload")

    tweets = []
    seen = set()
    for post in payload["tweets"]:
        if not isinstance(post, dict) or post.get("is_reply") or post.get("retweeted_status"):
            continue
        tid = post.get("id")
        text = post.get("full_text")
        if not isinstance(tid, str) or not tid.isdigit() or tid in seen:
            continue
        if not isinstance(text, str) or not text.strip():
            continue
        seen.add(tid)
        tweets.append({"id": tid, "text": text, "createdAt": post.get("created_at")})
    return _x_timeline_entries(tweets, handle, source, now_dt)


def _fetch_x_via_twitterapi_io(
    handle: str,
    api_key: str,
    source: Dict[str, Any],
    user_agent: str,
    timeout: int,
    now_dt: datetime,
) -> FetchResult:
    url = "https://api.twitterapi.io/twitter/user/last_tweets?" + urlencode({"userName": handle})
    _, body, _, _ = _http_get(
        url=url,
        user_agent=user_agent,
        timeout=min(timeout, 15),
        extra_headers={"X-API-Key": api_key, "Accept": "application/json"},
    )
    payload = json.loads(body)
    tweets = payload.get("tweets")
    if tweets is None and isinstance(payload.get("data"), dict):
        tweets = payload["data"].get("tweets")
    if not isinstance(tweets, list):
        raise ValueError("Unexpected twitterapi.io response payload")
    return _x_timeline_entries(tweets, handle, source, now_dt)


def _x_timeline_entries(
    tweets: List[Dict[str, Any]], handle: str, source: Dict[str, Any], now_dt: datetime
) -> FetchResult:

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    max_items = int(source.get("max_items", 10))
    entries: List[RawEntry] = []

    for tw in tweets:
        if not isinstance(tw, dict):
            continue
        if tw.get("retweeted_tweet") or tw.get("isReply"):
            continue
        text = clean_text(str(tw.get("text") or ""))
        if not text:
            continue
        tid = str(tw.get("id") or "").strip()
        raw_url = str(tw.get("url") or "").strip()
        link = f"https://x.com/{handle}/status/{tid}" if tid else (raw_url or source.get("url", ""))
        pub_dt = parse_iso_datetime(str(tw.get("createdAt") or "")) or now_dt
        canonical = f"https://x.com/{handle}/status/{tid}" if tid else link.split("?")[0].rstrip("/")
        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(text, 200),
                summary=truncate_text(text, 320),
                bullets=[],
                url=link,
                published_at=format_iso(pub_dt),
                version=extract_version(text[:120]),
                raw_text=text[:3000],
                content=text[:MAX_CONTENT_CHARS],
            )
        )
        if len(entries) >= max_items:
            break

    return FetchResult(source_id=source_id, status="ok", entries=entries)


def _fetch_x_via_official_api(
    handle: str,
    bearer_token: str,
    source: Dict[str, Any],
    source_state: Dict[str, Any],
    user_agent: str,
    timeout: int,
    now_dt: datetime,
) -> FetchResult:
    auth_headers = {"Authorization": f"Bearer {bearer_token}", "Accept": "application/json"}
    user_id = str(source_state.get("x_user_id") or "").strip()
    if not user_id:
        user_url = f"https://api.x.com/2/users/by/username/{handle}"
        _, user_body, _, _ = _http_get(
            url=user_url, user_agent=user_agent, timeout=min(timeout, 15), extra_headers=auth_headers
        )
        user_payload = json.loads(user_body)
        user_id = str((user_payload.get("data") or {}).get("id") or "").strip()
        if not user_id:
            raise ValueError(f"Could not resolve X user_id for @{handle}")
        source_state["x_user_id"] = user_id

    max_items = max(5, min(int(source.get("max_items", 10)), 20))
    tweets_url = f"https://api.x.com/2/users/{user_id}/tweets?" + urlencode(
        {"max_results": max_items, "exclude": "retweets,replies", "tweet.fields": "created_at"}
    )
    _, body, _, _ = _http_get(
        url=tweets_url, user_agent=user_agent, timeout=min(timeout, 15), extra_headers=auth_headers
    )
    payload = json.loads(body)
    tweets = payload.get("data") or []
    if not isinstance(tweets, list):
        tweets = []

    source_id = source["id"]
    source_name = source["name"]
    product = source["product"]
    category = resolve_source_category(source)
    entries: List[RawEntry] = []

    for tw in tweets:
        if not isinstance(tw, dict):
            continue
        text = clean_text(str(tw.get("text") or ""))
        if not text:
            continue
        tid = str(tw.get("id") or "").strip()
        link = f"https://x.com/{handle}/status/{tid}" if tid else source.get("url", "")
        pub_dt = parse_iso_datetime(str(tw.get("created_at") or "")) or now_dt
        canonical = link.split("?")[0].rstrip("/")
        entries.append(
            RawEntry(
                id=make_item_id(source_id, canonical),
                source_id=source_id,
                source_name=source_name,
                product=product,
                category=category,
                title=truncate_text(text, 200),
                summary=truncate_text(text, 320),
                bullets=[],
                url=link,
                published_at=format_iso(pub_dt),
                version=extract_version(text[:120]),
                raw_text=text[:3000],
                content=text[:MAX_CONTENT_CHARS],
            )
        )

    return FetchResult(source_id=source_id, status="ok", entries=entries)


def _is_xml_response(body: str, content_type: str) -> bool:
    ct = (content_type or "").lower()
    if any(k in ct for k in ("xml", "atom", "rss")):
        return True
    head = body.lstrip("\ufeff \t\r\n")[:200].lower()
    return head.startswith("<?xml") or head.startswith("<feed") or head.startswith("<rss")


def _fetch_single_url(
    url: str,
    source: Dict[str, Any],
    user_agent: str,
    timeout: int,
    etag: Optional[str],
    last_modified: Optional[str],
    now_dt: datetime,
    is_x: bool = False,
    existing_seen: Optional[set] = None,
) -> FetchResult:
    status, body, resp_headers, final_url = _http_get(
        url=url,
        user_agent=user_agent,
        timeout=timeout,
        etag=etag,
        last_modified=last_modified,
    )
    if status == 304:
        return FetchResult(
            source_id=source["id"],
            status="not_modified",
            etag=resp_headers.get("etag") or etag,
            last_modified=resp_headers.get("last-modified") or last_modified,
        )
    content_type = resp_headers.get("content-type", "")
    src_type = source.get("type", "")
    if src_type == "codex_rss":
        entries = parse_codex_rss(body, source, final_url, now_dt)
    elif src_type == "claude_changelog":
        entries = parse_claude_changelog(body, source, final_url, now_dt)
    elif src_type == "markdown_changelog" or final_url.endswith((".md", ".md.txt")):
        entries = parse_markdown_changelog(body, source, final_url, now_dt)
    elif _is_xml_response(body, content_type) or src_type in ("atom", "rss", "x_rss"):
        entries = parse_feed_xml(body, source, final_url, now_dt, is_x=is_x)
    else:
        entries = parse_html_changelog(
            body,
            source,
            final_url,
            now_dt,
            user_agent=user_agent,
            timeout=timeout,
            existing_seen=existing_seen,
            fetch_details=True,
        )

    return FetchResult(
        source_id=source["id"],
        status="ok",
        entries=entries,
        etag=resp_headers.get("etag"),
        last_modified=resp_headers.get("last-modified"),
    )


def fetch_source(
    source: Dict[str, Any],
    source_state: Dict[str, Any],
    defaults: Dict[str, Any],
    x_mirrors: List[str],
    now_dt: Optional[datetime] = None,
    force: bool = False,
) -> FetchResult:
    now_dt = now_dt or now_shanghai()
    source_id = source["id"]
    if not source.get("enabled", True):
        return FetchResult(source_id=source_id, status="skipped")

    interval_minutes = int(source.get("interval_minutes", 30))
    last_checked = parse_iso_datetime(source_state.get("last_checked_at"))
    if not force and last_checked is not None:
        elapsed_minutes = (now_dt - last_checked).total_seconds() / 60.0
        if elapsed_minutes < max(0, interval_minutes - 2):
            return FetchResult(
                source_id=source_id,
                status="skipped",
                etag=source_state.get("etag"),
                last_modified=source_state.get("last_modified"),
            )

    user_agent = defaults.get("user_agent", "AI-Update-Radar/1.0")
    timeout = int(source.get("timeout_seconds", defaults.get("timeout_seconds", 20)))
    etag = None if force else source_state.get("etag")
    last_modified = None if force else source_state.get("last_modified")
    existing_seen = set(source_state.get("seen_ids", []))

    if source.get("type") == "x_rss":
        handle = source.get("handle", "").lstrip("@")
        if not handle:
            return FetchResult(source_id=source_id, status="silent_error", error="No X handle configured")

        errors: List[str] = []
        twitterapi_key = os.environ.get("TWITTERAPI_IO_KEY", "").strip()
        sorsa_key = os.environ.get("SORSA_API_KEY", "").strip()
        if sorsa_key:
            try:
                return _fetch_x_via_sorsa(handle, sorsa_key, source, user_agent, timeout, now_dt)
            except (OSError, ValueError, http.client.HTTPException) as exc:
                errors.append(f"sorsa: {type(exc).__name__}")
        elif twitterapi_key:
            try:
                return _fetch_x_via_twitterapi_io(handle, twitterapi_key, source, user_agent, timeout, now_dt)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"twitterapi.io: {type(exc).__name__}: {exc}")

        x_bearer = os.environ.get("X_BEARER_TOKEN", "").strip()
        if x_bearer:
            try:
                return _fetch_x_via_official_api(handle, x_bearer, source, source_state, user_agent, timeout, now_dt)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"x_api_v2: {type(exc).__name__}: {exc}")

        env_mirrors_raw = os.environ.get("X_RSS_MIRRORS", "").strip()
        env_mirrors = [m.strip() for m in re.split(r"[,;\n]+", env_mirrors_raw) if m.strip()] if env_mirrors_raw else []
        all_mirrors = env_mirrors + [m for m in x_mirrors if m not in env_mirrors]

        last_mirror_err = ""
        for template in all_mirrors:
            mirror_url = template.format(handle=handle) if "{handle}" in template else template
            try:
                res = _fetch_single_url(
                    url=mirror_url,
                    source=source,
                    user_agent=user_agent,
                    timeout=min(timeout, 12),
                    etag=None,
                    last_modified=None,
                    now_dt=now_dt,
                    is_x=True,
                )
                if res.status == "ok" and res.entries:
                    return res
                last_mirror_err = f"{urlparse(mirror_url).netloc}: empty"
            except Exception as exc:  # noqa: BLE001
                last_mirror_err = f"{urlparse(mirror_url).netloc}: {exc}"
                continue

        if last_mirror_err:
            errors.append(f"mirrors: {last_mirror_err}")
        if not sorsa_key and not twitterapi_key and not x_bearer and not env_mirrors:
            err_msg = f"no SORSA_API_KEY/TWITTERAPI_IO_KEY/X_BEARER_TOKEN/X_RSS_MIRRORS configured ({'; '.join(errors) or 'mirrors failed'})"
        else:
            err_msg = "; ".join(errors) or "all X fetch paths failed"
        return FetchResult(source_id=source_id, status="silent_error", error=err_msg)

    urls = [source["url"]] + list(source.get("fallback_urls", []))
    last_err = ""
    for idx, url in enumerate(urls):
        try:
            res = _fetch_single_url(
                url=url,
                source=source,
                user_agent=user_agent,
                timeout=timeout,
                etag=etag if idx == 0 else None,
                last_modified=last_modified if idx == 0 else None,
                now_dt=now_dt,
                is_x=False,
                existing_seen=existing_seen,
            )
            if res.status == "not_modified":
                return res
            if res.entries or idx == len(urls) - 1:
                return res
        except Exception as exc:  # noqa: BLE001
            last_err = f"{url}: {exc}"
            continue

    return FetchResult(
        source_id=source_id,
        status="silent_error" if source.get("silent_on_failure") else "error",
        error=last_err,
    )
