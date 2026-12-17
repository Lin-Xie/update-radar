# 2026 年 12 月 3 日 — Compliance API 的远程会话列表现在可以仅返回自指定时间以来有活动的会话……

- **原文标题**：December 3, 2026 — The Compliance API’s remote session list can now return only the sessions with activity since a…
- **分类**：Claude
- **产品**：Claude API
- **来源**：Claude API Release Notes
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-03T09:00:00+08:00
- **标签**：新版本, 新模型, Agent, CLI/SDK
- **官方链接**：https://platform.claude.com/docs/en/release-notes/overview#december-3-2026

## 中文摘要

Compliance API 的远程会话列表现在可以仅返回自指定时间以来有活动的会话：将 order_by=updated_at 与 updated_at.gte 或 updated_at.gt 配合使用。参见“轮询有新活动的会话”。

## 完整更新要点

- Compliance API 的远程会话列表现在可以仅返回自指定时间以来有活动的会话：将 order_by=updated_at 与 updated_at.gte 或 updated_at.gt 配合使用。参见“轮询有新活动的会话”。
- 我们已推出 Terraform provider 测试版，让您能够以代码方式管理 Claude Platform 资源。它支持管理工作区、服务账号、Workload Identity Federation 签发方和联合身份规则等组织资源，也支持管理代理、环境、保险库和技能等 Claude Managed Agents 资源。在 Claude Models on Google Cloud（由 Anthropic 管理）和 Claude Platform on AWS 上，您可以管理其中的许多资源；在 Amazon Bedrock 上的 Claude Managed Agents 中，您可以管理代理、记忆存储和记忆。可通过源地址 anthropics/anthropic 从 Terraform Registry 安装。

## 官方原文

- The Compliance API’s remote session list can now return only the sessions with activity since a given time: use order_by=updated_at with updated_at.gte or updated_at.gt . See Poll for sessions with new activity .

- We’ve launched the Terraform provider in beta, so you can manage Claude Platform resources as code. It manages organization resources, such as workspaces, service accounts, Workload Identity Federation issuers, and federation rules. It also manages Claude Managed Agents resources, such as agents, environments, vaults, and skills. On Claude Models on Google Cloud (Anthropic managed) and Claude Platform on AWS , you can manage many of these resources . On Claude Managed Agents on Amazon Bedrock , you can manage agents, memory stores, and memories. Install it from the Terraform Registry with the source address anthropics/anthropic .
