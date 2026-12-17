# v2.39.0 — 对话分支、个人 Gemini API 密钥、重新设计的侧边栏以及整合的权限预设 `v2.39.0`

- **原文标题**：v2.39.0 — Conversation forking, personal Gemini API keys, redesigned sidebar, and consolidated permissions
- **分类**：Gemini
- **产品**：Antigravity Desktop
- **来源**：Antigravity Desktop Changelog
- **重要度**：重大更新 (major)
- **发布时间**：2026-12-08T09:00:00+08:00
- **标签**：官方更新, 新版本, 新模型, MCP
- **官方链接**：https://antigravity.google/releases?tab=hub&version=2.39.0

## 中文摘要

此版本引入了本地对话分支、个人 Gemini API 密钥支持、重新设计的左侧边栏、设置搜索以及整合后的“请求审核”权限预设。此外，还新增了远程对话桌面工具、Agent Plugins 1.1.0 支持、内置浏览器的“保存图片”功能、OpenTelemetry 导出以及企业 MCP Store 允许列表，并……

## 完整更新要点

- [改进] 为本地桌面对话启用对话分支功能。在任意已完成的对话轮次中打开“创建对话分支”，或从对话标题栏或左侧边栏菜单中选择“创建分支”，即可选择“在当前文件夹中创建分支”或“在新 Git Worktree 中创建分支”（适用于 Git 仓库）。通过“分支来源”横幅，可返回原始对话或与原始对话并排比较。
- [改进] 支持个人 Google 账号在“设置 > 模型 > API 密钥”中使用个人 Gemini API 密钥。重新启动应用后，本地对话和提交消息生成即可直接通过 Gemini Developer API 处理。
- [改进] 将“默认”和“请求审核”权限预设整合为一个默认的“请求审核”预设，与 Auto 和 Turbo 并列。该预设会在终端沙箱可用时在其中运行命令，并在敏感操作前请求确认；如果沙箱不可用，则会在每条命令执行前请求确认。
- [改进] 默认启用重新设计的左侧边栏，按状态对对话分组，提供用于存放固定工作区和对话的“已固定”区域，以及统一的“自定义侧边栏”菜单，用于设置筛选、排序（包括手动排序）和显示选项。
- [改进] 在设置侧边栏、统一搜索以及命令面板的独立“设置”类别中启用设置搜索。可通过 Option+Cmd+,（macOS）或 Ctrl+Alt+,（Windows 和 Linux）直接打开命令面板中的该类别，按标签、描述、选项或关键词搜索设置，并直接跳转至匹配项。
- [改进] 桌面应用现已支持 Agent Plugins 1.1.0，包括可移植的 hooks.json 钩子和 1.1.0 MCP 服务器定义。
- [改进] 在消息框的斜杠命令菜单中新增 /feedback 命令，无需向代理发送消息即可直接打开反馈对话框。
- [改进] 为远程对话启用对话菜单中的“移至项目”和侧边栏拖放功能，可将对话移至其他云项目、创建新项目或将其恢复为独立对话。
- [改进] 在桌面应用中为远程对话启用实时浏览器预览、交互式终端、远程 swarm 的 Swarm 面板以及本地技能上传功能。
- [改进] 支持对整页 HTML 制品中选定的文本发表评论，并可对 HTML 制品和虚拟文件标签页中的选定文本使用“添加到聊天”。
- [改进] 将内置浏览器、内置浏览器代理和浏览器元素选择器扩展至符合条件的 Google Workspace 商业版套餐，并在遵循组织 MCP 管控策略的前提下，为所有 Gemini Enterprise 和 Pay As You Go 套餐启用 MCP Apps。
- [改进] 在个人账号上，为官方 Google Workspace Marketplace 插件（Gmail、Google Calendar、Google Drive、Google Docs、Google Sheets 和 Google Slides）启用固定版本的可信 CLI 二进制文件和细粒度操作权限，减少只读操作的提示，并将草稿、发送、写入和删除操作的审批分开。
- [改进] 在内置浏览器的右键菜单中新增“保存图片”，右键点击图片并选择该选项，即可将图片直接保存到配置的下载文件夹。
- [改进] 更新集成终端标签页和窗格标题栏，实时显示运行中程序设置的标题，而不再始终显示可执行文件名。
- [改进] 将重新设计的侧边栏中的插件条目移至可折叠的“插件”区域，不再占用顶部固定导航栏的空间。
- [改进] 更新本地自动化：点击“立即运行”后，“上次运行”列和运行列表会立即显示“正在启动”状态及加载动画，直至新运行记录生成。
- [改进] 支持通过环境变量启用向自有收集器导出 OpenTelemetry 追踪和日志，让组织能够了解令牌用量、延迟和错误情况。
- [改进] 更新 MCP Store 以遵循企业管理员允许列表：隐藏未经批准的公共服务器、应用管理员覆盖设置，并列出组织自定义的 MCP 服务器。
- [改进] 对于管理员策略允许 Auto 或 Turbo 权限的企业组织，全新安装 Antigravity 时默认启用 Auto 模式。
- [改进] 更新首次使用流程以及“设置 > 账号”中的 Google Workspace 许可卡片标题，显示为套餐等级名称，后接组织名称。
- [改进] 在预付费额度耗尽和超额计费已禁用的横幅中添加了“了解详情”链接，并为 Google Workspace 用户添加了“获取更多使用权限”按钮。
- [改进] 更新了 Gemini API 密钥的错误处理方式，使 Antigravity 直接显示 API 错误消息，而不是显示通用错误或提示用户升级账户、登录。
- [改进] 在 Marketplace 中添加了合作伙伴插件 PolicyMate，并将 InVideo 插件更新为托管的 MCP 服务器，无需本地安装。
- [修复] 修复了 Windows 使用 macOS 风格应用图标、而非适配各显示缩放比例的 Windows 图标的问题，并确保关闭“在后台运行”后系统托盘图标仍然可见。
- [修复] 修复了 Windows 和 macOS 上的登录及后端请求忽略操作系统代理设置，导致未设置代理环境变量时请求超时的问题。
- [修复] 修复了访问受限错误页面可能使用户陷入反复重新加载的问题：新增“退出登录”按钮，并使“重新加载”刷新整个应用。
- [修复] 修复了达到滚动 5 小时用量上限时，显示订阅升级提示而非 5 小时限额重置提示的问题。
- [修复] 修复了在设置页面之间切换时保留上一页面滚动位置、而非从所选页面顶部开始的问题。
- [修复] 修复了在消息框中跨提及标签选中文本后按左或右方向键，光标跳至标签旁边而非选区边缘的问题。
- [修复] 修复了对仍在发送的消息选择“撤销”时可能触发回退失败的问题；现在该选项会保持禁用，直到消息得到确认。
- [修复] 修复了在侧边栏覆盖层打开或侧边栏最大化时插入的旁支提问引用，可能在关闭或还原侧边栏时丢失的问题。
- [修复] 修复了带空行的 Markdown 列表中，进行中任务的复选框显示为纯文本而非复选框的问题。
- [修复] 修复了嵌入式 HTML 小组件和 HTML 制品预览使用系统字体，而非匹配“外观”中所选字体的问题。
- [修复] 修复了在 Windows 的设置中复制技能文件路径时丢失盘符的问题。
- [修复] 修复了在响应麦克风权限提示前取消听写，或在麦克风仍在启动时发送消息，可能导致麦克风保持开启的问题；同时修复了在消息框外按 Ctrl+M 可能启动录音的问题。
- [修复] 修复了在 Live Voice 通话期间退出登录或切换账户，可能导致麦克风和语音会话继续在后台运行的问题。
- [修复] 修复了 Live Voice 通话在切换蓝牙麦克风时可能卡住、开始时扬声器无声音，以及被打断时转录文本可能从单词中间截断的问题。
- [修复] 修复了用户或项目的工具调用前钩子执行失败时，导致匹配的工具调用中止，而非记录错误并允许工具运行的问题。
- [修复] 修复了磁盘空间耗尽时，应用可能因写入日志而中止，或在保存的对话记录中留下损坏的不完整条目的问题。
- [修复] 修复了本地对话存储中单个空文件或损坏文件可能导致该目录下其他项目无法加载的问题。
- [修复] 修复了重试启动失败的对话时，该对话可能从侧边栏和搜索结果中持续隐藏，直到重启 Antigravity 才恢复的问题。
- [修复] 修复了在侧边栏中按住 Cmd 或 Ctrl 时，1-9 快速切换标记偏移到每行状态列左侧的问题。
- [修复] 修复了“自定义侧边栏”菜单中的“自动固定”信息提示框偏离图标，而非紧贴图标上方显示的问题。
- [修复] 修复了在使用从右到左布局语言的 Windows 系统，以及窗口按钮左对齐的 Linux 桌面环境中，重新设计的标题栏可能与原生窗口控件重叠的问题。

