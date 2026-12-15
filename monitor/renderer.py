"""Render Markdown update cards (data/docs/<id>.md) and responsive HTML emails."""

from __future__ import annotations

import html
from typing import Any, Dict, List

from .utils import sanitize_http_url


PRODUCT_COLORS = {
    "Antigravity": "#2563eb",
    "Gemini": "#0ea5e9",
    "Claude": "#d97706",
    "OpenAI": "#10b981",
    "X 动态": "#64748b",
}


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


def _render_item_card_html(item: Dict[str, Any]) -> str:
    product = html.escape(item.get("product", ""))
    color = PRODUCT_COLORS.get(item.get("product", ""), "#334155")
    severity = item.get("severity", "minor")
    sev_badge = (
        '<span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;'
        'font-weight:600;background:#fee2e2;color:#b91c1c;margin-left:6px;">重大更新</span>'
        if severity == "major"
        else '<span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;'
        'font-weight:500;background:#f1f5f9;color:#475569;margin-left:6px;">常规动态</span>'
    )
    ver = item.get("version", "")
    ver_badge = (
        f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:11px;'
        f'font-family:ui-monospace,Consolas,monospace;background:#e2e8f0;color:#0f172a;margin-left:6px;">'
        f"{html.escape(ver)}</span>"
        if ver
        else ""
    )
    title_display = html.escape(item.get("title_zh") or item.get("title", ""))
    orig_title = item.get("title", "")
    orig_sub = (
        f'<div style="font-size:12px;color:#64748b;margin-bottom:6px;">{html.escape(orig_title)}</div>'
        if item.get("title_zh") and item.get("title_zh") != orig_title
        else ""
    )
    summary = html.escape(item.get("summary_zh") or item.get("summary", ""))
    url = html.escape(sanitize_http_url(item.get("url", ""), fallback="#"))
    pub = html.escape(item.get("published_at", "")[:16].replace("T", " "))
    src = html.escape(item.get("source_name", ""))

    bullets_html = ""
    bullets = item.get("bullets_zh") or item.get("bullets") or []
    if bullets:
        li_items = "".join(
            f'<li style="margin:4px 0;color:#334155;font-size:13px;line-height:1.55;">{html.escape(b)}</li>'
            for b in bullets[:10]
        )
        more_note = (
            f'<div style="font-size:12px;color:#64748b;margin-top:4px;">… 另有 {len(bullets) - 10} 条更新，点击下方查看完整公告</div>'
            if len(bullets) > 10
            else ""
        )
        bullets_html = f'<ul style="margin:10px 0 12px 18px;padding:0;">{li_items}</ul>{more_note}'

    return f"""
    <div style="border:1px solid #e2e8f0;border-left:4px solid {color};border-radius:10px;padding:16px 18px;margin-bottom:14px;background:#ffffff;">
      <div style="margin-bottom:8px;">
        <span style="display:inline-block;padding:2px 9px;border-radius:999px;font-size:11px;font-weight:600;background:{color};color:#ffffff;">{product}</span>
        {ver_badge}
        {sev_badge}
        <span style="float:right;font-size:12px;color:#64748b;">{pub}</span>
      </div>
      <div style="font-size:16px;font-weight:600;color:#0f172a;line-height:1.4;margin-bottom:4px;">
        <a href="{url}" style="color:#0f172a;text-decoration:none;">{title_display}</a>
      </div>
      {orig_sub}
      <div style="font-size:13px;color:#475569;line-height:1.6;margin-bottom:8px;">{summary}</div>
      {bullets_html}
      <div style="font-size:12px;color:#64748b;margin-top:8px;">
        来源：{src} &nbsp;·&nbsp;
        <a href="{url}" style="color:#2563eb;text-decoration:none;font-weight:500;">查看官方原文 &rarr;</a>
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
) -> Dict[str, str]:
    """Return {'subject': ..., 'html': ..., 'text': ...} for baseline / major / digest mails."""
    count = len(items)
    if kind == "baseline":
        subject = f"[{site_title}] 监控已启动 · 最近 {count} 条最新动态快照"
        heading = "监控已启动"
        subtitle = f"已完成首次基线初始化（共记录当前快照，展示最近 {count} 条动态）。历史旧更新不会重复推送。"
    elif kind == "major":
        first_prod = items[0]["product"] if items else "AI"
        first_title = items[0]["title"] if items else "重大更新"
        if count == 1:
            subject = f"[{site_title} · 重大更新] {first_prod}: {first_title}"
        else:
            subject = f"[{site_title} · 重大更新] 新增 {count} 条重大更新（含 {first_prod}）"
        heading = f"发现 {count} 条重大更新"
        subtitle = "检测到核心工具或模型能力重大发布，已即时为您合并推送。"
    else:
        subject = f"[{site_title} · 每日摘要] {generated_at[:10]} 共 {count} 条常规动态"
        heading = f"每日动态摘要（{generated_at[:10]}）"
        subtitle = f"过去 24 小时共收录 {count} 条常规更新与动态。"

    cards_html = "".join(_render_item_card_html(it) for it in items)
    site_btn = ""
    safe_site_raw = sanitize_http_url(public_site_url, fallback="")
    if safe_site_raw:
        safe_site = html.escape(safe_site_raw)
        site_btn = (
            f'<div style="text-align:center;margin:22px 0 8px;">'
            f'<a href="{safe_site}" style="display:inline-block;padding:10px 22px;border-radius:8px;'
            f'background:#0f172a;color:#ffffff;font-size:13px;font-weight:600;text-decoration:none;">'
            f"打开独立公告时间线 &rarr;</a></div>"
        )

    body_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{html.escape(subject)}</title>
</head>
<body style="margin:0;padding:24px 12px;background:#f8fafc;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif;color:#0f172a;">
  <div style="max-width:680px;margin:0 auto;">
    <div style="background:#0f172a;color:#f8fafc;border-radius:12px;padding:20px 24px;margin-bottom:18px;">
      <div style="font-size:12px;letter-spacing:0.08em;text-transform:uppercase;color:#94a3b8;margin-bottom:6px;">{html.escape(site_title)}</div>
      <div style="font-size:21px;font-weight:700;margin-bottom:6px;">{html.escape(heading)}</div>
      <div style="font-size:13px;color:#cbd5e1;line-height:1.5;">{html.escape(subtitle)}</div>
    </div>
    {cards_html}
    {site_btn}
    <div style="text-align:center;font-size:11px;color:#94a3b8;margin-top:20px;line-height:1.6;">
      生成时间：{html.escape(generated_at)} · 由 AI Update Radar 自动生成
    </div>
  </div>
</body>
</html>
"""

    text_lines = [subject, "=" * len(subject), subtitle, ""]
    for it in items:
        ver = f" ({it['version']})" if it.get("version") else ""
        text_lines.append(f"[{it['product']}]{ver} {it['title']}")
        text_lines.append(f"  {it.get('summary', '')}")
        text_lines.append(f"  {it['url']}")
        text_lines.append("")
    if public_site_url:
        text_lines.append(f"独立公告网页: {public_site_url}")

    return {"subject": subject, "html": body_html, "text": "\n".join(text_lines)}
