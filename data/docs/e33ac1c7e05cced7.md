# Codex CLI 版本：0.173.0 `v0.173.0`

- **原文标题**：Codex CLI Release: 0.173.0
- **分类**：OpenAI
- **产品**：Codex CLI
- **来源**：OpenAI Codex CLI Releases
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-02T08:00:00+08:00
- **标签**：CLI, 新版本, MCP, Agent
- **官方链接**：https://developers.openai.com/codex/changelog/#github-release-465721177

## 中文摘要

完整更新日志：rust-v0.172.0...rust-v0.173.0

## 完整更新要点

- [新特性] 自定义状态行可以将项目左对齐、居中、右对齐，或使其均匀分布在终端宽度内。( #62569 , #62637 )
- [新特性] 终端 Markdown 现在支持渲染 Mermaid 流程图箭头上的多行标签、行间公式中带标签的下花括号，以及单个字符上的 \widetilde。( #62550 , #62554 , #62577 )
- [新特性] Codex 默认共享 MCP 连接，并支持要求将 initialize 作为首个请求的旧版本地服务器。( #62552 )
- [新特性] 受支持的同步命令钩子和 MCP 工具钩子可将 onFailure 设为 block。这样，PreToolUse 检查失败时将阻止工具运行。( #62831 )
- [新特性] 管理员可在受管的 requirements.toml 或本地 MDM 策略中设置 features.daemon_updates = false，同时阻止计划内和手动的守护进程更新。( #62690 )
- [新特性] 省略 config_server.oauth 时，Codex 会自动发现配置服务器发布的 OAuth 端点。( #62824 )
- [修复] 磁盘上的文件发生更改时，已打开的侧边栏预览会刷新，即使编辑器在保存时替换了文件也是如此。( #62583 )
- [修复] 粘贴图片路径时会创建私有副本，因此即使在发送前移动或删除原文件，附件仍然可用。( #62687 )
- [修复] 其他客户端进行更改时，Agents 概览会刷新 Cloud 线程的名称、状态和未读指示。( #62858 )
- [修复] 任务提及选择器现在会对显示的标题进行模糊匹配，并在结果中保留最近的线程。( #62691 )
- [修复] 重新加载配置、登录或退出登录时，运行中的线程会采用更新后的审批要求和 Guardian 策略。( #62585 , #62614 )
- [修复] 即使上传停滞或失败，Codex 也能报告服务器拒绝 WebSocket 请求的原因，包括请求过大的情况。( #62749 , #62771 )
- [文档] TUI 样式指南说明了如何将键盘快捷键与其操作配对，并设置样式提示，例如 esc close。( #62560 )
- [杂项] 缩小 npm 包体积，减少安装或更新 Codex 时的下载量。( #62643 )
- [更新日志] #62525 复用已解析的内置模型目录 @jif-oai
- [更新日志] #62532 避免克隆 PostToolUse 钩子负载 @jif-oai
- [更新日志] #62534 添加内置命名空间指引和预算工具描述前缀 @tz-openai
- [更新日志] #62537 因代理邮箱消息而唤醒时遵守 app-server 轮次准入规则 @jif-oai
- [更新日志] #62540 在扩展轮次上下文中借用用户输入 @jif-oai
- [更新日志] #62547 防止远程 app-server 关闭时因队列已满而挂起 @jif-oai
- [更新日志] #62550 渲染 Mermaid 流程图边上的多行标签 @etraut-openai
- [更新日志] #62552 默认启用 MCP 连接共享 @charliemarsh-oai
- [更新日志] #62554 在终端 Markdown 数学公式中渲染 \widetilde @etraut-openai
- [更新日志] #62557 在并发的 unified exec 更新期间保留进程状态 @jif-oai
- [更新日志] #62558 在 rusty_v8 构建中为 mksnapshot 准备 ICU 数据 @charliemarsh-oai
- [更新日志] #62559 在入账前拒绝会导致溢出的 rollout 预算扣费 @tz-openai
- [更新日志] #62560 记录如何渲染 TUI 快捷键标签 @fcoury-oai
- [更新日志] #62564 修复核心集成测试中的时序竞争 @dylan-hurd-oai
- [更新日志] #62566 移除 OTLP 标头辅助函数超时测试中的实时等待 @dylan-hurd-oai
- [更新日志] #62567 为子代理生命周期添加 OpenTelemetry 支持 @bryanashley
- [更新日志] #62568 将受管凭据加载的 future 装箱 @charliemarsh-oai
- [更新日志] #62569 为自定义状态行添加对齐方式 @joesavona
- [更新日志] #62571 为服务探测保持异步 Guardian 评分处于启用状态 @jif-oai
- [更新日志] #62573 对云端线程标签使用云朵表情符号 @bc-openai
- [更新日志] #62577 在 TUI 行间公式中渲染 LaTeX 下花括号 @etraut-openai
- [更新日志] #62582 即使出现无关的挂载警告，也允许 macOS 安装程序清理 @etraut-openai
- [更新日志] #62583 文件更改时刷新已打开的侧边栏文件预览 @fcoury-oai
- [更新日志] #62585 对运行中的线程执行刷新后的 Guardian 策略 @ioanbudea-OAI
- [更新日志] #62587 集中处理配置诊断的模式选择 @charliemarsh-oai
- [更新日志] #62588 支持为 Guardian 使用主机选定的推理提供商 @XMLIU-oai
- [更新日志] #62589 从请求和 rollout 中移除累积 MCP 归因信息 @owenlin0
- [更新日志] #62593 说明 Windows 沙箱登录策略失败的原因 @zm-oai
- [更新日志] #62599 通过 stdio 流式传输 app-server fs/readFile 响应 @charliemarsh-oai
- [更新日志] #62601 对 exec-server 的瞬时连接失败进行重试 @richardopenai
- [更新日志] #62602 交付轮次输入时应用额外上下文 @dylan-hurd-oai
- [更新日志] #62604 在 CodexThread 上公开当前轮次的准入状态 @keitht-openai
- [更新日志] #62607 通过显式指定 Guardian 提供方启用 Guardian V2 评分 @XMLIU-oai
- [更新日志] #62609 在线程恢复时对 app-server 请求重放施加背压 @ztanner-oai
- [更新日志] #62610 安装状态变化后刷新插件推荐 @zamoshchin-openai
- [更新日志] #62614 配置重新加载及账户变更时刷新 Guardian 策略 @rreichel3-oai
- [更新日志] #62615 将内存中的执行策略规则拆分到独立的 crate @charliemarsh-oai
- [更新日志] #62621 在各个核算路径中处理 rollout 预算决策 @tz-openai
- [更新日志] #62624 在 TUI 中共享斜杠命令的参数范围映射 @imac-oai
- [更新日志] #62627 在后台重试 Guardian 模型发现 @XMLIU-oai
- [更新日志] #62633 集中分配线程上下文 ID @euroelessar
- [更新日志] #62635 在 ThreadContextIds 中集中处理请求 ID 和前缀 ID @euroelessar
- [更新日志] #62636 减少列出线程时的 rollout 扫描开销 @dkovalenko-oai
- [更新日志] #62637 为状态栏行添加居中和末端对齐方式 @joesavona
- [更新日志] #62639 在保留的最终回答之后延迟处理仅入队邮件 @pash-openai
- [更新日志] #62640 跨轮次复用执行器的 Discovery V2 清单 @TAFOYA-OAI

## 官方原文

Full Changelog: rust-v0.172.0...rust-v0.173.0

- [New Features] Custom status lines can align items left, center, or right, or spread them across the terminal width. ( #62569 , #62637 )

- [New Features] Terminal Markdown now renders multiline labels on Mermaid flowchart arrows, labeled underbraces in display equations, and \widetilde over a single character. ( #62550 , #62554 , #62577 )

- [New Features] Codex shares MCP connections by default and supports older local servers that require initialize as their first request. ( #62552 )

- [New Features] Supported synchronous command and MCP tool hooks can set onFailure to block . A failed PreToolUse check then prevents the tool from running. ( #62831 )

- [New Features] Administrators can block both scheduled and manual daemon updates by setting features.daemon_updates = false in managed requirements.toml or local MDM policy. ( #62690 )

- [New Features] Codex automatically discovers OAuth endpoints published by a config server when config_server.oauth is omitted. ( #62824 )

- [Bug Fixes] Open sidebar previews refresh when files change on disk, even when an editor replaces the file on save. ( #62583 )

- [Bug Fixes] Pasting an image path creates a private copy, so the attachment survives moving or deleting the original before sending. ( #62687 )

- [Bug Fixes] The Agents overview refreshes Cloud thread names, status, and unread indicators when another client makes changes. ( #62858 )

- [Bug Fixes] The task mention picker now fuzzy-matches the titles you see and keeps recent threads in the results. ( #62691 )

- [Bug Fixes] Running threads pick up updated approval requirements and Guardian policies when you reload configuration, sign in, or sign out. ( #62585 , #62614 )

- [Bug Fixes] Codex can report why the server rejected a WebSocket request, including when it was too large, even if the upload stalls or fails. ( #62749 , #62771 )

- [Documentation] The TUI style guide shows how to pair a keyboard shortcut with its action and style hints such as esc close . ( #62560 )

- [Chores] Smaller npm packages reduce the download size when installing or updating Codex. ( #62643 )

- [Changelog] #62525 Reuse the parsed bundled model catalog @jif-oai

- [Changelog] #62532 Avoid cloning the PostToolUse hook payload @jif-oai

- [Changelog] #62534 Add built-in namespace guidance and budget tool description prefixes @tz-openai

- [Changelog] #62537 Respect app-server turn admission for agent mailbox wakes @jif-oai

- [Changelog] #62540 Borrow user input in extension turn contexts @jif-oai

- [Changelog] #62547 Prevent remote app-server shutdown from hanging on a full queue @jif-oai

- [Changelog] #62550 Render multiline Mermaid flowchart edge labels @etraut-openai

- [Changelog] #62552 Enable MCP connection sharing by default @charliemarsh-oai

- [Changelog] #62554 Render \widetilde in terminal Markdown math @etraut-openai

- [Changelog] #62557 Preserve process state across concurrent unified exec updates @jif-oai

- [Changelog] #62558 Stage ICU data for mksnapshot in rusty_v8 builds @charliemarsh-oai

- [Changelog] #62559 Reject overflowing rollout budget charges before posting @tz-openai

- [Changelog] #62560 Document how to render TUI shortcut labels @fcoury-oai

- [Changelog] #62564 Fix timing races in core integration tests @dylan-hurd-oai

- [Changelog] #62566 Remove the real-time wait from the OTLP headers helper timeout test @dylan-hurd-oai

- [Changelog] #62567 Add OpenTelemetry for subagent lifecycles @bryanashley

- [Changelog] #62568 Box the managed credential loading future @charliemarsh-oai

- [Changelog] #62569 Add justification to custom statusline rows @joesavona

- [Changelog] #62571 Keep async Guardian scoring active for serving probes @jif-oai

- [Changelog] #62573 Use the cloud emoji for cloud thread labels @bc-openai

- [Changelog] #62577 Render LaTeX underbraces in TUI display math @etraut-openai

- [Changelog] #62582 Allow macOS installer cleanup despite unrelated mount warnings @etraut-openai

- [Changelog] #62583 Refresh open sidebar file previews when files change @fcoury-oai

- [Changelog] #62585 Enforce refreshed Guardian policy on running threads @ioanbudea-OAI

- [Changelog] #62587 Centralize schema selection for config diagnostics @charliemarsh-oai

- [Changelog] #62588 Support a host-selected inference provider for Guardian @XMLIU-oai

- [Changelog] #62589 Remove cumulative MCP attribution from requests and rollouts @owenlin0

- [Changelog] #62593 Explain Windows sandbox logon policy failures @zm-oai

- [Changelog] #62599 Stream app-server fs/readFile responses over stdio @charliemarsh-oai

- [Changelog] #62601 Retry transient exec-server connection failures @richardopenai

- [Changelog] #62602 Apply additional context when turn input is delivered @dylan-hurd-oai

- [Changelog] #62604 Expose current turn admission state on CodexThread @keitht-openai

- [Changelog] #62607 Enable Guardian V2 scoring with an explicit Guardian provider @XMLIU-oai

- [Changelog] #62609 Apply backpressure to app-server request replay on thread resume @ztanner-oai

- [Changelog] #62610 Refresh plugin recommendations after installed state changes @zamoshchin-openai

- [Changelog] #62614 Refresh Guardian policy on config reload and account changes @rreichel3-oai

- [Changelog] #62615 Split in-memory execution policy rules into a separate crate @charliemarsh-oai

- [Changelog] #62621 Handle rollout budget decisions in each accounting path @tz-openai

- [Changelog] #62624 Share slash command argument range mapping in the TUI @imac-oai

- [Changelog] #62627 Retry Guardian model discovery in the background @XMLIU-oai

- [Changelog] #62633 Centralize thread context ID allocation @euroelessar

- [Changelog] #62635 Centralize request and prefix ID handling in ThreadContextIds @euroelessar

- [Changelog] #62636 Reduce rollout scanning overhead when listing threads @dkovalenko-oai

- [Changelog] #62637 Add center and end alignment to status line rows @joesavona

- [Changelog] #62639 Defer queue-only mail after a retained final answer @pash-openai

- [Changelog] #62640 Reuse executor Discovery V2 inventories across turns @TAFOYA-OAI