## 官方原文

This release introduces local conversation forking, personal Gemini API key support, a redesigned left sidebar, Settings Search, and a consolidated Request Review permission preset. It also adds desktop tools for remote conversations, Agent Plugins 1.1.0 support, built-in browser Save Image, OpenTelemetry export, and enterprise MCP Store allowlists, and includes 23 improvements and 21 fixes.

- [Improvements] Enabled conversation forking for local desktop conversations. Open Fork Conversation on any completed turn, or select Fork from the conversation header or left sidebar menu, to choose Fork in Current Folder or Fork in New Git Worktree (for Git repositories), with a Forked from banner to return to or compare side by side with the original conversation.

- [Improvements] Enabled personal Gemini API keys in Settings under Models > API Keys on personal Google Accounts, letting you route local conversations and commit message generation directly through the Gemini Developer API after relaunching the app.

- [Improvements] Consolidated the Default and Request Review permission presets into a single default Request Review preset alongside Auto and Turbo, running commands inside the terminal sandbox when available and asking before sensitive operations (or before every command when the sandbox is unavailable).

- [Improvements] Enabled the redesigned left sidebar with status-based conversation grouping by default, a Pinned section for pinned workspaces and conversations, and a unified Customize Sidebar menu for filtering, sorting (including Manual Order), and display options.

