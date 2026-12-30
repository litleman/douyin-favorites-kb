# 视频取流与分段的硬规则

本项目通吃"任意可播放的网络视频"。以下规则是踩坑换来的，改代码前先读。

## 一、取流路由

1. **默认 `--browser auto`**：已知 MSE 站点（抖音、小红书、快手、微博……）直接嗅探；其余先 yt-dlp，失败回退嗅探。**B 站故意走 yt-dlp**（有成熟 extractor，能精确切段、会挑 AVC），不要把它加回 MSE 白名单。
2. **嗅探只监听目标 `page`，绝不监听 `ctx`**。挂 context 会把用户后台标签页的请求一起收进来，症状是"拿 A 站链接却返回 B 站直链"。
3. **Referer 必须用页面最终地址（`final_url`），不是站点根域**。B 站 CDN 对 `https://www.bilibili.com/` 直接 403，对视频页 URL 放行。
4. **`.m4s` 是整条 DASH 流，不是分片**，不要按 `.ts` 一起过滤；只跳过 `.ts`。
5. 嗅探到的直链有时效（分钟级），拿到就立刻用。

## 二、ffmpeg 输入的两个硬限制

1. **`-headers` 有 4KB 上限**，超了报 `[https] overlong headers` / `Invalid argument`。cookie 现在动辄 7KB+，必须按 `COOKIE_PRIORITY` 裁剪（`browser_fetch.py::_pick_cookies` / `HDR_BUDGET=3800`）。给 requests/NDM 用的是完整 cookie，两套头别混用。
2. **fMP4（尤其 AV1）不能让 ffmpeg 直接读 URL**：同一 URL requests 能拿完整 10.4MB，ffmpeg 只吐前 20 秒。整片一律"requests 落盘 → 本地 `-c copy` 合流"（`browser_fetch.py::download_full`）。

## 三、时间参数的纪律

1. **不给 `--start/--end` 就是整片**，两条路线都必须守这个语义。浏览器路线曾经在 `end is None` 时偷偷用 `start + 120`，结果"看整片"只拿到 120 秒（596 秒的视频被当成 120 秒）。现在 `_fetch_via_browser` 在 `t1 is None` 时用嗅探到的 `duration`。
2. **`index.md` 会抽样，台词会跟着丢**（596 秒 → 385 条台词只剩 25 段）。要"完整阅读"必须另外写全量 `talk.md`，不要指望调大 `--max-frames` 解决。
3. **动 `--start/--end` 之前先探总长**：yt-dlp 用 `--print "%(duration)s"`，嗅探用 `sniff()` 返回的 `duration`（取自页面 `<video>.duration`，必须在 page 关闭前取）。
4. `t0 >= dur` **直接报错并打出总长**；`t1 > dur` 收敛到片尾。以前静默吐 3.6s 残片，查了很久。
5. **验证结论前确认自己调的是不是整片路径**：`browser_fetch.py` 的 CLI `--out` 不给 `--end` 时默认切 20 秒，拿它当"整片"会得出"这视频只有 20 秒"的错误结论（真实案例：把 278.77s 的视频误判成 20s，进而误判 ffmpeg 有 seek bug）。

## 四、验证习惯

- 改完取流代码，至少跑通三条：**抖音（分离流嗅探）/ B 站（yt-dlp 深 seek 合法性）/ 一次 `--save` 整片收藏**，并核对 ffprobe 的 duration 与落图张数。
- `save_frame()` 必须用 `cv2.imencode + tofile`，**不能用 `cv2.imwrite`**（中文路径下静默失败，日志说有图实际为空）。

## 五、日志与提示的纪律

1. **whisper 的 verbose 是反的**：`verbose=False` 反而打开 tqdm 进度条（源码是 `disable=verbose is not False`），真正静默要传 `verbose=None`。进度自己用 `_ticker()` 每 60 秒报一行。
2. **只压与任务无关的警告**：用 `warnings.catch_warnings()` 包住 `model.transcribe` 并只过滤 `.*Triton kernels.*`（没装 CUDA toolkit 的 DTW 兜底提示）。其它警告一律照旧可见。
3. **降级要透明但不吓人**：插件 notes 走 "Section download unavailable (fresh cookies required); captured the stream from the signed-in browser." 这种中性措辞，**但原因必须写**（隐藏措辞可以，隐藏原因不行）。成功路径的 notes 只留一条，不要刷屏。
4. **退出码要真**：PowerShell 里 `& python ... ; "EXIT=$LASTEXITCODE"` 才能确认真实退出码，别拿日志里的 `[done]` 推断成功——越界输入实测 EXIT=1、正常路径 EXIT=0。

## 六、收藏夹批量任务的规矩

1. **批量必须可续跑、可重试**：状态写 `state.json`（`done/failed/running/skip`）。`running` 是上次被杀的残留，下次当 `failed` 处理；`failed` 必须显式 `--retry` 才重跑，否则用户以为"跑完了"。
2. **一条失败不能带走整批**：单条异常只记原因继续下一条；`KeyboardInterrupt` 先存盘再退（返回 130）。
3. **目录名要么全合法要么不用**：Windows 会吞掉尾随空格/点，`desc[:24]` 截断后可能正好落在空格上，必须再 `.strip(" .")` 一次，否则 `makedirs` 建的目录和后续拼出来的路径不是一个。
4. **无音轨不是失败**：先 `has_audio()` 判断（`ffmpeg -i` 输出里找 `Audio:`），没有就跳过转写、照常出画面；把"没音轨"当异常处理会让 whisper 抛出 `Output file does not contain any stream`。
5. **单条混流 mp4 的音视频要一起 map**：`-map 0:v:0? -map 0:a:0?`；只 map 视频会切出哑片。
6. **纯 BGM 视频不要硬转写**：`language` 强制 `zh` 只会把日文歌词翻成中文幻觉，`no_speech_prob > 0.6` 的段要丢掉；仍有幻觉就在 `note.md` 里如实标"无台词"。

## 七、图文作品（相册）的读取

1. **`duration == 0` 不等于坏数据**：那是图文作品。判据是 `media_type == 2` + `images[]` 非空 + `video.duration == 0`。以前把它当"不该读的条目"跳过，等于整本条目的内容一个字都没拿到。
2. **逐页**：`aweme/v1/web/aweme/detail/?aweme_id=` 取 `images[].url_list[0]`，requests 带 UA + Referer 下载，PIL 转 jpg 存 `pages/page_NN.jpg`（webp 不能直喂 OCR）。
3. **OCR 用 mobile 模型 + 把图缩到 1080 宽**：`PP-OCRv5_server` 在 2160×3840 上要 **49 秒/页**，`PP-OCRv5_mobile` + 1080 宽只要 **1.6 秒/页**，读 PPT、聊天记录、清单截图够用。paddle 装的是 CPU 版（`paddle.device.is_compiled_with_cuda()` 为 False），别指望 GPU。
4. **`desc` 是截断的**：常以"……版本过低，升级后可展示全部信息"结尾，别把它当正文；真正的正文在图片里。
5. 图文条目产出 `pages.md`（逐页文字），与视频的 `talk.md` 平级；`is_done()` 认 `pages.md` / `talk.md` / `index.md` 三者之一。
6. **`ensure_cdp` 起 Edge 必须走 PowerShell 的 `Start-Process`**：从 Python 用 `subprocess.Popen` 启动时，命令行里明明有 `--remote-debugging-port`，进程也在跑，但端口永远不监听；换 `Start-Process`（独立进程组、不继承句柄）1 秒就起来。另外 kill 之后必须**等进程真的清零**再启动，否则新命令行会被残留实例接管。
