"""Main CLI entrypoint for AI Update Radar."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from monitor.classifier import classify_entry
from monitor.fetcher import fetch_source, resolve_source_category
from monitor.mailer import is_smtp_configured, load_smtp_config, send_html_email
from monitor.renderer import render_email_html, render_item_markdown
from monitor.translator import summarize_items_for_email, translate_items_batch
from monitor.utils import (
    format_iso,
    load_dotenv,
    now_shanghai,
    parse_iso_datetime,
    read_json,
    write_json_atomic,
    write_text_atomic,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"
UPDATES_PATH = DATA_DIR / "updates.json"
STATE_PATH = DATA_DIR / "state.json"


def _default_state() -> Dict[str, Any]:
    return {
        "initialized": False,
        "last_run_at": "",
        "last_digest_date": "",
        "sources": {},
        "pending_digest_ids": [],
    }


def _in_digest_window(now_dt: datetime, rules: Dict[str, Any], last_digest_date: str) -> bool:
    digest_cfg = rules.get("digest", {})
    target_hour = int(digest_cfg.get("hour", 9))
    window_minutes = int(digest_cfg.get("window_minutes", 90))
    today_str = now_dt.strftime("%Y-%m-%d")
    if last_digest_date == today_str:
        return False
    minutes_since_midnight = now_dt.hour * 60 + now_dt.minute
    start_min = target_hour * 60
    end_min = start_min + window_minutes
    return start_min <= minutes_since_midnight < end_min


def _latest_version_for_source(existing_items: List[Dict[str, Any]], source_id: str) -> Optional[str]:
    for item in existing_items:
        if item.get("source_id") == source_id and item.get("version"):
            return str(item["version"])
    return None


def run_monitor(
    *,
    root_dir: Path = ROOT_DIR,
    dry_run: bool = False,
    force: bool = False,
    retranslate: bool = False,
    preview_mail_dir: Optional[Path] = None,
    now_override: Optional[datetime] = None,
    test_mail: bool = False,
) -> Dict[str, Any]:
    load_dotenv(root_dir / ".env")
    config_dir = root_dir / "config"
    data_dir = root_dir / "data"
    docs_dir = data_dir / "docs"
    updates_path = data_dir / "updates.json"
    state_path = data_dir / "state.json"

    sources_cfg = read_json(config_dir / "sources.json", default={})
    rules_cfg = read_json(config_dir / "rules.json", default={})
    site_title = sources_cfg.get("site_title", "AI Update Radar")
    defaults = sources_cfg.get("defaults", {})
    x_mirrors = sources_cfg.get("x_rss_mirrors", [])
    sources = sources_cfg.get("sources", [])
    max_total_items = int(defaults.get("max_total_items", 300))

    now_dt = now_override or now_shanghai()
    now_iso = format_iso(now_dt)

    if test_mail:
        existing_data = read_json(updates_path, default={"items": []})
        sample_items = existing_data.get("items", [])[:5]
        if not sample_items:
            sample_items = [
                {
                    "id": "test-mail-sample",
                    "category": "Gemini",
                    "product": "Antigravity Desktop",
                    "source_id": "antigravity-changelog",
                    "source_name": "Antigravity Desktop Changelog",
                    "version": "v1.0.0",
                    "severity": "major",
                    "title": "AI Update Radar SMTP 连通性测试邮件",
                    "summary": "如果您看到这封邮件，说明 SMTP 凭据与 HTML 渲染链路已经完全就绪。",
                    "bullets": ["支持重大更新即时推送", "支持常规动态北京时间 09:00 每日摘要"],
                    "tags": ["测试"],
                    "published_at": now_iso,
                    "url": "https://antigravity.google/changelog",
                }
            ]
        briefs = summarize_items_for_email(sample_items)
        mail = render_email_html(
            kind="baseline",
            items=sample_items,
            site_title=site_title,
            generated_at=now_iso,
            public_site_url=load_smtp_config().get("public_site_url", ""),
            briefs=briefs,
        )
        preview_file = (preview_mail_dir / "test_mail.html") if preview_mail_dir else None
        ok, status = send_html_email(
            mail["subject"], mail["html"], mail["text"], dry_run=dry_run, preview_path=preview_file
        )
        return {"mode": "test_mail", "mail_ok": ok, "mail_status": status}

    state = read_json(state_path, default=_default_state())
    existing_payload = read_json(updates_path, default={"site_title": site_title, "items": []})
    existing_items: List[Dict[str, Any]] = list(existing_payload.get("items", []))
    sources_by_id = {s["id"]: s for s in sources if s.get("id")}
    for it in existing_items:
        src_cfg = sources_by_id.get(it.get("source_id", ""))
        if src_cfg:
            it["category"] = resolve_source_category(src_cfg)
            it["product"] = src_cfg["product"]
            it["source_name"] = src_cfg["name"]
        elif not it.get("category"):
            it["category"] = resolve_source_category({"id": it.get("source_id", ""), "product": it.get("product", "")})
    items_by_id: Dict[str, Dict[str, Any]] = {it["id"]: it for it in existing_items if it.get("id")}

    is_initial = not bool(state.get("initialized", False))
    new_items: List[Dict[str, Any]] = []
    source_stats: List[Dict[str, Any]] = []

    for src in sources:
        sid = src["id"]
        existing_src_state = state.setdefault("sources", {}).get(sid)
        is_new_source = is_initial or (
            existing_src_state is None
            or (not existing_src_state.get("last_checked_at") and not existing_src_state.get("seen_ids"))
        )
        src_state = state.setdefault("sources", {}).setdefault(
            sid, {"etag": None, "last_modified": None, "last_checked_at": "", "seen_ids": []}
        )
        seen_ids = list(src_state.get("seen_ids", []))
        seen_set = set(seen_ids)

        res = fetch_source(
            source=src,
            source_state=src_state,
            defaults=defaults,
            x_mirrors=x_mirrors,
            now_dt=now_dt,
            force=force or is_initial or is_new_source,
        )

        # Record check timestamp for every non-skipped attempt (including silent X failures so X waits 60m)
        if res.status != "skipped":
            src_state["last_checked_at"] = now_iso
        if res.etag:
            src_state["etag"] = res.etag
        if res.last_modified:
            src_state["last_modified"] = res.last_modified

        added_count = 0
        if res.status == "ok":
            prev_ver = _latest_version_for_source(existing_items, sid)
            for raw in res.entries:
                if raw.id in seen_set or raw.id in items_by_id:
                    continue
                classified = classify_entry(raw, rules_cfg, previous_version=prev_ver)
                seen_ids.append(raw.id)
                seen_set.add(raw.id)
                if classified is None:
                    continue
                classified["fetched_at"] = now_iso
                classified["mail_status"] = "baseline" if is_new_source else (
                    "instant_sent" if classified["severity"] == "major" else "digest_queued"
                )
                new_items.append(classified)
                items_by_id[classified["id"]] = classified
                if classified.get("version"):
                    prev_ver = classified["version"]
                added_count += 1

            # Bound seen_ids size per source
            src_state["seen_ids"] = seen_ids[-500:]

        source_stats.append(
            {
                "source_id": sid,
                "category": resolve_source_category(src),
                "product": src["product"],
                "status": res.status,
                "fetched": len(res.entries),
                "added": added_count,
                "error": res.error if res.status in ("error", "silent_error") else None,
            }
        )

    # Sort all items by published_at descending, keep latest max_total_items
    all_items = sorted(
        items_by_id.values(),
        key=lambda it: (it.get("published_at", ""), it.get("fetched_at", "")),
        reverse=True,
    )[:max_total_items]

    # Translate new items and incrementally backfill any previously untranslated items (newest first)
    prev_snapshots = {it["id"]: (it.get("title_zh"), it.get("translator")) for it in all_items}
    translated_count = translate_items_batch(
        all_items,
        max_items=100 if (is_initial or retranslate) else 35,
        force_retranslate=retranslate,
    )
    newly_translated_ids = {
        it["id"]
        for it in all_items
        if (it.get("title_zh"), it.get("translator")) != prev_snapshots.get(it["id"])
    }

    # Generate/refresh markdown docs for newly added or newly translated items
    docs_dir.mkdir(parents=True, exist_ok=True)
    new_item_ids = {it["id"] for it in new_items}
    for item in all_items:
        if item["id"] in new_item_ids or item["id"] in newly_translated_ids:
            doc_file = root_dir / item["doc_path"]
            write_text_atomic(doc_file, render_item_markdown(item))

    # Decide and dispatch notifications
    smtp_cfg = load_smtp_config()
    public_site_url = smtp_cfg.get("public_site_url", "")
    mail_events: List[Dict[str, Any]] = []

    if is_initial:
        snapshot_limit = int(rules_cfg.get("baseline_snapshot_limit", 5))
        snapshot_items = all_items[:snapshot_limit]
        if snapshot_items:
            briefs = summarize_items_for_email(snapshot_items)
            mail = render_email_html(
                kind="baseline",
                items=snapshot_items,
                site_title=site_title,
                generated_at=now_iso,
                public_site_url=public_site_url,
                briefs=briefs,
            )
            preview_file = (preview_mail_dir / "baseline_mail.html") if preview_mail_dir else None
            ok, status = send_html_email(
                mail["subject"], mail["html"], mail["text"], dry_run=dry_run, preview_path=preview_file
            )
            mail_events.append({"kind": "baseline", "count": len(snapshot_items), "ok": ok, "status": status})
            state["initialized"] = True
        elif all_items:
            state["initialized"] = True
    else:
        notify_items = [it for it in new_items if it.get("mail_status") != "baseline"]
        new_majors = [it for it in notify_items if it["severity"] == "major"]
        new_minors = [it for it in notify_items if it["severity"] == "minor"]

        if new_majors:
            new_majors.sort(key=lambda it: it.get("published_at", ""), reverse=True)
            briefs = summarize_items_for_email(new_majors)
            mail = render_email_html(
                kind="major",
                items=new_majors,
                site_title=site_title,
                generated_at=now_iso,
                public_site_url=public_site_url,
                briefs=briefs,
            )
            preview_file = (preview_mail_dir / "major_mail.html") if preview_mail_dir else None
            ok, status = send_html_email(
                mail["subject"], mail["html"], mail["text"], dry_run=dry_run, preview_path=preview_file
            )
            if not ok and not dry_run:
                for it in new_majors:
                    it["mail_status"] = "instant_failed"
            mail_events.append({"kind": "major", "count": len(new_majors), "ok": ok, "status": status})

        pending_ids: List[str] = list(state.get("pending_digest_ids", []))
        for it in new_minors:
            if it["id"] not in pending_ids:
                pending_ids.append(it["id"])
        state["pending_digest_ids"] = pending_ids

        # Daily 09:00 Asia/Shanghai digest window
        if pending_ids and _in_digest_window(now_dt, rules_cfg, state.get("last_digest_date", "")):
            digest_items = [items_by_id[iid] for iid in pending_ids if iid in items_by_id]
            digest_items.sort(key=lambda it: it.get("published_at", ""), reverse=True)
            if digest_items:
                briefs = summarize_items_for_email(digest_items)
                mail = render_email_html(
                    kind="digest",
                    items=digest_items,
                    site_title=site_title,
                    generated_at=now_iso,
                    public_site_url=public_site_url,
                    briefs=briefs,
                )
                preview_file = (preview_mail_dir / "digest_mail.html") if preview_mail_dir else None
                ok, status = send_html_email(
                    mail["subject"], mail["html"], mail["text"], dry_run=dry_run, preview_path=preview_file
                )
                mail_events.append({"kind": "digest", "count": len(digest_items), "ok": ok, "status": status})
                if ok or dry_run or not is_smtp_configured(smtp_cfg):
                    for it in digest_items:
                        it["mail_status"] = "digest_sent"
                    state["pending_digest_ids"] = []
                    state["last_digest_date"] = now_dt.strftime("%Y-%m-%d")

    state["last_run_at"] = now_iso

    updates_payload = {
        "generated_at": now_iso,
        "site_title": site_title,
        "items": all_items,
    }
    write_json_atomic(updates_path, updates_payload)
    write_json_atomic(state_path, state)

    return {
        "generated_at": now_iso,
        "is_initial": is_initial,
        "total_items": len(all_items),
        "new_items": len(new_items),
        "new_major": sum(1 for it in new_items if it["severity"] == "major"),
        "new_minor": sum(1 for it in new_items if it["severity"] == "minor"),
        "translated": translated_count,
        "sources": source_stats,
        "mail_events": mail_events,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="AI Update Radar monitor runner")
    ap.add_argument("--dry-run", action="store_true", help="Do not send real SMTP emails")
    ap.add_argument("--force", action="store_true", help="Bypass polling intervals and ETag/Last-Modified")
    ap.add_argument("--retranslate", action="store_true", help="Retranslate items not yet translated by active AI_MODEL")
    ap.add_argument("--preview-mail", type=str, default="", help="Directory to write rendered HTML email previews")
    ap.add_argument("--test-mail", action="store_true", help="Send (or preview) a test confirmation email")
    ap.add_argument("--now", type=str, default="", help="Override current time (ISO-8601) for testing")
    args = ap.parse_args(argv)

    preview_dir = Path(args.preview_mail) if args.preview_mail else None
    now_dt = parse_iso_datetime(args.now) if args.now else None

    summary = run_monitor(
        dry_run=args.dry_run,
        force=args.force,
        retranslate=args.retranslate,
        preview_mail_dir=preview_dir,
        now_override=now_dt,
        test_mail=args.test_mail,
    )

    print(f"[AI Update Radar] run completed at {summary.get('generated_at', '')}")
    if summary.get("mode") == "test_mail":
        print(f"  test_mail: ok={summary['mail_ok']} status={summary['mail_status']}")
        return 0 if summary["mail_ok"] else 1

    print(
        f"  initial={summary['is_initial']} total={summary['total_items']} "
        f"new={summary['new_items']} (major={summary['new_major']}, minor={summary['new_minor']}, translated={summary.get('translated', 0)})"
    )
    for st in summary["sources"]:
        err_part = f" err={st['error']}" if st.get("error") else ""
        print(f"  - {st['source_id']} [{st['product']}]: {st['status']} fetched={st['fetched']} added={st['added']}{err_part}")
    for ev in summary["mail_events"]:
        print(f"  mail[{ev['kind']}]: count={ev['count']} ok={ev['ok']} status={ev['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
