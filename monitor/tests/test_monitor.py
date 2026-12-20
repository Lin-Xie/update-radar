"""Unit tests for AI Update Radar rules, parsers, mail scheduling, and renderers."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from monitor.classifier import classify_entry
from monitor.fetcher import (
    FetchResult,
    RawEntry,
    fetch_source,
    parse_antigravity_blog,
    parse_antigravity_changelog,
    parse_claude_changelog,
    parse_codex_rss,
    parse_feed_xml,
    parse_html_changelog,
    parse_markdown_changelog,
    parse_openai_changelog,
)
from monitor.mailer import send_html_email
from monitor.renderer import render_email_html, render_item_markdown
from monitor.run import run_monitor
from monitor.translator import summarize_items_for_email, translate_item_inplace
from monitor.utils import SHANGHAI_TZ, extract_version, normalize_url, read_json, sanitize_http_url

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
RULES = read_json(ROOT_DIR / "config" / "rules.json")
SOURCES_CFG = read_json(ROOT_DIR / "config" / "sources.json")


class TestClassifierRules(unittest.TestCase):
    def _entry(self, **kwargs) -> RawEntry:
        base = dict(
            id="abc1234567890def",
            source_id="gemini-api-changelog",
            source_name="Gemini API Changelog",
            product="Gemini",
            title="Default title",
            summary="Default summary",
            bullets=[],
            url="https://example.com/update",
            published_at="2026-12-15T10:00:00+08:00",
            version="",
            raw_text="",
        )
        base.update(kwargs)
        if not base["raw_text"]:
            base["raw_text"] = f"{base['title']}\n{base['summary']}"
        return RawEntry(**base)

    def test_tier1_antigravity_hard_major(self) -> None:
        e = self._entry(
            source_id="antigravity-changelog",
            product="Antigravity",
            title="Minor UI polish in workspace switcher",
        )
        res = classify_entry(e, RULES)
        self.assertIsNotNone(res)
        self.assertEqual(res["severity"], "major")

    def test_tier1_cli_semver_minor_vs_patch(self) -> None:
        e_minor_bump = self._entry(
            source_id="antigravity-cli-releases",
            product="Antigravity",
            title="Release v2.41.0",
            version="v2.41.0",
        )
        res_major = classify_entry(e_minor_bump, RULES, previous_version="v2.40.0")
        self.assertEqual(res_major["severity"], "major")

        e_patch_bump = self._entry(
            source_id="antigravity-cli-releases",
            product="Antigravity CLI",
            category="Gemini",
            title="Release v2.40.1",
            version="v2.40.1",
        )
        res_minor = classify_entry(e_patch_bump, RULES, previous_version="v2.40.0")
        self.assertEqual(res_minor["severity"], "minor")
        self.assertEqual(res_minor["category"], "Gemini")
        self.assertEqual(res_minor["product"], "Antigravity CLI")

        e_prerelease = self._entry(
            source_id="gemini-cli-releases",
            product="Gemini CLI",
            category="Gemini",
            title="Release v0.75.0-preview.0",
            version="v0.75.0",
        )
        res_pre = classify_entry(e_prerelease, RULES, previous_version="v0.74.0")
        self.assertEqual(res_pre["severity"], "minor")

    def test_tier2_model_launch_and_high_impact_major(self) -> None:
        e1 = self._entry(
            product="Gemini",
            title="Introducing Gemini 3.0 Pro Preview",
            summary="A new model with improved reasoning.",
        )
        self.assertEqual(classify_entry(e1, RULES)["severity"], "major")

        e2 = self._entry(
            product="Claude",
            source_id="anthropic-api-release-notes",
            title="API pricing and rate limit update",
            summary="Adjusted token pricing and context window.",
        )
        self.assertEqual(classify_entry(e2, RULES)["severity"], "major")

        e3 = self._entry(
            product="OpenAI",
            source_id="openai-platform-changelog",
            title="Doc clarification and typo fix",
            summary="Fixed a small typo in REST API docs.",
        )
        self.assertEqual(classify_entry(e3, RULES)["severity"], "minor")

    def test_tier3_x_noise_filter_and_major_promotion(self) -> None:
        rt = self._entry(
            source_id="x-openai",
            product="X 动态",
            title="RT @someone: Introducing GPT-5",
        )
        self.assertIsNone(classify_entry(rt, RULES))

        reply = self._entry(
            source_id="x-openai",
            product="X 动态",
            title="@dev_user Thanks for the feedback!",
        )
        self.assertIsNone(classify_entry(reply, RULES))

        hiring = self._entry(
            source_id="x-anthropic-ai",
            product="X 动态",
            title="We're hiring systems engineers — apply now!",
        )
        self.assertIsNone(classify_entry(hiring, RULES))

        orig_minor = self._entry(
            source_id="x-google-deepmind",
            product="X 动态",
            title="Great discussion on research methodology today.",
        )
        self.assertEqual(classify_entry(orig_minor, RULES)["severity"], "minor")

        orig_major = self._entry(
            source_id="x-google-deepmind",
            product="X 动态",
            title="Introducing Gemini 3 Flash, now available in preview!",
        )
        self.assertEqual(classify_entry(orig_major, RULES)["severity"], "major")


class TestParsersAndEndToEndFlow(unittest.TestCase):
    def test_atom_and_html_parsers(self) -> None:
        now_dt = datetime(2026, 12, 16, 1, 0, tzinfo=SHANGHAI_TZ)
        atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>tag:github.com,2008:Repository/1/v2.41.0</id>
            <title>v2.41.0</title>
            <link rel="alternate" href="/google-antigravity/antigravity-cli/releases/tag/v2.41.0"/>
            <updated>2026-12-15T08:00:00Z</updated>
            <content type="html">&lt;ul&gt;&lt;li&gt;Added MCP app support&lt;/li&gt;&lt;/ul&gt;</content>
          </entry>
        </feed>"""
        src = {"id": "antigravity-cli-releases", "name": "CLI", "product": "Antigravity", "max_items": 5}
        entries = parse_feed_xml(atom_xml, src, "https://github.com/google-antigravity/antigravity-cli/releases.atom", now_dt)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].version, "v2.41.0")
        self.assertIn("Added MCP app support", entries[0].bullets[0])

        html_doc = """<html><body><main>
          <h2 id="dec-15">December 15, 2026</h2>
          <p>Introducing Gemini 3.0 with 2M context window.</p>
          <ul><li>Expanded thinking budget controls</li><li>New MCP tool integration</li></ul>
        </main></body></html>"""
        html_src = {"id": "gemini-api-changelog", "name": "Gemini", "product": "Gemini", "type": "html_changelog"}
        h_entries = parse_html_changelog(html_doc, html_src, "https://ai.google.dev/gemini-api/docs/changelog", now_dt)
        self.assertEqual(len(h_entries), 1)
        self.assertIn("December 15, 2026", h_entries[0].title)
        self.assertEqual(len(h_entries[0].bullets), 2)

        md_doc = """# Release notes

## December 11, 2026 {#12-11-2026}

*   **Gemini 4 prompt caching pricing update**: Cache writes cost 1.25x.
*   **Gemini Transcribe 1**: Released new audio model.
"""
        md_src = {
            "id": "gemini-api-changelog",
            "name": "Gemini API Changelog",
            "product": "Gemini",
            "type": "markdown_changelog",
            "public_url": "https://ai.google.dev/gemini-api/docs/changelog",
        }
        md_entries = parse_markdown_changelog(md_doc, md_src, "https://ai.google.dev/gemini-api/docs/changelog.md.txt", now_dt)
        self.assertEqual(len(md_entries), 1)
        self.assertEqual(md_entries[0].url, "https://ai.google.dev/gemini-api/docs/changelog#12-11-2026")
        self.assertEqual(len(md_entries[0].bullets), 2)

        # Antigravity changelog dedicated parser with detail JSON map
        ag_html = '''<article class="rn-row release-entry" id="rel-hub-2.41.0">
          <h3 class="rn-version-heading"><a href="/releases?tab=hub&amp;version=2.41.0" class="rn-version-tag">v2.41.0</a></h3>
          <time class="rn-date-text">December 15, 2026</time>
          <div class="rn-card">
            <h3 class="rn-headline">Manual plan refresh</h3>
            <div class="rn-summary"><p>Adds manual quota refresh and browser launcher.</p></div>
            <details class="rn-accordion" data-product="hub" data-version="2.41.0"></details>
          </div>
        </article>'''
        ag_src = {"id": "antigravity-changelog", "name": "Antigravity", "product": "Antigravity", "max_items": 5}
        with mock.patch(
            "monitor.fetcher._fetch_antigravity_detail_map",
            return_value={"hub": {"2.41.0": {"Improvements": ["Imp A", "Imp B"], "Fixes": ["Fix 1"]}}},
        ):
            ag_entries = parse_antigravity_changelog(ag_html, ag_src, "https://antigravity.google/docs/changelog/", now_dt)
        self.assertEqual(len(ag_entries), 1)
        self.assertEqual(ag_entries[0].version, "v2.41.0")
        self.assertEqual(len(ag_entries[0].bullets), 3)
        self.assertIn("[Improvements] Imp A", ag_entries[0].bullets[0])

        # Antigravity blog parser: undated hero banner (no trailing slash) must merge with dated list card
        blog_html = '''<main>
          <div class="hero">
            <a href="/blog/gemini-4-neon-in-google-antigravity">New Gemini 4 Neon and Orchestrator now in Google Antigravity</a>
          </div>
          <section class="list">
            <article>
              <a href="/blog/gemini-4-neon-in-google-antigravity/"><h3>Gemini 4 Neon in Google Antigravity</h3></a>
              <span class="caption">November 18, 2026</span>
            </article>
          </section>
        </main>'''
        blog_src = {"id": "antigravity-blog", "name": "Antigravity Blog", "product": "Antigravity", "max_items": 10}
        blog_entries = parse_antigravity_blog(
            blog_html,
            blog_src,
            "https://antigravity.google:443/blog/",
            now_dt,
            fetch_article_bodies=False,
        )
        self.assertEqual(len(blog_entries), 1)
        self.assertTrue(blog_entries[0].published_at.startswith("2026-11-18"))
        self.assertEqual(blog_entries[0].url, "https://antigravity.google/blog/gemini-4-neon-in-google-antigravity/")

        # URL entity unescape, default port stripping, and currency-price version exclusion
        self.assertEqual(
            normalize_url("https://antigravity.google:443/docs/changelog/", "/releases?tab=hub&amp;version=2.41.1"),
            "https://antigravity.google/releases?tab=hub&version=2.41.1",
        )
        self.assertEqual(extract_version("Available at pricing of $3.00 per 1M input tokens"), "")
        self.assertEqual(extract_version("Paid tier at $0.10 per request and 1.25x cache write"), "")
        self.assertEqual(extract_version("Release v2.41.1 — Claude Opus 4.6"), "v2.41.1")

        # OpenAI changelog per-event split parser
        oai_html = '''<div class="mb-12"><h3 class="_ChangelogSectionTitle_1">December, 2026</h3>
          <div class="mt-5"><div class="grid"><div><div data-variant="outline">Dec 11</div></div>
          <div><div><div data-variant="soft">Feature</div><div data-variant="soft">gpt-6.3</div></div>
          <div class="_ChangelogMarkdown_1"><p>GPT-6.3 launched with audio support.</p><p>Migration guide available.</p></div>
          </div></div></div></div>'''
        oai_src = {"id": "openai-platform-changelog", "name": "OpenAI", "product": "OpenAI", "max_items": 5}
        oai_entries = parse_openai_changelog(oai_html, oai_src, "https://developers.openai.com/api/docs/changelog", now_dt)
        self.assertEqual(len(oai_entries), 1)
        self.assertTrue(oai_entries[0].published_at.startswith("2026-12-11"))
        self.assertIn("Migration guide available.", oai_entries[0].content)

        # Translator batch test (mocked HTTP)
        item = {
            "title": "Introducing Gemini 4",
            "summary": "New reasoning model released.",
            "bullets": ["Faster responses", "Lower pricing"],
            "content": "New reasoning model released.\n\n- Faster responses\n\n- Lower pricing",
        }
        with mock.patch(
            "monitor.translator.translate_texts_batch",
            return_value=["推出 Gemini 4", "发布了新的推理模型。", "更快的响应", "更低的价格", "- 更快的响应", "- 更低的价格"],
        ):
            ok = translate_item_inplace(item)
        self.assertTrue(ok)
        self.assertEqual(item["title_zh"], "推出 Gemini 4")
        self.assertEqual(len(item["bullets_zh"]), 2)

    def test_new_agent_parsers_and_x_api_channels(self) -> None:
        now_dt = datetime(2026, 12, 17, 12, 0, tzinfo=SHANGHAI_TZ)

        # Gemini CLI Atom: exclude nightly builds
        gemini_atom = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <id>tag:github.com,2008:Repository/1/v0.76.0-nightly.20261217</id>
            <title>Release v0.76.0-nightly.20261217</title>
            <link rel="alternate" href="/google-gemini/gemini-cli/releases/tag/v0.76.0-nightly.20261217"/>
            <updated>2026-12-17T01:00:00Z</updated>
            <content type="html">&lt;p&gt;Nightly build&lt;/p&gt;</content>
          </entry>
          <entry>
            <id>tag:github.com,2008:Repository/1/v0.74.0</id>
            <title>Release v0.74.0</title>
            <link rel="alternate" href="/google-gemini/gemini-cli/releases/tag/v0.74.0"/>
            <updated>2026-12-15T08:00:00Z</updated>
            <content type="html">&lt;ul&gt;&lt;li&gt;Added MCP workspace tools&lt;/li&gt;&lt;/ul&gt;</content>
          </entry>
        </feed>"""
        g_src = {
            "id": "gemini-cli-releases",
            "category": "Gemini",
            "product": "Gemini CLI",
            "name": "Gemini CLI Releases",
            "exclude_title_regex": "(?i)(?:nightly|alpha)",
            "max_items": 10,
        }
        g_entries = parse_feed_xml(gemini_atom, g_src, "https://github.com/google-gemini/gemini-cli/releases.atom", now_dt)
        self.assertEqual(len(g_entries), 1)
        self.assertEqual(g_entries[0].category, "Gemini")
        self.assertEqual(g_entries[0].product, "Gemini CLI")
        self.assertEqual(g_entries[0].version, "v0.74.0")

        # Codex RSS: separate Codex App (Markdown) vs Codex CLI (HTML) and drop iOS mobile
        codex_rss = """<?xml version="1.0" encoding="UTF-8"?>
        <rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/">
          <channel>
            <item>
              <title>Codex CLI Release: 0.178.0</title>
              <link>https://developers.openai.com/codex/changelog/#github-release-1</link>
              <guid>https://developers.openai.com/codex/changelog/#github-release-1</guid>
              <pubDate>Tue, 15 Dec 2026 00:00:00 GMT</pubDate>
              <content:encoded><![CDATA[<h2>New Features</h2><ul><li>Added persistent mode via /persistent</li></ul><h2>Bug Fixes</h2><ul><li>Fixed reconnect queue</li></ul>]]></content:encoded>
            </item>
            <item>
              <title>Codex app</title>
              <link>https://developers.openai.com/codex/changelog/#codex-2026-12-10-app</link>
              <guid>https://developers.openai.com/codex/changelog/#codex-2026-12-10-app</guid>
              <pubDate>Thu, 10 Dec 2026 00:00:00 GMT</pubDate>
              <content:encoded><![CDATA[# Codex app
### New features
- Choose **Collapse all projects** from the Projects menu.
### Bug fixes
- Fixed sidebar scroll jump.]]></content:encoded>
            </item>
            <item>
              <title>ChatGPT for iOS</title>
              <link>https://developers.openai.com/codex/changelog/#codex-2026-12-10-mobile</link>
              <guid>https://developers.openai.com/codex/changelog/#codex-2026-12-10-mobile</guid>
              <pubDate>Thu, 10 Dec 2026 00:00:00 GMT</pubDate>
              <description>Mobile update</description>
            </item>
          </channel>
        </rss>"""
        app_src = {
            "id": "openai-codex-app",
            "category": "OpenAI",
            "product": "Codex App",
            "name": "OpenAI Codex App Changelog",
            "codex_variant": "app",
            "max_items": 10,
        }
        cli_src = {
            "id": "openai-codex-cli",
            "category": "OpenAI",
            "product": "Codex CLI",
            "name": "OpenAI Codex CLI Releases",
            "codex_variant": "cli",
            "max_items": 10,
        }
        app_entries = parse_codex_rss(codex_rss, app_src, "https://developers.openai.com/codex/changelog/rss.xml", now_dt)
        cli_entries = parse_codex_rss(codex_rss, cli_src, "https://developers.openai.com/codex/changelog/rss.xml", now_dt)
        self.assertEqual(len(app_entries), 1)
        self.assertEqual(app_entries[0].product, "Codex App")
        self.assertIn("Collapse all projects", app_entries[0].title)
        self.assertIn("[New features]", app_entries[0].bullets[0])
        self.assertEqual(len(cli_entries), 1)
        self.assertEqual(cli_entries[0].product, "Codex CLI")
        self.assertEqual(cli_entries[0].version, "v0.178.0")
        self.assertIn("[New Features]", cli_entries[0].bullets[0])

        # Claude Desktop changelog parser
        claude_html = '''<article class="post" data-post="">
          <span class="postDate">Dec 16, 2026</span>
          <h2><a href="/changelog/desktop-3p-mcp-file-transfers">You can now send and save files with managed MCP servers</a></h2>
          <div class="summary"><p>Desktop users can now upload and save files via managed MCP servers.</p></div>
          <div class="tags"><a href="/changelog?surface=desktop">Desktop</a><a href="/changelog?feature=plugins">Plugins</a></div>
        </article>'''
        cd_src = {
            "id": "claude-desktop-changelog",
            "category": "Claude",
            "product": "Claude Desktop",
            "name": "Claude Desktop Changelog",
            "max_items": 10,
        }
        cd_entries = parse_claude_changelog(claude_html, cd_src, "https://claude.com/changelog?surface=desktop", now_dt)
        self.assertEqual(len(cd_entries), 1)
        self.assertEqual(cd_entries[0].category, "Claude")
        self.assertEqual(cd_entries[0].product, "Claude Desktop")
        self.assertEqual(cd_entries[0].url, "https://claude.com/changelog/desktop-3p-mcp-file-transfers")
        self.assertIn("Plugins", cd_entries[0].extra_tags)

        # Antigravity Desktop only_sub_products filters out CLI entries
        ag_mixed = '''<article class="rn-row release-entry" id="rel-cli-1.5.32">
          <a href="/releases?tab=cli&amp;version=1.5.32" class="rn-version-tag">v1.5.32</a>
          <time class="rn-date-text">December 17, 2026</time>
          <h3 class="rn-headline">CLI release</h3>
          <div class="rn-summary"><p>CLI only</p></div>
          <details data-product="cli" data-version="1.5.32"></details>
        </article>
        <article class="rn-row release-entry" id="rel-hub-2.41.2">
          <a href="/releases?tab=hub&amp;version=2.41.2" class="rn-version-tag">v2.41.2</a>
          <time class="rn-date-text">December 17, 2026</time>
          <h3 class="rn-headline">Desktop fix</h3>
          <div class="rn-summary"><p>Desktop app fix</p></div>
          <details data-product="hub" data-version="2.41.2"></details>
        </article>'''
        ag_desk_src = {
            "id": "antigravity-changelog",
            "category": "Gemini",
            "product": "Antigravity Desktop",
            "name": "Antigravity Desktop Changelog",
            "only_sub_products": ["hub", "models"],
            "max_items": 5,
        }
        ag_desk_entries = parse_antigravity_changelog(
            ag_mixed, ag_desk_src, "https://antigravity.google/docs/changelog/", now_dt, fetch_details=False
        )
        self.assertEqual(len(ag_desk_entries), 1)
        self.assertEqual(ag_desk_entries[0].version, "v2.41.2")

        # X TwitterAPI.io ingestion channel
        x_src = {
            "id": "x-openai",
            "category": "X",
            "product": "X @OpenAI",
            "name": "X @OpenAI",
            "type": "x_rss",
            "handle": "OpenAI",
            "url": "https://x.com/OpenAI",
            "interval_minutes": 60,
            "enabled": True,
            "max_items": 5,
        }
        fake_tw_json = json.dumps(
            {
                "tweets": [
                    {"id": "101", "text": "Introducing GPT-6.4 now available in API!", "createdAt": "Thu Dec 17 10:00:00 +0000 2026", "isReply": False},
                    {"id": "102", "text": "RT @someone: retweet", "createdAt": "Thu Dec 17 09:00:00 +0000 2026", "retweeted_tweet": {"id": "99"}},
                ]
            }
        )
        with mock.patch.dict("os.environ", {"TWITTERAPI_IO_KEY": "fake-key", "SORSA_API_KEY": ""}, clear=False), mock.patch(
            "monitor.fetcher._http_get", return_value=(200, fake_tw_json, {}, "https://api.twitterapi.io/twitter/user/last_tweets")
        ):
            x_res = fetch_source(x_src, {}, {}, [], now_dt=now_dt, force=True)
        self.assertEqual(x_res.status, "ok")
        self.assertEqual(len(x_res.entries), 1)
        self.assertEqual(x_res.entries[0].category, "X")
        self.assertEqual(x_res.entries[0].product, "X @OpenAI")
        self.assertEqual(x_res.entries[0].url, "https://x.com/OpenAI/status/101")

    def test_sorsa_preserves_x_timeline_identity(self) -> None:
        src = {"id": "x-lab", "type": "x_rss", "handle": "@lab", "product": "X @lab",
               "name": "Lab", "max_items": 2}
        first = {"id": "1999999999999999999", "full_text": "Release v1.2.3",
                 "created_at": "Thu Dec 17 10:00:00 +0000 2026"}
        posts = [dict(first, is_reply=True), dict(first, retweeted_status={"id": "1"}),
                 first, first, dict(first, id="2"), dict(first, id="3")]
        with mock.patch.dict("os.environ", {"SORSA_API_KEY": "test"}, clear=True), mock.patch(
            "monitor.fetcher.urllib.request.urlopen"
        ) as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(
                {"tweets": posts, "next_cursor": "more"}
            ).encode()
            result = fetch_source(src, {}, {}, [], force=True)
        urlopen.assert_called_once()
        request = urlopen.call_args[0][0]
        self.assertEqual(request.full_url, "https://api.sorsa.io/v3/user-tweets")
        self.assertEqual(request.unredirected_hdrs.get("Apikey"), "test")
        self.assertEqual(json.loads(request.data), {"username": "lab", "with_replies": False})
        self.assertEqual(result.status, "ok")
        self.assertEqual([e.url for e in result.entries], [
            "https://x.com/lab/status/1999999999999999999", "https://x.com/lab/status/2",
        ])
        self.assertEqual(result.entries[0].published_at, "2026-12-17T18:00:00+08:00")
        self.assertEqual(result.entries[0].version, "v1.2.3")

    def test_baseline_then_incremental_major_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            (root / "config" / "rules.json").write_text(json.dumps(RULES), encoding="utf-8")
            mini_sources = {
                "site_title": "AI Update Radar",
                "defaults": {"timeout_seconds": 5, "max_items_per_source": 5, "max_total_items": 50},
                "x_rss_mirrors": [],
                "sources": [
                    {
                        "id": "gemini-api-changelog",
                        "product": "Gemini",
                        "name": "Gemini API Changelog",
                        "type": "html_changelog",
                        "url": "https://ai.google.dev/gemini-api/docs/changelog",
                        "interval_minutes": 30,
                        "enabled": True,
                    }
                ],
            }
            (root / "config" / "sources.json").write_text(json.dumps(mini_sources), encoding="utf-8")
            preview_dir = root / "previews"

            baseline_raw = [
                RawEntry(
                    id="1111111111111111",
                    source_id="gemini-api-changelog",
                    source_name="Gemini API Changelog",
                    product="Gemini",
                    title="Baseline Gemini Update",
                    summary="Initial snapshot entry.",
                    bullets=["Point A"],
                    url="https://ai.google.dev/gemini-api/docs/changelog#1",
                    published_at="2026-12-15T12:00:00+08:00",
                    raw_text="Baseline Gemini Update",
                )
            ]

            with mock.patch(
                "monitor.run.fetch_source",
                return_value=FetchResult(source_id="gemini-api-changelog", status="ok", entries=baseline_raw),
            ), mock.patch("monitor.run.translate_items_batch", return_value=0), mock.patch(
                "monitor.run.summarize_items_for_email", return_value={}
            ):
                res1 = run_monitor(
                    root_dir=root,
                    dry_run=True,
                    preview_mail_dir=preview_dir,
                    now_override=datetime(2026, 12, 16, 1, 0, tzinfo=SHANGHAI_TZ),
                )
            self.assertTrue(res1["is_initial"])
            self.assertTrue((preview_dir / "baseline_mail.html").exists())
            self.assertTrue((root / "data" / "docs" / "1111111111111111.md").exists())

            # Incremental run at 08:00 with 1 major + 1 minor
            inc_raw = [
                RawEntry(
                    id="2222222222222222",
                    source_id="gemini-api-changelog",
                    source_name="Gemini API Changelog",
                    product="Gemini",
                    title="Introducing Gemini 3.5 Pro GA",
                    summary="General availability of Gemini 3.5 Pro.",
                    bullets=["Faster thinking mode"],
                    url="https://ai.google.dev/gemini-api/docs/changelog#2",
                    published_at="2026-12-16T07:50:00+08:00",
                    raw_text="Introducing Gemini 3.5 Pro GA",
                ),
                RawEntry(
                    id="3333333333333333",
                    source_id="gemini-api-changelog",
                    source_name="Gemini API Changelog",
                    product="Gemini",
                    title="Minor doc typo fix",
                    summary="Clarified parameter description.",
                    bullets=["Fixed typo"],
                    url="https://ai.google.dev/gemini-api/docs/changelog#3",
                    published_at="2026-12-16T07:55:00+08:00",
                    raw_text="Minor doc typo fix",
                ),
            ]
            with mock.patch(
                "monitor.run.fetch_source",
                return_value=FetchResult(source_id="gemini-api-changelog", status="ok", entries=inc_raw),
            ), mock.patch("monitor.run.translate_items_batch", return_value=0), mock.patch(
                "monitor.run.summarize_items_for_email", return_value={}
            ):
                res2 = run_monitor(
                    root_dir=root,
                    dry_run=True,
                    force=True,
                    preview_mail_dir=preview_dir,
                    now_override=datetime(2026, 12, 16, 8, 0, tzinfo=SHANGHAI_TZ),
                )
            self.assertFalse(res2["is_initial"])
            self.assertEqual(res2["new_major"], 1)
            self.assertEqual(res2["new_minor"], 1)
            self.assertTrue((preview_dir / "major_mail.html").exists())
            self.assertFalse((preview_dir / "digest_mail.html").exists())

            # 09:05 Asia/Shanghai triggers daily digest for pending minor item
            with mock.patch(
                "monitor.run.fetch_source",
                return_value=FetchResult(source_id="gemini-api-changelog", status="not_modified"),
            ), mock.patch("monitor.run.summarize_items_for_email", return_value={}):
                res3 = run_monitor(
                    root_dir=root,
                    dry_run=True,
                    force=True,
                    preview_mail_dir=preview_dir,
                    now_override=datetime(2026, 12, 16, 9, 5, tzinfo=SHANGHAI_TZ),
                )
            self.assertTrue((preview_dir / "digest_mail.html").exists())
            state = read_json(root / "data" / "state.json")
            self.assertEqual(state["pending_digest_ids"], [])
            self.assertEqual(state["last_digest_date"], "2026-12-16")

    def test_markdown_and_email_rendering(self) -> None:
        item = {
            "id": "deadbeef12345678",
            "product": "Antigravity",
            "source_id": "antigravity-changelog",
            "source_name": "Antigravity Official Changelog",
            "version": "v2.41.0",
            "severity": "major",
            "title": "MCP Apps Support",
            "summary": "Side pane and global MCP apps now supported.",
            "bullets": ["Added aux_pane entrypoint", "Added global sidebar entrypoint"],
            "tags": ["新版本", "MCP"],
            "published_at": "2026-12-15T13:20:00+08:00",
            "url": "https://antigravity.google/changelog",
        }
        md = render_item_markdown(item)
        self.assertIn("# MCP Apps Support `v2.41.0`", md)
        self.assertIn("Added aux_pane entrypoint", md)
        mail = render_email_html(
            kind="major",
            items=[item],
            site_title="AI Update Radar",
            generated_at="2026-12-16T01:00:00+08:00",
            public_site_url="https://example.github.io/update-radar/",
            briefs={"deadbeef12345678": "新增侧边栏与全局侧栏 MCP Apps 入口。"},
        )
        self.assertIn("重大更新", mail["subject"])
        self.assertIn("打开完整时间线", mail["html"])
        self.assertIn("https://example.github.io/update-radar/?item=deadbeef12345678", mail["html"])
        self.assertIn("新增侧边栏与全局侧栏 MCP Apps 入口。", mail["html"])
        self.assertIn("官方原文", mail["html"])
        self.assertNotIn("<ul", mail["html"])
        self.assertNotIn("background:#0f172a", mail["html"])

        # Fallback to official URL when public_site_url is unset
        mail_no_site = render_email_html(
            kind="major",
            items=[item],
            site_title="AI Update Radar",
            generated_at="2026-12-16T01:00:00+08:00",
            public_site_url="",
        )
        self.assertIn("https://antigravity.google/changelog", mail_no_site["html"])
        self.assertIn("查看官方原文", mail_no_site["html"])

        # LLM brief summarizer: model token masking + keyless fallback
        llm_item = {
            "id": "gpt6item",
            "product": "OpenAI",
            "title_zh": "GPT-6.3 发布",
            "summary_zh": "新增音频支持与长上下文。",
            "bullets_zh": ["新增 GPT-6.3 音频输入", "修复若干小问题"],
        }
        with mock.patch(
            "monitor.translator.get_llm_config",
            return_value={"api_key": "k", "base": "https://api.anthropic.com", "model": "claude-sonnet-5-5", "protocol": "anthropic"},
        ), mock.patch(
            "monitor.translator._call_anthropic_messages",
            return_value='["推出 __AURM0__ 并新增音频输入支持。"]',
        ):
            briefs = summarize_items_for_email([llm_item])
        self.assertEqual(briefs, {"gpt6item": "推出 GPT-6.3 并新增音频输入支持。"})

        with mock.patch("monitor.translator.get_llm_config", return_value=None):
            self.assertEqual(summarize_items_for_email([llm_item]), {})

    def test_security_url_sanitization_and_smtp_error_masking(self) -> None:
        self.assertEqual(sanitize_http_url("javascript:alert(1)", fallback="#"), "#")
        self.assertEqual(sanitize_http_url("data:text/html,<script>alert(1)</script>", fallback="#"), "#")
        self.assertEqual(
            normalize_url("https://example.com/news", "javascript:void(0)"),
            "https://example.com/news",
        )
        self.assertEqual(
            normalize_url("https://example.com/news", "/post/1"),
            "https://example.com/post/1",
        )

        malicious_item = {
            "id": "xss1234567890abc",
            "product": "X 动态",
            "source_id": "x-openai",
            "source_name": "X Mirror",
            "severity": "minor",
            "title": "Test <script>alert(1)</script>",
            "summary": "Safe summary",
            "bullets": [],
            "published_at": "2026-12-16T01:00:00+08:00",
            "url": "javascript:alert(document.cookie)",
        }
        mail = render_email_html(
            kind="digest",
            items=[malicious_item],
            site_title="AI Update Radar",
            generated_at="2026-12-16T01:00:00+08:00",
            public_site_url="javascript:alert(2)",
        )
        self.assertNotIn("javascript:", mail["html"])
        self.assertNotIn("<script>", mail["html"])

        with mock.patch(
            "monitor.mailer.load_smtp_config",
            return_value={
                "host": "smtp.invalid.local",
                "port": "465",
                "user": "secret-user@example.com",
                "password": "super-secret-password",
                "mail_to": "target@example.com",
                "public_site_url": "",
            },
        ), mock.patch("monitor.mailer.smtplib.SMTP_SSL", side_effect=OSError("connection refused")):
            ok, status = send_html_email("subj", "<p>hi</p>", "hi", dry_run=False)
        self.assertFalse(ok)
        self.assertTrue(status.startswith("smtp_error:"))
        self.assertNotIn("super-secret-password", status)
        self.assertNotIn("secret-user@example.com", status)


if __name__ == "__main__":
    unittest.main()
