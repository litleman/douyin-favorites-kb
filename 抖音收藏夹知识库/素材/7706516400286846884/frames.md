# 画面逐帧 · 一次讲透11个主流Agent的工具系统！           @观远数据

- 原链接：https://www.douyin.com/video/7706516400286846884
- 有效画面：100 帧（均匀采样 + 场景切点，dHash 去重）

## 00:00  `f_0001.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔高
- 2026
- 坑③：命令乱跑
- 坑②：改文件失败
- 坑①：工具太多
- 做Aaent产品
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- 2026

## 00:04  `f_0002.jpg`

- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 工具越加越多，提示词被说明书撑满
- 第一个，工具越加越多
- 4.0s

## 00:08  `f_0003.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- 工具越加越多，提示词被说明书撑满
- 工具加载问题
- 模型知道怎么改，一落到文件上就失败
- 第二个，模型明明知道怎么改
- 8.0s

## 00:14  `f_0004.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- 工具越加越多，提示词被说明书撑满
- 工具加载问题
- 模型知道怎么改，一落到文件上就失败
- 文件编辑问题
- Agent 随手一条命令，动了不该动的文件
- 把不该动的文件给动了
- 14.0s

## 00:15  `f_0005.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 更强的模型
- 问题还在这
- 这三个问题
- 15.4s

## 00:22  `f_0006.jpg`

- 工具加载
- 文件编辑
- 设计卡
- VOL.84
- 开场
- 执行隔离
- 2026
- Harness 论文·七个部分
- 工具系统
- 第8章
- 我们这个系列直在拆的Harness论
- 22.0s

## 00:26  `f_0007.jpg`

- 执行隔高
- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 2026
- Harness论文·七个部分
- 工具系统
- 第章
- 近4000位小伙伴收院丁这个系列
- 第8章一共5节
- 26.0s

## 00:28  `f_0008.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 8.1 工具数量光谱
- 8.2 工具接口架构
- 工具加载
- 8.3 延迟加载
- 8.4 文件编辑策略
- 文件编辑
- 8.5执行与沙箱
- 正好对应这三个问题
- 28.0s

## 00:30  `f_0009.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 看主流 Agent 怎么解决
- 工具加载
- 文件编辑
- 执行隔离
- 主流Agent各自是怎么做的？
- 我们就来看看主流Agent是怎么解决的
- 30.0s

## 00:32  `f_0010.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 全都接上！
- 越多越能干？
- 很多人做 Agent
- 31.9s

## 00:38  `f_0011.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 论文里的反例
- 但论偏偏有一个反例
- 38.0s

## 00:40  `f_0012.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 论文里的反例
- Mini-SWE-Agent
- 全身上下只有个具：Bash
- 40.0s

