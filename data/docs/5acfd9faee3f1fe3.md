# 1.5.32 `v1.5.32`

- **原文标题**：1.5.32
- **分类**：Gemini
- **产品**：Antigravity CLI
- **来源**：Antigravity CLI Releases
- **重要度**：常规动态 (minor)
- **发布时间**：2026-12-16T14:48:49+08:00
- **标签**：CLI, 新版本, 新模型, MCP
- **官方链接**：https://github.com/google-antigravity/antigravity-cli/releases/tag/1.5.32

## 中文摘要

新增支持通过 MDM 部署的 admin_settings.json 文件，对没有 Gemini Enterprise 云端管理员控制功能的组织强制实施智能体、浏览器、MCP 和功能治理（agentControls、browserControls、mcpControls 和 featureControls）；适用时以云端管理员控制策略为准。

## 完整更新要点

- 新增支持通过 MDM 部署的 admin_settings.json 文件，对没有 Gemini Enterprise 云端管理员控制功能的组织强制实施智能体、浏览器、MCP 和功能治理（agentControls、browserControls、mcpControls 和 featureControls）；适用时以云端管理员控制策略为准。
- 调整了进行中的 Remote Control WebRTC 会话，强制实施 2 分钟的失联宽限期（计入操作系统休眠时间）：在信令、策略或配置刷新短暂中断时保持现有会话，同时在检查恢复前阻止新的传入握手，并在持续中断后关闭会话。
- 调整了 Esc 的处理逻辑：按下 Esc 时，先退出 ! shell 模式或当前聚焦的活动项，再中断正在执行的轮次。
- 改进了账户资格被拒时的提示，直接显示服务器消息，不再显示原始前缀 Eligibility check failed: PERMISSION_DENIED (code 403):；对于被拒绝的权限范围或没有补救链接的账户级权限拒绝，追加提示 "Run /logout to sign in with another account."。
- 改进了对话摘要的持久化：启动时从 SQLite 加载摘要，定期及关闭时将摘要写入旧版摘要文件，而不再在智能体运行期间每秒重写该文件。
- 改进了媒体附件处理：将保存的用户媒体作为产物存储，不再在对话历史中保留内联副本；将文件读取和 MIME 类型过滤推迟到请求发送时，使不受支持的附件在会话中切换模型后仍被保留；并按从新到旧的顺序处理内联媒体，将超出每次请求 24 MiB 限制的较旧附件降级为包含源路径的文本描述。
- 改进了 run_command 输出流的内存使用：将缓冲区到字符串的复制推迟到每次节流刷新时，并在输出发布或停止后释放缓冲内容。
- 改进了子智能体的显示和审批安全性：复用的子智能体开始新轮次时重置计时器并清除过期的已停止状态；在 send_message 摘要中隐藏原始 UUID 收件人；在子智能体详情视图中待审批项切换时重置选择，并短暂延迟后再接受输入。
- 改进了权限提示中的通配符检查：将所有 regex: 命令允许规则视为通配符，并在禁止宽泛授权时识别更多 POSIX、Windows 和 URI 格式的文件系统根路径写法。
- 改进了“始终允许”命令规则建议：规范化 Windows 启动程序扩展名（.exe、.cmd、.bat、.com），并在反斜杠转义的命令名与 Windows 反斜杠路径之间采用更严格的策略。
- 改进了本地和 Remote Control RPC 输入验证，拒绝格式错误的对话及消息 ID、包含多个路径段的自定义文件名，以及以 - 开头或包含 NUL 字节的分支名。
- 改进了主机上的 Remote Control 点对点 WebRTC 安全性，对 sha-256 DTLS 指纹强制执行严格的 SDP 解析。
- 改进了本地服务器配置：移除捆绑的自签名 localhost TLS 证书，并停止 CLI 在环回 HTTP 服务器之外默认开启随机端口的本地 HTTPS 监听器。
- 改进了 Remote Control 浏览器视图中的图片附件：将输入框的压缩上限从 1024px 提高到 2000px（原始大小 3.75 MiB），对已在限制内的 PNG 跳过重新编码，并在 PNG 转码为 JPEG 后更新 MIME 类型。
- 修复了 /logout 登出后仍有智能体轮次和后台任务运行的问题，现在会清除排队的输入并取消这些任务。
- 修复了进行中的 /btw 旁问在上下文切换后仍保持活动的问题：切换对话时会取消并关闭旁问；执行 /logout 或切换账户时会取消旁问并清除旁问历史。
- 修复了 -i / --prompt-interactive 在登录、设置验证、引导流程、工作区信任确认及恢复的对话加载完成前就发送提示词的问题；现在拒绝信任工作区时会退出，不执行提示词。
- 修复了启动时读取有效的 settings.json 文件会将其重写的问题，保留文件格式、显式设置为默认值的键和未知字段，并避免只读文件报错。
- 修复了保存 settings.json 和 keybindings.json 时将符号链接配置文件替换为普通文件的问题：现在会解析符号链接后执行原子写入，在 macOS 和 Linux 上保留现有文件权限，并拒绝符号链接循环或非普通文件目标。
- 修复了通过 --add-dir 或 /add-dir 添加的额外文件夹因字母排序靠前而取代启动工作目录成为主工作区的问题。
- 修复了 agy remote-control serve 会话中忽略 --add-dir 工作区文件夹的问题，现在会注册有效且去重后的目录，并跳过不存在或非目录的路径。
- 修复了首次获取功能标志失败或离线运行时，默认启用的自定义配置和插件被视为已禁用的问题。现在会回退到内置默认值，并在后续发生临时错误时保留此前加载的标志。
- 修复了 /mcp 为管理员禁用的 MCP 服务器显示 ? 指示符和内联操作的问题。现在此类服务器会以暗色显示，带有 - 指示符和“已被管理员禁用”状态，并隐藏内联操作和退出登录提示。
- 修复了 Windows 上插件安装、升级和卸载因访问被拒绝而失败的问题：更改期间会暂停监视目标插件目录和被替换的插件目录，忽略隐藏的暂存目录，并缩小监视器重新扫描的范围以减少不必要的操作。
- 修复了流式 Markdown 表格在 token 到达时水平抖动的问题。现在会根据已完成的行确定列宽并采用滞后机制，待表格完成后再最终收紧列宽。
- 修复了可点击的 OSC 8 终端超链接在包含非 ASCII 字符、控制字节、空格或 ; 时被截断或泄露原始 URI 文本的问题。现在会对链接目标进行百分号编码，同时保持显示的 URL 不转义。
- 修复了 OSC 9 桌面通知在 tmux 中被拦截的问题。现在会将通知包装在 tmux 直通序列中（tmux 3.3+ 需要设置 allow-passthrough on；3.4+ 的后台窗口需要设置 all），并从标题和通知中移除 C1 控制字符。
- 修复了全屏（altscreen）模式和 /artifact 中因遗漏鼠标释放事件而导致鼠标选择拖动及自动滚动卡住的问题。现在无按键悬停、终端失去焦点或按下 Esc 时会结束活动拖动。
- 修复了显示内联反馈调查横幅时，括号粘贴会丢失文本的问题。现在粘贴会关闭横幅而不提交评分，并将文本插入提示输入框。
- 修复了 /swarm 看板在筛选到帖子可全部显示在屏幕内的成员时重新启用自动跟随的问题。现在按 Esc 清除筛选时会保留滚动位置。
- 修复了 agy acp 忽略 AGY_CLI_AUTO_COMPACT_OVERRIDE 的问题。现在会针对每个会话根据当前模型的上下文窗口解析该设置，同时保留现有检查点设置。
- 修复了 agy acp 中的 session/list 忽略可选 cwd 筛选条件的问题，现在会以 JSON-RPC -32602 拒绝格式错误的参数或非绝对路径，并正确解码百分号编码、Windows 盘符及 UNC/WSL 格式的 file:// 工作区 URI。
- 修复了 /remote-control 和 --remote-control 被管理员阻止时提示“您的账号未启用远程控制。”的问题。现在会提示“组织策略已禁用远程控制。”，包括策略检查失败并默认拒绝的情况。
- 修复了 agy remote-control 对 Application Default Credentials 的处理：现在 start 和 serve 会预先拒绝 AGY_ADC_AUTH，且不会触发服务重启循环；start 和 status 还会输出“Signed in as: ”。
- 修复了 Windows 上后台 agy remote-control 守护进程启动 stdio MCP 服务器、hooks 或 Git 等子进程时，短暂闪现控制台窗口的问题。
- 修复了账号信息查询停滞或取消时，AGY_ADC_AUTH 登录可能挂起的问题。现在会响应调用方的取消操作，并设置 30 秒的兜底超时。
- 修复了 Application Default Credentials（AGY_ADC_AUTH）会话在实时获取默认配置遇到 USER_PROJECT_DENIED、非结构化 HTTP 403 代理拦截、HTTP 407/502/503/504，或网络、TLS 和超时错误时丢失模型目录和功能默认值的问题。现在会回退到内置默认值，同时在遇到身份验证、IAM_PERMISSION_DENIED 和 HTTP 500 错误时仍会快速失败。
- 修复了 Gemini Enterprise 和其他非消费者会话将启动和配额请求发送到消费者端点的问题，避免错误显示 100% 的消费者配额条，以及请求在 VPC Service Controls 边界内被阻止。
- 修复了工作区规则文件（AGENTS.md、GEMINI.md 和 .agents/rules/*.md）通过 @[label](path) 引入工作区外文件的问题。现在会阻止父目录遍历、相对于用户主目录的路径、绝对路径以及指向工作区外的符号链接，同时保持全局规则和受信任的全局插件不变。
- 修复了后台会话搜索索引在每次扫描时反复重试不存在或无法读取的会话文件的问题。现在会采用指数退避，并在文件发生更改时立即重试。
- 修复了分叉会话中的回退问题：现在会阻止回退分叉点之前的文件更改，并避免删除或修改从原始会话继承的产物和任务日志。
- 修复了 --remote-agent 会话中的 /projects 创建和更新问题。现在会在上传前拒绝超过 8 MiB 的文件，避免项目创建被回滚或更新只部分完成。
- 修复了 MCP 工具和资源响应将空、格式错误或 MIME 类型不匹配的二进制媒体内联的问题：预先验证载荷（并将 image/jpg 规范化为 image/jpeg），将未通过验证的媒体保留在磁盘上，避免其导致后续轮次出现 HTTP 400 错误。
- 修复了二进制媒体验证，恢复了对 read_file、agy acp 提示和 MCP 媒体的 PDF 检查；无法读取的旧版媒体引用将降级为文本描述，不再导致后续轮次失败。
- 修复了大型 PDF 的 token 数量估算过高、导致上下文过早压缩的问题：将后备页数估算上限设为 50 页，并根据模型采用相应的每页 token 数。
- 修复了服务器 URL 或配置的 OAuth 客户端变更后，MCP OAuth 登录仍复用过期待处理流程的问题：将待处理流程绑定到服务器 URL 和客户端凭据，并丢弃不匹配的流程。
- 修复了本地插件凭据代理：在账户操作和凭据注入期间固定当前用户作用域，防止切换账户影响其他用户的账户状态或待认证缓存；显示存储和数据损坏错误，而非报告账户不存在；检测有歧义的认证规则时规范化主机模式。
- 修复了已删除的子智能体在父级对话中留下过期指针的问题，并缓存了权限授予查询未命中的结果，避免长时间运行的会话反复检查磁盘上已删除的子智能体文件。
- 修复了配额错误分类：即使缺少结构化错误元数据，也将第三方返回的配额已达上限视为配额耗尽，而非临时速率限制。
- 修复了 Gemini 工具和响应的 JSON Schema 规范化：将 Draft-07 元组形式的 items 和 additionalItems 转换为 prefixItems 和 items，接受顶层布尔 Schema，并对 required 字段去重。
- 修复了默认 Orchestrator 模型的配额降至 0% 时，即使所选自定义规划模型仍有配额，Remote Control 浏览器视图中的发送按钮仍被禁用并显示配额耗尽警告的问题。
- 修复了同一轮对话中稍后启动定时任务或后台唤醒时，已完成回复中的产物卡片在 Remote Control 浏览器视图中消失的问题。
- 修复了带 CommonMark 标题的 Markdown 链接在 Remote Control 浏览器视图中因标题被并入链接目标地址而失效的问题，并改进了对包含空格和成对圆括号的路径以及转义方括号的处理。
- 修复了对话侧边栏在滚动越过吸附的分区标题后收缩时，可能导致 Remote Control 浏览器视图空白的崩溃问题。

## 官方原文

- Added support for enforcing agent, browser, MCP, and feature governance ( agentControls , browserControls , mcpControls , and featureControls ) from an MDM-deployed admin_settings.json file for organizations without Gemini Enterprise cloud admin controls, with cloud admin controls taking precedence where they apply.

- Changed live Remote Control WebRTC sessions to enforce a 2-minute lost-contact grace window (accounting for OS sleep), keeping active sessions open across brief signaling, policy, or configuration-refresh blips while blocking new incoming handshakes until checks recover and closing after sustained outages.

- Changed Esc handling so pressing Esc exits ! shell mode or focused active items before interrupting a running turn.

- Improved account eligibility refusal messages to display the server's message directly without the raw Eligibility check failed: PERMISSION_DENIED (code 403): prefix, appending "Run /logout to sign in with another account." for refused scopes or account-level permission denials without a remediation link.

- Improved conversation summary persistence by loading summaries from SQLite at startup and checkpointing the legacy summary file periodically and on shutdown instead of rewriting it every second while agents are active.

- Improved media attachment handling by storing saved user media as artifacts instead of keeping inline copies in conversation history, deferring file reads and MIME-type filtering until request delivery so unsupported attachments survive mid-session model switches, and resolving inline media newest-first while degrading older attachments past the 24 MiB per-request limit to text descriptors with source paths.

- Improved run_command output streaming memory usage by deferring buffer-to-string copies until each throttled flush and releasing buffered output once published or stopped.

- Improved subagent display and approval safety by resetting the elapsed timer and clearing stale stopped status when a reused subagent starts a new turn, hiding raw UUID recipients in send_message summaries, and resetting selection with a brief delay before accepting input when a pending approval rotates in the subagent detail view.

- Improved permission prompt wildcard checks to treat all regex: command allow grants as wildcards and catch additional POSIX, Windows, and URI spellings of filesystem root paths when broad grants are disallowed.

- Improved "Always allow" command rule suggestions by normalizing Windows launcher extensions ( .exe , .cmd , .bat , .com ) and applying the stricter policy between backslash-escaped command names and Windows backslash paths.

- Improved local and Remote Control RPC input validation to reject malformed conversation and message IDs, multi-segment customization filenames, and branch names starting with - or containing NUL bytes.

- Improved Remote Control peer-to-peer WebRTC security on the host by enforcing strict SDP parsing for sha-256 DTLS fingerprints.

- Improved local server hygiene by removing the bundled self-signed localhost TLS certificate and stopping the CLI from opening a default random-port local HTTPS listener alongside its loopback HTTP server.

- Improved image attachments in the Remote Control browser view by raising the composer compression limit from 1024px to 2000px (3.75 MiB raw), skipping re-encoding for PNGs already within budget, and refreshing MIME types after PNG-to-JPEG transcoding.

- Fixed /logout leaving active agent turns and background tasks running after sign-out by clearing queued input and canceling them.

- Fixed in-flight /btw side questions staying active across context changes by canceling and dismissing them when switching conversations, and canceling them while clearing side-question history on /logout and account switches.

- Fixed -i / --prompt-interactive sending its prompt before sign-in, settings validation, onboarding, workspace trust, and resumed-conversation loading finish, so declining workspace trust exits without running the prompt.

- Fixed startup rewriting valid settings.json files on read, preserving formatting, explicit default-valued keys, and unknown fields and avoiding failures on read-only files.

- Fixed saving settings.json and keybindings.json replacing symlinked config files with regular files by writing atomically through resolved symlinks, preserving existing file permissions on macOS and Linux, and rejecting symlink loops or non-regular targets.

- Fixed extra folders added via --add-dir or /add-dir that sort alphabetically earlier from displacing the launch working directory as the primary workspace.

- Fixed --add-dir workspace folders being ignored in agy remote-control serve sessions, registering valid deduplicated directories while skipping missing or non-directory paths.

- Fixed default-enabled customizations and plugins being treated as disabled when the initial feature-flag fetch fails or runs offline, falling back to built-in defaults while preserving previously loaded flags across later transient errors.

- Fixed /mcp showing a ? indicator and inline actions for administrator-disabled MCP servers; they now render dimmed with a - indicator and "disabled by admin" status, hiding inline actions and sign-out prompts.

- Fixed plugin installs, upgrades, and uninstalls failing with access-denied errors on Windows by pausing file watches on target and superseded plugin directories while they change, ignoring hidden staging directories, and narrowing watcher rescans to reduce churn.

- Fixed streaming Markdown tables jittering horizontally as tokens arrive by sizing columns from completed rows with hysteresis and deferring final column tightening until the table finishes.

- Fixed clickable OSC 8 terminal hyperlinks truncating or spilling raw URI text on non-ASCII characters, control bytes, spaces, or ; by percent-encoding link targets while keeping displayed URLs unescaped.

- Fixed OSC 9 desktop notifications being swallowed inside tmux by wrapping them in a tmux passthrough sequence (requires allow-passthrough on in tmux 3.3+, or all in 3.4+ for background windows) and stripping C1 control characters from titles and notifications.

- Fixed stuck mouse-selection drags and auto-scrolling in full-screen ( altscreen ) mode and /artifact when a mouse-release event is missed by ending active drags on buttonless hover, terminal focus loss, or Esc .

- Fixed bracketed paste dropping text while the inline feedback survey banner is visible; pasting now dismisses the banner without submitting a rating and inserts the text into the prompt.

- Fixed /swarm board re-enabling auto-follow when filtering to a member whose posts fit on screen, preserving your scroll position when pressing Esc to clear the filter.

- Fixed agy acp ignoring AGY_CLI_AUTO_COMPACT_OVERRIDE by resolving it per session against the active model's context window while preserving existing checkpoint settings.

- Fixed session/list in agy acp ignoring the optional cwd filter (rejecting malformed parameters or non-absolute paths with JSON-RPC -32602 ) and properly decoded percent-encoded, Windows drive, and UNC/WSL file:// workspace URIs.

- Fixed /remote-control and --remote-control reporting "Remote control is not enabled for your account." when blocked by an administrator; they now report "Remote control is disabled by organization policy." (including when the policy check fails closed).

- Fixed agy remote-control Application Default Credentials handling by rejecting AGY_ADC_AUTH up front in start and serve (without triggering service restart loops), and printed "Signed in as: " in start and status .

- Fixed the background agy remote-control daemon on Windows flashing transient console windows when spawning child processes such as stdio MCP servers, hooks, or Git.

- Fixed AGY_ADC_AUTH sign-in potentially hanging on stalled or canceled account-info lookups by honoring caller cancellation and applying a 30-second fallback timeout.

- Fixed…
