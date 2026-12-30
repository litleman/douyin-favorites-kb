# 画面逐帧 · AI审稿四个维度，我按顺序拆了一遍

- 原链接：https://www.douyin.com/video/7703779954042932520
- 有效画面：17 帧（均匀采样 + 场景切点，dHash 去重）

## 00:00  `f_0001.jpg`

- B938
- 开始
- 插入
- 编银
- 页面
- 批注
- 工具
- 保护
- 转换
- WPS AI
- 未上云
- C分享
- 86.42%
- 1(1/29)
- 选择
- PDF转换输出为图片拆分合并
- 缅放
- 旋转文档回单页朋双页连续间读同读模式
- 查找替换编内容识别表格截图对比文件压缩划词翻译
- 全文译
- fusion model is learned to operate wthin that latemt domain
- and the intemsediate difusion features with VFM repeesenta-
- while kocping the pretrained visual sokenizer fronen.
- Bians (cg. DNOv3 [50]) andis opeimized cnd-o-<nd with
- SpeeDift:ScalablePixel-AnchoredEnd-to-EndLatentDiusionModel
- Recent advanoes in LDMs have largely focused on cn-
- both dilfusion and VAE.
- hancing the VAEs by leveraging visicn foundation models
- Oar final method, SpeDiff, is a single-stagecnd-lo-end
- (VFMs) [1X, 40, 45, 50, 61]. Despite theirsuccess, VAEs
- Lateat difusion framework that joinely trains theVAE and
- Bingliang Zhang12.
- Wenda Chut2
- Yizhuo Li1
- Linjie Yang'
- tmained with reconstructicn objectives primarily capture low-
- Bions (sec FigIb), simplifying the conventiomal rwo-stage
- difasicm model froen scralch without stop-gradient opera-
- Yisong Yue²
- Katherine L. Bouman2
- Yang Song
- Qiushan Guo
- directly associate with suffcient semantic kaowlodge.pos-
- level pixel staistics, resolting in latent spaces that do noe
- pipeline whilesubstantially acelerating dirfusion conver-
- ing challenges for the difasion model to leam efficiently.
- gence (see Fig. Ie)and improving scaling effect (see Fig.Id).
- 1ByteDance Seed2Califormia Institute ofTechnology
- Meta
- supervie pretmined VFMs, recent works cither incorporate
- Moeivated by semantically rich repeescntations freen self.
- compare SpeeDiff variants with and withoer REPA++. The
- To assess the conenbutioe of represcntation aligrnent. we
- representationalignmen to a VFM [33. S] or directly re-
- mxdel witbout aligamcnt achicves an FID or2.42 seming
- Vanle SiT
- SpeeDIf (te REPA++)
- place the VAE cncoder with a VFM [3, 5, 49.63]. These
- VFM alignment, wheress incoeporating REPA+ further re-
- a ngw sate-of-the-art among mcthos that co not rely on
- MAE Duote
- REPA
- REAL
- 10
- ing efficiency aasd penerative qualiry.
- approaches have achicvod remarkable improvenncnts in train-
- SoeeOrt (mo REA++)
- madel usinga eticient 32xcompessed VAE achicves an
- duces thc FIDto1.50.ForhmagcNet512×512.SpeeDi-XL.
- (aoutpnb aM) Cu
- SpoeDIt (! REPA+)
- VFMs, mach less anention has been given to enhancing i
- In contrast to improving the visual tokenizer through
- FID of 1.53 without guidance.
- Bte 2 D n T
- >140x faster
- via cnd-to-ead optimmization with direct feedback froen the
- dilfusioo model training. This idea can in fact be tracod back
- 2.Background
- Datatin
- 6lx taster
- to L.SGM [54]. wbese the VAE and diffusion model were
- jointly rained. However, vanila end-to-end taining was
- Variational autoencoder as tokenizer. Visual tokenizens
- found to degrade overall perfonance, a phenomnencn that
- fed [35, S5] Iatent representations. We focuson coetinuous
- cmploy cither continuous [32, 46], discrete [10, 30],or uni-
- has also becn revisined in recent stafies [33].We believe that
- cnabling oruly cnd-to-cad opeimization holds the polential to
- tokenizers for visaal genenation, which are predominantly
- 11
- s0C 1800
- 20
- 60 10
- 200
- farther push the performance limits of LDMs. yet existing
- Such VAE-based tokenizers huve becone a fundamental
- implemented using vatiaticeal autoencodees (VAEs) [28, 46].
- Dteson FLOPs (G)
- aeproaches sil lack cffecaive mechanisms to sopport tha.
- .Tae 1DM1
- h. SpeeDilr ierni
- .Iopenat apood on 256 peartin
- d. Smpnl walabliy oe 512 gonemioe
- In this paper, we focus on the coec idea of embarncing
- component of modem texl-to-image and video generation
- the VAE: shrough end to-ed dinet grademe feedhack from
- systems[15,29,32, 43,55].
- Formally.theVAE encoder porametcrized by o, defines
- Figore 1. Overview of SpeeDir for end-to-end joint training of VAE and diffusion model from seratch. (a) Corcntional rwo-tags
- L.DM taining. a CNN-bened VONE [2i] in firttrained nd then froren, after which a dilfuion (sally a DiT [41 I in trained on its laaret
- difision raining,and show that aowing the latent space to
- evolve ander generative supervision fanher improves beh
- Po(Ro[xa)-N(mo:a(xo),(xo)). while the decoder
- spgade operaion, withina hallyamfomebaed wchectme. c Taning eiceny: e laeNet 256x256generation. SpoDif
- spoce. (b) SpeeDsff. a scalable, pixelanctored endHeo-end puradigm tut joeatly unalan the VAE and dilfunioe moded from seratch, without
- training eficiency and synthesis qaality. After carefully
- D reconstrst the image So = D(zo).whewe xo and x
- acoelentes covergemoe by oer 140x compared o Vamila SiT d 61 × comnpured to REPA. (d) Scalhiiy. on ImapeNet 512×512
- analyring the vanilla end-to-end training. we find that the
- lively. They are optimized with recomstrnuction and varia-
- deaote the clean image and its latent representation, respec-
- peaeraon. SpeeDiffdemonsrates ckearcalabilay wiha me ecie2×copesed VAEw dlfee model sie (B.X.XL.).
- generate representation. Specifically, we oberve that the
- diftusicn loss tends to collapse the lasent space into a de
- ional KL loss givenby evidence lower bound (ELBO)[28].
- Abstradt
- merr, our methodf enatles joraly acaling o fatly truamuformer-
- lacnt statisties cxhibitseverely suppeessed per-channel vari.
- complemented with perceptual loss [12, 62]and adveesarial
- To achieve better delity. the reconstruction term is often
- within the end-boend framework Oor SpeeDiXL.mo
- haoedarhitecr andenhances epresewtatiom aligment
- ances and large per-channel biass (see Fig 3). We further
- Wepresenr Scalable Pisel-anchored End-to-end Difusion
- 论文写完了
- dempmstrate tha this latent collapse can be effectively alle-
- kos [10, 16].
- (SpeeDif, a latent diffoasiom mrthad that joinaly tnains the
- achieves over 140x andf 61× faster rraining compar
- Dirrasion modetsDifusion and fow-based generative
- VAE anal the defoessom model from orratch o prin iple. jainr
- Vimila SiTand REPA. respeetivel, while ataining an
- moxdels synthcsize images by gradually cransforming Gaas-

## 00:03  `f_0002.jpg`

- B938
- 开始
- 插入
- 编银
- 页面
- 批注
- 工具
- 保护
- 转换
- FWPS AI
- 未上云
- C分享
- 手型
- 86.42%
- 1(1/29)
- 全文翻译
- 选择
- PDF转换输出为图片拆分合井
- 缅放
- 旋转文档
- 回单页
- 明双页
- 吕连续间读同读模式
- 查找替换编银内容识别表格截图对比文件压缩文划词翻译
- GuB
- 62x fatee
- H LSGM [54]wtene the VAE and diusten odel were
- pxmty manet Hoever. vamlia end-fo-end enaimng wa
- Variatimal autowmceder as tokemizet.Visuat tokent
- Sound oo derade overallpertomance, a phenoxioe that
- coploy cueronnoous132an]dierte[1or
- 全文题详
- has also becn revistedim rocent stadies [33We believe that
- Bed [35, 55] laent repeecatatices. We focus on coatini
- enahling traly cnd-to-end opeimizatios holds the potental to
- rckemizers for visaal generation, which are predominanely
- int fnin
- 29
- 300
- 800 31400
- 20
- 50
- 106 200
- 508
- Aurther push tbe perfomaoce limits of LDMs, yer cxisting
- implemented using variatioeal aatoencodes (VAEs) [28.46].
- 10
- Faring Faocta
- Dartasien FLOPs0G0
- approaches still lack effective mechanisms to support tha.
- Such VAE-based sokenizers huve become a fundamcrtal
- a. Twoatge 1LD81
- b. SpeeDeff booni
- e .impeored epeod on 256 genraicon
- d.npod albiiyon12oon
- In this paper, we focus on the core idea of emhamcing
- stems[15,29,32, 43, 55]
- conponent of modem text-to-image and video gcneratioo
- Fpure1.OvervkwoSpeedir for end-4oendjointtnining ofVAEad dision model fromserateh.(a) Cocational wostae
- nhe VAE therogh enst-tr-emdl dfirecr grodiene foedhack from
- fifiriom iraining, and show that allowing the laeent space to
- Formally, the VAE cncoder, parameteriaed by . detines
- LDM mingaCNN-heed VAE2 is fistnined d then froen. ar whicha ditesion sally aD 41D isaind on its ae
- Po(xo|xa)=N(zo:(xa),(xa)f). while tbe decoder
- space. (h) SpeeDifE a scalahle, pixelanchored endHo-cal puradign that jortly tsin the VAE and diffuion modd froen serach, without
- training efficiency and symhesis quality. Ater carefully
- cvolve under generative supervisioe funher improves boeh
- opgradent operaion, within a hully tramaonerbaed archiaectue. (c) Training cicienycn ImageNet256x256 penetaton, SpoeDeff
- D reconsaract the image xo D(zo),wbec xo and zo
- acoelerates coeverpenee by over 140x compared o Vamitla SiT uad 61× compured to REPA. (d) Scalabiiny:on ImapeNet S12×512
- analyzing the vanilla cnd-to-end training. we find that the
- inely. They are optimiaed with recomstraction and varia-
- denote the clean image and its latent representation, respec-
- generaion, SpeeDiff demonsrates ckear scalbility wit a moome cfhciemt 32x coenpeened VAE wah dfener model ire (B,X, XL.).
- difrusion less tends to collapse the lasent space into a de-
- generate representation. Specifically, we observe that the
- tional KL. loss given by evidence lower bound (ELBO)[28]
- Abstradt
- more, our merthod enables joinaly scaling a fiully tronsfonmer-
- latcnt satisties cxhbit severely supprcssed per-channel vari-
- To achieve bester tdelity, the reconstruction term is often
- beased architecture and enhences repre sentatiom aligmmaen
- ances and large per-channel biass (see Fig. 3). We farther
- complemented with perceptual loss [12,62]and advesarial
- We presenr ScalablePiuel-anchored End-to-endDiffusion
- within the end-ro-end framework Oar SpeeDif-XL. moded
- demonstrate shat this latent sollaose can be effectively alke
- loss [10, 16].
- (Speeif. a latent difusion methed rha jointly tnains rhe
- achieves over I40x and 61× faster training compand ro
- viaed with a simple Twedie Piel Rrcorstrctiom(TPR)
- Dirfusion models, Dirusion and How-based generative
- VAE and ahe digfaexion model from serarch, Inr principle. joint
- ef 1.50withour guidance on lmageNer 256×256 genrratiom
- Vianilla SiT and HEPA, respectivefy, while attaiming an FID
- codfing the peodicted clean latemt from an intermeliate noisy
- loss, which cormputes a pisel-level recotstruction loss by de-
- models synthesize images by gradally transforming Gam-
- training allows the difasion lons gradient to dinectly gwide
- sian noise into clean data samples [22, 24, 41,52]. How-
- the VAE cmcoader, ecounaging the fommaion of a greratian-
- Wiaha mone eficienr 32×compre sed VAE, or model fur-
- ther reaches anFID of 1.53 without gwidance en ImageNer
- show that this additional pisel-leved feedhack wachos the
- sEate using Twcedie's formula [9].Extensive caperimcnts
- cver, training those models directly in pised spece re.
- frienlly latent apace and potentially yielding faster com-
- yergemer than the commvemrional rwo-stege appwach with a
- 512×512gemeruriom.
- VAE and preventes latent degcneracy, resalting in rotust and
- (L.DMs)[11, 41,42,46]operae in compact latenl spacespeo-
- mains computationally demanding. Latent difusion models
- peerrainedf focen VAE However a nihe emt toenl imple-
- well-convergod end-o-cnd training.
- duced by pretrained okeminer to reduce costs. In this work.
- mentation severely degrades perfomance, as umnestriced
- 1.Introduction
- Building upon the end-to-end tmining framowork, we
- we adopt e LDM formelatice under the unitied perspextive
- hac ipropogarion of thr di fasion loss leads ao lanent space
- fanher improve latent diffiesicn mmodel through rwo enhance-
- of stochastic interpolants [1,37].
- collapse. Our meain technicaf comrrihution is a simple yet
- Latent diffusion models (LDMs) [41,46,54]haveensergod
- ments. We fiest retfine the architecture by replacing the con-
- N(0,1),.the interpolam is deined asx-(1-t)en+te,te
- Givem a lanent embedding Ze and Ganssidn aoist
- effective Tweedie Pixel Reconstnrcrion (TPR) los. which
- els perform the ditfusion process ina compact latent space
- as a dominant paradigm for visual syrthesis. These mod-
- Vemtional convlutional VAE (CNN-VAE) with a vision
- prowides allirional pisrl-leel fedback by decoding a pre-
- rasfonmer-based variast (ViT-VAE) and modemiring the
- [0.1]. The marginal distribution p(zy) can be derved by
- dicted clean laterr from an intermediate noisy state asing
- produced by a visual tokenize, typically a variational m
- difasion backboee (DT [37, 41D) with recent arehisectaral
- solving the probability flow ODE with  velocity Bo
- Tweedie's formwla. shereby alleviating collapse. Firrther-
- boencoder(VAE) [2s].In the standand rwvo-stage traintng
- improvements. In addition, inspered by REPA [33, 60].we
- pipeline, the visual tokenizer is first trained to cncede raw
- introduce REPt++, a enhanced representation alignmen
- sion models Va are trained s appresimate the velocity held
- *Woek done during istermship ar Bysetance Seed.
- viseal data into a compressed latemt space, ater whch a duf-
- mcthod in our end-corend training that aligns both the latent
- by minimizing the fow matstong los m Ibe tacnt space.
- 但真到审稿人手里

## 00:04  `f_0003.jpg`

- B938
- 科研分享
- 让AI模拟审稿人
- 论文预审四步法
- 用审稿人的眼光，提前发现论文里的问题
- 2026年11月
- 今天分享一个周路

## 00:08  `f_0004.jpg`

- B938
- 科研分享
- 让AI模拟审稿人
- 论文预审四步法
- 用审稿人的眼光，提前发现论文里的问题
- 帮你提前预审一遍

## 00:09  `f_0005.jpg`

- B938
- 背景与问题
- 01/09
- 论文自评'看着顺"，不代表审稿人'看得过"
- 为什么要让AI做“预审”？
- 论写完了，通读遍觉得逻辑通顺、论证完整，但真到审稿，往往会被挑出堆问题选题站
- 不住、创新点不新、实验设计有漏洞、证据链断裂。
- 直接把论丢给AI说"帮我看看写得咋样”，它概率只会夸你。要让它真正有，得给它套审稿框架，让它站
- 在审稿人的场上去挑刺。
- 关键不是'让AI夸你"，而是'让AI挑刺"一给它框架，它才会真正帮你找问题。
- 但别直接丢给他说

## 00:14  `f_0006.jpg`

- B938
- 框架总览
- 02/09
- 四步预审框架：从选题到证据链，逐层把关
- 审稿框架概览
- 01
- 选题值不值
- 问题是否真实存在？缺是否真的没填过?
- 02
- 查创新度
- 放回研究脉络里跟代表工作横向对比
- 03
- 枢方法和实验设计
- 数据、样本、对照组、基线、消融、显著性检验
- 04
- 验证证据链
- 主张与证据逐条对照，相关不等于因果
- 得给他一套审稿框架

## 00:16  `f_0007.jpg`

- B938
- 第一步·选题审查
- 03/09
- 先别管笔，先问“这个问题到底值不值得做”
- 第一步：选题值不值
- 让AI回答三个问题：
- 关键动作：
- ·这篇论文到底想解决什么问题？
- •让AI去翻相关领域的已有工作
- ·这个问题在领域是不是真的没解决过？
- ·把“作者说的缺口“和“献真实的缺口”分开对
- ·作者说的"空'和献真实存在的缺口，是不是回事?
- ·引里说“填补空白”，往往只是作者自以为的空白
- 这一步筛掉的，是那种选题上就不成的研究一一方向错了，写得再好也没用。
- 第一步先看他选题值不值

## 00:18  `f_0008.jpg`

- B938一步·选题审查
- 先别管文笔，先问“这个问题到底值不值得做”
- 第一步：选题值不值
- 让AI回答三个问题：
- 关键动作：
- ·这篇论到底想解决什么问题？
- •让AI去翻相关领域的已有作
- •这个问题在领域是不是真的没解决过?
- •把"作者说的缺“和"献真实的缺"分开对
- •作者说的"空"和献真实存在的缺，是不是回事？
- •引里说"填补空白，往往只是作者以为的空白

## 00:38  `f_0009.jpg`

- B938
- 第二步·创新度审查
- 04/09
- 作者自己列的创新点，一个都不能直接信
- 第二步：查创新度
- 让AI把论文放回整个研究脉络里，跟同方向代表工作对比：
- 理论层面
- 方法层面
- 实验层面
- 理论上有新东西吗？还是只是换了个说
- 是真改进，还是把个旧方法拼在起？
- 实验能不能撑住它宣称的效果？
- 进阶做法：让A找几篇相近论文做横向对照，跳出论文自己的叙事来打分。
- 创新度要在研究脉络里横向比，不是作者说了算一一自己说'新'不算数。
- 第二步查创新度

## 00:46  `f_0010.jpg`

- B938作者自己列的创新点，一个都不能直接信
- 第二步：查创新度
- 让AI把论放回整个研究脉络里，跟同方向代表工作对比：
- 理论层面
- 方法层面
- 实验层面
- 理论上有新东西吗？还是只是换了个说
- 是真改进,还是把个旧法拼在起?实
- 实验能不能撑住
- 进阶做法：让AI找篇相近论做横向对照，跳出论的叙事来打分。
- 跟同方向的代表工作去对比

## 01:00  `f_0011.jpg`

- B938
- 第三步·方法与实验
- 05/09
- 这一步最能看出研究的靠谱程度
- 第三步：枢方法和实验设计
- 让A把研究问题、假设、实验设计、评价指标串起来检查：
- •数据从哪来？样本怎么选的？
- 不同学科，侧重点不同：
- ·机器学习：盯数据泄漏和泛化能力
- ·有没有对照组和基线?
- ·医学：盯样本量和混杂因素
- ·该做的消融和显著性检验做了没？
- 别用一份通用清单糊弄所有论
- 方法和实验的严谨度，直接决定结论可不可信。
- 方法和实验设计的严谨度，决定了结论可不可信一一这是审稿人最较真的环节。
- 第三步抠方法和实验设计

## 01:10  `f_0012.jpg`

- 这一步最能看出研究的靠诣程度
- B938
- 第三步：枢方法和实验设计
- 让AI把研究问题、假设、实验设计、评价指标串起来检查：
- 不同学科，侧重点不同：
- •数据从哪来？样本怎么选的?
- •机器学习：盯数据泄漏和泛
- •有没有对照组和基线?
- ·医学：盯样本量和混杂因素
- •该做的消融和显著性检验做了没?
- 别用一份通用清单糊弄所有论
- 方法和实验的严谨度，直接决定结论丽不可信
- 样本怎么选的

## 01:16  `f_0013.jpg`

- 最能署出研究的靠谱程度
- 步：枢方法和实验设计
- 究问题、假设、实验设计、评价指标串起来检查：
- 不同学科，侧重点不同：
- 哪来？样本怎么选的?
- ·机器学习：盯数据泄漏和泛化能力
- 对照组和基线?
- ·医学：盯样本量和混杂因素
- 消融和显著性检验做了没？
- 别用一份通用清单糊弄所有论文
- 验的严谨度，直接决定结论可不可信。
- 验设计的严谨度，决定了结论可不做机器学习的要盯数据泄露和泛化

## 01:23  `f_0014.jpg`

- B938
- 第四步·证据链验证
- 06/09
- 最容易被忽略的一步一一证据链是否闭合
- 第四步：验证证据链
- 用主张一证据的方式逐条对照：
- ·把论每条核结论，跟撑它的数据、统计结果、献引条条对上
- ·有没有证据不够就下结论？把相关说成因果？结论跑出了实验范围？
- ·再问句：有没有别的解释能说明同样的结果？结论稳不稳?
- 每条结论都要有对应证据，相关不等于因果这是审稿最看重的逻辑闭环。
- 每条结论都要有对应证据，相关不等于因果一一证据链断了，结论就站不住。
- 别用一份通用清单糊弄所有论文

## 01:30  `f_0015.jpg`

- B938
- 最容易被忽略的一步一一证据链是否闭合
- 第四步：验证证据链
- 用主张一证据的方式逐条对照：
- •把论每条核结论，跟撑它的数据、统计结果、献引条条对上
- •有没有证据不够就下结论？把相关说成因果？结论跑出了实验范围?
- •再问句：有没有别的解释能说明同样的结果？结论稳不稳?
- 每条结论都要有对应证据，相关不等于因果这是审稿最看重的逻辑闭环。

## 01:46  `f_0016.jpg`

- B938
- 使用建议
- 07/09
- AI意见要分级，不能全盘接收也不能全盘否定
- 拿到意见后怎么用
- 第一步：分级处理
- 第二步：人来把关
- 区分哪些是动摇研究根基的大问题，哪些是改改就能过的小问
- AI对创新性的判断、对参考文献真假的核验，都只能当参考，
- 题，每条都要落到具体位置、有理有据。
- 最后还得人来把关。
- AI是预审助，不是最终裁判它帮你提前发现问题，但判断和修改还是你来做。
- AI是预审助，不是最终裁判一它帮你提前发现问题，最终判断权在你里。
- 哪些是动摇研究根基的大问题

## 01:52  `f_0017.jpg`

- B938
- 总结回顾
- 四步预审框架
- 01选题值不值一问题是否真实存在，缺口是否真的没人填过
- 02查创新度一放回研究脉络里跟代表工作横向对比
- 03抠方法和实验设计一数据、样本、对照组、基线、消融、显著性检验
- 04验证证据链一主张与证据逐条对照，相关不等于因果
- AI是预审助，不是最终裁判一提前发现问题，最终判断权在你里。
- Questions &Discussion
- 另外A/对创新性的判断