## 00:48  `f_0013.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- Recommendation 3. Begin with just a bash tool. Add more tools only in response to observed
- failure modes. Evidence: MINI-SWE-AGENT's single-tool design reports 74%+ on SWE-Bench
- with essentially no tool infrastructure (self-reported); Aizawa et al. [18] caution that "more tools
- don't always lead to better outcomes." A common sequence is: add read_file and write_file
- 出处：Harness Engineering (arxiv 2609.00006） 第68 页， S16.3 Recommendation 3
- 在SWE-bench上自报的成绩
- 48.0s

## 00:52  `f_0014.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- Mini-SWE-Agent
- 工具数量
- 43
- claude Code
- ClaudeCode有43个工具
- 52.0s

## 00:54  `f_0015.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- Mini-SWE-Agent
- Hermes
- 69
- 工具数量
- 43
- 100+
- claude code
- Openclaw
- OpenClaw 超过 100个
- 54.0s

## 01:04  `f_0016.jpg`

- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 论文引用·Anthropic工具设计工程文章
- 讲工具设计的工程章
- 63.8s

## 01:10  `f_0017.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 论文引用·Anthropic工具设计工程文章
- 论文的第一条工具建议
- ”工具更多，
- 不一定带来更好的结果“
- 论文给的第一条工具建议因此很简单
- 70.0s

## 01:12  `f_0018.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 论文引用·Anthropic工具设计工程文章
- 论文的第一条工具建议
- ”工具更多，
- 第一版只给Bash
- 不一定带来更好的结果“
- 遇到具体问题，再加工具
- 遇到具体问题再加工具
- 72.0s

## 01:14  `f_0019.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 43个
- 1个工具
- 为什么要43个？
- 74%
- 既然1个工具就能拿到74%
- 74.0s

## 01:17  `f_0020.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 1个工具就能拿到 74%
- Claude Code 为什么还要做43个？
- 因为在成熟的产品里
- 77.4s

## 01:24  `f_0021.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- ClaudeCode每个工具都要声明
- 参数校验
- 权限检查
- 一个工具
- ≠只是一个函数
- 参数怎么校验，权限怎么检查
- 84.0s

## 01:28  `f_0022.jpg`

- 开场
- 设计卡
- VOL.84
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- ClaudeCode每个工具都要声明
- 参数校验
- 权限检查
- 一个工具
- ≠只是一个函数
- 能否并发
- 界面显示
- 拆得越细→每一步越可控
- 拆得越细，每一步动作就越可控
- 88.0s

## 01:36  `f_0023.jpg`

- 开场
- VOL.84
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 新的麻烦
- 96.0s

## 01:38  `f_0024.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 名字·用途·参数格式，全写进提示词
- 新的麻烦
- 每个工具都要把名字、用途
- 98.0s

## 01:39  `f_0025.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 名字·用途·参数格式，全写进提示词
- 新的麻烦
- 参数格式写进提示词
- 99.3s

## 01:41  `f_0026.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 还在加…
- 工具说明
- 看不见了
- Agent 还没开始干活
- 101.3s

## 01:46  `f_0027.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 43个工具，模型一开始看不全
- Claude Code的43个工具
- 106.0s

## 01:50  `f_0028.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 其余工具
- 三E
- 这就是延迟加载
- 110.0s

## 01:52  `f_0029.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 其余工具·延迟加载
- 被标记为延迟加载的工具
- 112.0s

## 01:56  `f_0030.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 上下文窗口·模型此刻能看到的
- 核心工具
- 模型平时只看到核心工具
- 116.0s

## 02:00  `f_0031.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 上下文窗口·模型此刻能看到的
- 核心工具
- ToolSearch
- 119.5s

## 02:01  `f_0032.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- failure modes. Evidence: MiNI-SWE-AGENT's single-tool design reports 74%+ on SWE-Bench
- with essentially no tool infrastructure (self-reported); Aizawa et al. [18] caution that "more tools
- don't always lead to better outcomes." A common sequence is: add read_file and write_file
- henbash
- uncation becomes a problem; add grep/glob when bash+find/rg feels
- Recommendation 4. When your tool count exceeds ~15, adopt deferred tool loading. Ev-
- idenee. CLAUDE CoDE's shouldDefer fag + ToolSearchTool reduces the initial prompt
- by ~40%;CoDEx independently converged with defer_loading fags plus a BM25-ranked
- tool_search; HERMEs collapses overflowing MCP catalogs into three BM25-searched bridge
- tools once schemas would exceed 10% of the context window. Below ~15 tools the indirection
- is not worth the added complexity; above it, the prompt bloat becomes prohibitive.
- 出处：Harness Engineering (arxiv 2609.00006）第68页， S16.3 Recommendation 4
- 初始提示词因此减少了约40%
- 121.3s

## 02:06  `f_0033.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- 不止 Claude Code 一家
- claude code
- Codex
- shouldDefer 标记
- defer_loading 标记
- + ToolSearch
- +BM25关键词搜索
- 独立做出几乎一样的设计
- Codex后来独做出了乎样的设计
- 126.0s

## 02:12  `f_0034.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- 不止 claude Code 一家
- claude code
- Codex
- Hermes
- shouldDefer 标记
- defer_loading 标记
- 超过窗口10%
- + ToolSearch
- +BM25关键词搜索
- 自动折叠
- Hermes 更进一步
- 132.0s

## 02:20  `f_0035.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 不止 Claude Code 一家
- claude Code
- Codex
- Hermes
- shouldDefer 标记
- defer_loading 标记
- 超过窗口10%
- + ToolSearch
- +BM25关键词搜索
- 自动折叠
- 10%
- 搜索工具
- 查看说明
- 调用工具
- 搜索工具、查看说明、调用工具
- 140.0s

## 02:24  `f_0036.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 工具都做好了
- 不给模型看
- 工具做出来了，但压根不给模型看
- 144.0s

## 02:34  `f_0037.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 工具做出来了，但不给模型看
- Hermes·内置注册 69 个
- Pi·内置7个，默认开放4个
- 这个平台的模型只看得到这一组
- 默认只开放4个
- 154.0s

## 02:42  `f_0038.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 名字里带"延迟"
- ≠延迟加载
- Mistral Vibe·defer_mcp 开关
- 启动
- Mistral Vibe也有一个defer_mcp 开关
- 162.0s

## 02:47  `f_0039.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 连上以后，全塞进来了
- 推迟的只是连接
- 延迟连接
- 连上以后
- 167.4s

## 02:52  `f_0040.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- 所以论文不算它是延迟加载
- 判断标准：工具说明有没有从模型眼前拿走？
- 工具说明有没有从模型眼前拿走
- 172.5s

## 03:02  `f_0041.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- 工具一多，就该上延迟加载？
- 约15个
- 10
- 15
- 20
- 25
- 30
- 少于15：多层搜索不值得
- 超过15：提示词膨胀难以承受
- 超过15个
- 182.0s

## 03:08  `f_0042.jpg`

- 工具加载
- 文件编辑
- 设计卡
- VOL.84
- 开场
- 执行隔离
- 2026
- 约 15个
- 15
- 20
- 25
- 30
- 我能培多小工目
- "模型此刻需要看见多少工具"
- 是“模型此刻需要看见多少具”
- 188.0s

## 03:20  `f_0043.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 最后一个细节：Hermes 的工具会替模型兜底
- 开源模型常把数字写成带引号的字符串
- "42”
- Hermes 工具
- 不报错，先修
- 先把它修成数字再执行
- 200.0s

## 03:21  `f_0044.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 该不该兜底？
- 42
- “42"→42
- 工具该不该替模型兜底?
- 201.2s

## 03:26  `f_0045.jpg`

- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 2026
- 第二个问题
- 文件编辑
- 第二个问题，文件编辑
- 205.8s

## 03:30  `f_0046.jpg`

- 开场
- 设计卡
- VOL.84
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 模型碰不到文件
- 编辑工具
- 旧代码→新代码
- 先说一个很多人没意识到的事实
- 210.0s

## 03:36  `f_0047.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 一条指令
- 模型
- 旧代码：write(path，"ok")
- 新代码：write(path，data)
- Harness 编辑工具
- 真正去件里找、去替换的
- 216.0s

## 03:41  `f_0048.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- Observation 4. The file-editing strategy is one of the most important determinants of code-
- modification accuracy in an SWE agent, and model-aware polymorphism is no longer AiDER's
- alone. AIDER selects the edit format per model through a prompt-class factory; OpEnCoDE
- 出处：Harness Engineering (arxiv 2609.00006）第29页，S8.4 Observation 4
- 是决定 Agent 改代码准确率
- 221.3s

## 03:46  `f_0049.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 2026
- 11 个系统
- 8种完全不同的策略
- 用了8种完全不同的策略
- 226.0s

## 03:52  `f_0050.jpg`

- 工具加载
- 文件编辑
- 设计卡
- VOL.84
- 开场
- 执行隔离
- 2026
- 因为"找"这步，经常找不到
- 模型给的旧代码
- 文件里的代码
- def save(path):
- data =load()
- write(path,'ok')
- write(path,"ok")
- 和件的不完全样
- 232.0s

## 03:55  `f_0051.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 选哪条？
- 替模型容错
- 直接报错
- 这时候，编辑工具必须做一个决定
- 235.0s

## 04:04  `f_0052.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 1严格匹配
- 2逐级放宽
- 3让模型来修
- claude Code
- 必须和件里一字不差
- 244.0s

## 04:06  `f_0053.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 1严格匹配
- 2逐级放宽
- 3让模型来修
- claude Code
- 和文件一字不差
- 在文件里只出现一次
- 且在件只能出现次
- 246.0s

## 04:10  `f_0054.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 1严格匹配
- 2逐级放宽
- 3让模型来修
- claude Code
- 和文件一字不差
- 在文件里只出现一次
- 找不到/找到好几处
- 就把错误连同上下交回模型
- 250.0s

## 04:16  `f_0055.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 2 逐级放宽·OpenCode 九级匹配
- OpenCode准备了套九级匹配
- 256.0s

## 04:22  `f_0056.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 接着放宽缩进和转义字符
- 262.0s

## 04:24  `f_0057.jpg`

- 工具加载
- 文件编辑
- 执行隔离
- VOL.84
- 开场
- 设计卡
- 2026
- its ancestry.
- OPENCoDE's nine-stage replacer cascade (exact → line-trimmed  block-anchor
- whitespace/indentation/escape-normalized
- →context-aware, under Levenshtein 0.65 with a
- disproportionate-match guard
- carries header comments crediting Cline and GEMINI CLI evals;
- 出处：Harness Engineering（arxiv2609.00006）第29页，58.4文件编辑
- 路放宽到相似度0.65也算匹配上
- 263.9s

## 04:32  `f_0058.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 3 让模型来修·GeminiCLI
- 所有匹配都失败
- 所有匹配都失败以后
- 272.0s

## 04:40  `f_0059.jpg`

- 工具加载
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 文件编辑
- 2026
- →fuzzy) that ends in something no other system had:an LLM edit-fixer subcall that repairs the
- failed old/new pair against a model-supplied instructionthe corpus's
- first in-tool LLM-assisted
- edit repair.
- 出处：HarnessEngineering（arxiv2609.00006）第29页，S8.4文件编辑
- 这在论文研究的系统里是第一个
- 280.0s

## 04:42  `f_0060.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 最聪明?
- 逐级放宽
- 少报很多错
- 你大概会觉得逐级放宽最聪明
- 282.0s

## 04:52  `f_0061.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- cline
- "参考OpenCode"
- Opencode
- Hermes
- 源码注明参考
- 注明参考了Cline和GeminiCLI
- 292.0s

## 04:54  `f_0062.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 这套放宽机制，一代一代传了下来
- cline
- 参考 Opencode"
- Opencode
- Hermes
- Gemini CLI
- 源码注明参考
- 这套放宽机制
- 294.0s

## 04:58  `f_0063.jpg`

- 开场
- 设计卡
- VOL.84
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 一字不差
- Mistral Vibe: 反着走
- 逐级放宽
- →g0→00
- 但开头那家公司，偏偏反着走
- 298.0s

## 05:08  `f_0064.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 2026 年 4月
- 7月
- 一个季度
- 跟claude Code 一样
- SEARCH/REPLXCE 改代码工具
- 改跟ClaudeCode一样的规则
- 308.0s

## 05:26  `f_0065.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 为什么严格反而更好？
- 我的理解
- 容错，本来是为了弥补模型的失误
- 326.0s

## 05:32  `f_0066.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 为什么严格反而更好？
- 我的理解
- 模型弱的时候
- 模型强了以后
- 容错，本来是为了弥补模型的失误
- 旧代码经常对不上
- 工具不容错→一直失败、一直重试
- 但模型强了
- 332.0s

## 05:40  `f_0067.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 猜一个最像的
- 悄悄改错地方
- “最像的位置”去改
- 340.0s

## 06:07  `f_0068.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- 同一个Agent，给不同模型换不同的工具
- GPT系列→Codex风格补丁
- Opencode
- 字符串替换工具整个拿掉
- 367.3s

## 06:10  `f_0069.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- 同一个 Agent，给不同模型换不同的工具
- GPT系列→Codex风格补丁
- Opencode
- 字符串替换工具整个拿掉
- 其他模型→继续用替换
- 按模型选编辑格式
- Aider
- Aider也是按模型选编辑格式
- 370.0s

## 06:16  `f_0070.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 严格
- 放宽
- 折中
- 还有折中做法
- 376.0s

## 06:26  `f_0071.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 不想走极端？还有折中做法
- Pi：不设相似度阈值，只做规范化
- 全角/半角
- 再精确匹配
- 智能引号
- 统一掉
- 行尾空格
- 没改到的行，保留原来的每一个字节
- 保留原来的每一个字节
- 386.0s

## 06:36  `f_0072.jpg`

- 开场
- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 2026
- make_absolute() reconstructs original indentation. This enables edit blocks to work across different
- indentation levels, a common failure mode for other systems
- Combined with fuzzy matching via
- 出处：Harness Engineering (arxiv 2609.00006）第29 页，S8.4 Aider RelativeIndenter
- 恰恰是其他系统最常见的失败原因之一
- 396.0s

## 06:42  `f_0073.jpg`

- 文件编辑
- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 2026
- 不管选哪条路，论文明确说不要做：
- 让模型按行号改代码
- 402.0s

## 06:48  `f_0074.jpg`

- 开场
- 设计卡
- VOL.84
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 按行号改
- ←前面多3一行
- 10:
- 13:
- 改错地方了
- 你想，文件只要前面改了一处
- 408.0s

## 06:58  `f_0075.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔高
- 2026
- 如果没有沙箱，直接在你电脑上跑
- Agent 的每一条命令
- Agent执行的每一条命令
- 418.0s

## 07:00  `f_0076.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔高
- 2026
- 如果没有沙箱，直接在你电脑上跑
- Agent 的每一条命令
- =你本人的权限
- 420.0s

## 07:02  `f_0077.jpg`

- 执行隔离
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 设计卡
- 2026
- 你能删的,它都能删
- 你的权限
- 你能访问的网络，它都能访问
- 422.0s

## 07:08  `f_0078.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔高
- 2026
- 真正的沙箱长什么样？
- 做得最重的是Codex
- Linux
- Bubblewrap
- Linux上Bubblewrap 做命名空间隔离
- 428.0s

## 07:14  `f_0079.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔高
- 2026
- 真正的沙箱长什么样？
- 做得最重的是Codex
- Linux
- macOs
- Windows
- Bubblewrap
- Seatbelt
- 受限令牌进程
- 命名空间隔离
- 系统自带
- Windows上用受限令牌的进程
- 434.0s

## 07:16  `f_0080.jpg`

- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 2026
- processes.
- Protected paths(.git, .agents, .codex) are re-marked read-only even when they sit
- inside a writable root.
- The result is OS-level isolation without the overhead of a container runtime.
- 出处：HarnessEngineering（arxiv2609.00006）第31页，S8.5执行与沙箱
- .codex 这些目录
- 436.0s

## 07:20  `f_0081.jpg`

- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 2026
- processes.
- Protected paths(.git, .agents, .codex) are re-marked read-only even when they sit
- inside a writable root.
- The result is OS-level isolation without the overhead of a container runtime.
- 出处：HarnessEngineering（arXiv2609.00006）第31页，58.5执行与沙箱
- 也会被重新标记成只读
- 440.0s

## 07:22  `f_0082.jpg`

- 工具加载
- 文件编辑
- 设计卡
- VOL.84
- 开场
- 执行隔离
- 2026
- 可写的项目目录
- src/
- .git/
- .codex/
- 可改
- 只读
- Agent 能改你的代码，但动不了.git 本身
- 也就是说，Agent 能改你的代码
- 442.0s

## 07:34  `f_0083.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- Gemini CLI·第二个三平台沙箱
- 每条命令执行前的环境变量
- PATH=/usr/bin
- AI/S SECDET-
- OPENAI API KEY-...
- HOME=<用户目录路径，已脱敏>
- 名字带TOKEN/SECRET/KEY的先清掉
- 命令被塞了恶意内容，也拿不到你的凭证
- 命令就算被塞进了恶意内容
- 454.0s

## 07:39  `f_0084.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- 大产品
- 都有沙箱？
- 大=有罩子？
- 111
- 看到这里，你可能会以为
- 459.2s

## 07:51  `f_0085.jpg`

- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 2026
- Observation 6. OS-level sandboxing is one of the most code-expensive capabilities in the
- corpus, and it is a choice rather than a consequence of scale. The April corpus suggested a
- size correlation (its two largest systems were its two cross-platform sandboxers); the expanded
- corpus breaks it. HERMEs, among the largest systems here, ships zero OS-level isolation primi-
- 出处：Harness Engineering (arxiv 2609.00006） 第37页， S8.5 Observation 6
- 七月版扩大样本以后
- 470.8s

## 08:03  `f_0086.jpg`

- 工具加载
- VOL.84
- 开场
- 文件编辑
- 执行隔高
- 设计卡
- 2026
- 更容易踩坑的是
- 483.4s

## 08:12  `f_0087.jpg`

- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- VOL.84
- 开场
- 2026
- OpenCode 里叫 sandbox 的东西 = Git worktree
- 同一个仓库
- 工作目录·main
- 工作目录·feature-a
- 工作目录·agent-fix
- 同时开出好几个工作目录
- 492.0s

## 08:20  `f_0088.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 设计卡
- 2026
- worktree
- 照样能联网
- 照样能删
- Agent在worktree 里跑一条命令
- 499.9s

## 08:32  `f_0089.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 我不做沙箱
- 需要就自己装扩展
- 而Pi了另一个极端
- 511.6s

## 08:40  `f_0090.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- Pi的理由
- 只做了一半的进程内沙箱
- 被误当成安全边界
- 很容易被误当成安全边界
- 520.0s

## 08:58  `f_0091.jpg`

- 开场
- 文件编辑
- 设计卡
- VOL.84
- 工具加载
- 执行隔离
- 2026
- 从零写
- 轻得多
- 系统自带
- GeminiCLI的做法是直接调
- 538.0s

## 09:06  `f_0092.jpg`

- 开场
- 文件编辑
- VOL.84
- 工具加载
- 执行隔离
- 设计卡
- 2026
- 要不要做沙箱，看 Agent 在什么环境下跑
- 开发者自己用
- 企业·共享·自动化
- 先靠审批模式控制风险
- 上系统级沙箱
- 成本没想象中高：GeminiCLI直接调用系统自带的沙箱程序
- 不从零写底层隔离，投入比Codex轻得多
- 审批和权限规则→安全那一期细讲
- 我们放到安全那一期细讲
- 546.0s

## 09:10  `f_0093.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- 2026
- 工具设计卡
- Harness设计手册3/7
- 工具加载
- 具加载：第版只给个Bash
- 550.0s

## 09:12  `f_0094.jpg`

- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔高
- 设计卡
- 2026
- 工具设计卡
- Harness设计手册3/7
- 第一版先做
- 什么信号出现再升级
- 只给一个 Bash
- 工具加载
- 551.8s

## 09:26  `f_0095.jpg`

- 文件编辑
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 设计卡
- 2026
- 工具设计卡
- Harness设计手册3/7
- 第一版先做
- 什么信号出现再升级
- 只给一个 Bash
- 输出常被截断→加读写文件
- 工具加载
- 找内容别扭→加grep、glob
- 整文件重写费Token→加搜索替换
- 超过约15个→延迟加载
- 前沿模型：精确匹配
- 文件编辑
- 就做精确匹配，旧代码必须唯一
- 566.0s

## 09:34  `f_0096.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 工具设计卡
- Harness设计手册3/7
- 第一版先做
- 什么信号出现再升级
- 只给一个 Bash
- 输出常被截断→加读写文件
- 工具加载
- 找内容别扭→加grep、glob
- 整文件重写费Token→加搜索替换
- 超过约15个→延迟加载
- 前沿模型：精确匹配
- 开源/较弱模型→加逐级放宽
- 文件编辑
- 旧代码唯一，对不上就报错
- 不要按行号改
- 先想清楚命令在哪儿跑
- 执行隔离
- 执隔离：先想清楚命令在哪跑
- 574.0s

## 09:44  `f_0097.jpg`

- 文件编辑
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 设计卡
- 2026
- 工具设计卡
- 建议存下来
- 第一版先做
- 什么信号出现再升级
- 只给一个Bash
- 输出常被截断→加读写文件
- 工具加载
- 找内容别扭→加grep、glob
- 整文件重写费Token→加搜索替换
- 超过约15个→延迟加载
- 前沿模型：精确匹配
- 开源/较弱模型→加逐级放宽
- 文件编辑
- 旧代码唯一，对不上就报错
- 不要按行号改
- 先想清楚命令在哪儿跑
- 无人值守/共享/企业→系统级沙箱
- 执行隔离
- 自己用：先靠审批
- worktree 不是沙箱
- 照着第一列先做
- 584.0s

## 09:46  `f_0098.jpg`

- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 执行隔离
- 2026
- 快满了
- 上下文
- 工具越来越多，读文件、跑命令、搜代码
- 585.6s

## 09:51  `f_0099.jpg`

- 执行隔离
- 设计卡
- VOL.84
- 开场
- 工具加载
- 文件编辑
- 2026
- 这时候，该删什么，该留什么？
- 591.4s

## 09:54  `f_0100.jpg`

- 文件编辑
- 设计卡
- VOL.84
- 开场
- 工具加载
- 执行隔离
- 2026
- 上下文满了：
- 该删什么，该留什么？
- 下一期
- 我们拆Harness 的第四个部分
- 594.0s
