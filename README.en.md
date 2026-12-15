<div align="center">

# AI Update Radar · AI 更新雷达

[简体中文](./README.md) | **English**

Stay on top of official updates from major AI products without checking changelogs, blogs, and X every day.

[![Monitor](https://github.com/Lin-Xie/update-radar/actions/workflows/monitor.yml/badge.svg)](https://github.com/Lin-Xie/update-radar/actions/workflows/monitor.yml)
[![Pages](https://github.com/Lin-Xie/update-radar/actions/workflows/pages.yml/badge.svg)](https://lin-xie.github.io/update-radar/)
[![Live Timeline](https://img.shields.io/badge/Live-Timeline-0f172a?style=flat)](https://lin-xie.github.io/update-radar/)

<br/>

<a href="https://lin-xie.github.io/update-radar/">
  <img src="./assets/preview.png" alt="AI Update Radar Preview" width="100%" />
</a>

</div>

---

## Highlights

- **First-Party Tracking**: Continuously monitors official changelogs, blogs, releases, and key X accounts for Antigravity, Gemini, Claude, and OpenAI, with automatic deduplication and full detail extraction.
- **Side-by-Side Bilingual Reading**: New English announcements are translated to Simplified Chinese upon ingestion and stored alongside the original text—switch languages anytime with zero extra API calls.
- **Tiered Email Alerts**: Major launches trigger instant alerts while minor updates bundle into a daily digest—each item is distilled into a concise brief by your configured LLM and links straight to the full timeline entry.
- **Serverless & Free to Host**: Runs on GitHub Actions and publishes automatically to GitHub Pages—fork once to launch your own live timeline.
- **Web Dashboard & Native Plugin**: Browse, filter, search, and export Markdown in the standalone web app, or use the native Antigravity side-pane plugin to switch model keys visually and run one-click AI deep dives.

## Monitored Sources

| Product | Sources |
| :--- | :--- |
| **Antigravity** | Official Changelog · Official Blog · CLI Releases |
| **Gemini** | Gemini API Changelog |
| **Claude** | Claude API Release Notes |
| **OpenAI** | OpenAI Platform Changelog (with Official News RSS fallback) |
| **Official X** | `@antigravity` · `@GoogleDeepMind` · `@AnthropicAI` · `@OpenAI` |

## Quick Self-Hosting

1. **Fork this repository**.
2. Go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Go to **Settings → Secrets and variables → Actions** and add the secrets you need (all optional—works out of the box with zero secrets):

| Group | Secret | Description |
| :--- | :--- | :--- |
| **LLM (Translation & Briefs)** *(optional)* | `AI_API_PROTOCOL` | `anthropic` or `openai` (auto-detected if omitted) |
| | `AI_API_BASE` | Official or compatible gateway URL (e.g. `https://api.anthropic.com`) |
| | `AI_API_KEY` | Your API key (falls back to free keyless translation when unset) |
| | `AI_MODEL` | Model name (e.g. `claude-sonnet-5-5`, `gpt-4o-mini`) |
| **Email Alerts** *(optional)* | `SMTP_HOST` | SMTP host (e.g. `smtp.qq.com` or `smtp.gmail.com`) |
| | `SMTP_PORT` | `465` (SSL) or `587` (STARTTLS) |
| | `SMTP_USER` | Sender email address |
| | `SMTP_PASS` | SMTP authorization code / App Password |
| | `MAIL_TO` | Recipient email(s), comma-separated |
| | `PUBLIC_SITE_URL` | Your GitHub Pages URL (email cards deep-link straight to the matching entry) |

4. Open **Actions → AI Update Radar Monitor → Run workflow** once to populate updates and publish Pages.

## Switching Your Translation Model & Key

- **Cloud Monitor**: Update `AI_API_*` in **Settings → Secrets** (invoked only for new updates and email summaries; idle runs make zero API calls).
- **Antigravity Plugin**: Click `⚙ 设置` in the panel header to configure protocol, endpoint, model, and API key with live connectivity testing.
- **Local CLI**: Copy `.env.example` to `.env` and fill in your credentials.
