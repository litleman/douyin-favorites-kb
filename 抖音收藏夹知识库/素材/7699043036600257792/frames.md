# 画面逐帧 · 分享四个绘图很好用的skill

- 原链接：https://www.douyin.com/video/7699043036600257792
- 有效画面：41 帧（均匀采样 + 场景切点，dHash 去重）

## 00:00  `f_0001.jpg`

- 接下来向你登场的是

## 00:02  `f_0002.jpg`

- scipilot-figure
- Vivid llustrationSk
- Paper Plot Skills
- 从完整数据图模板与可复用SVG架构资
- 这里是我自己在用的，一套用于复理
- SciPilot Skills family.Scientit
- VividIllustrationSkill面向论文、数学建
- 研数据可视化顾问，先思考
- 合）、196套统一SVG架构资产和7套配
- 我仔细选取了自己阅读过论文里绘
- 码：架构图还能导出为可改字、可移动模
- 重复工作。
- License MIT
- Python 3.9+
- Status
- Skill使用轻量总入口+数据图/架构图
- 这个仓库只是提供了一个起始点，
- ditaPlot·艾迪
- 使用方式。
- A Claude Code / Codex/ Cursc
- 下载完整源码·Ski安装·工作台说明·
- chart for the argument you wa
- 仅限个人、非商业使用；未经书面许
- 这些skills会随着你的复现过程不断
- PNAS/Chinese journals. Built
- AI驱动的可编辑科研绘图工价
- 复杂架构资产示例·VA-103：候选计划筛
- 如果对你有用，麻烦点一个star
- auto-configuration so Chinese
- I-guided editable scientific fi
- DNN Model
- Op
- 中文文档|English
- OpO
- 预置风格一览
- only
- Python 3.10-3.12
- Codex
- Op1
- Stars962
- 风格
- 中文文档
- ComF
- English·中文为主要说明语
- Hardware Specification
- PI
- [bar_paired_delta](#bar_paired
- SRAMCoreCore SRAM
- indows本地科研绘图Skill。
- 概览
- SRAM CoreCore SRAM
- all
- [bar_grouped_hatch](#bar_group
- 图形元素、调用Origin并验证
- IPU_code.cpp
- 科研工作者最大的画图痛点往
- co
- [line_confidence_band]
- SciPilotSkills家族的第二个成员
- ope
- nd)
- 也不会让Python预览图冒
- ope
- 科研人的四大绘图装备！
- op
- 它的首要能力是【思考与判断】
- 不确定的列单独列出来请你确
- hgtnnt

## 00:04  `f_0003.jpg`

- 第一个SciPilot Figure Skill

## 00:05  `f_0004.jpg`

- A Claude Code / Codex/ Cursor Skill that does two things in order: (1) profiles your data and recommends the right
- chart for the argurment you want to make, (2)renders it at publication grade forNature/ Science/IEEE/Elsevier/
- PNAS/Chinese journals. Built on matplotlib+seaborn +SciencePlots [static)and plotly (interactive),with CuK font
- auto-configuration so Chinese text never renders as boxes,
- 中文文档|English
- 中文文档
- 概览
- 科研工作者量大的画图痛点往往不是"不会用matplotib，而是”手上一堆数据，不知道该用什么圆把结论讲清楚。
- sc1p1lot-f1gure-sk1ll是SciPilotSkils家族的第二个成员，专做这件事
- 它的首要能力是【思考与判断】，其次才是【绘制]。
- 为什么这不只是个画图工具
- 普通画网工号
- 第一个 SciPilot Figure Skill

## 00:07  `f_0005.jpg`

- 中文文档IEnglish
- 中文文档
- 概览
- 科研作者最的画图痛点往往不是“不会matplotlib"，是"上堆数据，不知道该什么图把结论讲清楚“。
- scipilot-figure-skill是SciPilotSkills家族的第二个成员，专做这件事
- 它的首要能力是【思考与判断】，其次才是【绘制】。
- 为什么这不只是个画图工具
- 普通画图工具
- scipilot-figure-skill
- 你说“画柱状图”
- 先EDA：每列类型、样本量、分布、异常值、相关性
- 直接plt.bar()
- 再问：“你想论证什么？组间差异？关系？趋势？“
- 按数据
- 这位属干科研绘图界的选图军师
- $n=5想
- 维度

## 00:10  `f_0006.jpg`

- 中文文档
- 概览
- 研作者最的画图痛点往往不是“不会matplotlib"，是“上堆数据，不知道该什么图把结论讲清楚”。
- scipilot-figure-skill是SciPilotSkills家族的第二个成员，专做这件事
- 它的首要能力是【思考与判断】，其次才是【绘制】。
- 为什么这不只是个画图工具
- 普通画图工具
- scipilot-figure-skill
- 你说“画柱状图”
- 先EDA：每列类型、样本量、分布、异常值、相关性
- 直接plt.bar()
- 再问：“你想论证什么？组间差异？关系？趋势？“
- 按数据特征+论证目标查决策框架推荐图型
- n=5想画t均值柱时主动拦截→改用stripplot
- 维度>12时建议拆图，不硬塞
- 最后才进入绘制→期刊规范→自检→导出
- 手里一堆实验数据不知道画什么图？