- [Improvements] Enabled Settings Search across the Settings sidebar, Unified Search, and a dedicated Settings category in the command palette (opened directly with Option+Cmd+, on macOS or Ctrl+Alt+, on Windows and Linux), letting you search settings by label, description, option, or keyword and jump straight to the matching row.

- [Improvements] Enabled Agent Plugins 1.1.0 support in the desktop app, including portable hooks.json hooks and 1.1.0 MCP server definitions.

- [Improvements] Added the /feedback slash command to the message box slash menu so you can open the feedback dialog directly without sending a message to the agent.

- [Improvements] Enabled Move to Project in the conversation menu and sidebar drag-and-drop for remote conversations so you can move them across cloud projects, create a new project, or return them to standalone.

- [Improvements] Enabled live browser preview, an interactive terminal, the Swarm panel for remote swarms, and local skill upload for remote conversations in the desktop app.

- [Improvements] Enabled commenting on selected text inside full-page HTML artifacts and using Add to Chat on text selections in HTML artifacts and virtual file tabs.

- [Improvements] Expanded the built-in browser, built-in browser agent, and browser element picker to eligible Google Workspace business plans, and enabled MCP Apps across all Gemini Enterprise and Pay As You Go plans subject to organization MCP controls.

- [Improvements] Enabled pinned trusted CLI binaries and granular action permissions for the official Google Workspace Marketplace plugins (Gmail, Google Calendar, Google Drive, Google Docs, Google Sheets, and Google Slides) on personal accounts, reducing prompts for read-only actions while separating draft, send, write, and delete approvals.

