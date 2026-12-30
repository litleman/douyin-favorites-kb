# 视频分段取帧（watch_video.py）

把一段视频切成"内容段"，**每段配一张代表画面 + 该段正在说的那句台词**，让模型只花几张图的 token 就能"看"完整段视频。
目标场景：设计/教学/讲解类视频——信息重点在画面（排版、配色、组件、图表），字幕不够用。

取帧/切点/转写/去重全在本地跑（CPU+GPU），"看懂画面"交给 API 识图（图片作为附件进上下文）。

## 用法

```powershell
python watch_video.py <文件或URL> --out out_dir `
    [--preset outline|detail] [--start 秒] [--end 秒] [--max-frames 40] [--width 768] `
    [--model small] [--srt sub.srt] [--lang zh] [--scene auto|0.35] [--shot 5] `
    [--block 6] [--no-audio] [--dup-thresh 6] [--device auto|cpu] `
    [--max-height 480] [--proxy ...] [--cookies cookies.txt] [--cookies-from-browser edge]
```

| 参数 | 含义 | 默认 |
|---|---|---|
| `--preset outline` | 粗看整片：25 帧、段长 8s、768 宽、480p | — |
| `--preset detail` | 精看某段：20 帧、段长 3s、1280 宽、1080p | — |
| `--max-frames` | 落图上限（token 预算闸门） | 40 |
| `--width` | 落图宽度（只缩不放）；768 约 400–500 token/张 | 768 |
| `--model` | whisper；中文实听 `small` 明显好于 `base` | small |
| `--start/--end` | 只处理这一段：URL 只下这一段，本地文件先 ffmpeg 精确裁剪 | — |
| `--scene` | 场景阈值；`auto` = 按 `--shot` 目标镜头长度取分位 | auto |
| `--shot` | auto 模式的目标镜头时长（秒） | 5 |
| `--block` | 段长上限（秒），只在句读/切点处切，不切词 | 6 |
| `--dup-thresh` | dHash 去重阈值 | 6 |
| `--device` | whisper 设备；`auto` = 有 CUDA 就用 | auto |
| `--no-audio` | 跳过转写（纯画面索引） | 关 |
| `--srt` | 已有字幕，跳过 whisper（裁剪时会自动平移时间） | — |

产物：`frames/seg_XXX.jpg`、`segments.json`、`index.md`（表格：段号/时间/台词/画面，"画面同第 N 段"表示去重命中）。

## 两阶段交付（省 token 的正解）

```powershell
# 1) 目录：整片粗看
python watch_video.py "https://www.bilibili.com/video/av758923988" --out o --preset outline
# 2) 精看：只回看可疑的那 90 秒
python watch_video.py o\_src\src.mp4 --out o_detail --preset detail --start 1200 --end 1290
```

## 完整阅读长视频

`index.md` 受 `--max-frames` 预算约束，长视频会抽样，**台词跟着丢**（实测 596 秒 → 385 条台词，只保留 25 段）。要逐句读，看同目录的 `talk.md`：全量时间线，不抽样。

```powershell
# 不给 --start/--end 就是整片（浏览器路线以前会偷偷截成 120 秒，已修）
python watch_video.py "<URL>" --out 抖音完整
```

产物：`talk.md`（全量台词）＋ `index.md`（25 段带图）＋ `frames/*.jpg`。实例见 `抖音完整/`（596 秒抖音、385 条台词）和 `抖音完整/阅读笔记.md`（读完后的结构化笔记 + 转写勘误表）。

## 收藏夹学习（抖音）

两步：先把收藏夹列表抓下来，再逐条读成笔记。

```powershell
python fav.py                                    # 全部收藏夹 → 收藏夹\<夹名>\items.json
python fav.py --only 论文                        # 只抓一个夹（可重复 --only）
python learn.py --only 论文 --max-per-folder 3   # 先小批试
python learn.py                                  # 全量（自动跳过已读）
python learn.py --list                           # 只看进度，不跑
python learn.py --retry                          # 只重跑失败的
python learn.py --force --only 发刊              # 无视状态重做
```

