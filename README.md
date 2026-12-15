<div align="center">

# AI 更新雷达 · AI Update Radar

**简体中文** | [English](./README.en.md)

**Antigravity · Gemini · Claude · OpenAI · 官方 X** 全天候官方更新雷达<br/>
自动抓取 · 中英双语 · 重大更新即时邮件 · 静态时间线 · Antigravity 原生插件

[在线时间线](https://lin-xie.github.io/update-radar/)

</div>

---

## 功能一览

- **24/7 自动追踪**：每 30 分钟巡检五大 AI 产品官方 Changelog / Blog / Releases，每 60 分钟轮询官方 X 镜像。
- **双语零消耗切换**：新增英文公告自动翻译为简体中文并与原文并存，点击 `🌐 中文 / EN` 纯本地切换、**0 额度消耗**。
- **防炸信邮件推送**：重大更新即时提醒，常规动态汇总至每天 `09:00`（北京时间）发送一份日报。
- **多端即用**：提供独立静态网页（自适应深浅色 / 筛选 / 搜索 / 复制 Markdown）与 Antigravity 侧边栏原生插件（内置 `⚙ 设置` 面板可视化切换本地翻译 Key 与一键深度解读）。

---

## 快速自部署（Fork 即用）

1. **Fork 本仓库**。
2. 打开 **Settings → Pages**，将 **Source** 设为 **GitHub Actions**。
3. 打开 **Settings → Secrets and variables → Actions**，按需添加下表 Secrets：

| 分类 | Secret 名称 | 说明 |
| :--- | :--- | :--- |
| **翻译模型** *(可选)* | `AI_API_PROTOCOL` | `anthropic` 或 `openai`（留空自动识别） |
| | `AI_API_BASE` | 官方或兼容网关地址（如 `https://api.anthropic.com`） |
| | `AI_API_KEY` | 你的 API Key（不填则自动降级免费翻译） |
| | `AI_MODEL` | 模型名（如 `claude-sonnet-5-5`、`gpt-4o-mini`） |
| **邮件推送** *(可选)* | `SMTP_HOST` | SMTP 服务器（QQ 邮箱填 `smtp.qq.com`） |
| | `SMTP_PORT` | `465`（SSL）或 `587`（STARTTLS） |
| | `SMTP_USER` | 发件邮箱地址 |
| | `SMTP_PASS` | 邮箱 SMTP 授权码（非登录密码） |
| | `MAIL_TO` | 收件邮箱（多个用逗号分隔） |
| | `PUBLIC_SITE_URL` | 你的 GitHub Pages 网址（邮件内跳转按钮） |

4. 前往 **Actions → AI Update Radar Monitor → Run workflow** 手动触发一次，即可生成数据并自动部署网页。

---

## 切换自定义翻译 Key

- **云端自动巡检**：在 GitHub 仓库 `Settings → Secrets` 修改上述 `AI_API_*` 即可（仅翻译新增条目，无新更新时 0 消耗）。
- **Antigravity 插件本地使用**：点击面板右上角 `⚙ 设置`，可视化修改协议、地址、模型与 Key 并测试连通性（Key 仅脱敏保存在本机，不会上传仓库）。
- **本地脚本运行**：复制 `.env.example` 为 `.env` 填入对应字段即可。
