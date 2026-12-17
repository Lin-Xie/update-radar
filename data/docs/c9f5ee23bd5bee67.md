# v2.1.349 `v2.1.349`

- **原文标题**：v2.1.349
- **分类**：Claude
- **产品**：Claude Code CLI
- **来源**：Claude Code CLI Releases
- **重要度**：常规动态 (minor)
- **发布时间**：2026-12-17T02:15:07+08:00
- **标签**：CLI, 新版本, 新模型, MCP
- **官方链接**：https://github.com/anthropics/claude-code/releases/tag/v2.1.349

## 中文摘要

新增订阅 MCP 服务器事件的功能（Pro、Max 和 Ultra 用户可选择加入 Beta 测试）。详见 https://code.claude.com/docs/en/mcp ，并可在 https://github.com/anthropics/claude-code/issues 分享反馈

## 完整更新要点

- 新增订阅 MCP 服务器事件的功能（Pro、Max 和 Ultra 用户可选择加入 Beta 测试）。详见 https://code.claude.com/docs/en/mcp ，并可在 https://github.com/anthropics/claude-code/issues 分享反馈
- 在 Pro、Max 和 Ultra 的交互式终端会话中新增内置插件 Claude Platform，可在开发过程中搜索 Claude API 文档；可在 /plugin 中关闭
- 当 MCP 服务器或 claude.ai 连接器在工具调用期间要求身份验证时，新增登录提示
- 新增 CLAUDE_CODE_WEB_SEARCH_MODEL，用于选择执行网页搜索和总结搜索结果的模型
- 修复超过 10,000 个字符的 Bash 命令因带引号的 heredoc（如提交消息）中提及 deny 或 ask 规则中的命令而被阻止或要求确认的问题（2.1.347 中引入的回归问题）
- 修复在 Amazon Bedrock 和 Google Cloud 的 Agent Platform 上，没有可用的 Opus 模型且 deniedModels 阻止 Sonnet 时消息发送失败的问题（2.1.348 中引入的回归问题）
- 修复启用沙箱时，双引号括起的 shell 别名中的 $PWD 展开为 / 的问题（macOS 和 Linux）。现在它会指向一个空文件夹；如需使用当前文件夹，请使用单引号（2.1.348 中引入的回归问题）
- 修复启用 permissions.blockReadsOutsideWorkingDirectories 时，自动模式和计划模式对普通 shell 命令要求确认的问题。现在由自动模式的分类器决定；Read 仍会拒绝读取外部文件
- 修复 Claude Code 在回复过程中被终止或崩溃后，恢复的会话有时会再次执行命令或编辑的问题：现在会告知 Claude 相关操作可能已经执行
- 修复 Claude Code 将文件、编辑内容和命令中以文本形式编写的 Unicode 转义序列（如 \u00e9）转换为字符的问题
- 修复关闭空闲时压缩后，返回会话时 Claude 仍将长对话替换为摘要的问题（ #108089 ）
- 修复在恢复的会话中或格式化工具 hook 运行后，通过 @ 提及小文件中的其他行时，Claude 覆盖该文件中已保存编辑的问题
- 修复在 VS Code 中或使用 Agent SDK 的 forkSession() 派生的会话，在一条超长消息后丢失先前消息的问题
- 修复非全屏模式下，API 错误后重试回复，或在 Ctrl+O 展开视图或 /status 等高面板打开时收到回复，导致屏幕缺行的问题
- 修复打开回退菜单时输入的文本丢失或导致菜单选项变动的问题：现在输入会关闭菜单并进入提示输入框
- 修复在回答 Claude 的问题时粘贴的多行文本显示为一行、行间以 � 分隔的问题
- 修复 MCP 服务器在后台重新加载时，IDE 中打开的文件或选定的代码行从提示输入框中消失的问题
- 修复 Claude 有时将排队中的请求应用到发送请求后才在 IDE 中打开的文件上的问题
- 修复在桌面应用和 VS Code 中，Claude 有时忽略紧接在以引用行结尾的粘贴邮件后输入的请求的问题（2.1.347 中引入的回归问题）
- 修复在空闲提示输入框中按 Ctrl+C 会永久停止后台代理的问题：现在可以要求 Claude 恢复这些代理，使用 claude --resume 后也可以
- 修复子代理的超长初始提示因自动压缩而丢失，以及通过 /login 登录其他账户后 400K 自动压缩窗口被重置为 1M 的问题
- 修复子代理无法停止其启动的后台代理的问题
- 修复子代理混淆同时获取的不同网页中的事实的问题
- 修复重启云会话时，如果在后台代理启动后向 Claude 发送过消息，会导致后台代理保持停止状态，以及嵌套代理和派生技能从头开始的问题
- 修复在 -p、SDK、VS Code、桌面应用和云会话中，使用 context: fork 的技能有时返回 "Skill execution completed" 或 "Command completed" 而非最后一段文本的问题
- 修复无法从 .claude/settings.local.json 中 permissions.additionalDirectories 所列的受信任文件夹加载技能和代理的问题
- 修复原会话仍打开时，--fork-session 副本继续处理原会话的 /goal 的问题；现在目标保留在原会话中，也可以在副本中设置目标
- 修复在 Bedrock、Vertex 和 Foundry 上、使用 API 密钥时，以及使用最新 MCP 协议的服务器时，一个工具格式错误就会导致 MCP 服务器丢失所有工具的问题
- 修复 MCP 登录时未请求服务器指定的 scope，导致获取的令牌可能被服务器拒绝的问题
- 修复插件的 .mcpb 或 .dxt MCP 服务器在其清单省略 args 时无法启动的问题
- 修复 claude plugin test 丢失长报告末尾内容的问题，该问题可能导致总计信息被隐藏或通过的测试显示为失败（ #103055 、 #109252 ）
- 修复 claude plugin validate 未对 hooks 为文件路径或数组的 marketplace 条目发出警告的问题，此类条目无法加载
- 修复启用 sandbox.autoAllowBashIfSandboxed 时，沙箱内的 Monitor 工具命令总是要求授权的问题。现在这些命令遵循 Bash 的权限规则，但在少数情况下仍可能要求授权
- 修复了 PreToolUse hook 在一次响应中延迟多个工具调用时，-p 和 SDK 会话丢失工具调用的问题；第一个调用仍会延迟，Claude 会收到重试其余调用的提示。
- 修复了同一条回复包含其他工具调用时，claude -p --resume 执行被 hook 延迟的工具调用后，向 Claude 返回错误而非结果的问题。
- 修复了 /web-setup 上传云会话无法续期的临时 GitHub CLI 令牌的问题。现在会打开网页以连接 GitHub。
- 修复了取消计划任务的云端运行后，其状态显示为失败的问题。
- 修复了 Team 和 Enterprise 成员因付款逾期、套餐结束或没有 Claude Code 席位而被错误告知其组织已禁用 Claude Code 的问题。
- 修复了 /code-review 对 --fixx 等拼错的标志不作提示的问题；现在会指出该标志并列出有效标志。
- 修复了后台会话和 agent 视图建议重启却无法应用更新的问题；现在会提示使用可应用更新的 claude respawn 命令。
- 修复了已停止和重试的回复、计费的自动模式检查、后台请求及启动检查缺少 OpenTelemetry api_request 事件的问题；request_status 用于标记提前结束的回复。
- 修复了 OpenTelemetry api_request 事件中的 cost_usd 包含先前尝试费用的问题；现在每次尝试都有独立事件，需将所有事件相加才能得到总费用。
- 修复了 OpenTelemetry 指标遗漏后台请求和在 Claude apps 网关处被截断的回复，以及 llm_request span 遗漏重试、失败和停止的回复的 token 数量的问题。
- 修复了部分 Claude Desktop 会话发送遥测数据时未包含托管设置中的 OTEL_RESOURCE_ATTRIBUTES 的问题。
- macOS：修复了禁止运行主文件夹中程序的托管 Mac 上反复弹出有关 rm 的权限对话框的问题（2.1.347 中引入的回归问题）。
- macOS：修复了 MacBook 合盖后每次短暂唤醒都会重新发送同一个长请求，导致一夜间耗尽用量并使该轮对话失败的问题。
- Linux：修复了 Claude Code 耗尽系统文件监视配额，导致开发服务器和其他程序因 "No space left on device" 而停止的问题。
- Linux：修复了在 pgrep 支持 --ignore-ancestors 的系统上，claude -p "Run X" 中的 pgrep -f X 循环永不结束，以及 kill $(pgrep -f X) 会终止 Claude Code 的问题。
- Remote Control：修复了 Claude 工作时从网页或移动应用发送的斜杠命令被当作纯文本读取，而未在该轮对话结束时执行的问题。
- 改进了直接连接 Anthropic 时的自动模式：子 agent 结束后，也会向您询问是否允许运行其被拦截的命令。
- 改进了云端、-p 和 Agent SDK 会话：后台命令达到两小时限制时，Claude 现在可以继续等待长时间运行的任务，或恢复该任务。
- 改进了因内存不足而停止的后台命令：Claude 现在可以重新启动命令，以继续等待或恢复任务。
- Windows：提升了计算机重启后 Claude Code 的启动速度（x64）。
- 更改了沙箱的网络提示：访问您尚未允许的网站的命令现在会立即失败；该轮对话结束后会显示确认卡片。Ctrl+X O 允许本次会话访问，Ctrl+X Y 始终允许访问，随后 Claude 会重试。
- 将单个会话中并发运行的子 agent 默认上限从 20 个提高到 64 个；内存不超过 4 GB 时上限为 32 个。可设置 CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS 指定其他上限。
- 更改了包含长时间 sleep 的命令的处理方式：现在所有提供商都允许运行此类命令，而非将其拦截；命令超时或您发送消息时，它们会转入后台。
- 更改了 PostToolUse hook 的行为：当包含 sleep 的命令转入后台时，hook 收到的输出很少或为空；设置 CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 可避免这种情况，但会关闭所有后台任务。
- 更改了交互式会话的行为：项目配置了 extraKnownMarketplaces 时，不再从其 enabledPlugins 加载未安装的插件。请安装这些插件或运行 /reload-plugins。
- 更改了启动行为：如果插件市场仅由项目声明，或项目设置了自定义环境变量，启动时不再从您自己的 enabledPlugins 中下载插件；请运行 claude plugin install。
- 更改了 macOS 和 Linux 上沙箱会话的行为：在空文件夹中运行 shell 启动文件，因此不会加载项目专属的别名和函数；Claude Desktop 中的变量也不会加载（请在设置中配置 env）。

