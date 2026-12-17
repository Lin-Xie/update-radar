# Codex CLI 发布：0.175.0 `v0.175.0`

- **原文标题**：Codex CLI Release: 0.175.0
- **分类**：OpenAI
- **产品**：Codex CLI
- **来源**：OpenAI Codex CLI Releases
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-09T08:00:00+08:00
- **标签**：CLI, 新版本, MCP, Agent
- **官方链接**：https://developers.openai.com/codex/changelog/#github-release-474571381

## 中文摘要

完整更新日志：rust-v0.174.0...rust-v0.175.0

## 完整更新要点

- [新特性] 使用 codex exec --cloud 从脚本运行 Cloud 任务，恢复现有 Cloud 线程，并以 JSON 格式流式输出结果。( #65586 )
- [新特性] /diff 现在可以显示整个工作树中已暂存、未暂存和未跟踪的更改，即使从子目录运行也不例外。( #65094 , #65211 )
- [新特性] 在 config.toml 中设置 tui.max_conversation_width，限制宽屏终端中对话和提示输入框的宽度。( #65216 )
- [新特性] 配置 Unicode 键盘快捷键，并在快捷键指南中查看修饰键组合和操作标签。( #65112 , #65176 )
- [新特性] 在 /status 中查看自定义模型提供商报告的速率限制。( #65091 )
- [新特性] Agent Plugins 现在可以在 plugin.json 中声明钩子，并使用现有的钩子审批流程。( #65316 )
- [修复] 在 WSL 中加载图像预览或从 Windows 剪贴板粘贴图像时，保持 TUI 响应。( #65079 , #65083 , #65362 )
- [修复] 在受支持的终端中恢复 Ctrl+C 和 Ctrl+D 在非 ASCII 键盘布局下的功能。( #65162 )
- [修复] 启动本地对话时保留通过 --add-dir 指定的目录，并遵循其他客户端对工作区所做的更改。( #65084 , #65087 )
- [修复] 防止 --approve-for-me 的设置延续到之后通过 /new 或 /resume 打开的对话中。( #65563 )
- [修复] 即使输出管道阻塞，也允许中断 Unix 上运行的本地 codex exec。( #65099 )
- [修复] 切换主题、重新获得焦点或从外部编辑器返回时刷新终端颜色。( #65221 , #65238 )
- [文档] 补充通过 app-server API 流式获取助手文本和读取特定提供商支出限额的文档。( #65167 , #65193 )
- [文档] 说明如何在阻止 HTTP CONNECT 的网络上为 SSH 隧道选择 WebSocket 传输。( #65212 )
- [杂项] 弃用 -c 和 --config，并将其限制为仅适用于旧版配置键。其他设置请使用专用标志或 config.toml。( #65357 )
- [杂项] 移除旧版 codex cloud 和 codex apply 命令。非交互式 Cloud 运行请使用 codex exec --cloud。( #65173 , #65586 )
- [更新日志] #65066 替换登录凭据前验证配置服务器策略 @vishnu-oai
- [更新日志] #65067 跟踪每个工具贡献者的逐步准备过程 @wiltzius-openai
- [更新日志] #65069 减少文件系统沙箱路径检查中的重复工作 @dkovalenko-oai
- [更新日志] #65070 允许向获准的目标地址导出 OTLP HTTP 数据 @karlr-openai
- [更新日志] #65071 允许 Guardian 上下文预算中包含更大的文本条目 @felixxia-oai
- [更新日志] #65076 要求 V3 worker 使用 send_message 报告结果 @jif-oai
- [更新日志] #65077 为拦截到的 apply_patch 命令运行补丁钩子 @Aismit
- [更新日志] #65079 在后台加载 TUI 图像预览并缩小大型 JPEG 图像 @fcoury-oai
- [更新日志] #65083 在 WSL 中粘贴图像时保持 TUI 响应 @fcoury-oai
- [更新日志] #65084 TUI 启动轮次时保留线程所选的工作区 @etraut-openai
- [更新日志] #65086 修复无项目 TUI 启动时的细粒度审批默认设置 @etraut-openai
- [更新日志] #65087 启动本地 TUI 线程时保留 --add-dir @etraut-openai
- [更新日志] #65091 在 /status 中显示自定义提供商的速率限制 @etraut-openai
- [更新日志] #65092 为 /model --speed 使用特定于模型的速度设置 @etraut-openai
- [更新日志] #65093 修复从管道安装程序启动时 Codex 的键盘输入问题 @etraut-openai
- [更新日志] #65094 使 /diff 从子目录运行时覆盖整个工作树 @etraut-openai
- [更新日志] #65099 使本地 codex exec 在输出阻塞时仍可中断 @etraut-openai
- [更新日志] #65101 并行执行远程 MCP 配置读取和能力发现 @bromano-oai
- [更新日志] #65103 支持在共享后台服务器中使用 --search @etraut-openai
- [更新日志] #65105 将启动预热关联到首轮的 OpenTelemetry 追踪 @wiltzius-openai
- [更新日志] #65106 在 app-server 启动客户端之间共享运行时注册 @iceweasel-oai
- [更新日志] #65107 在键盘和鼠标输入之间共享输入框的复制处理逻辑 @fcoury-oai
- [更新日志] #65108 确保 TUI 后台任务始终关联其来源 app server @bc-openai
- [更新日志] #65109 提高分叉启动期间 TUI 工作树测试的稳定性 @dylan-hurd-oai
- [更新日志] #65110 统计远程模型目录 ETag 提示的处理结果 @aakash-oai
- [更新日志] #65111 创建分叉时传递最后一个继承的轮次 ID @owenlin0
- [更新日志] #65112 在 TUI 快捷键指南中显示修饰键层级和操作标签 @bc-openai
- [更新日志] #65113 在 RPC 延迟测试中等待读取器取消 @owenlin0
- [更新日志] #65114 将 Noise 中继握手失败视为可重试的断开连接 @kchainani-oai
- [更新日志] #65115 为 exec 服务器添加多路复用 stdio 传输 @hesham-oai
- [更新日志] #65117 为 OAuth 网关保留主身份验证 @shuo-openai
- [更新日志] #65118 在初始环境上下文中包含宿主子代理列表 @wemmanuel-oai
- [更新日志] #65119 要求 MCP HTTP 请求头辅助工具使用本地运行时 @ostrowr
- [更新日志] #65120 记录 MCP 运行时刷新的原因 @won-openai
- [更新日志] #65123 衡量模型目录查询和 HTTP GET 尝试 @aakash-oai
- [更新日志] #65126 在 Codex TUI 中内联显示任务打开进度 @imac-oai
- [更新日志] #65127 避免使用过期的 GitHub 发布资源重定向 @imac-oai
- [更新日志] #65128 在压缩期间保留活动输入上下文的顺序 @dylan-hurd-oai
- [更新日志] #65130 列出账户技能和兼容 Cloud 的插件安装项 @bc-openai
- [更新日志] #65134 集中处理 CLI 配置标志展开 @bc-openai
- [更新日志] #65135 统一各 Codex 客户端的响应请求 ID @anp-oai
- [更新日志] #65140 为已注册的环境 ID 添加会话范围内的别名 @anp-oai
- [更新日志] #65142 在 codex doctor 中报告工作负载身份验证状态 @ALVINF-OAI
- [更新日志] #65145 显示工作负载身份登录期间的 TLS 失败信息 @ALVINF-OAI

## 官方原文

Full Changelog: rust-v0.174.0...rust-v0.175.0

- [New Features] Run Cloud tasks from scripts with codex exec --cloud , resume existing Cloud threads, and stream results as JSON. ( #65586 )

- [New Features] /diff now shows staged, unstaged, and untracked changes across the entire worktree, even from a subdirectory. ( #65094 , #65211 )

- [New Features] Set tui.max_conversation_width in config.toml to limit the width of conversations and the prompt box on wide terminals. ( #65216 )

- [New Features] Configure Unicode keyboard shortcuts and explore modifier combinations and action labels in the shortcut guide. ( #65112 , #65176 )

- [New Features] View rate limits reported by custom model providers in /status . ( #65091 )

- [New Features] Agent Plugins can now declare hooks in plugin.json using the existing hook approval flow. ( #65316 )

- [Bug Fixes] Keep the TUI responsive while loading image previews or pasting images from the Windows clipboard in WSL. ( #65079 , #65083 , #65362 )

- [Bug Fixes] Restore Ctrl+C and Ctrl+D on non-ASCII keyboard layouts in supported terminals. ( #65162 )

- [Bug Fixes] Preserve directories supplied with --add-dir when starting local conversations and respect workspace changes made by other clients. ( #65084 , #65087 )

- [Bug Fixes] Keep --approve-for-me from carrying over to later conversations opened with /new or /resume . ( #65563 )

- [Bug Fixes] Allow local codex exec runs on Unix to be interrupted even when an output pipe is blocked. ( #65099 )

- [Bug Fixes] Refresh terminal colors when switching themes, regaining focus, or returning from an external editor. ( #65221 , #65238 )

- [Documentation] Document streaming assistant text and reading provider-specific spending limits through the app-server API. ( #65167 , #65193 )

- [Documentation] Explain how to select WebSocket transport for SSH tunnels on networks that block HTTP CONNECT . ( #65212 )

- [Chores] Deprecated -c and --config and restricted them to legacy configuration keys. Use dedicated flags or config.toml for other settings. ( #65357 )

- [Chores] Removed the legacy codex cloud and codex apply commands. Use codex exec --cloud for non-interactive Cloud runs. ( #65173 , #65586 )

- [Changelog] #65066 Validate config server policy before replacing login credentials @vishnu-oai

- [Changelog] #65067 Trace per-step preparation for each tool contributor @wiltzius-openai

- [Changelog] #65069 Reduce repeated work in filesystem sandbox path checks @dkovalenko-oai

- [Changelog] #65070 Allow OTLP HTTP exports to approved destinations @karlr-openai

- [Changelog] #65071 Allow larger text entries in Guardian context budgets @felixxia-oai

- [Changelog] #65076 Require V3 workers to report results with send_message @jif-oai

- [Changelog] #65077 Run patch hooks for intercepted apply_patch commands @Aismit

- [Changelog] #65079 Load TUI image previews in the background and downscale large JPEGs @fcoury-oai

- [Changelog] #65083 Keep the TUI responsive during WSL image paste @fcoury-oai

- [Changelog] #65084 Preserve the thread's selected workspace when the TUI starts a turn @etraut-openai

- [Changelog] #65086 Fix granular approval defaults at projectless TUI startup @etraut-openai

- [Changelog] #65087 Preserve --add-dir when starting local TUI threads @etraut-openai

- [Changelog] #65091 Show custom provider rate limits in /status @etraut-openai

- [Changelog] #65092 Use model-specific speeds for /model --speed @etraut-openai

- [Changelog] #65093 Fix Codex keyboard input when launching from a piped installer @etraut-openai

- [Changelog] #65094 Make /diff worktree-wide from subdirectories @etraut-openai

- [Changelog] #65099 Make local codex exec interruptible when output blocks @etraut-openai

- [Changelog] #65101 Overlap remote MCP config reads with capability discovery @bromano-oai

- [Changelog] #65103 Support --search with the shared background server @etraut-openai

- [Changelog] #65105 Link startup prewarm to the first turn's OpenTelemetry trace @wiltzius-openai

- [Changelog] #65106 Share runtime registration across app-server startup clients @iceweasel-oai

- [Changelog] #65107 Share composer copy handling across keyboard and mouse input @fcoury-oai

- [Changelog] #65108 Keep TUI background work tied to its originating app server @bc-openai

- [Changelog] #65109 Stabilize the TUI worktree test during fork startup @dylan-hurd-oai

- [Changelog] #65110 Count remote model catalog ETag hint outcomes @aakash-oai

- [Changelog] #65111 Pass the last inherited turn ID when creating a fork @owenlin0

- [Changelog] #65112 Show modifier layers and action labels in the TUI shortcut guide @bc-openai

- [Changelog] #65113 Wait for reader cancellation in the RPC delay test @owenlin0

- [Changelog] #65114 Treat Noise relay handshake failures as retryable disconnects @kchainani-oai

- [Changelog] #65115 Add a multiplexed stdio transport to the exec server @hesham-oai

- [Changelog] #65117 Preserve primary authentication for OAuth gateways @shuo-openai

- [Changelog] #65118 Include the host subagent roster in initial environment context @wemmanuel-oai

- [Changelog] #65119 Require a local runtime for MCP HTTP headers helpers @ostrowr

- [Changelog] #65120 Record why MCP runtimes refresh @won-openai

- [Changelog] #65123 Measure model catalog lookups and HTTP GET attempts @aakash-oai

- [Changelog] #65126 Show task-opening progress inline in the Codex TUI @imac-oai

- [Changelog] #65127 Avoid stale GitHub release asset redirects @imac-oai

- [Changelog] #65128 Preserve active input context order during compaction @dylan-hurd-oai

- [Changelog] #65130 List account skills and Cloud-compatible plugin installations @bc-openai

- [Changelog] #65134 Centralize CLI config flag expansion @bc-openai

- [Changelog] #65135 Standardize response request IDs across Codex clients @anp-oai

- [Changelog] #65140 Add session-scoped aliases for registered environment IDs @anp-oai

- [Changelog] #65142 Report workload identity authentication in codex doctor @ALVINF-OAI

- [Changelog] #65145 Surface TLS failures during workload identity sign-in @ALVINF-OAI
