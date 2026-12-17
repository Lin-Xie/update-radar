"""Render Markdown update cards (data/docs/<id>.md) and responsive HTML emails."""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .utils import sanitize_http_url


PRODUCT_COLORS = {
    "Antigravity Desktop": "#2563eb",
    "Antigravity CLI": "#4f46e5",
    "Antigravity Blog": "#7c3aed",
    "Gemini CLI": "#0891b2",
    "Gemini API": "#0284c7",
    "Codex App": "#059669",
    "Codex CLI": "#0d9488",
    "OpenAI API": "#16a34a",
    "Claude Desktop": "#d97706",
    "Claude Code CLI": "#ea580c",
    "Claude API": "#b45309",
    # Legacy fallbacks
    "Antigravity": "#2563eb",
    "Gemini": "#0ea5e9",
    "Claude": "#d97706",
    "OpenAI": "#10b981",
    "X": "#475569",
    "X 动态": "#64748b",
}


def _product_color(product: str, category: str = "") -> str:
    if product in PRODUCT_COLORS:
        return PRODUCT_COLORS[product]
    if product.startswith("X ") or category == "X":
        return "#475569"
    if category in PRODUCT_COLORS:
        return PRODUCT_COLORS[category]
    return "#334155"


def render_item_markdown(item: Dict[str, Any]) -> str:
    severity_label = "重大更新 (major)" if item.get("severity") == "major" else "常规动态 (minor)"
    version_part = f" `{item['version']}`" if item.get("version") else ""
    tags = ", ".join(item.get("tags", [])) or "无"
    title_zh = item.get("title_zh") or item["title"]
    summary_zh = item.get("summary_zh") or item.get("summary") or item["title"]
    bullets_zh = item.get("bullets_zh") or item.get("bullets") or []
    content_zh = item.get("content_zh") or item.get("content") or ""

    lines = [
        f"# {title_zh}{version_part}",
        "",
        f"- **原文标题**：{item['title']}",
        *([f"- **分类**：{item['category']}"] if item.get("category") else []),
        f"- **产品**：{item['product']}",
        f"- **来源**：{item['source_name']}",
        f"- **重要度**：{severity_label}",
        f"- **发布时间**：{item['published_at']}",
        f"- **标签**：{tags}",
        f"- **官方链接**：{item['url']}",
        "",
        "## 中文摘要",
        "",
        summary_zh,
        "",
    ]
    if bullets_zh:
        lines.append("## 完整更新要点")
        lines.append("")
        for b in bullets_zh:
            lines.append(f"- {b}")
        lines.append("")
    elif content_zh and content_zh != summary_zh:
        lines.append("## 完整正文")
        lines.append("")
        lines.append(content_zh)
        lines.append("")

    if item.get("title_zh") and item.get("content"):
        lines.append("## 官方原文")
        lines.append("")
        lines.append(item["content"])
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def _build_item_target_url(item: Dict[str, Any], public_site_url: str) -> str:
    """Build deep-link URL to the public timeline item when configured, else official URL."""
    safe_site = sanitize_http_url(public_site_url, fallback="")
    item_id = str(item.get("id") or "").strip()
    if safe_site and item_id:
        parts = urlsplit(safe_site)
        query_items = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "item"]
        query_items.append(("item", item_id))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query_items), ""))
    return sanitize_http_url(item.get("url", ""), fallback="#")


def _render_item_card_html(
    item: Dict[str, Any],
    *,
    public_site_url: str = "",
    brief: str = "",
) -> str:
    product = html.escape(item.get("product", ""))
    color = _product_color(item.get("product", ""), item.get("category", ""))
    severity = item.get("severity", "minor")
    sev_badge = (
        '<span style="display:inline-block;padding:2px 7px;border-radius:999px;font-size:11px;'
        'font-weight:600;background:#fef2f2;color:#b91c1c;margin-left:6px;">重大更新</span>'
        if severity == "major"
        else ""
    )
    ver = item.get("version", "")
    ver_badge = (
        f'<span style="display:inline-block;padding:2px 7px;border-radius:999px;font-size:11px;'
        f'font-family:ui-monospace,Consolas,monospace;background:#f1f5f9;color:#334155;margin-left:6px;">'
        f"{html.escape(ver)}</span>"
        if ver
        else ""
    )
    title_display = html.escape(item.get("title_zh") or item.get("title", ""))
    brief_text = html.escape(
        brief.strip() or item.get("summary_zh") or item.get("summary") or item.get("title_zh") or item.get("title", "")
    )
    safe_site = sanitize_http_url(public_site_url, fallback="")
    target_url = html.escape(_build_item_target_url(item, safe_site))
    orig_url_raw = sanitize_http_url(item.get("url", ""), fallback="")
    pub = html.escape(item.get("published_at", "")[:16].replace("T", " "))

    if safe_site:
        orig_link = (
            f' &nbsp;·&nbsp; <a href="{html.escape(orig_url_raw)}" style="color:#64748b;text-decoration:none;">官方原文 &nearr;</a>'
            if orig_url_raw
            else ""
        )
        footer_links = (
            f'<a href="{target_url}" style="color:#2563eb;text-decoration:none;font-weight:500;">查看完整明细 &rarr;</a>'
            f"{orig_link}"
        )
    else:
        footer_links = (
            f'<a href="{target_url}" style="color:#2563eb;text-decoration:none;font-weight:500;">查看官方原文 &rarr;</a>'
        )

    return f"""
    <div style="border:1px solid #e2e8f0;border-left:3px solid {color};border-radius:10px;padding:14px 16px;margin-bottom:12px;background:#ffffff;">
      <div style="margin-bottom:7px;">
        <span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:600;background:{color};color:#ffffff;">{product}</span>
        {ver_badge}
        {sev_badge}
        <span style="float:right;font-size:12px;color:#94a3b8;">{pub}</span>
      </div>
      <div style="font-size:15px;font-weight:600;color:#0f172a;line-height:1.4;margin-bottom:6px;">
        <a href="{target_url}" style="color:#0f172a;text-decoration:none;">{title_display}</a>
      </div>
      <div style="font-size:13.5px;color:#334155;line-height:1.65;margin-bottom:9px;">{brief_text}</div>
      <div style="font-size:12px;color:#64748b;">
        {footer_links}
      </div>
    </div>
    """


