# Gemini 4 Hydrogen 和 Orchestrator

- **原文标题**：Gemini 4 Hydrogen and Orchestrator
- **分类**：Gemini
- **产品**：Antigravity Blog
- **来源**：Antigravity Official Blog
- **重要度**：重大更新 (major)
- **发布时间**：2026-11-12T09:00:00+08:00
- **标签**：官方更新, Model, 新版本, 新模型
- **官方链接**：https://antigravity.google/blog/gemini-4-hydrogen-in-google-antigravity/

## 中文摘要

今天，我们在 Google Antigravity 中推出 Gemini 4 Hydrogen，同时在模型下拉菜单中新增 Orchestrator 选项，将 Hydrogen 与……配合使用。

## 完整更新要点

- 今天，我们在 Google Antigravity 中推出 Gemini 4 Hydrogen，同时在模型下拉菜单中新增 Orchestrator 选项。它将 Hydrogen 与 Gemini 4 Carbon 等最强模型配合使用，处理长周期任务，在质量、效率和延迟之间实现优化平衡。
- 在 Google Antigravity 的模型选择器中选择 Orchestrator。
- 本周早些时候，我们推出了 Gemini 4 Carbon 和 /swarm，利用并行智能体团队应对大规模、多工作树工程任务。短短几天内，用户已在 Antigravity 上启动了数万个 swarm，将前沿智能应用于最棘手的问题。
- 对于单个会话中的日常功能开发和调试，如果在每项常规任务的每一步都运行前沿推理模型和多个并行智能体，会拖慢工作流程并消耗前沿模型配额。业界常见的做法是使用静态“模型路由器”，根据首条提示词推测任务难度，然后将整个任务交给能胜任的成本最低的模型。但随着智能体运行时间变长，这种方式往往失效：任务不同阶段所需的复杂度各不相同，而且通常要随着任务推进才能确定。
- Orchestrator 在单个任务轨迹推进过程中，采用 Carbon 与 Gemini 4 Hydrogen 之间的动态双向切换方式。例如，Carbon 可以先以只读模式探索依赖关系、消除歧义，并制定包含明确重新规划触发条件的具体计划。随后，Hydrogen 可以接手修改代码、更新软件包并运行测试。如果 Hydrogen 遇到困难，它会将任务交回 Carbon，由 Carbon 检查状态、修正计划并恢复执行。这使 Orchestrator 在达到接近 Carbon 任务成功率的同时，速度更快、配额使用效率更高。在 Terminal-Bench 4.1 测试中，Orchestrator 的任务成功率接近 Carbon，平均配额消耗减少 24%，完成速度提升 19%。
- 将 Gemini 4 Hydrogen 和 Gemini 4 Carbon 与 Antigravity SDK 结合使用，自动分诊开源项目 issue 并生成代码。

## 官方原文

Today, we're rolling out Gemini 4 Hydrogen inside Google Antigravity alongside a new model dropdown option called Orchestrator, which pairs Hydrogen with…

Today, we’re rolling out Gemini 4 Hydrogen inside Google Antigravity alongside a new model dropdown option called Orchestrator, which pairs Hydrogen with our strongest models for long-horizon tasks, including Gemini 4 Carbon, in an optimized balance of quality, efficiency, and latency.

Selecting Orchestrator from the model selector in Google Antigravity.

Earlier this week, we introduced Gemini 4 Carbon alongside /swarm for tackling massive, multi-worktree engineering tasks with parallel agent teams. In just a couple of days, tens of thousands of swarms have been launched on Antigravity, pushing frontier intelligence on the hardest problems.

For everyday feature work and debugging inside a single session, running a frontier reasoning model with multiple parallel agents on every step of every routine task slows down your loop and burns frontier quota. A common industry approach is to use a static “model router” that guesses task difficulty from your first prompt and routes the entire task to the cheapest model that is good enough to complete the task. Unfortunately, these start breaking down as agents become longer running, requiring different levels of complexity at different stages, often discovered as the task evolves.

Orchestrator takes a dynamic, bidirectional approach between Carbon and Gemini 4 Hydrogen within the evolution of a single trajectory. For example, Carbon can start in a read-only phase to explore dependencies, resolve ambiguities, and build a concrete plan with explicit re-planning triggers. Hydrogen could then take over to write edits, update packages, and run tests. If Hydrogen hits friction, it would hand back to Carbon to inspect the state, repair the plan, and resume execution. This allows Orchestrator to reach near-Carbon task success while being faster and more quota-efficient. On Terminal-Bench 4.1, Orchestrator reached near-Carbon task success rates while, on average, consuming 24% less quota and completing 19% faster.

Pairing Gemini 4 Hydrogen and Gemini 4 Carbon with the Antigravity SDK for automated open-source issue triage and code generation.