## 官方原文

- Added subscribing to events from MCP servers (opt-in beta on Pro, Max and Ultra). See https://code.claude.com/docs/en/mcp , and share feedback at https://github.com/anthropics/claude-code/issues

- Added Claude Platform, a built-in plugin that searches the Claude API docs as you build, on Pro, Max and Ultra in interactive terminal sessions; turn it off in /plugin

- Added a sign-in prompt when an MCP server or a claude.ai connector asks for authentication during a tool call

- Added CLAUDE_CODE_WEB_SEARCH_MODEL to choose the model that runs web searches and summarizes the results

- Fixed Bash commands over 10,000 characters being blocked or asked about because a quoted heredoc, such as a commit message, mentions a command in your deny or ask rules (regression in 2.1.347)

- Fixed messages failing on Amazon Bedrock and Google Cloud's Agent Platform when no Opus model was available and deniedModels blocked Sonnet (regression in 2.1.348)

- Fixed $PWD in double-quoted shell aliases expanding to / with the sandbox on (macOS and Linux). It's now an empty folder; for the current folder, use single quotes (regression in 2.1.348)

- Fixed auto mode and plan mode asking about ordinary shell commands when permissions.blockReadsOutsideWorkingDirectories is on. Auto mode's classifier now decides; Read still refuses outside files

