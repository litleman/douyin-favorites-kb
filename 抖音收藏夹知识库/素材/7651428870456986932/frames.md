# 画面逐帧 · 这是我搭建的第一个Harness_Engineer：Taor   前后共花了3天，打磨了很多遍，终于做出来了一个我认为比

- 原链接：https://www.douyin.com/video/7651428870456986932
- 有效画面：12 帧（均匀采样 + 场景切点，dHash 去重）

## 00:00  `f_0001.jpg`

- Taor
- 从零构建一个 Al Agent 运行时
- 12包·13,700代码·154个测试·3天

## 00:34  `f_0002.jpg`

- Al Agent 运行时是什么?
- 引擎内部
- 用户看到的
- 提示词
- 推理
- 工具调用
- 一个聊天窗口
- 输入问题→收到回答
- 权限检查
- 结果收集
- 记忆存储
- 「看起来很简单]
- 循环
- 先问一个问题
- 没有运行时=每次写AI应用都要从零搭脚手架。有运行时=可靠性是「长在框架里的]

## 01:38  `f_0003.jpg`

- 为什么自己造？
- 三条路，选了最难的那条
- 方案A
- 方案B
- 方案C食
- LangChain
- 厂商SDK
- Taor
- 30万行依赖，框架厚重
- 绑定一家LLM
- 13,700行独立代码
- 出问题不知道哪里炸
- 换模型=重写代码
- 零多余依赖
- 黑盒，无法掌控
- 不灵活，受制于人
- 每一行都知道为什么在那里
- 太重·不可控
- 锁定·不通用
- 轻量·完全掌控
- 依赖越少，出问题的表面积越小。每一行代码我都知道它为什么在那里。

## 02:46  `f_0004.jpg`

- 12 包全景架构
- core·类型引擎
- adapters·LLM接口
- tools·工具校验
- permission·权限
- TAOR循环
- hooks·生命周期
- subagent
- 子代理
- menory·记忆
- compressor·压缩
- Think→ActObserve
- engine·组装工厂
- mcp·服务桥接
- telemetry·追踪
- cli·命令行
- 好了，来看看这里面到底有什么
- 12个模块，每个只做一件事。接口通信一一个崩了不会拖死整个系统。

## 03:48  `f_0005.jpg`

- TAOR 循环：引擎的心脏
- Think
- Act
- Observe
- 模型推理
- 执行工具
- 收集结果
- 流式生成
- 权限检查
- 写入记忆
- AsyncGenerator
- Promise resolve
- Turn record
- AsyncGenerator状态机 | ~1,100TypeScript | 双向事件通道 | 可中断/可恢复/可暂停
- 接下来我给你们看这个心脏是怎么跳的
- AsyncGenerator是天然的状态机一
- 状态转换确定，「卡在中间状态」的井发bug无处藏身。

## 05:05  `f_0006.jpg`

- 通信&安全层
- 指挥官猫头鹰：“每一个请求进门前，都有人查证件。
- Adapters翻译
- Permission门
- Telemetry观
- MCP信使
- Hooks接线员
- 察员
- 3家LLM，一个接口
- deny→boundary→allo
- stdio/SSE双传输
- 13个生命周期钩子
- OpenTelemetry 分布式
- Anthropic· OpenAl.
- w→ask
- 追踪
- 连接外部工具服务
- 四级裁决，每次调用必过
- 不改源码即可扩展行为
- DeepSeek
- 5种Span类型
- 650行完整实现
- 外部服务桥接
- 4级权限引擎
- 13个钩子点
- OTLP + Console
- 接下来看外围
- 通信层统一抽象+安全层拦截检查=模型输出不会直接变成系统操作，中间永远有审查。

## 07:02  `f_0007.jpg`

- 数据＆状态层
- 大象管理员：重要的事我不会忘，不重要的我帮你压。
- Memory图书管理员
- Compressor 压缩工
- Tools工具箱
- 三层记忆：用户/项目/会话
- 五层管线：
- 三条定义路径归一化
- 三种后端：内存/JSON/SQLite
- trim→summarize→chunk→embed→trun
- defineTool/tool0/class Tool
- 自动flush，TTL清理
- cate
- 上下文字数超阈值自动触发
- 两阶段提交+批量去重
- 3层+3后端
- 5层压缩管线
- 3路径一1描述符
- 三个模块
- 三层记忆=重要信息不丢失·五层压缩=上下文窗口永不溢出·两阶段提交=坏的工具定义永不生效。

## 09:10  `f_0008.jpg`

- 编排＆交付层
- 总装工：“把所有人叫齐，点一遍名，确认都能工作，然后开工。
- Subagent 分身忍者
- Engine 总装工
- CLI前台
- child_process.fork进程隔离
- 校验环境变量&配置
- harness run/config /tool
- 5s心跳ping/30s超时
- 实例化所有子系统
- 一行命令启动 agent
- 子进程挂了不拖死主进程
- 注入到Harness核心
- npm install即可用
- 进程隔离+心跳
- 240行工厂函数
- 命令行入口
- 子进程挂了，不影响主进程
- 进程隔离=子进程挂了不拖死主进程·心跳超时自动回收僵尸进程·工厂函数校验一切再启动。

## 09:45  `f_0009.jpg`

- 开发历程
- 3天·5个阶段·从零到生产就绪
- 6/11
- 6/12
- 6/13
- TGO
- TG1
- TG2
- TG3
- TG4
- 骨架
- 器官
- 打磨
- 修复
- 发布
- 9包·~6,100行
- +2,500行
- Chunk 策略
- 20项修复
- 12包·13,700行
- 10/10冒烟测试
- 错误恢复·进程隔离
- CL·npm发布准备
- API校验·SQLite
- 154测试·CI全绿
- 累计审查113+条意见闭环
- 20项生产就绪修复
- 0已知Bug
- 这个东西不是一晚上写出来的
- 可靠性不是「写出来]的，是「审查出来」的。113条审查意见=113个潜在的未来
- 提前消灭。

## 11:26  `f_0010.jpg`

- 10
- 4个关键工程决策
- 好的架构不追求「功能多」，追求「出错的方式少]
- 模块互相import，循环依赖
- 依赖倒置：core永不import上层
- 审批用callback[回头再说]
- Promiseresolver：调用方暂停，等待用户决策
- 三种工具定义API各写各的
- 归一化为统一descriptor+入口校验
- 五层管线：trim→summarize→chunk→embed
- 压缩=直接删消息
- →truncate
- 工程决策的质景
- 「板绝了什么」。
- 我觉得值得单独拿出来讲

## 13:44  `f_0011.jpg`

- 11
- Demo：它真的能跑
- $ npm install @taor/engine
- import { createHarness,AnthropicAdapter } from
- "@taor/engine";
- const taor = createHarness({
- adapter:new AnthropicAdapter(),
- for await (const event of taor) { ... }
- Node 20
- Node 22
- Node 24
- 154 tests passing. npm publish ready
- github.com/Tubo2333/taor
- 好，讲了这么多理论
- 从npm install到agent跑起来，不到10行代码。MIT开源，欢迎来玩。

## 14:16  `f_0012.jpg`

- 12
- TAOR
- Think, Act, Observe,Repeat
- 一个 Al Agent 运行时的可靠，
- 不在于它能做什么，而在于它不允许什么出错。
- github.com/Tubo2333/taor