## 00:12  `f_0007.jpg`

- 最后才进入绘制→期刊规范→自检→导出
- 核心工作流（8步）
- 0.理解任务
- 一这张图要论证什么?数据在哪?
- 1.部析数据
- 一profile_data.py：列类型/样本量/分布/异常/相关
- 2.选图
- —chartselection.md：按数据形态+论证目标决策
- ↓(主动拦截→viz_pitfalls.md)
- 3.查规范
- —journal_specs.md：栏宽/字号/DPI/字体
- 4.配环境
- —setup_style.py：期刊预设+CJk字体
- 5.绘制
- —plot_recipes.md：9类图配方
- 6.自检闭环—程序检visual_qa+AI读图visual_review.md（缺字/裁切/重叠/对齐→回改）
- 7.导出
- 一export_figure.py：多格式+按最终尺寸+灰度预览
- 它会先分析数据分布异常值和变量关系
- 2.1新增：出图后的

## 00:14  `f_0008.jpg`

- 最后才进入绘制+期刊规范→自检
- 核心工作流（8步）
- 异常值
- 理解任务
- 一这张图要论证什么？数据在哪？
- 1.剖析数据
- 一profile_data.py：列类型/样本量/分布/异常/相关
- 2.选图
- —chartselection.md：按数据形态+论证目标决策
- 变量关系
- ↓(主动拦截→viz_pitfalls.md)
- 3.查规范
- 一journal_specs.md：栏宽/字号/DpI/字体
- 4.配环境
- —setup_style.py：期刊预设+CJk字体
- 5.绘制
- —plot_recipes.md：9类图配方
- 6.自检闭环
- 一程序自检visual_qa+AI读图visual_review.md（缺字/裁切/重益/对齐→回改）
- 7.导出
- export_figure.py：多格式+按最终尺寸+灰度预览
- 它会先分析数据分布异常值和变量关系
- 2.1新增：出图后的

## 00:18  `f_0009.jpg`

- Scatter plot with regression trend
- 100
- 80
- 60
- 40
- 20
- 10
- 20
- 3C
- 60
- 折线图 散点图 热力图都能安排

## 00:22  `f_0010.jpg`