- 入口层级：`收藏夹\索引.md`（总览）→ `<夹名>\清单.md`（夹内表格）→ `<aweme_id>_<标题>\note.md`（单条）。
- 单条产物：`talk.md`（全量台词）/ `index.md`（分段 + 截图）/ `frames/*.jpg` / `segments.json`。
- `state.json` 状态机：`done` / `failed`（带原因，要 `--retry` 才重跑）/ `running`（上次被杀，下次自动当失败重试一次）/ `skip`（旧版本遗留：时长为 0 的图文，现在会被正常读取）。
- 收藏夹接口在已登录页面里直接 `fetch` 就返回 `status_code: 0`，**不需要 a_bogus 签名**；但会偶发 `status_code 4`，`fav.py` 已做 4 次退避重试，`collects/video/list/` 每页 10 条。
- 抖音短视频常只给一条混流 mp4（`audio` 为空），切片必须 `-map 0:v:0? -map 0:a:0?` 同时带音视频；只 map 视频会切出哑片，whisper 那边还会报 `Output file does not contain any stream`。
- 无音轨 / 纯 BGM 的视频没有台词，`note.md` 里会写明，不当作失败。
- **实测规模**：53 个夹 / 277 条（235 个唯一视频），全量跑完 225 成功 0 失败，179 分钟，产物 229 MB（179 份 talk.md、196 份 note.md、1659 张截图）。

### 图文作品（相册）照样能读

`duration == 0` 的条目不是坏数据，是**图文作品**——正文全在图片里（PPT、聊天记录、清单截图）。`learn.py` 会逐页下载原图再 OCR：

```powershell
python learn.py --images-only     # 只跑图文作品
python learn.py --videos-only     # 只跑视频
```

- 判据：`media_type == 2` + `images[]` 非空 + `video.duration == 0`。
- 产物：`pages/page_NN.jpg`（原图）+ `pages.md`（逐页文字，与视频的 `talk.md` 平级）；`note.md` 里直接给节选和作品正文。
- OCR 用 paddleocr 的 `PP-OCRv5_mobile` 且把图缩到 1080 宽：server 模型在 2160×3840 上要 49 秒/页，mobile@1080 只要 1.6 秒/页，读 PPT / 聊天记录足够。
- 作品正文（`desc`）常被抖音截断成"……版本过低，升级后可展示全部信息"，所以正文以 `pages.md` 为准。

### 二次整理（把 235 条读成主题）

```powershell
python digest.py            # 生成 收藏夹\汇总.tsv 与 收藏夹\知识整理\汇总.md
```

`digest.py` 只读不走网络，把每条已读条目的「夹 / id / 时长 / 标题 / 开场 3 句台词」拉成一张表。
跨夹主题归纳看 `收藏夹\知识整理\知识地图.md`（13 个主题，含转写噪声和重复收藏的说明）。

## 在线视频

- `--start/--end` → `yt-dlp --download-sections`，只下需要的那段（实测 35s@360p 仅 1.5MB）；
- 自动尝试官方/自动字幕，抓到就跳过 whisper（B站多数视频无字幕，退回 whisper）；
- YouTube 国内直连被 reset（`ConnectionResetError 10054`）→ 用 `--proxy`；
- **清晰度**：B站未登录上限 480p；要 1080p 需 `--cookies cookies.txt`。`--cookies-from-browser edge` 实测失败（`Could not copy Chrome cookie database`，yt-dlp issue 7271），导出 cookies.txt 更稳；
- 下载物落在 `<out>/_src/`，随时可删。

**到不了的地方才录屏**：DRM、强制登录墙、直播流、纯 Canvas 播放器 —— 留给最后手段。

## 浏览器嗅探（MSE / DASH 站点）

`<video src>` 是 `blob:`、yt-dlp 拿不到直链的站点（抖音、小红书、快手、微博……），走浏览器嗅探：附着到**你自己已登录的 Edge**（调试端口 9222），只监听**目标标签页**真实发出的媒体请求，拿到带签名的裸流 URL，再交给 ffmpeg。

`--browser auto`（默认）的路由：已知 MSE 站点直接嗅探；**其余站点先试 yt-dlp，不通就自动回退嗅探**——所以给一条链接就行，不用先判断它归哪类。B 站故意不在 MSE 名单里：yt-dlp 有成熟的 bilibili extractor（会挑 AVC 而不是 AV1、能精确切段），比单条 `.m4s` 更可靠；想强制嗅探用 `--browser on`。