def render_email_html(
    *,
    kind: str,
    items: List[Dict[str, Any]],
    site_title: str,
    generated_at: str,
    public_site_url: str = "",
    briefs: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Return {'subject': ..., 'html': ..., 'text': ...} for baseline / major / digest mails."""
    count = len(items)
    brief_map = briefs or {}
    if kind == "baseline":
        subject = f"[{site_title}] 监控已启动 · 最近 {count} 条最新动态"
        heading = f"最近 {count} 条更新速览"
    elif kind == "major":
        first_prod = items[0]["product"] if items else "AI"
        first_title = (items[0].get("title_zh") or items[0].get("title")) if items else "重大更新"
        if count == 1:
            subject = f"[{site_title} · 重大更新] {first_prod}: {first_title}"
        else:
            subject = f"[{site_title} · 重大更新] 新增 {count} 条重大更新（含 {first_prod}）"
        heading = f"发现 {count} 条重大更新"
    else:
        subject = f"[{site_title} · 每日摘要] {generated_at[:10]} 共 {count} 条动态"
        heading = f"每日动态摘要 · {generated_at[:10]}（{count} 条）"

    safe_site_raw = sanitize_http_url(public_site_url, fallback="")
    cards_html = "".join(
        _render_item_card_html(
            it,
            public_site_url=safe_site_raw,
            brief=brief_map.get(str(it.get("id") or ""), ""),
        )
        for it in items
    )

    site_btn = ""
    if safe_site_raw:
        safe_site = html.escape(safe_site_raw)
        site_btn = (
            f'<div style="text-align:center;margin:20px 0 6px;">'
            f'<a href="{safe_site}" style="display:inline-block;padding:9px 20px;border-radius:8px;'
            f'border:1px solid #cbd5e1;background:#ffffff;color:#0f172a;font-size:13px;font-weight:600;text-decoration:none;">'
            f"打开完整时间线 &rarr;</a></div>"
        )

    body_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{html.escape(subject)}</title>
</head>
<body style="margin:0;padding:24px 14px;background:#ffffff;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif;color:#0f172a;">
  <div style="max-width:640px;margin:0 auto;">
    <div style="padding:2px 0 14px;border-bottom:1px solid #e2e8f0;margin-bottom:18px;">
      <div style="font-size:11px;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;color:#64748b;margin-bottom:6px;">{html.escape(site_title)}</div>
      <div style="font-size:21px;font-weight:700;color:#0f172a;line-height:1.3;">{html.escape(heading)}</div>
    </div>
    {cards_html}
    {site_btn}
    <div style="text-align:center;font-size:11px;color:#94a3b8;margin-top:18px;line-height:1.6;">
      {html.escape(generated_at[:16].replace('T', ' '))} · {html.escape(site_title)}
    </div>
  </div>
</body>
</html>
"""

    text_lines = [subject, "=" * len(subject), ""]
    for it in items:
        ver = f" ({it['version']})" if it.get("version") else ""
        title_txt = it.get("title_zh") or it.get("title", "")
        brief_txt = brief_map.get(str(it.get("id") or ""), "").strip() or it.get("summary_zh") or it.get("summary", "")
        link_txt = _build_item_target_url(it, safe_site_raw)
        text_lines.append(f"[{it['product']}]{ver} {title_txt}")
        if brief_txt:
            text_lines.append(f"  {brief_txt}")
        text_lines.append(f"  {link_txt}")
        text_lines.append("")
    if safe_site_raw:
        text_lines.append(f"完整时间线: {safe_site_raw}")

    return {"subject": subject, "html": body_html, "text": "\n".join(text_lines)}
