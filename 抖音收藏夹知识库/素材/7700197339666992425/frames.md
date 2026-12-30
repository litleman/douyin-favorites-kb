# 画面逐帧 · AI 编程助手续命神器，CLI省TOKEN就靠它 AI 写代码写着写着就变笨、失忆？很可能是上下文被工具输出塞满了。开源

- 原链接：https://www.douyin.com/video/7700197339666992425
- 有效画面：15 帧（均匀采样 + 场景切点，dHash 去重）

## 00:00  `f_0001.jpg`

- 12%
- 上下文窗口

## 00:02  `f_0002.jpg`

- CONTEXT OVERFLOW
- 旦木型
- 36%
- 上下文窗口
- 你的AI 编程助手不是变笨了

## 00:04  `f_0003.jpg`

- CONTEXT OVERFLOW
- 旦木型
- 59KB
- 90%
- 上下文窗口
- 是编程时上下文被垃圾数据活活撑爆了！

## 00:06  `f_0004.jpg`

- THE PROBLEM
- 上下文黑洞
- The Problem
- Every MCP tool call dumps raw data into your context window. A Playwright
- snapshot costs 56 KB. Twenty GitHub issues cost 59 KB. One access log
- —45 KB. After 30 minutes, 40% of your context is gone. And when the
- agent compacts the conversation to free space, it forgets which files it was
- editing, what tasks are in progress, and what you last asked for. On top of
- that, the agent wastes output tokens on filler, pleasantries, and verbose
- explanations—burning context from both sides.
- 56KB
- 一张网页快照
- 一张网页快照56KB

## 00:10  `f_0005.jpg`

- THE PROBLEM
- 上下文黑洞
- The Problem
- Every MCP tool call dumps raw data into your context window. A Playwright
- snapshot costs 56 KB. Twenty GitHub issues cost 59 KB. One access log
- —45KB.After 30minutes, 40% of your context is gone. And when the
- agent compacts the conversation to free space, it forgets which files it was
- editing, what tasks are in progress, and what you last asked for. On top of
- that, the agent wastes output tokens on filler, pleasantries, and verbose
- explanationsburning context from both sides.
- 干活30分钟
- 干活半小时

## 00:12  `f_0006.jpg`

- COMPACTING.
- 一压缩就失忆
- agent memory
- auth.ts
- 正在修改
- 三任务：修复登录 Bug
- 进行中
- 更离谱的是一压缩对话

## 00:16  `f_0007.jpg`

- OPEN SOURCE·GITHUB
- Sign in
- mksglu/ context-mode
- <>code
- Actions
- ①Security and quality~ Insights
- context-mode
- Public
- Sponsor
- Notifications
- Fork2.4k
- ☆Star 31.3k
- About
- gmain
- Go to file
- <>Code
- Context window optimization
- for Al coding agents.
- github-actions[bot] ci: update install stats
- a1712db.2 hours ago
- Sandboxes tool output(98%
- reduction), persists session
- agents/plugins
- fix(codex): avoid marketplace s...
- 5 months ago
- memory, and enforces routing
- .claude-plugin
- 1.0.169
- 4 months ago
- across 17 platforms via MCP +
- hooks.
- .claude
- docs/tests:update adapter cou...
- 4 months ago
- context-mode.com
- .codex-plugin
- 1.0.169
- 4months ago
- antigravity
- claude
- .cursor-plugin
- 1.0.169
- 4 months ago
- claude-code
- .github
- feat(pi):fix adapter routing, MC...
- 5 months ago
- claude-code-hooks
- claude-code-plugins
- .openclaw-plugin
- 1.0.169
- 4 months ago
- 这个3万多星的开源神器

## 00:19  `f_0008.jpg`

- STEP 01·SANDBOX
- RAW 56KB
- RAW 59KB
- 3k
- 工具输出全关进沙箱

## 00:22  `f_0009.jpg`

- STEP 01·SANDBOX
- 第一招 沙箱隔离
- 上下文
- CONTEXT
- RAW BBKB
- 结果 1KB
- 沙箱
- ctx_execute()
- 干净√
- 原始数据不进上下文
- 只把结果送进上下文

## 00:24  `f_0010.jpg`

- STEP 02·SESSION MEMORY
- 第二招会话记忆
- 任务
- 报错
- 文件
- <1\r}$
- SQLite
- FTS5+BM25
- 全记进数据库

## 00:26  `f_0011.jpg`

- STEP 02·SESSION MEMORY
- 第二招会话记忆
- auth.ts 改到
- √精准命中
- auth.ts 第42行
- SQLite
- 任务：修复登录
- FTS5 + BM25
- 压缩后精准捞回来

## 00:29  `f_0012.jpg`

- STEP 03·THINK IN CODE
- 第三招写脚本
- agent.js
- ctx_execute("js"
- files.forEach(f =>
- console.log(count(f)))
- 傻读47次文件
- 1个脚本
- 700KB
- 3.6KB
- AI只看结果
- 不搬数据
- 不再傻读几十个文件！

## 00:32  `f_0013.jpg`

- BEFORE→AFTER
- 5.4KB
- 315KB原始输出→5.4KB进上下文
- 315KB直接压到5.4KB

## 00:36  `f_0014.jpg`

- WORKS EVERYWHERE
- Claude Code
- Codex
- Cursor
- Gemini CLI
- Claude Code Codex Cursor Gemini

## 00:42  `f_0015.jpg`

- 我是
- 专挖宝藏开源神器
