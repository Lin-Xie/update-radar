# Gemini 4 Carbon 与 /swarm

- **原文标题**：Gemini 4 Carbon and /swarm
- **产品**：Antigravity
- **来源**：Antigravity Official Blog
- **重要度**：重大更新 (major)
- **发布时间**：2026-11-10T09:00:00+08:00
- **标签**：官方更新, Model, 新模型, Agent
- **官方链接**：https://antigravity.google:443/blog/gemini-4-carbon-in-google-antigravity/

## 中文摘要

今天，我们在 Google Antigravity 中推出 Gemini 4 Carbon，同时推出预览版 /swarm，将我们在长周期软件开发方面最强大的模型与……

## 完整更新要点

- 今天，我们在 Google Antigravity 中推出 Gemini 4 Carbon，同时推出预览版 /swarm，将我们在长周期软件工程、知识工作、科学发现和网络安全领域最强大的模型与原生多智能体团队编排能力相结合。
- 单个智能体适合处理范围明确的任务，但当一项变更涉及数十个文件和测试套件时，就难以胜任。动态子智能体让主智能体能够派生隔离的辅助智能体，适合委派一次性任务，但仍受限于单一协调者的上下文：每一步都要由它审查、综合和分派。借助 /swarm，使用 Antigravity 不再只是与单个智能体协作，而是编排一个由专业智能体组成的协同系统，并行规划、构建和验证。
- /swarm 不再依赖上下文会逐层流失的脆弱层级链，而是将你的提示词交给一组智能体：协调者在隔离的 git worktree 中启动并行的专业工作智能体，避免编辑冲突；对抗式验证智能体则专门负责运行测试和质疑代码差异。所有智能体通过共享的仅追加式消息板直接协作，空闲时不消耗 token，一旦有智能体需要输入便立即激活。
- 在输入框中输入 /swarm，协调者随即启动并行工作智能体和验证智能体，并向共享消息板发布消息。
- 为确保多智能体执行过程透明可见，而非不透明的黑箱，/swarm 在 Antigravity 的侧边栏中内置了 Swarm UI（在 CLI 中也可通过 /swarm board 或 Alt + S 打开实时全屏终端看板）：
- 在 Swarm 侧边栏中依次查看 Board 动态、Members 名单和交互式 Graph 时间线。

## 官方原文

Today, we're rolling out Gemini 4 Carbon inside Google Antigravity alongside /swarm (in preview), pairing our strongest model for long-horizon software…

Today, we’re rolling out Gemini 4 Carbon inside Google Antigravity alongside /swarm (in preview), pairing our strongest model for long-horizon software engineering, knowledge work, scientific discovery, and cybersecurity with native multi-agent team orchestration.

Working with a single agent works well for scoped tasks, but breaks down when a change spans dozens of files and test suites. Dynamic subagents evolved that into a primary agent spinning off isolated helper agents: powerful for delegating one-off tasks, but still bottlenecked by a single coordinator context reviewing, synthesizing, and routing every step. With /swarm , working with Antigravity turns into orchestrating a coordinated system of specialized agents that plan, build, and verify in parallel.

Instead of brittle hierarchical chains where context degrades, /swarm passes your prompt to a family of agents: a coordinator that spins up specialized parallel workers in isolated git worktrees so edits never collide, and adversarial verifiers dedicated to running tests and challenging diffs. Every agent collaborates directly on a shared, append-only message board, parking at zero token cost when idle and activating the instant an agent needs input.

Typing /swarm in the composer as the coordinator spins up parallel workers and a verifier that post to the shared message board.

To keep multi-agent execution transparent rather than an opaque black box, /swarm ships with a built-in Swarm UI in Antigravity’s side pane (and a live full-screen terminal board via /swarm board or Alt + S in the CLI):

Clicking through the Board feed, Members roster, and interactive Graph timeline in the Swarm side pane.