已实测：抖音（分离流，20s/1024x576/落图 2）、B 站（DASH，60–80s → 852x480/落图 3，也测过 `--browser on` → 640x360/落图 3）、抖音 `--save` 整片 12.5 MB / 596s → 本地裁段 → 落图 2（18.5s 全流程）。

```powershell
# 一次性：带调试端口重启 Edge（登录态不变，标签页自动恢复；之后保持它别全关）
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" `
  --remote-debugging-port=9222 `
  --user-data-dir="$env:LOCALAPPDATA\Microsoft\Edge\User Data" --restore-last-session

# 只看一段
python watch_video.py "https://www.douyin.com/video/7706516400286846884" --start 0 --end 40 --no-audio
python watch_video.py "https://www.bilibili.com/video/BV1nHyazWEDV" --start 60 --end 80

# 整片收藏（自动走 NDM 多线程下载）＋ 顺便取帧
python watch_video.py "<URL>" --save <视频目录> --preset outline
```

| 参数 | 含义 | 默认 |
|---|---|---|
| `--browser` | `auto`=已知站点直接嗅探、其余 yt-dlp 失败再回退；`on` 强制嗅探；`off` 只用 yt-dlp | auto |
| `--cdp` | 浏览器调试端口 | http://127.0.0.1:9222 |
| `--save` | 整片存到文件/目录；浏览器路线自动走 NDM 再合流 | — |

- `browser_fetch.py` 可单独跑：`python browser_fetch.py <URL> --json`，也支持 `--start/--end/--out` 直接切片。
- 调试端口没开时会自动关掉 Edge 再带端口重启（**同一 user-data-dir**，所以登录态保留）。
- `ndm.py` 直连 NDM 的 `ws://127.0.0.1:10007/download` 建任务，不模拟点击；下载完从 NeatDB.db 拿回文件路径。
- 音视频分离的站点（抖音 DASH、B 站 DASH）抽到两条链接，各下一条，再用 `ffmpeg -c copy -map 0:v:0 -map 1:a:0` 合流成一个 mp4。
- 直链有时效（分钟级），嗅探完要立刻用。
- `--start` 超出片长会**直接报错并给出总长**（`起始时间 900s 超出视频总长 278.8s（04:39）`），`--end` 超了自动收敛到片尾。以前这里静默吐一个 3.6s 残片，极难查。
- 嗅探拿到的 fMP4（尤其 B 站 AV1）**不能让 ffmpeg 直接读 URL**：同一 URL 用 requests 能拿到完整 10.4 MB，ffmpeg 只吐出前 20 秒。所以 `download_full` 改成先用 requests 落盘、再本地 `-c copy` 合流。

## 管线

1. **探针**（cv2）：时长/分辨率/帧率。
2. **场景切点**：`ffmpeg -vf "select='gt(scene,T)',metadata=print:key=lavfi.scene_score"` 拿逐帧分值；`auto` 阈值 = 第 `want` 高分位（`want = 时长/--shot`），最小间隔 0.8s。
3. **转写**：whisper `word_timestamps=True`，CUDA 可用则上 GPU；中文带 `initial_prompt` 压繁体，并过滤"把 prompt 念出来"的静音幻觉。
4. **分段**：边界 = `{0, 时长} ∪ 场景切点 ∪ 句读/停顿点`；`--block` 只是上限，贪心取"不超过上限的最远边界" → **不会把词或句子切一半**。
5. **台词回填**：word 级 cue 按中点落窗；SRT 整句跨窗时按时间比例切字符。纯停顿的空段并入上一段（不白占帧预算）。
6. **取帧时刻**：段内有切点取切点后 0.25s（画面已稳定），否则取段中点。
7. **去重**：`dHash 距离 ≤6` **且** `32×32 灰度平均绝对差 <6.0` 才算重复；**段首是切点的段强制落图**。
8. **预算**：段数超上限时按时间轴分层抽样（每层优先 cut 段）；cut 只保留分值最高的 `max(4, max_frames//2)` 个，段长随 `时长/max_frames` 自动放宽 → 首尾都覆盖。

## GPU 实测（2026-11-19，RTX 5060 8GB，torch 2.8.0+cu128）

| 模型 | 载入 | 35s 音频推理 | RTF |
|---|---|---|---|
| base | 0.7s | 3.7s | 0.10 |
| small | 51s（首次含 461MB 下载） | 2.1s | 0.06 |

