<div align="center">

# AI Update Radar · AI 更新雷达

[简体中文](./README.md) | **English**

24/7 automated update radar for **Antigravity · Gemini · Claude · OpenAI · Official X**<br/>
Auto-tracking · Bilingual EN/ZH · Instant Major Alerts · Static Timeline · Native Antigravity Plugin

[Live Timeline](https://lin-xie.github.io/update-radar/)

</div>

---

## Highlights

- **24/7 Official Tracking**: Polls official changelogs, blogs, and releases every 30 minutes, plus official X mirrors every 60 minutes.
- **Zero-Cost Bilingual Toggle**: Newly fetched updates are auto-translated to Simplified Chinese alongside the original English. Toggling `🌐 中文 / EN` happens locally with **0 API calls**.
- **Anti-Spam Email Alerts**: Instant HTML alerts for major launches; minor updates are batched into one daily digest at `09:00 Asia/Shanghai`.
- **Web + Native Plugin**: Standalone GitHub Pages timeline (adaptive dark/light, filters, search, Markdown copy) and a native Antigravity side-pane plugin with a built-in `⚙` API Key settings modal and one-click chat deep-dive.

---

## Quick Self-Hosting (Fork & Go)

1. **Fork this repository**.
2. Go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Go to **Settings → Secrets and variables → Actions** and configure the secrets you need:

| Group | Secret | Description |
| :--- | :--- | :--- |
| **Translation LLM** *(optional)* | `AI_API_PROTOCOL` | `anthropic` or `openai` (auto-detected if omitted) |
| | `AI_API_BASE` | Official or compatible gateway URL (e.g. `https://api.anthropic.com`) |
| | `AI_API_KEY` | Your API key (falls back to free keyless translation when unset) |
| | `AI_MODEL` | Model name (e.g. `claude-sonnet-5-5`, `gpt-4o-mini`) |
| **Email Alerts** *(optional)* | `SMTP_HOST` | SMTP host (e.g. `smtp.qq.com` or `smtp.gmail.com`) |
| | `SMTP_PORT` | `465` (SSL) or `587` (STARTTLS) |
| | `SMTP_USER` | Sender email address |
| | `SMTP_PASS` | SMTP authorization code / App Password |
| | `MAIL_TO` | Recipient email(s), comma-separated |
| | `PUBLIC_SITE_URL` | Your GitHub Pages URL (adds a button in emails) |

4. Open **Actions → AI Update Radar Monitor → Run workflow** once to populate updates and deploy Pages.

---

## Switching Your Translation Key

- **Cloud Monitor**: Update `AI_API_*` in GitHub **Settings → Secrets** (only new updates are translated; 0 calls when idle).
- **Antigravity Plugin**: Click `⚙ 设置` in the panel header to update protocol, endpoint, model, and key with live connectivity testing (stored locally, never committed).
- **Local CLI**: Copy `.env.example` to `.env` and fill in your credentials.
