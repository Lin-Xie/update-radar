<div align="center">

# AI 更新雷达 · AI Update Radar

**简体中文** | [English](./README.en.md)

面向 **Antigravity**、**Gemini**、**Claude**、**OpenAI** 及官方 **X 动态** 的 24/7 自动化更新追踪雷达。<br/>
基于零依赖 Python 3、GitHub Actions、GitHub Pages 与 Antigravity 原生 MCP App 插件构建。

</div>

---

## 核心特性

- **多源 24/7 自动巡检**：每 30 分钟抓取官方 Changelog / Blog / GitHub Releases（支持 `ETag` / `Last-Modified` 条件请求）；官方 X 动态每 60 分钟轮询公共镜像并内置静默容错。
- **三层重要度分级**：核心工具版本自动硬判定、模型发布/配额/价格高影响关键词识别、X 转发/回复/招聘噪声过滤。
- **完整双语与 0 消耗切换**：云端巡检自动将新增英文公告翻译为简体中文，并与英文原文同时存储在 `data/updates.json`。网页与插件端支持全局及单条 `🌐 中文 / EN` 毫秒级切换，**纯本地切换、0 API 消耗**。
- **智能邮件防炸信**：重大更新（`major`）即时发送精排 HTML 提醒邮件；常规动态（`minor`）汇总至北京时间每天 `09:00` 每日摘要。
- **独立静态网页 + Antigravity 原生插件**：
  - 静态时间线网页（GitHub Pages）：极简科技风格、自动跟随系统深浅色、产品筛选、重大/未读/收藏过滤、全文搜索、一键复制完整 Markdown。
  - Antigravity 原生插件：支持右侧辅助面板（`aux_pane`）与左侧全页入口（`global`），内置 `⚙ 设置` 面板可视化切换翻译 Key/模型并测试连通性，支持一键「✦ 让反重力深度解读」（仅在对话呈现，不写本地文件）。

## 架构总览

```text
GitHub Actions（每 30 分钟运行，免费托管）
  ├── monitor/run.py（官方源 30m、X 镜像 60m 静默兜底）
  ├── 三层重要度分级（major / minor）+ 增量双语翻译（支持自定义 LLM 或免 Key 兜底）
  ├── SMTP HTML 邮件推送（major 即时推送，minor 北京时间 09:00 日报）
  └── 自动提交 data/updates.json 与 data/docs/*.md → 自动部署 GitHub Pages（web/）

Antigravity 原生插件（plugin/）
  ├── MCP Server 自动同步云端 updates.json（离线自动回退本地）
  ├── 侧边栏（aux_pane）与全页（global）双入口时间线看板
  └── 内置「⚙ 设置」面板管理本机翻译 Key/模型 +「✦ 让反重力深度解读」
```

## 目录结构

- `config/sources.json`：声明式监控源列表、巡检间隔、备用地址与 X 镜像池。
- `config/rules.json`：三层分级规则、X 防噪规则、标签规则与日报发送窗口。
- `monitor/`：零依赖 Python 3 抓取器、分级器、多后端翻译器、渲染器与 SMTP 发信模块。
- `data/`：自动生成的 `updates.json`、`state.json` 与单条 Markdown 卡片（`data/docs/*.md`）。
- `web/`：纯静态时间线公告网页（可直接部署到 GitHub Pages）。
- `plugin/`：Antigravity MCP Server 与单文件 `@modelcontextprotocol/ext-apps` 前端源码及构建产物。
- `.github/workflows/`：30 分钟定时巡检（`monitor.yml`）与 GitHub Pages 部署（`pages.yml`）。

## 中英翻译与自定义 API Key

每条公告在 `data/updates.json` 中同时保留英文原文（`title` / `summary` / `bullets` / `content`）与简体中文译文（`*_zh`）：

- **切换语言 0 消耗**：点击 `🌐 中文 / EN` 或单条 `🌐 查看原文 / 切回中文` 仅在本地内存切换显示字段，不发起任何网络请求。
- **仅翻译增量新条目**：云端每 30 分钟巡检自动跳过已翻译条目，无新公告时 LLM 调用次数为 `0`。
- **免 Key 自动兜底**：未配置自定义 Key 时自动依次降级：`AI_API_KEY` → `GEMINI_API_KEY` → 免 Key Google `gtx` → `MyMemory`。

