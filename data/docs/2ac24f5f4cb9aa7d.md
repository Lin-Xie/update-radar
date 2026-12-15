# Google Antigravity 中的 Gemini 4 Neon

- **原文标题**：Gemini 4 Neon in Google Antigravity
- **产品**：Antigravity
- **来源**：Antigravity Official Blog
- **重要度**：重大更新 (major)
- **发布时间**：2026-11-18T09:00:00+08:00
- **标签**：官方更新, Model, 新模型, 推理/Thinking
- **官方链接**：https://antigravity.google:443/blog/gemini-4-neon-in-google-antigravity/

## 中文摘要

从今天起，我们将在 Google Antigravity 中推出 Gemini 4 Neon。

## 完整更新要点

- 从今天起，我们将在 Google Antigravity 中推出 Gemini 4 Neon。Neon 兼具前沿水平的智能和快速的端到端任务完成能力，定位介于适合最复杂长期项目的 Gemini 4 Carbon 与适合日常快速执行的 Gemini 4 Hydrogen 之间，取得理想平衡。
- 大多数编码和知识工作都处于这两者之间：它们足够复杂，需要前沿水平的推理能力；同时又足够频繁，要求每轮交互都快速高效。Gemini 4 Neon 专为实际 AI 编码和智能体运行框架而设计，能够可靠地遵循多步骤指令，处理仓库级编辑、调试、重构、安全代码生成、有依据的企业分析以及 STEM 推理。在 Google Antigravity 内部测试中，其虚构信息的发生率也是迄今最低的。
- 使用 Gemini 4 Neon 和 /swarm，Antigravity 可以搭建一个多关卡双人游戏，在内置浏览器中运行，并由智能体扮演第二位玩家。
- 即便 Neon 的能力定位恰到好处，多步骤任务中的每一步也并非都需要相同水平的推理能力。随着 Neon 推出，Google Antigravity 中的 Orchestrator 现已支持在同一会话中将 Gemini 4 Neon 用作规划模型，将 Gemini 4 Hydrogen 用作执行模型。
- 无需在任务中途手动切换模型：Orchestrator 使用 Neon 进行前期规划、架构设计和复杂推理，同时将常规代码编辑、软件包更新和测试运行交给 Hydrogen。如果 Hydrogen 遇到困难，它会将任务交还给 Neon，由后者检查当前状态、修正计划并恢复执行。这样，您可以在关键环节利用 Neon 的判断能力，在其他环节发挥 Hydrogen 的速度和令牌使用效率，让每次运行都更充分地利用配额。
- Gemini 4 Neon 为要求较高的日常编码和智能体工作流带来前沿水平的智能与速度。如果您希望结合 Neon 的规划能力和 Hydrogen 的速度，又不想手动切换模型，Orchestrator 可让您通过一条提示词同时调用这两个模型。从今天起，Gemini 4 Neon 开始面向付费 Google AI Pro 和 Google AI Ultra 订阅用户推出，可通过 Antigravity 桌面应用、Antigravity CLI 和 Antigravity IDE 扩展使用；Orchestrator 也同步支持搭配使用 Neon 和 Hydrogen。企业可通过 Gemini for business 在 Google Antigravity 中使用 Gemini 4 Neon。

## 官方原文

Today, we're rolling out Gemini 4 Neon inside Google Antigravity.

Today, we’re rolling out Gemini 4 Neon inside Google Antigravity. Bringing frontier-level intelligence with fast end-to-end task completion, Neon hits the sweet spot between Gemini 4 Carbon for your deepest long-horizon projects and Gemini 4 Hydrogen for rapid everyday execution.

Most coding and knowledge work sits right in the middle: complex enough to need frontier-level reasoning, yet frequent enough to demand speed and efficiency on every turn. Gemini 4 Neon is engineered for real-world AI coding and agent harnesses, handling repo-level edits, debugging, refactoring, secure code generation, grounded enterprise analysis, and STEM reasoning with reliable multi-step instruction following and our lowest fabrication rate yet in internal Google Antigravity testing.

Using Gemini 4 Neon with /swarm, Antigravity scaffolds a multi-level 2-player game that runs in the built-in browser while the agent plays as the second player.

Even with this model sweet spot, not every step in a multi-step task needs the same level of reasoning intelligence. Alongside Neon, Orchestrator in Google Antigravity now supports pairing Gemini 4 Neon as the planner with Gemini 4 Hydrogen as the executor in a single session.

Instead of manually switching models mid-task, Orchestrator uses Neon for upfront planning, architecture, and complex reasoning while handing off routine code edits, package updates, and test runs to Hydrogen. If Hydrogen hits friction, it hands back to Neon to inspect state, repair the plan, and resume execution. You get Neon’s judgment where it matters and Hydrogen’s speed and token efficiency everywhere else, stretching your quota further on every run.

Gemini 4 Neon brings frontier-level intelligence and speed to demanding daily coding and agentic workflows. When you want Neon’s planning paired with Hydrogen’s speed without managing model switches, Orchestrator puts both models behind one prompt. Starting today, Gemini 4 Neon is rolling out across paid Google AI Pro and Google AI Ultra subscribers in the Antigravity desktop app, Antigravity CLI, and Antigravity IDE extensions , alongside Orchestrator support pairing Neon and Hydrogen. Enterprises can access Gemini 4 Neon in Google Antigravity through Gemini for business .