- Fixed a resumed session sometimes running a command or edit again after Claude Code was killed or crashed in the middle of a reply: Claude is now told that it may have run already

- Fixed Claude Code turning written unicode escapes such as \u00e9 into characters in files, edits and commands

- Fixed Claude replacing a long conversation with a summary on your return after you had turned idle compaction off ( #108089 )

- Fixed Claude overwriting an edit that you had saved in a small file when you @-mentioned other lines of that file, in a resumed session or after a formatter hook ran

- Fixed sessions forked in VS Code or with the Agent SDK's forkSession() losing earlier messages after a very long message

- Fixed lines missing on screen outside fullscreen when a reply was retried after an API error, or arrived while Ctrl+O or a tall panel such as /status was open

- Fixed text typed while the rewind menu is open getting lost or moving the menu's selection: it now closes the menu and goes into the prompt

- Fixed several lines pasted into an answer to Claude's question showing as one line with � between them

- Fixed the IDE's open file or selected lines disappearing from the prompt when MCP servers reloaded in the background

- Fixed Claude sometimes applying a queued request to a file that you opened in the IDE after sending the request

- Fixed Claude sometimes ignoring a request typed right after a pasted email that ends in a quoted line, in the desktop app and VS Code (regression in 2.1.347)

- Fixed Ctrl+C at an idle prompt stopping background agents for good: Claude can now resume them when you ask, also after claude --resume

- Fixed subagents losing a very large starting prompt to auto-compaction, and a /login to another account resetting a 400K auto-compact window to 1M

- Fixed subagents being unable to stop the background agents they started

- Fixed subagents mixing up facts between web pages that they fetched at the same time

- Fixed cloud session restarts leaving background agents stopped if you had written to Claude since they started, and making nested agents and forked skills start over

- Fixed a skill with context: fork sometimes returning "Skill execution completed" or "Command completed" instead of its last text in -p , SDK, VS Code, desktop app and cloud sessions

- Fixed skills and agents not loading from trusted folders listed in permissions.additionalDirectories in .claude/settings.local.json

- Fixed --fork-session copies working on the original session's /goal while the original is still open; the goal now stays with the original, and you can set one in the copy

- Fixed an MCP server losing all its tools when one tool is malformed, on Bedrock, Vertex and Foundry, with API keys, and with servers on the newest MCP protocol

- Fixed MCP sign-in not asking for the scope that the server names, which could give a token that the server then refused

- Fixed a plugin's .mcpb or .dxt MCP server failing to start when its manifest leaves out args

- Fixed claude plugin test losing the end of a long report, which could hide the totals or show passing tests as failed ( #103055 , #109252 )

- Fixed claude plugin validate not warning about marketplace entries whose hooks is a file path or array, which never load

- Fixed sandboxed Monitor tool commands always asking for permission when sandbox.autoAllowBashIfSandboxed is on. They now follow Bash's permission rules, and can still ask in a few cases

- Fixed -p and SDK sessions losing a tool call when a PreToolUse hook deferred several in one response; the first stays deferred, and Claude is told to retry the others

- Fixed claude -p --resume running a tool call that a hook had deferred but giving Claude an error instead of its result, when the same reply had made other tool calls

- Fixed /web-setup uploading an expiring GitHub CLI token that cloud sessions can't renew. It now opens the web page for connecting GitHub instead

- Fixed a scheduled task's cloud run being shown as failed after you cancelled it

- Fixed Team and Enterprise members with a payment past due, an ended plan or no Claude Code seat being told that their organization had disabled Claude Code

- Fixed /code-review saying nothing about a mistyped flag such as --fixx ; it now names the flag and lists the valid ones

- Fixed background sessions and agent view suggesting a restart that doesn't apply an update; they now name the claude respawn command that does

- Fixed OpenTelemetry api_request events missing for stopped and retried replies, billed auto mode checks, background requests and startup checks; request_status marks a reply that ended early

- Fixed cost_usd on an OpenTelemetry api_request event including earlier tries; each try now has its own event, so add up every event for a total

- Fixed OpenTelemetry metrics leaving out background requests and replies cut off at a Claude apps gateway, and llm_request spans leaving out the tokens of retried, failed and stopped replies

- Fixed some Claude Desktop sessions sending telemetry without the OTEL_RESOURCE_ATTRIBUTES from managed settings

- macOS: Fixed a repeated permission dialog about rm on managed Macs that block programs in the home folder (regression in 2.1.347)

- macOS: Fixed a MacBook with its lid closed sending the same long request again at each short wake, which used up usage overnight and then failed the turn

- Linux: Fixed dev servers and other programs stopping with "No space left on device" because Claude Code had used up the system's file watches

- Linux: Fixed pgrep -f X loops never ending, and kill $(pgrep -f X) ending Claude Code, in claude -p "Run X" , on systems whose pgrep has --ignore-ancestors

- Remote Control: Fixed slash commands sent from the web or mobile app while Claude is working being read as plain text instead of running when the turn ends

- Improved auto mode, when connected to Anthropic directly, to also ask you about a command it blocked in a subagent, once the subagent has finished

- Improved cloud, -p and Agent SDK sessions: when a background command reaches its two-hour limit, Claude can now keep waiting for a long job, or resume it

- Improved background commands that are stopped because memory runs low: Claude can now restart one to keep waiting for something or to resume a job

- Windows: Improved how fast Claude Code starts after the computer restarts (x64)

- Changed the sandbox's network prompt: a command to a site you haven't allowed now fails at once; a card asks after the turn. Ctrl+X O allows it this session, Ctrl+X Y always, and Claude retries

- Changed the default limit on subagents…