### 3 种配置或更换 API Key 的方式

1. **Antigravity 插件内可视化设置面板（本地使用推荐）**
   - 点击插件面板右上角 `⚙ 设置`。
   - 选择协议（`auto` / `anthropic` / `openai`），填入 `API Base URL`、`翻译模型` 和 `API Key`，点击 **测试连通性** 后保存。
   - Key 仅加密/隔离保存在本机 `plugin/.data/llm-settings.json`（界面仅脱敏展示，永不回显明文），并可勾选同步写入本地 `.env`（均已被 `.gitignore` 排除，绝不上传公共仓库）。
2. **本地 `.env` 文件**
   - 复制 `.env.example` 为 `.env`，配置 `AI_API_PROTOCOL`、`AI_API_BASE`、`AI_API_KEY`、`AI_MODEL`（兼容官方 Anthropic / OpenAI 及任意兼容协议中转网关）。
   - 更换模型后如需用新模型重译旧条目，可手动运行 `python monitor/run.py --retranslate`。
3. **GitHub Actions Secrets（云端 30 分钟自动巡检）**
   - 在仓库 `Settings → Secrets and variables → Actions` 中按下方清单配置，GitHub 端到端加密存储，云端后端 Python 运行不受浏览器 CORS 限制。

## 快速本地运行

### 1. 运行监控引擎（干跑不发邮件）

```bash
python monitor/run.py --dry-run --force --preview-mail ./tmp-mail-preview
```

运行单元测试：

```bash
python -m unittest discover -s monitor/tests -v
```

### 2. 本地预览静态网页

```bash
python -m http.server 8765
# 浏览器打开 http://localhost:8765/web/
```

### 3. 构建与测试 Antigravity 插件

```bash
cd plugin
npm install
npm run build
npm test
```

## GitHub Actions 与 GitHub Pages 上线配置

1. 创建公开 GitHub 仓库并推送本项目。
2. 打开仓库 **Settings → Pages**，将 **Source** 设置为 **GitHub Actions**。
3. 打开 **Settings → Secrets and variables → Actions**，按需添加以下 Secrets：
   - **大模型翻译（可选，兼容任意 Anthropic / OpenAI 协议接口）**：
     - `AI_API_PROTOCOL`：`anthropic` 或 `openai`（留空自动识别）
     - `AI_API_BASE`：官方地址或兼容网关地址（如 `https://api.anthropic.com`、`https://api.openai.com/v1`）
     - `AI_API_KEY`：你的 API Key
     - `AI_MODEL`：模型名（如 `claude-sonnet-5-5`、`gpt-4o-mini`）
     - `GEMINI_API_KEY`：可选 Google AI Studio 备用 Key
   - **SMTP 邮件推送**：
     - `SMTP_HOST`：SMTP 服务器（如 QQ 邮箱 `smtp.qq.com`、Gmail `smtp.gmail.com`）
     - `SMTP_PORT`：`465`（SSL）或 `587`（STARTTLS）
     - `SMTP_USER`：发件邮箱地址
     - `SMTP_PASS`：邮箱 SMTP 授权码 / App Password（注意不是登录密码）
     - `MAIL_TO`：收件邮箱地址（多个用英文逗号分隔）
     - `PUBLIC_SITE_URL`：你的 GitHub Pages 网址（可选，用于在邮件底部生成直达按钮）
4. 前往 **Actions → AI Update Radar Monitor** 点击 **Run workflow** 手动触发一次（勾选 `test_mail` 可立即发送一封连通性确认邮件）。

## 隐私与安全边界

- `.env`、`plugin/.data/`、`docs/DESIGN.md`、`tmp-mail-preview/` 均已写入 `.gitignore`，绝不会被提交至公共仓库。
- 公开的 `data/updates.json` 仅包含公开抓取的官方公告与双语译文；个人已读与收藏状态仅保存在浏览器 `localStorage` 或本机 `plugin/.data/ui-state.json`。
- `.github/workflows/monitor.yml` 仅监听 `schedule` 与 `workflow_dispatch`（无 `pull_request` 触发器），外部 PR 无法访问仓库 Secrets；所有外部抓取 URL 均强制校验 `http://` / `https://` 协议白名单，SMTP 异常在日志中自动脱敏。