- [Improvements] Added Save Image to the built-in browser context menu so you can right-click an image and select Save Image to save it directly to your configured download folder.

- [Improvements] Updated integrated terminal tabs and pane headers to display live titles set by running programs instead of staying on the executable name.

- [Improvements] Moved plugin entries in the redesigned sidebar into a collapsible Plugins section instead of taking up space in the fixed top navigation header.

- [Improvements] Updated local automations so clicking Run now immediately displays a Starting status with a spinner in the Last run column and runs list until the new run is recorded.

- [Improvements] Added support for exporting OpenTelemetry traces and logs to your own collector when enabled using environment variables, giving organizations visibility into token usage, latency, and errors.

- [Improvements] Updated the MCP Store to respect enterprise admin allowlists by hiding unapproved public servers, applying admin overrides, and listing custom organization MCP servers.

- [Improvements] Enabled Auto mode by default on fresh Antigravity installations in enterprise organizations whose admin policy allows Auto or Turbo permissions.

- [Improvements] Updated Google Workspace license cards during onboarding and in Settings under Account to be titled with your tier name followed by your organization's name.

- [Improvements] Added a Learn more link to prepaid credit exhaustion and disabled overage billing banners, and added a Get more access button for Google Workspace users.

- [Improvements] Updated Gemini API key error handling so Antigravity displays API error messages directly instead of showing generic errors or account upgrade and sign-in prompts.

- [Improvements] Added the PolicyMate partner plugin to the Marketplace, and updated the InVideo plugin to run as a hosted MCP server with no local installation required.

- [Fixes] Fixed an issue where Windows used the macOS-style app icon instead of a Windows icon sized for each display scale, and kept the system tray icon visible when Run in background was turned off.

- [Fixes] Fixed an issue where sign-in and backend requests on Windows and macOS ignored OS system proxy settings and timed out unless proxy environment variables were set.

- [Fixes] Fixed an issue where the access-restricted error screen could trap you in a reload loop by adding a Sign Out button and making Reload refresh the full app.

- [Fixes] Fixed an issue where hitting your rolling 5-hour usage limit displayed a subscription upgrade prompt instead of 5-hour limit reset messaging.

- [Fixes] Fixed an issue where switching between Settings screens preserved the previous scroll position instead of starting at the top of the selected screen.

- [Fixes] Fixed an issue where pressing Left or Right Arrow after selecting across a mention chip in the message box snapped the cursor beside the chip instead of the edge of the selection.

- [Fixes] Fixed an issue where selecting Undo on a message that was still being sent could trigger a failed revert instead of staying disabled until the message was confirmed.

- [Fixes] Fixed an issue where side-question quotes inserted while a side panel overlay or maximized side panel was open could be lost when closing or unmaximizing the panel.

- [Fixes] Fixed an issue where in-progress task checkboxes inside spaced Markdown lists rendered as plain text instead of checkboxes.

- [Fixes] Fixed an issue where embedded HTML widgets and HTML artifact previews fell back to system fonts instead of matching your chosen Appearance typeface.

- [Fixes] Fixed an issue where copying a skill file path in Settings on Windows dropped the drive letter.

- [Fixes] Fixed an issue where canceling dictation before the microphone permission prompt was answered, or sending a message while the microphone was still starting, could leave the microphone active, and where pressing Ctrl+M outside the message box could start recording.

- [Fixes] Fixed an issue where signing out or switching accounts during an active Live Voice call could leave the microphone and voice session running in the background.

- [Fixes] Fixed an issue where Live Voice calls could stall when switching Bluetooth microphones, start without speaker audio, or cut transcripts mid-word on interruption.

- [Fixes] Fixed an issue where a failing user or project pre-tool hook aborted matching tool calls instead of logging the error and allowing the tool to run.

- [Fixes] Fixed an issue where running out of disk space…
