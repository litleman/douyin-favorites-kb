#!/usr/bin/env python
"""watch_video.py — 把一段视频切成“内容段”，每段给一张代表画面 + 该段台词。

设计要点（省 token 但不丢画面）：
  1. 场景切换检测（ffmpeg scene filter）→ 切点必然单独成段，绝不被均匀采样跳过；
  2. 台词取 Whisper 的 word 级时间戳，按“时间窗”回填到每段，保证“此刻说的词”与“此刻的画面”对齐；
  3. 每段只留 1 帧；与已有帧视觉几乎相同（dHash 距离小 且 32x32 灰度差小）则不落图，只写“画面同上”；
  4. 总帧数上限 --max-frames，超了先保切点段，再均匀补。

用法:
  python watch_video.py in.mp4 --out out_dir [--max-frames 40] [--width 768]
        [--model small] [--srt sub.srt] [--lang zh] [--scene auto] [--shot 5] [--block 6] [--no-audio]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import warnings
from dataclasses import dataclass, asdict

import cv2
import numpy as np


# ---------- 基础工具 ----------

def find_ffmpeg() -> str:
    from shutil import which
    for name in ("ffmpeg", "ffmpeg.exe"):
        p = which(name)
        if p:
            return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("找不到 ffmpeg：请 pip install imageio-ffmpeg 或把 ffmpeg 放进 PATH")


def has_audio(path: str) -> bool:
    """有没有音轨。没有就别交给 whisper——它的 ffmpeg 解码会直接抛
    `Output file does not contain any stream` / `Error opening output files`。"""
    ff = find_ffmpeg()
    p = subprocess.run([ff, "-hide_banner", "-i", path],
                       capture_output=True, text=True, errors="ignore")
    return "Audio:" in (p.stderr or "")


def probe(path: str) -> dict:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise SystemExit(f"打不开视频: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    dur = n / fps if fps else 0.0
    return {"fps": round(fps, 3), "frames": n, "width": w, "height": h, "duration": round(dur, 2)}


def scene_scores(path: str) -> list[tuple[float, float]]:
    """逐帧场景分数（0-1）。用 metadata=print 才能拿到连续分值，而不是只在超阈时打印。"""
    ff = find_ffmpeg()
    cmd = [ff, "-hide_banner", "-i", path,
           "-filter:v", "select='gte(scene,0)',metadata=print:key=lavfi.scene_score",
           "-an", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    out: list[tuple[float, float]] = []
    for line in (proc.stderr or "").splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m:
            t = float(m.group(1))
            out.append((t, -1.0))
            continue
        m = re.search(r"lavfi\.scene_score=([\d.]+)", line)
        if m and out:
            out[-1] = (out[-1][0], float(m.group(1)))
    return [(t, s) for t, s in out if s >= 0]


def scene_cuts(path: str, thresh: float | str, duration: float,
               period: float = 5.0) -> list[tuple[float, float]]:
    """返回 [(时间, 分值)]。thresh 为 'auto' 时按目标镜头时长自适应定阈，适合 PPT/网页录制。"""
    scores = scene_scores(path)
    if not scores:
        return []
    if isinstance(thresh, str) and thresh == "auto":
        vals = sorted((s for _, s in scores), reverse=True)
        want = max(2, int(duration / max(1.0, period)))
        thr = max(0.02, vals[min(want, len(vals) - 1)])
    else:
        thr = float(thresh)

    cuts: list[tuple[float, float]] = []
    for t, s in scores:
        if s < thr or t < 0.2 or t > duration - 0.2:
            continue
        if cuts and t - cuts[-1][0] < 0.8:  # 同一处渐变的连续高分只在第一帧记一次
            continue
        cuts.append((t, s))
    return cuts


def dhash(img: np.ndarray) -> int:
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    diff = g[:, 1:] > g[:, :-1]
    bits = 0
    for b in diff.flatten():
        bits = (bits << 1) | int(b)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def grab(cap: cv2.VideoCapture, t: float) -> np.ndarray | None:
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t) * 1000.0)
    ok, frame = cap.read()
    return frame if ok else None


# ---------- 台词 ----------

def parse_srt(path: str) -> list[dict]:
    def ts(s: str) -> float:
        h, m, rest = s.split(":")
        sec, ms = rest.replace(",", ".").split(".")
        return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms.ljust(3, "0")[:3]) / 1000

    segs, cur = [], {}
    for line in open(path, encoding="utf-8-sig", errors="ignore"):
        line = line.rstrip("\n")
        if "-->" in line:
            a, b = line.split("-->")
            cur = {"start": ts(a.strip()), "end": ts(b.strip()), "text": ""}
        elif line.strip() and cur:
            cur["text"] = (cur["text"] + " " + line.strip()).strip()
        elif not line.strip() and cur.get("text"):
            segs.append(cur)
            cur = {}
    if cur.get("text"):
        segs.append(cur)
    return segs


_PROMPT = "以下是普通话的句子请用简体中文转写。"
_HALLU = ("以下是普通话", "请用简体中文", "请不吝点赞", "字幕由", "Amara.org",
          "谢谢观看", "感谢观看", "订阅频道", "明镜与点点", "关注我们", "点赞订阅")


def _norm(t: str) -> str:
    return re.sub(r"[\s，。、！？,.!?：:；;“”\"'（）()\[\]…—－-]", "", t)


def _hallucinated(t: str) -> bool:
    """剔除 whisper 在静音/音乐段的自造台词（最常见的是把 initial_prompt 本身念出来）。"""
    n = _norm(t)
    if not n:
        return True
    if any(_norm(h) in n for h in _HALLU):
        return True
    return len(n) >= 4 and n in _norm(_PROMPT)


def _ticker(label: str, stop: threading.Event, every: float = 60.0) -> None:
    """长任务的心跳：每 `every` 秒说一句，长转写不会看起来卡死。"""
    t0 = time.time()
    while not stop.wait(every):
        print(f"[info] {label}… 已 {time.time() - t0:.0f}s", file=sys.stderr)


def _add_cuda_dlls() -> None:
    """ctranslate2 运行时找不到 cublas64_12.dll：torch 自带的那份在 torch/lib，
    某些环境在 nvidia/*/bin。都塞进 DLL 搜索路径。"""
    import glob
    import site

    cands: list[str] = []
    try:
        for base in site.getsitepackages():
            cands.append(os.path.join(base, "torch", "lib"))
            cands.extend(glob.glob(os.path.join(base, "nvidia", "*", "bin")))
    except Exception:  # noqa: BLE001
        pass
    for d in cands:
        if os.path.isdir(d):
            try:
                os.add_dll_directory(d)
            except (AttributeError, OSError):
                pass
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


def _decode_pcm(path: str, sr: int = 16000) -> "np.ndarray":
    """自己用 ffmpeg 解成 16k 单声道 float32。
    faster-whisper 自带的 decode_audio 调 `av.open(..., metadata_errors=...)`，
    本机 PyAV 没有这个参数，会 TypeError；绕开它直接喂 ndarray。"""
    import tempfile
    import wave

    ff = find_ffmpeg()
    fd, tmp = tempfile.mkstemp(suffix=".wav", prefix="asr_")
    os.close(fd)
    try:
        r = subprocess.run([ff, "-y", "-v", "error", "-i", path, "-vn",
                            "-ac", "1", "-ar", str(sr), "-f", "wav", tmp],
                           capture_output=True)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[:200])
        with wave.open(tmp, "rb") as w:
            raw = w.readframes(w.getnframes())
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    return np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0


def _transcribe_faster(path: str, model_name: str, language: str | None,
                       device: str = "auto") -> list[dict]:
    """faster-whisper（CTranslate2）后端：同精度下比 openai-whisper 快约 3 倍。"""
    from faster_whisper import WhisperModel

    _add_cuda_dlls()
    dev = "cpu" if device == "cpu" else "cuda"
    compute = "int8" if dev == "cpu" else "int8_float16"
    model = WhisperModel(model_name, device=dev, compute_type=compute)
    print(f"[info] faster-whisper 设备 {dev} 量化 {compute}", file=sys.stderr)
    audio = _decode_pcm(path)
    kw = {"initial_prompt": "以下是普通话的句子，请用简体中文转写。"} if (language or "zh") == "zh" else {}
    segs, _info = model.transcribe(audio, language=language, vad_filter=False,
                                   word_timestamps=True, condition_on_previous_text=False, **kw)
    out = []
    for s in segs:  # 生成器：这里才真正开始算
        if float(getattr(s, "no_speech_prob", 0.0) or 0.0) > 0.6:
            continue
        t = (s.text or "").strip()
        if not t or _hallucinated(t):
            continue
        words = [{"start": float(w.start), "end": float(w.end), "word": (w.word or "").strip()}
                 for w in (s.words or []) if (w.word or "").strip()]
        words = [w for w in words if not _hallucinated(w["word"])]
        out.append({"start": float(s.start), "end": float(s.end), "text": t, "words": words})
    return out


def transcribe(path: str, model_name: str, language: str | None, device: str = "auto") -> list[dict]:
    """Whisper 分段；失败返回空列表（退化为均匀分段）。

    后端：默认先试 faster-whisper（快 3 倍），不可用再回退 openai-whisper。
    环境变量 WATCH_ASR=ow 可强制走 openai-whisper。"""
    if not has_audio(path):
        print("[warn] 这段没有音轨，跳过转写（只出画面）", file=sys.stderr)
        return []
    backend = os.environ.get("WATCH_ASR", "auto").lower()
    if backend in ("auto", "fw", "faster-whisper"):
        t0 = time.time()
        try:
            print(f"[info] faster-whisper 载入 {model_name} …", file=sys.stderr)
            out = _transcribe_faster(path, model_name, language, device)
            print(f"[info] faster-whisper 转写完成 {time.time() - t0:.1f}s，{len(out)} 段", file=sys.stderr)
            return out
        except Exception as e:  # noqa: BLE001
            if backend != "auto":
                print(f"[warn] faster-whisper 失败（{type(e).__name__}: {e}），退化为无台词模式", file=sys.stderr)
                return []
            print(f"[warn] faster-whisper 不可用（{type(e).__name__}: {e}），回退 openai-whisper",
                  file=sys.stderr)
    try:
        import whisper
    except Exception as e:  # noqa: BLE001
        print(f"[warn] whisper 不可用（{e}），退化为无台词模式", file=sys.stderr)
        return []
    print(f"[info] whisper 载入 {model_name} …", file=sys.stderr)
    model = whisper.load_model(model_name)
    if device == "cpu":
        model = model.to("cpu")
    print(f"[info] whisper 计算设备 {next(model.parameters()).device}", file=sys.stderr)
    # 中文加一句引导词，显著减少繁体/夹杂英文的输出
    kw = {"initial_prompt": "以下是普通话的句子，请用简体中文转写。"} if (language or "zh") == "zh" else {}
    # verbose=None = 完全静默（whisper 的 verbose=False 反而会打开 tqdm 进度条：
    # 源码里是 disable=verbose is not False）。进度由下面的 _ticker 自己报。
    stop = threading.Event()
    th = threading.Thread(target=_ticker, args=("转写中", stop), daemon=True)
    th.start()
    try:
        with warnings.catch_warnings():
            # 只压这一条：没装 CUDA toolkit 时 DTW 的兜底提示，与本任务无关。
            # 其它警告（模型下载、显存、磁盘）照旧可见。
            warnings.filterwarnings("ignore", message=r".*Triton kernels.*")
            res = model.transcribe(path, language=language, verbose=None,
                                   condition_on_previous_text=False, word_timestamps=True, **kw)
    except Exception as e:  # noqa: BLE001
        # 音频解码/显存等运行时错误不该让整条任务失败，退化成无台词
        print(f"[warn] 转写失败（{type(e).__name__}: {e}），退化为无台词模式", file=sys.stderr)
        return []
    finally:
        stop.set()
    out = []
    for s in res.get("segments", []):
        # 纯 BGM 的视频会被模型硬转成歌词/外语，no_speech_prob 高说明这段其实没人说话
        if float(s.get("no_speech_prob") or 0.0) > 0.6:
            continue
        t = (s.get("text") or "").strip()
        if not t or _hallucinated(t):
            continue
        words = [{"start": float(w["start"]), "end": float(w["end"]),
                  "word": (w.get("word") or "").strip()}
                 for w in (s.get("words") or []) if (w.get("word") or "").strip()]
        words = [w for w in words if not _hallucinated(w["word"])]
        out.append({"start": float(s["start"]), "end": float(s["end"]), "text": t, "words": words})
    return out


# ---------- 分段 ----------

@dataclass
class Seg:
    start: float
    end: float
    text: str
    cut: bool = False          # 段首是不是场景切点
    frame_file: str = ""
    dup_of: int = -1           # 与第几段画面相同（0-based）


def _cues(trans: list[dict]) -> list[dict]:
    """把转写结果压成最细的时间标记：优先 word 级，否则用整句。"""
    cues: list[dict] = []
    for s in trans:
        ws = s.get("words") or []
        if ws:
            cues += [{"start": w["start"], "end": w["end"], "text": w["word"]} for w in ws]
        else:
            cues.append({"start": s["start"], "end": s["end"], "text": s["text"]})
    return cues


def _simplify(t: str) -> str:
    """whisper 中文偶尔整段吐繁体，统一转成简体（zhconv 缺失时原样返回）。"""
    try:
        import zhconv  # type: ignore
    except Exception:
        return t
    return zhconv.convert(t, "zh-cn")


def _join(pieces: list[str]) -> str:
    if not pieces:
        return ""
    txt = " ".join(pieces) if all(p.isascii() for p in pieces) else "".join(pieces)
    return _simplify(re.sub(r"\s+", " ", txt).strip())


def _sentence_bounds(cues: list[dict], duration: float) -> list[float]:
    """句读/停顿处的时间点：把段切成"说完一句"那么长，而不是在词中间硬切。"""
    ends = set("。！？!?…；;，,、：:")
    out: list[float] = []
    for i, c in enumerate(cues):
        t = (c["text"] or "").strip()
        if not t:
            continue
        gap = (cues[i + 1]["start"] - c["end"]) if i + 1 < len(cues) else 99.0
        if t[-1] in ends or gap > 0.35:
            out.append(c["end"])
    return [x for x in out if 0.3 < x < duration - 0.3]


def build_segments(trans: list[dict], cuts: list[float], duration: float, block: float) -> list[Seg]:
    """时间轴 = 场景切点 + 句子边界；block 只是上限，绝不把词/句切半。"""
    cues = _cues(trans)
    inner_cuts = [c for c in cuts if 0.2 < c < duration - 0.2]
    marks = sorted({0.0, round(float(duration), 3)}
                   | {round(c, 3) for c in inner_cuts}
                   | {round(x, 3) for x in _sentence_bounds(cues, duration)})
    edges: list[float] = [0.0]
    cur = 0.0
    while cur < duration - 0.05:
        nxt = None
        for m in marks:
            if m <= cur + 0.05:
                continue
            if m - cur <= block + 1e-6:
                nxt = m
            else:
                break
        edges.append(nxt if nxt is not None else min(duration, cur + block))
        cur = edges[-1]

    out: list[Seg] = []
    for a, b in zip(edges, edges[1:]):
        if b - a < 0.15:
            continue
        pieces: list[str] = []
        for c in cues:
            cs, ce, txt = c["start"], c["end"], c["text"]
            if not txt:
                continue
            # 主体落在本窗（word 级 cue 走这里，永不截断单词）
            if a <= (cs + ce) / 2 < b:
                pieces.append(txt)
                continue
            # 长 cue（SRT 整句）跨窗时按时间比例切片，避免整句丢失
            if ce - cs <= 1.0 or min(ce, b) - max(cs, a) <= 0.2:
                continue
            n, total = len(txt), ce - cs
            i0 = int(n * (max(cs, a) - cs) / total)
            i1 = int(n * (min(ce, b) - cs) / total)
            part = txt[i0:i1].strip()
            if part:
                pieces.append(part)
        out.append(Seg(a, b, _join(pieces), any(abs(a - c) < 0.2 for c in inner_cuts)))
    # 空台词且非切点的段（纯停顿）并进上一段，别白占一帧预算
    merged: list[Seg] = []
    for s in out:
        if not s.text and not s.cut and merged:
            merged[-1] = Seg(merged[-1].start, s.end, merged[-1].text, merged[-1].cut)
        else:
            merged.append(s)
    return merged


def pick_times(segs: list[Seg], cuts: list[float]) -> None:
    """给每段一个“最具信息量”的取帧时刻，写回 seg.end 之外的临时字段不用，直接算。"""
    for s in segs:
        span = max(0.05, s.end - s.start)
        inner = [c for c in cuts if s.start + 0.15 < c < s.end - 0.15]
        if inner:
            s.cut = True
            s._t = min(inner[-1] + 0.25, s.end)  # 切点后一点，等画面稳定
        else:
            s._t = s.start + span * 0.5


def save_frame(frame: np.ndarray, path: str, width: int) -> None:
    h, w = frame.shape[:2]
    if w > width:
        frame = cv2.resize(frame, (width, int(h * width / w)), interpolation=cv2.INTER_AREA)
    # cv2.imwrite 走 ANSI 路径，中文目录下会静默失败，必须自己编码再写字节
    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
    if not ok:
        raise RuntimeError(f"JPEG 编码失败：{path}")
    buf.tofile(path)


def mmss(t: float) -> str:
    m, s = divmod(int(round(t)), 60)
    return f"{m:02d}:{s:02d}"


def is_url(s: str) -> bool:
    return bool(re.match(r"^https?://", s.strip(), re.I))


def _wants_browser(url: str) -> bool:
    """这个站点的直链多半只能从浏览器播放请求里拿（MSE / blob:）。"""
    try:
        from browser_fetch import wants_browser
        return wants_browser(url)
    except Exception:
        return "douyin.com" in url or "iesdouyin.com" in url


def save_full(url: str, dst: str, browser: str = "auto",
              cdp: str = "http://127.0.0.1:9222", proxy: str = "",
              cookies: str = "") -> str:
    """下载整片存到 dst（收藏用）。浏览器路线走 NDM，多线程比 ffmpeg 快。

    dst 是目录时用视频标题命名；音视频分离的站点会自动合流成一个 mp4。
    """
    use_browser = browser == "on" or (browser != "off" and _wants_browser(url))
    if os.path.isdir(dst) or not os.path.splitext(dst)[1]:
        title = "video"
        if use_browser:
            try:
                from browser_fetch import ensure_cdp, sniff
                ensure_cdp(cdp)
                title = sniff(url, cdp=cdp)["title"].strip() or "video"
            except Exception:
                pass
        safe = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", title)[:80].strip(" ._") or "video"
        os.makedirs(dst, exist_ok=True)
        dst = os.path.join(dst, safe + ".mp4")

    ffmpeg = find_ffmpeg()
    if use_browser:
        import ndm
        from browser_fetch import ensure_cdp, http_headers, sniff
        ensure_cdp(cdp)
        print(f"[info] 嗅探直链后交给 NDM 下载整片：{url}", file=sys.stderr)
        st = sniff(url, cdp=cdp)
        headers = http_headers(st)
        urls = [u for u in (st["video"], st["audio"]) if u]
        files = ndm.download(urls, headers=headers)
        try:
            cmd = [ffmpeg, "-y", "-v", "error"]
            for f in files:
                cmd += ["-i", f["path"]]
            if len(files) >= 2:
                cmd += ["-map", "0:v:0", "-map", "1:a:0"]
            cmd += ["-c", "copy", dst]
            r = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="ignore")
            if r.returncode != 0:
                raise RuntimeError("合流失败：" + (r.stderr or "").strip()[-400:])
        finally:
            # 中间的分流文件没保留价值，只在合流成功后删
            if os.path.exists(dst):
                for f in files:
                    try:
                        os.remove(f["path"])
                    except OSError:
                        pass
        return dst

    exe = shutil.which("yt-dlp")
    base = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    cmd = base + ["--no-warnings", "--no-playlist", "-f", "bv*+ba/b",
                  "--merge-output-format", "mp4", "-o", dst, url]
    if proxy:
        cmd += ["--proxy", proxy]
    if cookies:
        cmd += ["--cookies", cookies]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="ignore")
    if r.returncode != 0 or not os.path.exists(dst):
        raise SystemExit("[err] 整片下载失败：\n" + (r.stderr or "").strip()[-600:])
    return dst


def _fetch_via_browser(url: str, workdir: str, t0: float, t1: float | None,
                       cdp: str) -> tuple[str, str]:
    """浏览器嗅探路线：复用已登录的 Edge 抓裸流直链，再交给 ffmpeg 切片。

    抖音这类站的 <video src> 是 blob:（MSE），yt-dlp 拿不到直链，只能监听
    浏览器实际发出的媒体请求。好处是登录态直接复用，不用导出 cookies。
    """
    from browser_fetch import ensure_cdp, sniff, slice_streams

    os.makedirs(workdir, exist_ok=True)
    ensure_cdp(cdp)
    print(f"[info] 浏览器嗅探直链：{url}", file=sys.stderr)
    st = sniff(url, cdp=cdp)
    has = f"视频={'有' if st['video'] else '无'} 音频={'有' if st['audio'] else '无'}"
    print(f"[info] {st['title'][:60]}（{has}）", file=sys.stderr)
    dur = float(st.get("duration") or 0.0)
    if t1 is None:
        # 不给结束时间 = 要看整片（默认就是这么用的），别偷偷截成 120 秒
        t1 = dur if dur > 0 else t0 + 120.0
    if dur > 0:
        if t0 >= dur:
            raise SystemExit(f"[err] 起始时间 {t0:g}s 超出视频总长 {dur:.1f}s（{mmss(dur)}）。")
        if t1 > dur:
            print(f"[info] 结束时间超过片长，收敛到 {dur:.1f}s", file=sys.stderr)
            t1 = dur
    dst = os.path.join(workdir, "src.mp4")
    slice_streams(st, dst, t0, t1, find_ffmpeg())
    return dst, ""


def _fetch_via_ytdlp(url: str, workdir: str, start: float | None, end: float | None,
                     max_height: int, proxy: str = "",
                     cookies: str = "") -> tuple[str, str]:
    """yt-dlp 路线：拿 -g 直链后由 ffmpeg 在远端 seek，只落窗口那一段。

    默认不下载整片（实测 32 分钟的视频取 20 秒 = 0.26 MB / 0.5 秒）。
    """
    os.makedirs(workdir, exist_ok=True)
    ffmpeg = find_ffmpeg()
    t0 = max(0.0, start or 0.0)
    t1 = end if end is not None else (t0 + 120.0)   # 没给 --end 就只取 2 分钟，绝不整片
    length = max(1.0, t1 - t0)

    exe = shutil.which("yt-dlp")
    base = [exe] if exe else [sys.executable, "-m", "yt_dlp"]
    dst = os.path.join(workdir, "src.mp4")

    def resolve() -> list[str]:
        fmt = f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b" if max_height else "bv*+ba/b"
        cmd = base + ["--no-warnings", "--no-playlist", "-g", "-f", fmt]
        if proxy:
            cmd += ["--proxy", proxy]
        if cookies:
            cmd += ["--cookies", cookies]
        cmd.append(url)
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if r.returncode != 0:
            raise RuntimeError("\n".join((r.stderr or "").strip().splitlines()[-6:]) or "yt-dlp -g 失败")
        return [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip().startswith("http")]

    def check(text: str) -> None:
        low = text.lower()
        if "drm" in low or "widevine" in low:
            raise SystemExit("[err] 这个链接有 DRM 保护，yt-dlp 解不了，无法取帧。")
        if any(k in low for k in ("login", "sign in", "member", "vip", "premium", "403", "401")):
            raise SystemExit("[err] 这个链接需要登录/会员：导出 cookies.txt 后用 --cookies 传进来。\n" + text)

    # 先问总时长：超出范围时 ffmpeg 会静默吐一个几秒的残片，比报错还难查
    dur = 0.0
    try:
        r = subprocess.run(base + ["--no-warnings", "--no-playlist", "--print", "%(duration)s", url],
                           capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if r.returncode == 0 and (r.stdout or "").strip():
            dur = float((r.stdout or "0").strip().splitlines()[-1])
    except (ValueError, OSError):
        dur = 0.0
    if dur > 0:
        if t0 >= dur:
            raise SystemExit(f"[err] 起始时间 {t0:g}s 超出视频总长 {dur:.1f}s（{mmss(dur)}）。")
        if t1 > dur:
            print(f"[info] 结束时间超过片长，收敛到 {dur:.1f}s", file=sys.stderr)
            t1 = dur
            length = max(1.0, t1 - t0)

    # 方案 A：直读切片（远端 seek，只落窗口）
    try:
        urls = resolve()
        print(f"[info] 直读切片 {t0:g}–{t1:g}s（{length:g}s）：不下整片", file=sys.stderr)
        cmd = [ffmpeg, "-y", "-v", "error"]
        for u in urls[:2]:
            cmd += ["-headers", f"Referer: {url.split('/video/')[0]}/\r\nUser-Agent: Mozilla/5.0\r\n"]
            cmd += ["-ss", f"{t0:.3f}", "-i", u]
        if len(urls) >= 2:
            cmd += ["-map", "0:v:0", "-map", "1:a:0"]
        cmd += ["-t", f"{length:.3f}", "-c", "copy", dst]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if r.returncode != 0 or not os.path.exists(dst):
            raise RuntimeError((r.stderr or "").strip()[-400:] or "ffmpeg 直读切片失败")
    except (RuntimeError, SystemExit) as err:
        if isinstance(err, SystemExit):
            raise
        check(str(err))
        # 方案 B：只下这一段（服务端不支持 seek 时）
        print(f"[info] 直读切片不可用（{str(err).splitlines()[-1][:80]}），改为只下这一段", file=sys.stderr)
        cmd = base + ["--no-warnings", "--no-playlist", "--newline", "--force-keyframes-at-cuts",
                      "--download-sections", f"*{t0:g}-{t1:g}",
                      "-f", f"bv*[height<={max_height}]+ba/b[height<={max_height}]/b" if max_height else "bv*+ba/b",
                      "--merge-output-format", "mp4", "-o", dst]
        if proxy:
            cmd += ["--proxy", proxy]
        if cookies:
            cmd += ["--cookies", cookies]
        cmd.append(url)
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if r.returncode != 0:
            tail = "\n".join((r.stderr or "").strip().splitlines()[-6:])
            check(tail)
            raise SystemExit(f"[err] 取流失败：\n{tail}")
    if not os.path.exists(dst):
        raise SystemExit("[err] 取流完成但没找到片段文件")

    # 字幕：只在片段内抓，失败不影响取帧
    srt_out = ""
    try:
        sub = base + ["--no-warnings", "--no-playlist", "--skip-download",
                      "--write-subs", "--write-auto-subs", "--sub-langs", "zh.*,zh-CN,zh-Hans,zh-Hant,en.*",
                      "--convert-subs", "srt", "-o", os.path.join(workdir, "src.%(ext)s")]
        if proxy:
            sub += ["--proxy", proxy]
        if cookies:
            sub += ["--cookies", cookies]
        sub.append(url)
        subprocess.run(sub, capture_output=True, text=True, encoding="utf-8", errors="ignore")
        srts = [os.path.join(workdir, f) for f in os.listdir(workdir)
                if f.startswith("src.") and f.lower().endswith(".srt")]
        if srts:
            srt_out = sorted(srts)[0]
            _shift_srt(srt_out, t0)
    except Exception:
        pass
    return dst, srt_out


def fetch_online(url: str, workdir: str, start: float | None, end: float | None,
                 max_height: int, proxy: str = "", cookies: str = "",
                 cookies_from: str = "", browser: str = "auto",
                 cdp: str = "http://127.0.0.1:9222") -> tuple[str, str]:
    """在线视频 → 本地片段 + 字幕。

    路由：已知的 MSE 站点（抖音等）直接走浏览器嗅探；其余先试 yt-dlp，
    失败（拿不到直链 / 切不动 / 要登录）再自动回退浏览器嗅探。
    --browser off 只走 yt-dlp，--browser on 只走浏览器。
    """
    if browser == "on" or (browser != "off" and _wants_browser(url)):
        return _fetch_via_browser(url, workdir, max(0.0, start or 0.0), end, cdp)
    if browser == "off":
        return _fetch_via_ytdlp(url, workdir, start, end, max_height, proxy, cookies)

    try:
        return _fetch_via_ytdlp(url, workdir, start, end, max_height, proxy, cookies)
    except (SystemExit, RuntimeError) as err:
        msg = str(err)
        # 这些是"输入/权限"问题，换条路线也一样，直接抛给用户看
        if any(k in msg for k in ("DRM", "超出视频总长", "需要登录")):
            raise
        last = (msg.strip().splitlines() or ["未知错误"])[-1][:100]
        print(f"[info] yt-dlp 路线不通（{last}），改用浏览器嗅探", file=sys.stderr)
        return _fetch_via_browser(url, workdir, max(0.0, start or 0.0), end, cdp)


def _shift_srt(path: str, offset: float) -> None:
    """把整份字幕时间轴前移 offset 秒（片段是从 t0 开始的），并丢掉窗口外的条目。"""
    if offset <= 0:
        return
    stamp = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d\d\d)")
    def shift(m: re.Match) -> str:
        sec = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000 - offset
        if sec < 0:
            return "00:00:00,000"
        h, rem = divmod(sec, 3600)
        mi, s = divmod(rem, 60)
        return f"{int(h):02d}:{int(mi):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    with open(path, "r", encoding="utf-8", errors="ignore") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(stamp.sub(shift, text))


# ---------- 主流程 ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", help="本地文件路径，或 http(s) 在线视频地址")
    ap.add_argument("--out", default="out")
    ap.add_argument("--max-frames", type=int, default=40)
    ap.add_argument("--width", type=int, default=768)
    ap.add_argument("--model", default="small")
    ap.add_argument("--srt", default="")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--scene", default="auto", help="场景阈值：auto（自适应）或 0-1 数字")
    ap.add_argument("--shot", type=float, default=5.0, help="auto 模式的目标镜头时长（秒）")
    ap.add_argument("--block", type=float, default=6.0)
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--dup-thresh", type=int, default=6)
    ap.add_argument("--start", type=float, default=None, help="在线视频起点（秒），只下这一段")
    ap.add_argument("--end", type=float, default=None, help="在线视频终点（秒）")
    ap.add_argument("--max-height", type=int, default=480, help="在线视频下载分辨率上限")
    ap.add_argument("--proxy", default="", help="在线视频走代理，如 http://127.0.0.1:7890")
    ap.add_argument("--cookies", default="", help="cookies.txt 路径（B站高码率/会员/CC 字幕需要）")
    ap.add_argument("--cookies-from-browser", default="", help="直接读浏览器 cookies：edge / chrome / firefox（Windows 上常失败，建议 --cookies）")
    ap.add_argument("--browser", default="auto", choices=["auto", "on", "off"],
                    help="用已登录的浏览器嗅探直链：auto=按站点自动（抖音等），on=强制，off=只用 yt-dlp")
    ap.add_argument("--cdp", default="http://127.0.0.1:9222",
                    help="浏览器调试端口（--browser 用），默认已复用的 Edge")
    ap.add_argument("--save", default="",
                    help="下载整片收藏到这个文件或目录（浏览器路线的站点自动走 NDM 多线程）")
    ap.add_argument("--keep", action="store_true", help="保留 _src/ 里的取流片段（默认跑完即删）")
    ap.add_argument("--preset", default="", choices=["", "outline", "detail"], help="outline=粗看整片；detail=某段精看")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu"], help="whisper 计算设备")
    a = ap.parse_args()

    # 预设只改用户没显式动的参数（按默认值判断），显式传的一律优先
    if a.preset == "outline":      # 粗看整片：低分辨率、少量帧、长段
        a.max_frames = 25 if a.max_frames == 40 else a.max_frames
        a.block = 8.0 if a.block == 6.0 else a.block
        a.max_height = 480
        a.width = 768 if a.width == 768 else a.width
    elif a.preset == "detail":     # 精看某段：高分辨率、短段、图宽 1280
        a.max_frames = 20 if a.max_frames == 40 else a.max_frames
        a.block = 3.0 if a.block == 6.0 else a.block
        a.max_height = 1080
        a.width = 1280 if a.width == 768 else a.width

    src = a.video
    clip_off = 0.0          # 本地裁剪时切成片，时间轴整体前移的秒数
    local_cut = False
    if is_url(src):
        if a.save:
            src = save_full(src, a.save, a.browser, a.cdp, a.proxy, a.cookies)
            print(f"[info] 整片已保存：{src}（{os.path.getsize(src) / 1048576:.1f} MB）",
                  file=sys.stderr)
            local_cut = a.start is not None or a.end is not None
        else:
            src, auto_srt = fetch_online(src, os.path.join(a.out, "_src"), a.start, a.end,
                                         a.max_height, a.proxy, a.cookies, a.cookies_from_browser,
                                         a.browser, a.cdp)
            if auto_srt and not a.srt:
                a.srt = auto_srt
                print(f"[info] 抓到官方字幕：{os.path.basename(auto_srt)}（跳过 whisper）", file=sys.stderr)
    else:
        local_cut = a.start is not None or a.end is not None

    if local_cut:
        # 只精看一段：先无损对齐地切成独立片段，后续全在片段时间轴上跑
        t0 = max(0.0, a.start or 0.0)
        t1 = a.end
        dur = (t1 - t0) if t1 is not None else None
        work = os.path.join(a.out, "_src")
        os.makedirs(work, exist_ok=True)
        dst = os.path.join(work, "clip.mp4")
        cmd = [find_ffmpeg(), "-y", "-v", "error", "-i", src, "-ss", f"{t0:.3f}"]
        if dur is not None:
            cmd += ["-t", f"{dur:.3f}"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-c:a", "aac", "-movflags", "+faststart", dst]
        subprocess.run(cmd, check=True)
        clip_off, src = t0, dst
        print(f"[info] 本地裁剪 {t0:.1f}s → {(t1 if t1 is not None else '结尾')}"
              f"（{dur:.1f}s 片段）", file=sys.stderr) if dur is not None else \
            print(f"[info] 本地裁剪 从 {t0:.1f}s 到结尾", file=sys.stderr)

    info = probe(src)
    print(f"[info] {os.path.basename(src)}  {info['duration']}s  {info['width']}x{info['height']}  {info['fps']}fps",
          file=sys.stderr)

    scored = scene_cuts(src, a.scene, info["duration"], a.shot)
    raw_n = len(scored)
    if isinstance(a.scene, str) and a.scene == "auto" and raw_n > max(4, a.max_frames // 2):
        # 只留分值最高的若干个切点，否则 32 分钟视频会切出几百段，预算全被前几段吃掉
        kept_n = max(4, a.max_frames // 2)
        scored = sorted(sorted(scored, key=lambda p: -p[1])[:kept_n])
    cuts = [t for t, _ in scored]
    print(f"[info] 场景切点 {len(cuts)} 个（原始候选 {raw_n}）", file=sys.stderr)

    # 段长随帧预算放宽：保证整条时间轴都能被覆盖，而不是只看开头
    auto_block = info["duration"] / max(1, a.max_frames)
    if a.block < auto_block:
        print(f"[info] 段长自动放宽 {a.block:.1f}s → {auto_block:.1f}s（{a.max_frames} 帧铺满全片）",
              file=sys.stderr)
        a.block = auto_block

    if a.srt:
        trans = parse_srt(a.srt)
        if clip_off:
            kept = []
            for s in trans:
                b, e = s["start"] - clip_off, s["end"] - clip_off
                if e <= 0 or b >= info["duration"]:
                    continue
                s["start"], s["end"] = max(0.0, b), min(info["duration"], e)
                for w in s.get("words", []):
                    w["start"], w["end"] = max(0.0, w["start"] - clip_off), min(info["duration"], w["end"] - clip_off)
                kept.append(s)
            trans = kept
    elif a.no_audio:
        trans = []
    else:
        trans = transcribe(src, a.model, a.lang, a.device)
    print(f"[info] 台词段 {len(trans)} 条", file=sys.stderr)

    # index.md 受 --max-frames 预算约束，长视频会被抽样，台词会跟着丢。
    # talk.md 是全量时间线（不抽样），"完整阅读"看这个。
    if trans:
        tl = [f"# 台词全文 · {len(trans)} 条 · {mmss(info['duration'])}", ""]
        for s in trans:
            tl.append(f"- `{mmss(s['start'])}–{mmss(s['end'])}` {s['text']}")
        open(os.path.join(a.out, "talk.md"), "w", encoding="utf-8").write("\n".join(tl) + "\n")
        print(f"[info] 台词全文 → {a.out}/talk.md", file=sys.stderr)

    segs = build_segments(trans, cuts, info["duration"], a.block)
    pick_times(segs, cuts)

    # 帧预算：按时间轴分层抽样，每层优先取"切点段"，保证首尾都覆盖
    if len(segs) > a.max_frames:
        step = len(segs) / a.max_frames
        keep: list[int] = []
        for k in range(a.max_frames):
            lo = int(k * step)
            hi = max(int((k + 1) * step), lo + 1)
            cand = list(range(lo, min(hi, len(segs))))
            cut_in = [j for j in cand if segs[j].cut]
            keep.append(cut_in[0] if cut_in else cand[0])
        keep = sorted(set(keep))
        print(f"[info] 共发现 {len(segs)} 段，按时间轴分层选取 {len(keep)} 段",
              file=sys.stderr)
        segs = [segs[i] for i in keep]

    os.makedirs(os.path.join(a.out, "frames"), exist_ok=True)
    cap = cv2.VideoCapture(src)
    kept: list[tuple[int, int, np.ndarray]] = []  # (idx, dhash, 32x32 灰度)

    def thumb(img: np.ndarray) -> np.ndarray:
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32)

    for i, s in enumerate(segs):
        frame = grab(cap, s._t)
        if frame is None:
            continue
        h, tm = dhash(frame), thumb(frame)
        dup = -1
        if not s.cut:  # 段首是场景切点 → 画面必然变了，绝不去重
            for j, hj, tj in kept:
                if hamming(h, hj) <= a.dup_thresh and float(np.mean(np.abs(tm - tj))) < 6.0:
                    dup = j
                    break
        if dup >= 0:
            s.dup_of = dup
        else:
            f = f"frames/seg_{i + 1:03d}.jpg"
            save_frame(frame, os.path.join(a.out, f), a.width)
            s.frame_file = f
            kept.append((i, h, tm))
    cap.release()

    # 输出
    total_img = sum(1 for s in segs if s.frame_file)
    with open(os.path.join(a.out, "segments.json"), "w", encoding="utf-8") as fh:
        json.dump({"video": os.path.basename(src), "info": info,
                   "cuts": [round(c, 2) for c in cuts],
                   "segments": [{k: v for k, v in asdict(s).items() if not k.startswith("_")}
                                for s in segs]}, fh, ensure_ascii=False, indent=2)

    lines = [f"# {os.path.basename(src)}", "",
             f"{info['duration']}s · {info['width']}x{info['height']} · {info['fps']}fps · "
             f"切点 {len(cuts)} · 段 {len(segs)} · 落图 {total_img} 张", "",
             "| # | 时间 | 台词 | 画面 |", "|---|---|---|---|"]
    for i, s in enumerate(segs):
        pic = f"![](frames/seg_{i + 1:03d}.jpg)" if s.frame_file else f"（画面同第 {s.dup_of + 1} 段）"
        txt = (s.text or "—").replace("|", "\\|")
        lines.append(f"| {i + 1} | {mmss(s.start)}–{mmss(s.end)} | {txt} | {pic} |")
    open(os.path.join(a.out, "index.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

    # 默认不留下取流片段：跑完即删，磁盘净增 0；--keep 才保留（纳入下面的 TTL 清扫）
    work = os.path.join(a.out, "_src")
    if not a.keep:
        shutil.rmtree(work, ignore_errors=True)
    else:
        print(f"[info] 保留片段：{work}（记得稍后清理）", file=sys.stderr)

    print(f"[done] 段 {len(segs)}，落图 {total_img}，输出 {a.out}/index.md", file=sys.stderr)


if __name__ == "__main__":
    main()
