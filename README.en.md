<div align="center">

# AI Update Radar · AI 更新雷达

[简体中文](./README.md) | **English**

24/7 automated update radar for **Antigravity**, **Gemini**, **Claude**, **OpenAI**, and official **X** announcements — powered by zero-dependency Python 3, GitHub Actions, GitHub Pages, and a native Antigravity MCP App plugin.

</div>

---

## Highlights

- **24/7 Multi-Source Monitoring**: Polls official changelogs, blogs, and GitHub Releases every 30 minutes (`ETag` / `Last-Modified` conditional requests); checks official X accounts every 60 minutes via public RSS mirrors with silent fallback.
- **Three-Tier Severity Classification**: Hard rules for core Antigravity releases, keyword & semver scoring for major model/pricing/quota/API launches, and noise filters for X retweets, replies, and hiring posts.
- **Full Bilingual Support with Zero Switching Cost**: Automatically translates new English announcements into Simplified Chinese and stores both languages in `data/updates.json`. Global and per-item `🌐 中文 / EN` toggles switch locally in memory with **0 API calls**.
- **Anti-Spam Email Notifications**: Instant HTML alerts for `major` updates; daily digest at `09:00 Asia/Shanghai` for `minor` updates.
- **Static Timeline Dashboard + Native Antigravity Plugin**:
  - Static web dashboard (GitHub Pages): minimalist timeline, adaptive light/dark theme, product filters, major/unread/starred filters, full-text search, and one-click Markdown copy.
  - Native Antigravity plugin: side pane (`aux_pane`) and full-page sidebar (`global`) entrypoints, built-in `⚙` Settings modal to switch/test local LLM keys, and one-click `✦ Deep Dive` into the active chat (never writes local files).

## Architecture

```text
GitHub Actions (every 30 min)
  ├── monitor/run.py (official sources: 30m, X RSS mirrors: 60m with silent fallback)
  ├── Three-tier severity classifier (major / minor) + incremental bilingual translation
  ├── SMTP HTML notifications (instant for major, 09:00 Asia/Shanghai daily digest for minor)
  └── Commits data/updates.json & data/docs/*.md -> auto-deploys GitHub Pages (web/)

Antigravity Native Plugin (plugin/)
  ├── MCP Server syncs remote updates.json with local fallback
  ├── MCP App timeline in side pane (aux_pane) & left sidebar (global)
  └── Built-in Settings modal for local API keys + one-click chat deep-dive
```

## Directory Structure

- `config/sources.json`: Declarative source list, intervals, fallback URLs, and X RSS mirror pool.
- `config/rules.json`: Three-tier severity classification rules, X noise filters, tag extractors, and digest schedule.
- `monitor/`: Zero-dependency Python 3 fetcher, classifier, multi-backend translator, renderer, and SMTP mailer.
- `data/`: Generated `updates.json`, `state.json`, and per-item Markdown cards (`data/docs/*.md`).
- `web/`: Pure static timeline dashboard (ready for GitHub Pages).
- `plugin/`: Antigravity MCP Server and bundled single-file `@modelcontextprotocol/ext-apps` UI.
- `.github/workflows/`: Automated 30-minute monitor (`monitor.yml`) and GitHub Pages deployment (`pages.yml`).

## Translation & Custom API Keys

Every update entry stores both original English (`title`/`summary`/`bullets`/`content`) and Simplified Chinese (`*_zh`) fields in `data/updates.json`:

- **Zero extra cost on language switching**: Toggling `🌐 中文 / EN` (global or per-item) switches fields locally in memory without sending any API requests.
- **Incremental-only translation**: Scheduled runs skip already translated entries and only translate newly fetched items (`0` API calls when there are no new updates).
- **Automatic keyless fallback**: If no LLM key is configured, the engine falls back automatically (`AI_API_KEY` → `GEMINI_API_KEY` → keyless Google `gtx` → `MyMemory`).

### 3 Ways to Configure or Switch Your API Key

1. **Antigravity Plugin Settings Modal (Recommended for local use)**
   - Click `⚙ 设置` in the top-right corner of the AI Update Radar panel.
   - Choose protocol (`auto` / `anthropic` / `openai`), enter `API Base URL`, `Model`, and `API Key`, test connectivity, and save.
   - Keys are stored locally in `plugin/.data/llm-settings.json` (masked in UI, never displayed in plaintext) and optionally synced to local `.env` — both are gitignored and never pushed to GitHub.
2. **Local `.env` File**
   - Copy `.env.example` to `.env` and set `AI_API_PROTOCOL`, `AI_API_BASE`, `AI_API_KEY`, and `AI_MODEL` (supports Anthropic, OpenAI, and any OpenAI/Anthropic-compatible gateway).
   - Run `python monitor/run.py --retranslate` only if you want to retranslate existing entries after switching models.
3. **GitHub Actions Secrets (Cloud 30-Minute Monitor)**
   - Configure the encrypted secrets below in your repository settings. Backend Python execution in GitHub Actions is unaffected by browser CORS restrictions.

## Quick Start (Local)

### 1. Run Monitor Dry-Run

```bash
python monitor/run.py --dry-run --force --preview-mail ./tmp-mail-preview
```

Run unit tests:

```bash
python -m unittest discover -s monitor/tests -v
```

### 2. Preview Web Dashboard Locally

```bash
python -m http.server 8765
# Open http://localhost:8765/web/
```

### 3. Build & Test Antigravity Plugin

```bash
cd plugin
npm install
npm run build
npm test
```

## GitHub Actions & Pages Setup

1. Create a public GitHub repository and push this project.
2. In **Settings → Pages**, set **Source** to **GitHub Actions**.
3. In **Settings → Secrets and variables → Actions**, add the following secrets:
   - **LLM Translation (Optional — works with any Anthropic / OpenAI-compatible provider)**:
     - `AI_API_PROTOCOL`: `anthropic` or `openai` (optional, auto-detected if omitted)
     - `AI_API_BASE`: Official or gateway base URL (e.g., `https://api.anthropic.com` or `https://api.openai.com/v1`)
     - `AI_API_KEY`: Your API key
     - `AI_MODEL`: Target model name (e.g., `claude-sonnet-5-5`, `gpt-4o-mini`)
     - `GEMINI_API_KEY`: Optional Google AI Studio fallback key
   - **SMTP Email Notifications**:
     - `SMTP_HOST`: SMTP server hostname (e.g., `smtp.qq.com` or `smtp.gmail.com`)
     - `SMTP_PORT`: `465` (SSL) or `587` (STARTTLS)
     - `SMTP_USER`: Sender email address
     - `SMTP_PASS`: SMTP app password / authorization code
     - `MAIL_TO`: Recipient email address (comma-separated for multiple)
     - `PUBLIC_SITE_URL`: Your GitHub Pages URL (optional, adds a link button in emails)
4. Trigger **AI Update Radar Monitor** manually from the **Actions** tab (check `test_mail` to send an immediate SMTP connectivity confirmation email).

## Privacy & Security Notes

- `.env`, `plugin/.data/`, `docs/DESIGN.md`, and `tmp-mail-preview/` are excluded via `.gitignore` and never committed.
- Public `data/updates.json` contains only publicly fetched official announcements and bilingual translations; read/star states remain local in browser `localStorage` or `plugin/.data/ui-state.json`.
- `.github/workflows/monitor.yml` runs only on `schedule` and `workflow_dispatch` (no PR triggers), protecting repository secrets from external pull requests; all fetched URLs enforce an `http://` / `https://` allowlist and SMTP failures are masked in logs.
