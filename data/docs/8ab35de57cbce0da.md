# [新特性 · v1/organization/webhook_endpoints] 使用 Admin API 密钥列出组织可用的 webhook 事件类型、创建端点……

- **原文标题**：[Feature · v1/organization/webhook_endpoints] Use an Admin API key to list the webhook event types available to your organization , create an endpoint…
- **分类**：OpenAI
- **产品**：OpenAI API
- **来源**：OpenAI Platform Changelog
- **重要度**：常规动态 (minor)
- **发布时间**：2026-12-15T09:00:00+08:00
- **标签**：Feature, v1/organization/webhook_endpoints, v1/organization/webhook_event_types, CLI/SDK
- **官方链接**：https://developers.openai.com/api/reference/resources/admin/subresources/organization/subresources/webhooks/subresources/event_types/methods/list

## 中文摘要

使用 Admin API 密钥列出组织可用的 webhook 事件类型、创建端点并发送测试事件。查看 status_code 以了解服务器的响应。即使服务器返回 HTTP 500，测试也可能返回 success: true。

## 完整更新要点

- 使用 Admin API 密钥列出组织可用的 webhook 事件类型、创建端点并发送测试事件。查看 status_code 以了解服务器的响应。即使服务器返回 HTTP 500，测试也可能返回 success: true。

## 官方原文

Use an Admin API key to list the webhook event types available to your organization , create an endpoint , and send a test event . Check status_code to see how your server responded. The test can return success: true even if your server returned HTTP 500.