→ 1 小时音频约 3–6 分钟转写。

## 已验证（2026-11-19）

- **真实长视频**：B站 av758923988《PPT流程图这样处理…》1929s/480p → 下载 + 241→12 切点 + 757 台词段 + 25 图，**全流程 3.4 分钟**，覆盖 00:00–31:07。
  - seg_002 画面 = PPT 编辑界面＋手绘红圈，台词"这个页面有啥问题…版心没有装满"；
  - seg_018 画面 = 倾斜网格的一点透视版式，台词"这就是它的这个意识"。
- **detail 精看**：同一视频 `--start 1200 --end 1290 --preset detail` → 89.99s 片段、6 切点、12 段、8 图（其余画面相同已去重），台词在句末断开（"T型透射"完整）。
- **SRT 路径**：`temp/demo.mp4`（15s，2 切点）→ 3 段 3 图，seg_001=PANEL A、seg_003=PANEL C（柱状图），与台词对得上。

## 修过的坑

- 段尾切点被当"段内切点"，取帧落到下一画面 → 帧与台词整体错位一段；判定改 `start+0.15 < c < end-0.15`。
- 单 dHash 去重误杀平坦大色块 → 加 32×32 灰度差；且 cut 段不许去重。
- whisper 对连续朗读只吐 1 个 segment → 改 word 级时间戳回填。
- 预算原逻辑"取前 N 个 cut 段"：32 分钟视频 30 帧只覆盖 00:13–05:58 → 改分层抽样 + 段长自动放宽。
- `--start/--end` 原本只在 URL 分支生效，本地文件被静默忽略（detail 实测还是跑全片）→ 本地先 ffmpeg 裁剪成片段，SRT 时间同步平移。
- 按 `--block` 均分窗口会把句子切半（"T型透射"→"T"+"型透射"）→ 改为句子边界优先、block 只作上限。
- `cv2.imwrite` 走 ANSI 路径，**中文目录下静默失败**：日志说"落图 6 张"、`frames/` 却是空的 → 改 `cv2.imencode` + `tofile` 写字节。
- ffmpeg 的 `-headers` 有 **4KB 上限**，超了只报 `overlong headers` + `Error opening input: Invalid argument`（看起来像 URL 坏了，其实是头太长）。浏览器的 douyin cookie 能涨到 7KB+ → 只发 Referer/UA + 按重要性挑 cookie，总长压到 3800 字节内；实测 Referer+UA 就够抖音 CDN 放行。
- 嗅探的请求监听**必须挂 `page.on`，不能挂 `ctx.on`**：挂 context 会把用户后台其它标签页的请求一起收进来，拿 B 站链接却返回抖音的视频直链（403 就是这么来的，排查了很久）。
- `Referer` 要用**页面最终地址**，不能用站点根域：B 站 CDN 对 `https://www.bilibili.com/` 直接 403，用 `https://www.bilibili.com/video/BVxxx` 才放行；抖音两者都行，所以统一用前者。
- B 站用 DASH，媒体是 `https://.../...-1-30280.m4s`：`.m4s` 是**整条流**不是分片，早期当分片过滤掉导致"没嗅到任何媒体直链"；只有 HLS 的 `.ts` 该跳过。
- `_fetch_via_browser` 自己也要 `makedirs`：把 yt-dlp 那段拆成独立函数后，建目录的语句跟着搬走了，浏览器路线直接 `Error opening output ... No such file or directory`。

## 成本参考

- 768 宽 JPEG ≈ 400–500 token/张；852×480 原图约同量级。
- 1 小时视频 30fps = 108000 帧，全看不可能；场景切点常 100–300 段 → 4–12 万 token。
- 实践：outline 25 图 ≈ 1.2 万 token 拿目录 → detail 8–20 图 ≈ 4–8 千 token 精看。

## 华为杯（第二十三届 E 题）那套为什么不够

E 题走 CMU-MOSEI 预计算特征：vision 只有 **(50, 35)**——FACET/OpenFace 的面部 AU 强度 + 头姿，10Hz×50 步。
它回答"人脸表情有多强"，不回答"画面长什么样"：排版、配色、组件、图表、UI 全被压缩掉。
那套只能做情感分类，做不了设计审阅；要像素就得走本脚本（关键帧原图）这条线。
