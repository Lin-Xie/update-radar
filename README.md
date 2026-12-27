<div align="center">

# AI 更新雷达 · AI Update Radar

**简体中文** | [English](./README.en.md)

帮你盯住主流 AI 产品的官方更新，不用每天来回翻英文博客、更新日志和 X。

[![Monitor](https://github.com/Lin-Xie/update-radar/actions/workflows/monitor.yml/badge.svg)](https://github.com/Lin-Xie/update-radar/actions/workflows/monitor.yml)
[![Pages](https://github.com/Lin-Xie/update-radar/actions/workflows/pages.yml/badge.svg)](https://lin-xie.github.io/update-radar/)
[![Live Timeline](https://img.shields.io/badge/Live-在线时间线-0f172a?style=flat)](https://lin-xie.github.io/update-radar/)

<br/>

<a href="https://lin-xie.github.io/update-radar/">
  <img src="./assets/preview.png" alt="AI Update Radar 界面预览" width="100%" />
</a>

</div>

---

## 核心特性

- **官方一手追踪**：持续监控 Antigravity、Gemini、Claude、OpenAI 官方更新日志与核心 X 动态，自动去重并补全完整更新内容。
- **中英双语对照**：英文公告入库时自动译为中文并与原文并存，阅读时随时一键切换语言，不重复调用翻译接口。
- **分级邮件提醒**：重大版本发布即时推送、常规更新合并为每日早报，由配置的大模型提炼精简梗概，点击卡片直达对应完整明细。
- **零服务器免费托管**：基于 GitHub Actions 定时运行、GitHub Pages 自动发布，Fork 后即可拥有自己的在线时间线。
- **网页与插件双入口**：支持独立静态网页浏览、筛选与导出，也提供 Antigravity 原生侧边栏插件，可在插件内可视化更换模型 Key 或一键让 AI 深度解读。

## 追踪范围

| 顶部分类 | 卡片标签与追踪源 |
| :--- | :--- |
| **Gemini** | `Antigravity Desktop` · `Antigravity CLI` · `Antigravity Blog` · `Gemini CLI` · `Gemini API` |
| **OpenAI** | `Codex App` · `Codex CLI` · `OpenAI API` |
| **Claude** | `Claude Desktop` · `Claude Code CLI` · `Claude API` |
| **X** | `X @antigravity` · `X @GoogleDeepMind` · `X @AnthropicAI` · `X @OpenAI` |

## 快速自部署

1. **Fork 本仓库**。
2. 打开 **Settings → Pages**，将 **Source** 设为 **GitHub Actions**。
3. 打开 **Settings → Secrets and variables → Actions**，按需添加下表 Secrets（均为可选，不配也能零配置运行）：

| 分类 | Secret 名称 | 说明 |
| :--- | :--- | :--- |
| **翻译与摘要模型** *(可选)* | `AI_API_PROTOCOL` | `anthropic` 或 `openai`（留空自动识别） |
| | `AI_API_BASE` | 官方或兼容网关地址（如 `https://api.anthropic.com`） |
| | `AI_API_KEY` | 你的 API Key（留空自动降级免费翻译） |
| | `AI_MODEL` | 模型名（如 `claude-sonnet-5-5`、`gpt-4o-mini`） |
| **邮件推送** *(可选)* | `SMTP_HOST` | SMTP 服务器（如 QQ 邮箱 `smtp.qq.com`） |
| | `SMTP_PORT` | `465`（SSL）或 `587`（STARTTLS） |
| | `SMTP_USER` | 发件邮箱地址 |
| | `SMTP_PASS` | 邮箱 SMTP 授权码 / 应用专用密码 |
| | `MAIL_TO` | 收件邮箱（多个用逗号分隔） |
| | `PUBLIC_SITE_URL` | 你的 GitHub Pages 网址（邮件卡片点击直达对应详情） |
| **X 动态接入** *(可选)* | `SORSA_API_KEY` | [Sorsa API](https://api.sorsa.io/migrate-from-twitterapi-io) 独立密钥，每次轮询每个账号读取一页公开动态，按请求计费。使用 Actions 时，需自行在 monitor.yml 的运行步骤 env 中加入 `SORSA_API_KEY: ${{ secrets.SORSA_API_KEY }}`。 |
| | `TWITTERAPI_IO_KEY` | [TwitterAPI.io](https://twitterapi.io/) 已停止服务。旧密钥不会发送给 Sorsa。 |
| | `X_BEARER_TOKEN` | 官方 X API v2 Bearer Token（按量 Pay-Per-Use） |
| | `X_RSS_MIRRORS` | 自定义私有 RSSHub / RSS 模板（含 `{handle}`，逗号分隔） |

4. 前往 **Actions → AI Update Radar Monitor → Run workflow** 手动触发一次，即可抓取数据并自动发布网页。

## 切换翻译模型与 Key

- **云端定时巡检**：在仓库 **Settings → Secrets** 中更新 `AI_API_*` 即可（仅在新增更新与发信总结时调用，无新动态时不消耗额度）。
- **Antigravity 原生插件**：点击面板右上角 `⚙ 设置`，可视化修改协议、地址、模型与 Key 并测试连通性。
- **本地脚本运行**：复制 `.env.example` 为 `.env` 并填入对应配置即可。
