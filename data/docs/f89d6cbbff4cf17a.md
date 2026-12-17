# Codex CLI 发布：0.178.0 `v0.178.0`

- **原文标题**：Codex CLI Release: 0.178.0
- **分类**：OpenAI
- **产品**：Codex CLI
- **来源**：OpenAI Codex CLI Releases
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-15T08:00:00+08:00
- **标签**：CLI, 新版本, 新模型, MCP
- **官方链接**：https://developers.openai.com/codex/changelog/#github-release-483942721

## 中文摘要

完整更新日志：rust-v0.177.0...rust-v0.178.0

## 完整更新要点

- [新特性] 对于未配置模型且符合条件的个人和企业账户，新聊天默认使用 GPT-6.3 Astra。选择“在此对话中试用”即可切换，且不会更改已保存的默认设置。( #67276 , #67370 , #67380 )
- [新特性] 在支持的聊天中，先单独运行 /goal，然后发送任务。使用 /persistent 切换 Persistent 模式，使用 Tab 引导当前轮次，即使该轮次处于休眠状态也可以操作。( #67312 , #67313 , #67314 , #67315 )
- [新特性] Windows 用户现在可以通过实验性的 /agents 集成打开 Cloud 聊天。在 Cloud 聊天中，输入 $ 可选择已上传的技能、ChatGPT 内置技能或已安装插件中的技能。( #66826 , #66867 , #66941 , #67294 )
- [新特性] 在本地聊天中，可通过 /statusline 选择自定义 MCP 页脚，无需启用实验性设置或重启 Codex。( #66774 )
- [新特性] /status 会显示受支持的提供商和网关的月度支出。支出达到限额的 70% 和 85% 时，Codex 会发出提醒。( #66752 , #66772 , #66783 )
- [新特性] codex exec --json 现在会报告此前遗漏的工具调用、钩子提示和子代理活动，并为警告添加标识，方便脚本将其与错误区分开来。( #66906 )
- [修复] 切换、恢复或分叉聊天时，会保留各聊天的权限和工作区文件夹。如果重新连接后无法确认权限变更，Codex 会暂缓发送队列中的提示。( #67507 , #67508 , #67511 , #67512 , #67519 )
- [修复] codex exec resume 和 codex exec fork 会保留已保存的模型、提供商和推理强度，除非另行覆盖。两者现在都会将管道输入追加到明确指定的提示中。( #66960 , #67523 )
- [修复] codex exec 现在会等待活动目标的后续轮次完成，再返回最终答案。( #66928 )
- [修复] 重新连接 Cloud 时会恢复错过的回复，并保持草稿可编辑。如果无法确定消息是否已送达，Codex 会暂存消息以供检查。( #67295 , #67361 )
- [修复] 在 Linux 和 macOS 沙箱中，即使可写文件夹重叠，受保护的工作区元数据仍保持只读。( #66733 , #67048 , #67096 )
- [修复] 在 Unix 上，Codex 现在会在关闭时或启动失败后，终止本地 MCP 服务器遗留的子进程。( #66779 )
- [文档] 自定义状态栏指南现已说明如何检查 Codex 客户端支持哪些 UI 元素，以及如何处理旧版客户端。( #66773 )
- [文档] app-server 参考文档展示了如何在读取聊天历史时按需加载图像和工具输出。( #66785 , #67260 )
- [杂项] Linux x86-64 musl 构建版本现在可以在不支持 AVX 或 BMI2 的旧版 CPU 上运行。( #66998 )
- [杂项] exec server 现在默认可并发处理每个连接的最多 32 个请求。文件更改以及对各进程标准输入的写入仍按顺序执行。( #66666 , #67159 , #67263 )
- [更新日志] #66606 在托管轮次交接期间保留代理消息 @jif-oai
- [更新日志] #66608 将 aws-config 升级至 1.8.13 @andy-tang-oai
- [更新日志] #66615 使 exec-server 的文件打开操作可以安全取消 @anp-oai
- [更新日志] #66620 在资源操作中复用 MCP 工具调用事件辅助函数 @jif-oai
- [更新日志] #66624 明确 Guardian 检查点恢复的预期行为 @jif-oai
- [更新日志] #66626 在处理网络审批的同时记录其遥测结果 @jif-oai
- [更新日志] #66630 合并 view_image 的细节和分辨率测试 @jif-oai
- [更新日志] #66631 在线程轮次元数据中公开生成的图像 @btraut-openai
- [更新日志] #66635 统一上下文用户消息中的旧版警告检测 @jif-oai
- [更新日志] #66636 集中处理对话历史中的工具调用与输出匹配 @jif-oai
- [更新日志] #66637 使用信号量串行处理会话网络审批 @jif-oai
- [更新日志] #66638 过滤工具调用元数据时避免不必要的克隆 @jif-oai
- [更新日志] #66639 在一次处理中规范化不受支持的图像和音频 @jif-oai
- [更新日志] #66640 确保 TUI 提示文本在彩色背景上清晰可读 @fcoury-oai
- [更新日志] #66644 根据所选视图的后端路由 TUI 对话 @bc-openai
- [更新日志] #66647 测试网络审批读取是否会等待会话策略提交完成 @jif-oai
- [更新日志] #66650 为 Guardian 探测比较添加指标 @jif-oai
- [更新日志] #66651 提高安全缓冲重试确认快照的稳定性 @jif-oai
- [更新日志] #66656 在轮次元数据中汇总中间活动 @btraut-openai
- [更新日志] #66664 在 exec-server 写入和复制操作中拒绝 FIFO 目标 @jif-oai
- [更新日志] #66666 在 exec-server 中保留文件系统修改顺序 @jif-oai
- [更新日志] #66668 避免在统一执行中复制命令输出 @jif-oai
- [更新日志] #66669 在多代理工具中复用 JSON 输出处理逻辑 @jif-oai
- [更新日志] #66672 减少刷新轮次差异时的路径处理 @jif-oai
- [更新日志] #66675 在 Codex 升级期间固定 Linux 沙箱辅助程序 @iceweasel-oai
- [更新日志] #66676 发生错误后继续清理过时的辅助程序目录 @chess-oai
- [更新日志] #66678 在线程轮次元数据中公开子代理活动 @btraut-openai
- [更新日志] #66685 在同步审核和异步评分之间共享 Guardian 弹性限制 @ioanbudea-OAI
- [更新日志] #66686 在基线仓库中忽略 Git 替换引用 @andy-tang-oai
- [更新日志] #66689 在启动时恢复被拒绝的配置服务器 OAuth 授权 @vishnu-oai
- [更新日志] #66691 将未收集到的 Code Mode 单元格标记为不可用 @euroelessar
- [更新日志] #66692 将每个条目的网页搜索详情归入一条轮次元数据记录 @btraut-openai
- [更新日志] #66693 在冷恢复时使用基础 WebSocket 预热 @bkotsopoulos
- [更新日志] #66696 将 macOS 发布签名和验证提取为复合操作 @tarunoai
- [更新日志] #66699 在 TUI 树布局中缓存固有高度测量结果 @joesavona
- [更新日志] #66700 从 MCP 绑定捕获中移除 JSON 大小遥测 @dkovalenko-oai
- [更新日志] #66701 当线程无法使用 Search MCP 时回退到原生网页搜索 @willson-oai
- [更新日志] #66702 允许通过本地 Apps 网关使用 Search MCP @willson-oai
- [更新日志] #66707 更新 Windows CI 配置和文件系统回归测试 @chess-oai
- [更新日志] #66710 在 MCP 调用进行期间应用 Apps 工具目录更新 @fahad-OAI
- [更新日志] #66713 对 WinGet fork 同步的临时性失败进行重试 @imac-oai
- [更新日志] #66714 首次提交后关闭 TUI 入门提示 @imac-oai
- [更新日志] #66721 支持 Daybreak 使用通过命令认证的模型提供商 @pash-openai
- [更新日志] #66723 将 command/exec 工作区写入限制在所选项目内 @dkovalenko-oai

## 官方原文

Full Changelog: rust-v0.177.0...rust-v0.178.0

- [New Features] New chats default to GPT-6.3 Astra for eligible consumer and business accounts with no model configured. Choose Try in this thread to switch without changing your saved default. ( #67276 , #67370 , #67380 )

- [New Features] In supported chats, run /goal on its own, then send your task. Use /persistent to toggle Persistent mode and Tab to steer the current turn, even while it sleeps. ( #67312 , #67313 , #67314 , #67315 )

- [New Features] Windows users can now open Cloud chats through the experimental /agents integration. In Cloud chats, type $ to choose uploaded skills, built-in ChatGPT skills, or skills from installed plugins. ( #66826 , #66867 , #66941 , #67294 )

- [New Features] Choose a custom MCP footer from /statusline in local chats without enabling an experimental setting or restarting Codex. ( #66774 )

- [New Features] /status shows monthly spending for supported providers and gateways. Codex warns you at 70% and 85% of your spending limit. ( #66752 , #66772 , #66783 )

- [New Features] codex exec --json reports previously missing tool calls, hook prompts, and subagent activity. It also labels warnings so scripts can distinguish them from errors. ( #66906 )

- [Bug Fixes] Switching, resuming, or forking chats preserves each chat’s permissions and workspace folders. Codex holds queued prompts if it can’t confirm a permission change after reconnecting. ( #67507 , #67508 , #67511 , #67512 , #67519 )

- [Bug Fixes] codex exec resume and codex exec fork retain the saved model, provider, and reasoning effort unless overridden. Both now append piped input to an explicit prompt. ( #66960 , #67523 )

- [Bug Fixes] codex exec waits for an active goal’s follow-up turns before returning the final answer. ( #66928 )

- [Bug Fixes] Reconnecting to Cloud recovers missed replies and keeps your draft editable. Codex holds messages for review when it can’t tell whether they were delivered. ( #67295 , #67361 )

- [Bug Fixes] Linux and macOS sandboxes keep protected workspace metadata read-only when writable folders overlap. ( #66733 , #67048 , #67096 )

- [Bug Fixes] On Unix, Codex now stops child processes left behind by local MCP servers during shutdown or after startup fails. ( #66779 )

- [Documentation] The custom status line guide explains how to check which UI elements a Codex client supports and handle older clients. ( #66773 )

- [Documentation] The app-server reference shows how to load images and tool output on demand when reading chat history. ( #66785 , #67260 )

- [Chores] Linux x86-64 musl builds now run on older CPUs that lack AVX or BMI2. ( #66998 )

- [Chores] The exec server now handles up to 32 requests per connection concurrently by default. File changes and writes to each process’s standard input still run in order. ( #66666 , #67159 , #67263 )

- [Changelog] #66606 Preserve agent messages during hosted turn handoff @jif-oai

- [Changelog] #66608 Bump aws-config to 1.8.13 @andy-tang-oai

- [Changelog] #66615 Make exec-server file opens safe to cancel @anp-oai

- [Changelog] #66620 Share MCP tool call event helpers with resource operations @jif-oai

- [Changelog] #66624 Make Guardian checkpoint recovery expectations explicit @jif-oai

- [Changelog] #66626 Resolve network approvals alongside their telemetry outcomes @jif-oai

- [Changelog] #66630 Consolidate view_image detail and resolution tests @jif-oai

- [Changelog] #66631 Expose generated images in thread turn metadata @btraut-openai

- [Changelog] #66635 Consolidate legacy warning detection in contextual user messages @jif-oai

- [Changelog] #66636 Centralize tool call and output matching in conversation history @jif-oai

- [Changelog] #66637 Use a semaphore to serialize session network approvals @jif-oai

- [Changelog] #66638 Avoid unnecessary clones when filtering tool call metadata @jif-oai

- [Changelog] #66639 Normalize unsupported images and audio in one pass @jif-oai

- [Changelog] #66640 Keep TUI prompt text readable on tinted backgrounds @fcoury-oai

- [Changelog] #66644 Route TUI conversations by the selected view's backend @bc-openai

- [Changelog] #66647 Test that network approval reads wait for session policy commits @jif-oai

- [Changelog] #66650 Add metrics for Guardian probe comparisons @jif-oai

- [Changelog] #66651 Stabilize safety buffering retry confirmation snapshots @jif-oai

- [Changelog] #66656 Summarize intermediate activity in turn metadata @btraut-openai

- [Changelog] #66664 Reject FIFO destinations in exec-server writes and copies @jif-oai

- [Changelog] #66666 Preserve filesystem mutation order in exec-server @jif-oai

- [Changelog] #66668 Avoid copying command output in unified exec @jif-oai

- [Changelog] #66669 Share JSON output handling across multi-agent tools @jif-oai

- [Changelog] #66672 Reduce path processing when refreshing turn diffs @jif-oai

- [Changelog] #66675 Pin Linux sandbox helpers across Codex upgrades @iceweasel-oai

- [Changelog] #66676 Keep cleaning stale helper directories after an error @chess-oai

- [Changelog] #66678 Expose subagent activity in thread turn metadata @btraut-openai

- [Changelog] #66685 Share Guardian elastic limits across sync review and async scoring @ioanbudea-OAI

- [Changelog] #66686 Ignore Git replacement refs in baseline repositories @andy-tang-oai

- [Changelog] #66689 Recover rejected config server OAuth grants at startup @vishnu-oai

- [Changelog] #66691 Report uncollected Code Mode cells as unavailable @euroelessar

- [Changelog] #66692 Group web search details in one turn metadata record per item @btraut-openai

- [Changelog] #66693 Use a base WebSocket warm-up on cold resume @bkotsopoulos

- [Changelog] #66696 Extract macOS release signing and verification into composite actions @tarunoai

- [Changelog] #66699 Cache intrinsic height measurements in TUI tree layout @joesavona

- [Changelog] #66700 Remove JSON size telemetry from MCP binding capture @dkovalenko-oai

- [Changelog] #66701 Fall back to native web search when a thread cannot use Search MCP @willson-oai

- [Changelog] #66702 Allow Search MCP through local Apps gateways @willson-oai

- [Changelog] #66707 Update Windows CI setup and filesystem regression tests @chess-oai

- [Changelog] #66710 Adopt Apps tool catalog updates during active MCP calls @fahad-OAI

- [Changelog] #66713 Retry transient WinGet fork sync failures @imac-oai

- [Changelog] #66714 Dismiss TUI getting-started tips after the first submission @imac-oai

- [Changelog] #66721 Support Daybreak with command-authenticated model providers @pash-openai

- [Changelog] #66723 Scope command/exec workspace writes to the selected project @dkovalenko-oai