- 发现□题
- 回到对应步骤改图→重渲→再读，直到通过
- •程序抓确定性问题：visual ga.audit_layout（）同时盯warning+logging两条通道拦截缺字乱码，并查字越界
- 裁切、刻度标签重叠。
- ●AI读图抓感知性问题：渲成PNG后多模态读图能力核对图例是否压数据、图a/b/c是否对齐、配色灰度可分
- 这些程序查不出。
- •图标签一行对齐：layout_tools.add_panel_labels(fig)用统figure坐标让a/b/c/d横竖成线，不再摆易错
- ●字体兜底：setup_style全模式默认修负号框+自动配CJK字体，从源头少出乱码。
- 详见references/visual review.md。
- 五条硬性原则
- 1.按最终尺寸出图不二次缩放—figsize=(3.5，2.625）直接定Nature单栏
- 2.矢量优先数据图PDF/SVG/EPS；照才用TIFF/PNG；绝不JPEG
- 3.配色对色言友好一默认Okabe-Ito，加冗余编码，出图前查灰度
- 4.字号在最终尺寸下可读—7-9
- 还会检查配色字体和排版
- 5误美必有
- 图注必须写

## 00:24  `f_0011.jpg`

- ●字体兜底：setup_style全模式默认修负号框+自动配CJK字体，从源头少出乱码。
- 详见references/visual review.md。
- 五条硬性原则
- 1.按最终尺寸出图不二次缩放—figsize=(3.5，2.625）直接定Nature单栏
- 2.矢量优先一数据图走PDF/SVG/EPS；照片才用TIFF/PNG；绝不JPEG
- 3.配色对色友好一默认Okabe-Ito，加冗余编码，出图前查灰度
- 4.字号在最终尺寸下可读—7-9pt，最小6pt
- 5.误差必有交代图注必须写清SD/SEM/95%CI+n+检验方法
- 主动拦截的画图错误（精选）
- 完整15条在references/viz pitfalls.md
- P1：n<10/组的均值柱掩盖分布→改箱线+stripplot
- P2：双Y轴的“相关“是作图者
- 主打一个先想清楚再动手画
- P3：饼图与3D图-横向柱

## 00:26  `f_0012.jpg`

- 入口
- 名称
- 负责的任务
- Vivid llustration Skill
- 任务分流、整篇论或整题混合图集规划，以及
- L.md
- vivid-illustration-
- 场景插图等路线分派
- skil1
- nnels/vivid-figure-
- Vivid Figure Skill
- 145个数据图配方、3套完整组合、数据适配、保
- /SKILL.md
- vivid-figure-skill
- 与审图
- Vivid Architecture
- SVG架构、部件复、AVB、语义配、字体与
- nnels/vivid-architecture-
- Diagram Skill
- PPTX；按需使用Draw.io/TikZ/HTML/Mermaic
- gram-skill/SKILL.md
- vivid-architecture-
- 技术图路线
- diagram-skil1
- 画数据图时不加载架构图规则；单独画架构图时不加载数据图规则。整题同时包含两类图件时，由总入口先规
- 每张图分派对应通道。共享资源按实际需要读取，两个通道的默认配、审图与交付规则各效。
- 一个完整安装包。
- 第二个 Vivid Illustration Skill
- 包；宿主也不一定

## 00:28  `f_0013.jpg`

- 两个绘图通道
- 根目录SKILL.md负责识别任务和分派，不要求每次绘图都加载数据图与架构图的整套规则。已经明确图件类型时，可
- 以直接让助手读取对应子入口。
- 科研绘图素材库
- 入口
- 负责的任务
- Vivid Illustration Skill
- 任务分流、整篇论文或整题混合图集规划，以及科学
- SKILL.md
- vivid-illustration-
- 场景插图等路线分派
- skill
- channels/vivid-figure-
- Vivid Figure Skill
- 145个数据图配方、3套完整组合、数据适配、保真
- skill/SKILL.md
- vivid-figure-skill
- 与审图
- Vivid Architecture
- SVG架构、部件复用、A/B、语义配色、字体与
- channels/vivid-architecture-
- Diagram Skill
- PPTX；按需使用Draw.io/TikZ/HTML/Mermaid
- diagram-skill/SKILL.md
- vivid-architecture-
- 技术图路线
- diagram-skil1
- 单独画数据图时不加载架构图规则；单独画架构图时不加载数据图规则。整题同时包含两类图件时，由总入口先规划，
- 再为每张图分派对应通道。共享资源按实际需要读取，两个通道的默认配色、审图与交付规则各自生效。
- 这仍是一个完整安装包。channe
- 这位属干科研绘图素材库
- 的资源包；宿主也不一定自动发
- 现子目录的Skill。模板、架构
- vivid-illustration-skill包根
- 目录。

## 00:30  `f_0014.jpg`

- 两个绘图通道
- 根目录SKILL.md负责识别任务和分派，不要求每次绘图都加载数据图与架构图的整套规则。已经明确图件类型时，可
- 以直接让助手读取对应子入口。
- 入口
- 名称
- 负责的任务
- Vivid Illustration Skill
- 任务分流、整篇论文或整题混合图集规划，以及科学
- SKILL.md
- vivid-illustration-
- 场景插图等路线分派
- skill
- channels/vivid-figure-
- Vivid Figure Skill
- 145个数据图配方、3套完整组合、数据适配、保真
- skill/SKILL.md
- vivid-figure-skill
- 与审图
- Vivid Architecture
- SVG架构、部件复用、A/B、语义配、字体与
- channels/vivid-architecture-
- Diagram Skill
- PPTX；按需使用Draw.io/TikZ/HTML/Mermaid
- diagram-skill/SKILL.md
- vivid-architecture-
- 技术图路线
- diagram-ski11
- 单独画数据图时不加载架构图规则；单独画架构图时不加载数据图规则。整题同时包含两类图件时，由总入口先规划，
- 再为每张图分派对应通道。共享资源按实际需要读取，两个通道的默认配、审图与交付规则各效。
- 这仍是一个完整安装包。chanr
- 它内置7148个数据图模板
- 资源包；宿主也不一定自动发
- 现录的Skill。模板、架
- vid-illustration-skill包根
- 目录。

## 00:32  `f_0015.jpg`

- 文件式AI Skill
- 普通本地绘图工作台
- 完整Agent 工作台
- 主要入口
- SKILL
- manage-py serve
- manage.py agent
- 在能
- 执行代码、看图
- 自己搜索模板、导入数
- 操作方式
- 手动编辑，或在网页中对话绘图
- 的Al
- 描述任务
- 据、编辑图形
- 是否需要模型
- 需要
- 1助手
- 不需要
- 手动操作不需要；对话时需要
- 表格、字段对应、图形
- 原数据图编辑器+选图、数据整
- 数据图
- 完整
- 、审图、复现
- 编辑与导出
- 理、修改和图片检查
- 6套SVG资产、源码改
- 可浏览架构资源；不提
- 模块编辑、单候选架构Agent、版
- 架构图
- 造、A/B候选与最终交付
- 供架构编辑API
- 本与导出
- 新建架构图的
- 支持；可并或依次生成两份
- 当前是单画布、单候选，未实现完
- 不提供
- A/B流程
- 独立结果
- 整A/B调度与成对交付
- Python
- 3.10+
- 3.11+
- 详细说明
- 安装与宿主要求
- 工作台说明
- 数据图Agent/架构Agent
- 只想看图时，下载并解压仓库后，可以直接浏览器打开workbench/index.html、catalog/index.html或
- architecture/index.html。GitHub页面中的HTML链接用于查看件；交互图库请在本机打开。数据编辑、生成新图
- 和架构模块编辑需要下面的本地服务
- 196套SVG架构图素材
- 快速开始

## 00:36  `f_0016.jpg`

- 蓝天绿地·8色
- 柔绿森林·8色
- VIVID NGURES / COLOR STUOY
- VIVID HGURES / COLOR STUDY
- 配色方案
- 蓝天绿地
- 配色方案
- 柔绿森林
- 007
- RESAA
- AT
- HEINCMI
- OCSO1
- 数点
- 小提琴分布
- AL
- 3小琴分布
- 不管是数学建模实验报告还是日常数据展示

## 00:38  `f_0017.jpg`

- Featane 1
- 154.12
- 盐山海
- T实验报告
- 维叠色块
- D营色块
- Sccrx
- Sarrc ke
- Scort
- Sarsike
- id-5gn
- 粉彩少女·8色
- 海洋清风·8色
- VIVD FIGURES / COLOR STUDY
- VIVD RIGURES / COLOR STUDY
- 配色方案
- 粉彩少女
- 配色方案
- 海洋清风
- CCEAN MEEZE
- IA12
- RAAACAG
- AIRC
- FEIASK
- 截点孩
- 小号分布
- A散点
- 小琴分布
- 不管是数学建模实验报告还是日常数据展示

## 00:40  `f_0018.jpg`

- 配色方案
- 粉彩少女
- 配色方案
- 海洋清风
- WNIL EOSSOM
- CXCEAMMHEZE
- AAEEET
- AAAAINI
- MXIVE1
- PGIAEIC
- A数点藏
- 小号分布
- A.散点
- 小提号分布
- Featze1
- Grtiet
- 盐山
- D维叠色块
- 强山
- D叠色块
- 1U U0
- MJ
- 5core
- 5ccre
- 数据图Skill未指定配时默认使橄榄杏棕，数据图工作台图库预览使用粉彩少；架构图默认沿用资产的语义配。
- 同一任务的补图和修图沿用已选配色；也可提供一组自定义HEX色值。换色不应顺带改变已选布局、字体、透明度和图
- 都能找到参考
- 架构图通过语义角色映射使用项目色板：同
- 容器和深描边可属于同一身份，正、中性

## 00:42  `f_0019.jpg`

- 自动修复次数有限，与文件式Skill的候选修正规则不同。
- 继续对话时以当前已保存作品为起点；先前手动位移和标签应保留。发生并发版本冲突时保留候选结果，不直接覆盖人
- 工版本。网页目前不提供任意SVG导入、路径节点编辑、模块缩放、自动排版或自动布线；长标签也不会自动可靠地重
- 排整张图。
- 模块编辑器操作·架构Agent流程与边界
- 数据图：保留完整模板与原有编辑能力
- 数据图仍包含145个配方+3套完整组合模板，通过说明卡、预览、数据要求与完整源码统一检索。可以直接指定模
- 板，也可以只描述比较目标，让A先理解数据再选图。
- 环形分组对比柱状图
- 雷达山脊融合图
- 三维分组渐变柱状图
- GrouadiagPI
- 生成图片的同时还能保留绘图源码

## 00:44  `f_0020.jpg`

- 数据图仍包含145个配方+3套完整组合模板，通过说明卡、预览、数据要求与完整源码统一检索。可以直接指定模
- 板，也可以只描述比较目标，让A先理解数据再选图。
- 环形分组对比柱状图
- 雷达山脊融合图
- 三维分组渐变柱状图
- GroundingPI
- 立体方块相关性
- SHAP特征贡献
- 小提琴+Pearson组合
- 热图
- 组合
- 后面想改颜色调布局也比较方便
- 1.00
- .34

## 00:46  `f_0021.jpg`

- 立体方块相关性
- SHAP特征贡献
- 小提琴+Pearson组合
- 热图
- 组合
- 0182
- 0044
- 0040
- 1.0
- USE
- LIV
- 0372
- 0.75
- ATT
- 0.145
- 0.50
- PBC
- .0.045
- 0.25
- B1
- 0.005
- 0.00
- EVA
- VAA VV NS
- 0.059
- -0.25
- AWA
- -0.50
- SN
- -0.75
- ETH
- HL3
- −1.00
- Residual
- USE
- ATT
- PBC
- EVA
- AWA
- SN
- ETH
- 这些预览展示模板设计，使用示例数据或参考图数据，不是用户实验结果。环形分组图的默认柱长按每个任务内部的最
- 小值与最大值缩放，柱长仅可在同一任务内比较；跨任务读取原始数值，或明确改用共享尺度。
- 后面想改颜色调布局也比较方便
- 可表达的数据与任务

## 00:48  `f_0022.jpg`

- 选取了阅读过论绘图风格很有参考价值的各种图表，具有很强的参考意义，能极程度减少绘图时
- 库只是提供了个起始点，从9张真实论图表中提炼出系统化风格参数，持按风格填数据和从图复现
- kills会随着你的复现过程不断优化。
- 寸你有用，麻烦点一个star，鼓励我们不断优化这个仓库！
- 预置风格一览
- 风格
- 类型
- 来源论文
- 关键特征
- oaired deltal(#har nairer
- 第三个 Paper Plot Skills
- 柱+增益头，serif字体

## 00:49  `f_0023.jpg`

- 我仔细选取了自己阅读过论文里绘图风格很有参考价值的各种图表，具有很强的参考意义，能极大程度减少绘图时候的
- 重复工作。
- 这个仓库只是提供了一个起始点，从9张真实论图表中提炼出系统化风格参数，支持按风格填数据和从图复现两种
- 使用方式。
- 这些skills会随着你的复现过程不断优化。
- 如果对你有用，麻烦点一个star，鼓励我们不断优化这个仓库！
- 预置风格一览
- 风格
- 类型
- 来源论文
- 关键特征
- 柱状
- [bar_paired_delta](#bar_paired_delta)
- MemEvolve
- 配对柱+增益箭头，serif字体
- 柱状
- 分组柱+斜线填充主方法，柱顶数
- [bar_grouped_hatch](#bar_grouped_hatch)
- SPICE
- [line_confidence_band]
- 这位属干绘图风格复刻选手
- 平滑+置信区间阴影，LaTeX
- (#line_confidence_band)

## 00:52  `f_0024.jpg`

- 风格
- 类型
- 来源论文
- 关键特征
- 柱状
- [bar_paired_delta](#bar_paired_delta)
- MemEvolve
- 配对柱+增益箭头，serif字体
- 柱状
- 分组柱+斜线填充主方法，柱顶数
- [bar_grouped_hatch](#bar_grouped_hatch)
- SPICE
- [line_confidence_band]
- 折线
- Self-
- EMA平滑+置信区间阴影，LaTeX
- (#line_confidence_band)
- Distillation
- 字体
- [line_training_curve]
- 折线
- 垂直断点线+水平参考线，sans-
- DAPO
- (#line_training_curve)
- serif
- [1ine_loss_with_inset]
- 折线
- L形spine+轴端箭头+右侧zoom
- SiameseNorm
- (#line_loss_with_inset)
- inset
- 散点
- [scatter_tsne_cluster]
- t-SNE聚类+圆角彩色注释框，点
- MemGen
- (#scatter_tsne_cluster)
- 线网格
- [scatter_broken_axis]
- 散点
- Meta-Harness
- 折断X轴双面板，多marker类型
- (#scatter_bro
- 看到一张排版不错的学术图表不知道怎么画？
- 双方法对
- [radar_dual

## 00:54  `f_0025.jpg`

- (#line_confidence_band)
- Distillation
- 字体
- [line_training_curve]
- 折线
- 垂直断点线+水平参考线，sans-
- DAPO
- (#line_training_curve)
- serif
- [1ine_loss_with_inset]
- 形spine+轴端箭头+右侧zoom
- (#line_loss_with_inset)
- inset
- 迷茫
- [scatter_tsne_cluster]
- t-SNE聚类+圆彩注释框，点
- (#scatter_tsne_cluster)
- 线网格
- [scatter_broken_axis]
- 折断X轴双面板，多marker类型
- (#scatter_broken_axis)
- 正八边形虚线同格，双法对
- [radar_dual_series](#radar_dual_se
- Skills
- Skill
- 看到一张排版不错的学术图表不知道怎么画？
- plot-from-
- 风格画我的
- data
- 数据"

## 00:56  `f_0026.jpg`

- (#scatter_tsne_cluster)
- 线网格
- [scatter_broken_axis]
- 散点
- Meta-Harness
- 折断X轴双面板，多marker类型
- (#scatter_broken_axis)
- 边形虚线同格，双法对
- [radar_dual_series](#radar_dual
- 迷茫
- Skills
- Skill
- 触发方式
- plot-from-
- 选择上方任意反
- bar_grouped_hatch 风格画我的
- data
- plot-from-
- 上传论文截图，
- 我复现这张图“
- image
- matplotlib脚本
- 原图与复现总览
- 可以参考它的现成风格
- 图名
- 原图
- 复现图

## 00:58  `f_0027.jpg`

- (#scatter_tsne_cluster)
- 线网格
- 散点
- [scatter_broken_axis]
- Meta-Harness
- 折断X轴双面板，多marker类型
- (#scatter_broken_axis)
- 雷达
- 正八边形虚线同格，双法对
- [radar_dual_series](#radar_dual_series)
- DoRA
- Skills
- Skill
- 说明
- 触发方式
- plot-from-
- 选择上方任意风格，填入你的数据，生成dpi=300论
- "用bar_grouped_hatch风格画我的
- data
- 数据"
- plot-from-
- 上传论截图，动分析例/字体/配并复现为
- “帮我复现这张图“
- image
- matplotlib脚本
- 原图与复现总
- 也能根据参考图片分析字体配色和布局
- 图名
- 原图
- 复现图

## 01:00  `f_0028.jpg`

- Skills
- Skill
- 说明
- 触发方式
- plot-from-
- 选择上任意风格，填入你的数据，生成dpi=300论
- "用bar_grouped_hatch风格画我的
- data
- 数据"
- plot-from-
- 上传论截图，动分析比例/字体/配并复现为
- “帮我复现这张图”
- image
- matplotlib脚本
- 原图与复现总览
- 图名
- 原图
- 复现图
- owi-Werkfaree
- CK-Pro
- bar_memevolve
- 也能根据参考图片分析字体配色和布局

## 01:02  `f_0029.jpg`

- 图名
- 原图
- 复现图
- CK-Pro
- bar_memevolve
- GAI
- bar_spice
- LiveCodeBench v6
- 0.50
- LiveCodelBerac v6
- 0.45
- Koenooy
- 0.45
- 0.40
- line selfdistill train
- 0.35
- SDPO
- GRPO
- 0.30
- Claude Sonnet 4
- SDPO
- GNO
- Caale Sxet 1
- 再生成对应的绘图代码
- Nualber of Gratutiums
- 1Sk
- Madel scaling (Qwen3)

## 01:04  `f_0030.jpg`

- bar_spice
- LiveCodeBench v6
- LiveCodeBenr v6
- 0.50
- B.1
- 0.45
- 0.40
- line selfdistill train
- 0.35
- SDPO
- GRPO
- 0.30
- Claude Sonnet 4
- 0.1
- SDPO
- GHPO
- 5000
- 10000
- 15000
- 20000
- Caole Saewt 1
- Number ofGenerations
- 15k
- Nuloer of Grseretiems
- Model scaling (Qwen3)
- 0.5
- 0.4-
- AoeunooV
- 0.3-
- line_selfdistill_scale
- 0.2-
- 0.1
- 0.6
- 属干是好看的图不用每次从零研究了

## 01:07  `f_0031.jpg`

- EditaPlot·艾迪图
- AI驱动的可编辑科研绘图工作流
- Al-guided editable scientific figures
- license
- Apache-2.0
- platform
- Windows 10/11 x64 only
- Python 3.10-3.12
- Codex Skill
- Origin
- 2021-2026b target
- fully verified 2024b
- Stars
- 962
- English·中文为主要说明语言
- 把EditaPlot做成了一个面向Codex的Windows本地科研绘图Skill。
- 你把自己的实验数据交给它后，它会依次理解
- 据、逐列说明途、推荐图形、请你确认图形元素、调Origin并验证结果，最后成可编辑OPJU，同时导出
- NG、PDF、TIF。
- 不希望它只是一套“替换数字”的静态模板
- 第四个 EditaPlot
- 成图。科学含义和最终选择始终由你
- ：遇到把握不的数据，EditaPlot会
- 会擅自补列、拟合或推断结论。

## 01:10  `f_0032.jpg`

- 先理解数据，再决定画什么
- 很多科研表格并不是“每个数字都要画”。我会先把每一列放进下面种途，并用大白话请你确认：
- 用途
- 在图中怎么处理
- 主要证据
- 作为实测点、主曲线、柱体等核元素绘制
- 可见辅助
- 作为背景、拟合线、残差、参考线或物相刻线绘制
- 仅用于计算或验证
- 保留用于权重、筛选、坐标或布局，不画成曲线
- 保留但不绘制
- 留在数据映射和可编辑项目中，图上不显示
- 仍不确定
- 暂停规划，先问清楚用途，不能自动猜成新曲线
- 确认时你会看到“这是什么数据、哪些列会画、哪些列不会画、会出现哪些图形元素、哪些计算不会动做”。只要源
- 件、列映射或理解结果发生变化，这次确认就会失效，需要重新核对。
- GSAS/GSAS-IIXRD
- 只要电脑安裝了兼容版本的Origin

## 01:12  `f_0033.jpg`

- 仍不确定
- 暂停规划，先问清楚用途，不能自动猜成新曲线
- 确认时你会看到“这是什么数据、哪些列会画、哪些列不会画、会出现哪些图形元素、哪些计算不会动做”。只要源
- 件、列映射或理解结果发生变化，这次确认就会失效，需要重新核对。
- GSAS/GSAS-IlXRDRietveld示例
- 我已为普通XRD、GSAS-IlPowderCSV和PublicationCSV加入专门的理解规则。以精修表为例，EditaPlot可以把
- Observed识别为实测点、Calculated识别为计算线，并按件实际提供的内容加Background、Difference和具备明
- 确身份的Phase刻线；weight、Q、Used、diff/sigma、Axis-limits等列会保留为辅助或控制数据，不会被误画
- 成强度曲线。
- PublicationCSV中已经带显示位置的Diff会按源值直接绘制，不会再次偏移。我也不会动计算背景、差值、Rwp、
- x，或替你识别物相和峰归属。仓库内提供了
- example gsas_powder.csv
- 与example gsas_publication.csv,可以先拿
- 它们熟悉格式。
- 用参考图告诉我“想要这种表达”
- 你也可以上传一张PNG、JP
- 插图、点线柱等图形元素、
- 只要电脑安裝了兼容版本的Origin
- 数据编码和有限的视觉风格

## 01:13  `f_0034.jpg`

- 我已为普通XRD、GSAS-IlPowderCSV和PublicationCSV加入专门的理解规则。以精修表为例，EditaPlot可以把
- Observed识别为实测点、Calculated识别为计算线，并按件实际提供的内容加入Background、Difference和具备明
- 确身份的Phase刻线；weight、Q、Used、diff/sigma、Axis-limits等列会保留为辅助或控制数据，不会被误画
- 成强度曲线。
- PublicationCSV中已经带显示位置的Diff会按源值直接绘制，不会再次偏移。我也不会自动计算背景、差值、Rwp、
- x²，或替你识别物相和峰归属。仓库内提供了examplegsaspowder.csv
- example gsaspublication.csv,可以先拿
- 它们熟悉格式。
- 用参考图告诉我“想要这种表达”
- 你也可以上传一张PNG、JPEG或TIFF参考图。我会先把它理解为“图形简报”：提取面板、插图、点线柱等图形元素、
- 数据编码和有限的视觉风格，再把适合当前模板且有用户数据支撑的部分列出来请你单独确认。
- 这条路线不会从像素反推实验数据，不复制参考图中的数值、文字、拟合结果、物相、Loqo或水印，也不会把参考图
- 片塞进OPU。它的目标是安全借鉴图形语法，而不是承诺任意图片1：1复刻；当前模板表达不了的关键元素会明确拒
- 绝或保留模板默认值。
- 参考图只是建议，你自己
- 画幅比例，以及图例
- 就可以通过Codex调用它进行数据绘图
- 是否显示、是否无框和方
- 哪些因当前模板尚未

## 01:14  `f_0035.jpg`

- 确身份的Phase刻线；weight、Q、Used、diff/sigma、Axis-limits等列会保留为辅助或控制数据，不会被误画
- 成强度曲线。
- PublicationCSV中已经带显示位置的Diff会按源值直接绘制，不会再次偏移。我也不会动计算背景、差值、Rwp、
- x，或替你识别物相和峰归属。仓库内提供了example gsas powder.csv与example gsas_publication.csv,可以先拿
- 它们熟悉格式。
- 用参考图告诉我“想要这种表达
- 你也可以上传张PNG、JPEG或TIFF参考图。我会先把它理解为“图形简报”：提取板、插图、点线柱等图形元素、
- 数据编码和有限的视觉风格，再把适合当前模板且有用户数据支撑的部分列出来请你单独确认。
- 这条路线不会从像素反推实验数据，不复制参考图中的数值、字、拟合结果、物相、Logo或水印，也不会把参考图
- 塞进OPU。它的目标是安全借鉴图形语法，而不是承诺任意图1：1复刻；当前模板表达不了的关键元素会明确拒
- 绝或保留模板默认值。
- 参考图只是建议，你自己的明确选择优先。你可以直接指定想要的系列颜色、线宽、填充透明度、画幅比例，以及图例
- 是否显示、是否无框和放置位置。我会在绘图前逐项告诉你哪些会采用、哪些暂时保留模板默认、哪些因当前模板尚未
- 验证而拒绝；不会把“你可以提出偏好“句装成“所有模板都已白动
- 老图和外观偏好都不能改写原始数
- 据、列用途、结合能轴方
- 就可以通过Codex调用它进行数据绘图

## 01:15  `f_0036.jpg`

- 你也可以上传一张PNG、JPEG或TIFF参考图。我会先把它理解为“图形简报"：提取板、插图、点线柱等图形元素、
- 数据编码和有限的视觉风格，再把适合当前模板且有用户数据支撑的部分列出来请你单独确认。
- 这条路线不会从像素反推实验数据，不复制参考图中的数值、字、拟合结果、物相、Logo或印，也不会把参考图
- 塞进OPU。它的目标是安全借鉴图形语法，而不是承诺任意图1:1复刻；当前模板表达不了的关键元素会明确拒
- 绝或保留模板默认值。
- 参考图只是建议，你自己的明确选择优先。你可以直接指定想要的系列颜色、线宽、填充透明度、画幅比例，以及图例
- 是否显示、是否框和放置位置。我会在绘图前逐项告诉你哪些会采、哪些暂时保留模板默认、哪些因当前模板尚未
- 验证而拒绝；不会把“你可以提出偏好”包装成“所有模板都已动持”。对XPS，参考图和外观偏好都不能改写原始数
- 据、列用途、结合能轴方向、峰组分身份或稳定的单区域渐变填充API。
- 也就是说，你可以在三种式中选择：直接使用模板默认；让参考图提供近似风格建议；或给出精确自定义值。三者冲
- 突时，以你明确确认的精确值为准，但仍须通过当前模板的能力和反读门禁。
- XPS想精确改样式时，我建议你直接这样说：“Raw#173F5F、Envelope#C94C4C，线宽2.4pt、填充透明度
- 38%、画幅18x18cm，隐藏图例；科学含义保持不变。“我会把确认值冻结到--visual-style-json，不合法的精确
- 值会直接请你修正，不会静默退回默认。
- Star趋势
- 就可以通过Codex调用它进行数据绘图

## 01:18  `f_0037.jpg`

- 第一次远图，可以先看这张表
- 你想回答的问题
- 优先考虑
- 最少数据结构
- 比较多条光谱或随条件变化的曲线
- XPS/XRD/PL/UV-Vis/FTIR/NMR等谱线
- 共用X+—列或多列Y
- 比较组间水平并展示不确定性
- 柱状图、折线误差图或森林图
- 类别/X+数值+明确的SD/SEM/C
- 展示原始分布和离群形态
- 原始点、箱线、小提琴或Raincloud
- 组别+每个原始观测值
- 展示规则矩阵
- 热力图或混淆矩阵
- 行标签+多列数值矩阵
- 展示正权重流量或组成传递
- 桑基图
- Source + Tarqet + Value
- 比较多个阶段的定向、正负和权重
- 环形有向加权网络
- Panel+Source+Target+Weight;Sign可选
- 展示医学模型证据
- ROC/PR/校准/DCA/Bland-Altman等
- 预先计算的坐标或统计量
- Butio aros -Sarsie sze (8-22)
- R80
- Condition
- Cyeie 1 (mA)
- Cycde 2 (mA)
- (vu) suauuno
- 最方便的是 还能保存可编辑的Origin工程文件

## 01:20  `f_0038.jpg`

- 展示规则矩阵
- 热力图或混淆矩阵
- 行标签+多列数值矩阵
- 展示正权重流量或组成传递
- 桑基图
- Source + Target + Value
- 比较多个阶段的定向、正负和权重
- 环形有向加权网络
- Panel+Source+Target+Weight;Sign 可选
- 展示医学模型证据
- ROC/PR/校准/DCA/Bland-Altman等
- 预先计算的坐标或统计量
- Condition
- Exposure
- SoitDotyDanhed Denaty ai 1oca cat
- Cyoke2(mA)
- Cyoin1(mA
- (vu)vuaung
- -0.4
- -0.2
- 0.0
- Potential (V)
- 02
- 0.4
- 0.6
- 0.8
- Etect scoee
- (B/M)
- 后续修改坐标轴调整曲线和导出图表都比较方便
- Temperature (C)
- z(a)

## 01:22  `f_0039.jpg`

- Corerol
- Low
- Condition
- -Dashet Denety (mu]
- Biessine toeat ioe
- Cycis 1 (mA)
- Cyce 2 (mA)
- (vua)ueuung
- -0.4
- -0.2
- 0.0
- Potentilal (V)
- 0.2
- 0.4
- 06
- 0.8
- Enect scere
- (6)M)
- (0)_Z-
- 50
- 100
- 200
- 256
- 300
- Temperabure (°C)
- z(a)
- 后续修改坐标轴 调整曲线和导出图表都比较方便
- Treatnent (*/SEM)
- ontrol(-SD)
- Sampke B (mA cm-2)
- argie A (mA cm-2)

## 01:24  `f_0040.jpg`

- eeatFoeWg
- (BM)
- (0)Z-
- Caa
- 50
- 100
- 1tc
- 200
- 160
- 300
- 10
- 15
- 25
- Caien
- Temperature (C)
- z(Q)
- unog
- Otserved value
- 5.5
- 5.0
- Control (+/-SD)
- Samgle A (mA cm-2)
- Samgke B (mAcm-2)
- angeA
- ung
- Time (h)
- 20
- -0.2
- 0.0
- 02
- Potential (V)
- 0.4
- 0.6
- 0.0
- 安装地址和使用文档都整理好了

## 01:26  `f_0041.jpg`

- 点赞关注
- 收藏
