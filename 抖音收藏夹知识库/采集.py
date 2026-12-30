"""采集：把一条抖音作品变成"素材"（画面全覆盖 + 台词 + 逐帧文字）。

设计原则（对应 AGENTS.md 的规矩）：
- 画面不再抽样：每 STEP 秒取一帧 + 场景切点，再用 dHash 去重。口播视频画面几乎不动，
  去重后帧数很少；PPT/演示类视频场景切点多，自动加密。既不漏画面也不浪费 OCR。
- 每一帧都过 OCR，文字进 frames.md；有音轨再转写 talk.md。
- 只落素材，不做提炼（提炼是模型的事，见 条目/）。

用法：
    python 采集.py --id 7583674524677033225
    python 采集.py --ids-file sample.txt
    python 采集.py --id xxx --no-audio --step 3
"""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "视频分段取帧")
sys.path.insert(0, SRC)

import cv2  # noqa: E402

import media  # noqa: E402
import watch_video as wv  # noqa: E402

FAV = os.path.join(SRC, "收藏夹")
FFMPEG = wv.find_ffmpeg()
BF = os.path.join(SRC, "browser_fetch.py")
PY = sys.executable.split("\\")[-1]
PY = sys.executable


def log(msg: str) -> None:
    print(msg, flush=True)


def _gpu_path() -> str:
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp", ".gpu.lock")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def _pid_alive(pid: int) -> bool:
    """判断锁文件里记的进程还活着——被 kill 的进程会留下锁，不认它会把另一个 worker 卡一小时。"""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _gpu_take(path: str, timeout: float) -> bool:
    """抢锁一次，抢到返回 True；抢不到顺手清理崩溃残留。"""
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        stale = False
        try:
            if time.time() - os.path.getmtime(path) > timeout:
                stale = True
            else:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    holder = int((f.read() or "0").strip() or 0)
                if not _pid_alive(holder):
                    stale = True
        except (OSError, ValueError):
            stale = True
        if stale:
            try:
                os.remove(path)
            except OSError:
                pass
        return False


class _GpuHandle:
    def __init__(self, path: str):
        self.path = path

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        try:
            os.remove(self.path)
        except OSError:
            pass
        return False


def gpu_try_lock(timeout: float = 3600.0):
    """不等待版本：抢到返回上下文管理器，抢不到返回 None（先去干不需要显存的活）。"""
    path = _gpu_path()
    return _GpuHandle(path) if _gpu_take(path, timeout) else None


@contextlib.contextmanager
def gpu_lock(timeout: float = 3600.0):
    """多进程共用一个文件锁：whisper 同时载两个 medium 会把 8G 显存吃满互相拖慢。

    拿到锁才转写，拿不到就在原地等；锁文件超过 timeout 视为上个进程崩了留下的，直接抢。
    """
    path = _gpu_path()
    t0 = time.time()
    waited = False
    while not _gpu_take(path, timeout):
        if not waited:
            log("[info] 等另一个进程转写完（显存只够一个 whisper）…")
            waited = True
        time.sleep(3)
    try:
        yield
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def load_items(root: str = FAV) -> dict:
    out = {}
    for folder in sorted(os.listdir(root)):
        if folder == "收藏总表":   # 先读分夹，总表只补「未分夹」的收藏视频
            continue
        p = os.path.join(root, folder, "items.json")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        for it in data.get("items") or []:
            out[it["aweme_id"]] = (folder, it)
    p = os.path.join(root, "收藏总表", "items.json")
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        for it in data.get("items") or []:
            aid = it.get("aweme_id")
            if aid and aid not in out:
                out[aid] = ("未分夹", it)
    return out


def _sec_name(item: dict, folder: str) -> str:
    return item["aweme_id"]


def fetch_full(url: str, dst: str, retries: int = 3) -> bool:
    """整片下到 dst（浏览器嗅探路线）。

    取流偶发两类抖动，都与条目本身无关、重试即好：
      · `Page.evaluate: Execution context was destroyed`（嗅探途中页面被导航）
      · 抖音风控返回纯文本 "Blocked by ..."
    """
    import time

    import browser_fetch as bf

    os.makedirs(os.path.dirname(dst), exist_ok=True)
    bf.ensure_cdp(bf.CDP_DEFAULT)  # 端口不通就带调试端口重启 Edge（登录态保留）
    argv = [PY, "-X", "utf8", BF, url, "--full", "--out", dst]
    tail = []
    for i in range(retries):
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and os.path.isfile(dst):
            return True
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        if i < retries - 1:
            log(f"[warn] 取流第 {i + 1} 次失败，8 秒后重试：" + " / ".join(tail))
            time.sleep(8)
    log("[fail] 取流失败：" + " / ".join(tail))
    return False


def check_duration(mp4: str, expect: float) -> str | None:
    """片子时长对不对；正常返回 None。

    抖音直链偶尔只吐出前几秒（实测有一条 294 秒的视频下下来只有 2 秒），
    这种片子 OCR 出来只有两帧，看起来"成功了"其实是废的，必须拦下来重取。
    """
    try:
        got = float(wv.probe(mp4).get("duration") or 0.0)
    except Exception:  # noqa: BLE001
        got = 0.0
    if got <= 0:
        return "读不到时长"
    if expect and got < max(5.0, expect * 0.8):
        return f"只取到 {wv.mmss(got)}，应为 {wv.mmss(expect)}"
    # 反过来也要拦：抖音播完会自动连播下一个作品，页面一跳就会抓到**别人的视频**。
    # 实测 `7708347567288995123`（科研选题 Skill）抓回来的画面全是另一个"虐猫谣言"视频。
    # 直链的流不会比原片长太多，明显偏长基本就是抓错了。
    if expect and got > expect * 1.3 + 10.0:
        return f"取到 {wv.mmss(got)}，比原片 {wv.mmss(expect)} 长太多（可能抓到了连播的下一个视频）"
    return None


def frame_times(mp4: str, dur: float, step: float) -> list[float]:
    """候选时间点：均匀 + 场景切点。"""
    ts = set()
    t = 0.0
    while t < max(0.01, dur - 0.05):
        ts.add(round(t, 2))
        t += step
    try:
        cuts = wv.scene_cuts(mp4, "auto", dur, period=2.0)
        for c, _ in cuts:
            ts.add(round(c, 2))
    except Exception as e:  # 场景检测失败不影响均匀采样
        log(f"[warn] 场景检测失败（{type(e).__name__}），只用均匀采样")
    ts = sorted(x for x in ts if 0.0 <= x < dur)
    out = []
    for x in ts:  # 相邻 1 秒内只留一个，避免同一画面重复 OCR
        if not out or x - out[-1] >= 1.0:
            out.append(x)
    return out


def scan_frames(mp4: str, outdir: str, step: float, dup_h: int = 8) -> list[tuple[float, str]]:
    """抓帧 + dHash 去重，返回 [(时间, 图片路径)]。"""
    info = wv.probe(mp4)
    dur = float(info.get("duration") or 0.0)
    if dur <= 0:
        raise RuntimeError("读不到时长")
    cand = frame_times(mp4, dur, step)
    log(f"[info] 时长 {wv.mmss(dur)}，候选 {len(cand)} 帧")

    fdir = os.path.join(outdir, "frames")
    os.makedirs(fdir, exist_ok=True)
    cap = cv2.VideoCapture(mp4)
    kept: list[tuple[float, str]] = []
    hashes: list[int] = []
    idx = 0
    for t in cand:
        frame = wv.grab(cap, t)
        if frame is None:
            continue
        h = wv.dhash(frame)
        if any(wv.hamming(h, o) <= dup_h for o in hashes[-40:]):
            continue
        idx += 1
        p = os.path.join(fdir, f"f_{idx:04d}.jpg")
        wv.save_frame(frame, p, 1280)
        kept.append((t, p))
        hashes.append(h)
    cap.release()
    log(f"[info] 去重后 {len(kept)} 帧")
    return kept


def write_frames_md(outdir: str, item: dict, kept: list[tuple[float, str]], ocr: dict) -> str:
    p = os.path.join(outdir, "frames.md")
    lines = [
        f"# 画面逐帧 · {media._short(item.get('desc'), 60)}",
        "",
        f"- 原链接：{item.get('url')}",
        f"- 有效画面：{len(kept)} 帧（均匀采样 + 场景切点，dHash 去重）",
        "",
    ]
    for t, path in kept:
        txt = ocr.get(path) or []
        lines += [f"## {wv.mmss(t)}  `{os.path.basename(path)}`", ""]
        if txt:
            lines += [f"- {x}" for x in txt]
        else:
            lines.append("- （这一帧没有识别出文字）")
        lines.append("")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    return p


def do_video(item: dict, outdir: str, args) -> dict:
    mp4 = os.path.join(outdir, "full.mp4")
    if not (os.path.isfile(mp4) and os.path.getsize(mp4) > 10240):
        if not fetch_full(item["url"], mp4):
            raise RuntimeError("取流失败")
    expect = float(item.get("duration") or 0.0)
    bad = check_duration(mp4, expect)
    if bad:  # 片子不完整（常见：直链只给了前几秒）
        log(f"[warn] 片子不完整（{bad}），重取一次")
        try:
            os.remove(mp4)
        except OSError:
            pass
        if not fetch_full(item["url"], mp4):
            raise RuntimeError("取流失败（重试）")
        bad = check_duration(mp4, expect)
        if bad:
            raise RuntimeError(f"取流不完整：{bad}")
    need_audio = (not args.no_audio) and wv.has_audio(mp4)
    trans: list = []
    early = gpu_try_lock() if need_audio else None  # 抢到就先把 GPU 活干掉，抢不到先做画面
    if early is not None:
        with early:
            log("[info] 转写台词…")
            trans = wv.transcribe(mp4, args.model, args.lang, args.device)

    kept = scan_frames(mp4, outdir, args.step)
    if not kept:
        raise RuntimeError("一帧都没抓到")
    workers = max(1, int(getattr(args, "ocr_workers", 1) or 1))
    log(f"[info] 开始逐帧 OCR…（{len(kept)} 帧，{workers} 并发）")
    ocr = {}
    done = 0
    if workers == 1:
        for i, (t, path) in enumerate(kept, 1):
            ocr[path] = media.ocr_page(path, width=1280)  # 帧本身 1280 宽，不再缩，屏幕小字更准
            if i % 10 == 0:
                log(f"[info] OCR {i}/{len(kept)}")
    else:
        # PaddleOCR 的重活在 C++ 里，线程能真并行；OMP 线程数压到 1 避免和池子抢核
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(media.ocr_page, path, 1280): path for _, path in kept}
            for fut in concurrent.futures.as_completed(futures):
                path = futures[fut]
                try:
                    ocr[path] = fut.result()
                except Exception as exc:  # 单帧失败不该毁掉整条
                    log(f"[warn] 帧 OCR 失败 {os.path.basename(path)}: {exc}")
                    ocr[path] = []
                done += 1
                if done % 10 == 0:
                    log(f"[info] OCR {done}/{len(kept)}")
    write_frames_md(outdir, item, kept, ocr)

    talk = None
    if need_audio:
        if not trans:  # 开头没抢到 GPU，画面做完再来排队
            log("[info] 转写台词…")
            with gpu_lock():
                trans = wv.transcribe(mp4, args.model, args.lang, args.device)
        if trans:
            talk = os.path.join(outdir, "talk.md")
            with open(talk, "w", encoding="utf-8", newline="\n") as f:
                f.write(f"# 台词全文 · {len(trans)} 条\n\n")
                for s in trans:
                    f.write(f"- `{wv.mmss(s['start'])}–{wv.mmss(s['end'])}` {s['text'].strip()}\n")
    if not args.keep and os.path.isfile(mp4):
        os.remove(mp4)  # 素材只留帧与文字，省空间
    return {"kind": "video", "frames": len(kept), "talk": bool(talk)}


def do_images(item: dict, outdir: str, args) -> dict:
    import contextlib
    from playwright.sync_api import sync_playwright

    import browser_fetch as bf

    bf.ensure_cdp(bf.CDP_DEFAULT)
    with contextlib.ExitStack() as stack:
        pw = stack.enter_context(sync_playwright())
        browser = pw.chromium.connect_over_cdp(bf.CDP_DEFAULT)
        ctx = browser.contexts[0]
        page = ctx.new_page()
        stack.callback(page.close)
        page.goto("https://www.douyin.com/user/self", wait_until="domcontentloaded", timeout=60000)
        info = media.grab(page, item, outdir)
    return {"kind": info.get("kind", "images"), "frames": info.get("images", 0),
            "total_pages": info.get("total_pages"), "missing": info.get("missing") or [],
            "empty": info.get("empty_pages", 0), "article_len": info.get("article_len", 0)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", action="append", default=[])
    ap.add_argument("--ids-file")
    ap.add_argument("--step", type=float, default=2.0, help="均匀采样间隔（秒）")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--keep", action="store_true", help="保留 full.mp4")
    ap.add_argument("--model", default="medium")
    ap.add_argument("--lang", default="zh")
    ap.add_argument("--device", default="auto")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ocr-workers", type=int, default=1, help="并发 OCR 线程数；paddle CPU 版多线程会崩（0xC0000005），只能 1")
    a = ap.parse_args()

    ids = list(a.id)
    if a.ids_file:
        with open(a.ids_file, encoding="utf-8") as f:
            ids += [x.strip() for x in f if x.strip() and not x.startswith("#")]
    if not ids:
        raise SystemExit("需要 --id 或 --ids-file")

    items = load_items()
    ok = fail = 0
    for aid in ids:
        if aid not in items:
            log(f"[skip] {aid} 不在收藏夹里")
            continue
        folder, item = items[aid]
        outdir = os.path.join(HERE, "素材", _sec_name(item, folder))
        meta_p = os.path.join(outdir, "meta.json")
        if os.path.isfile(meta_p) and not a.force:
            log(f"[skip] {aid} 已采集")
            continue
        os.makedirs(outdir, exist_ok=True)
        log(f"\n=== {aid} [{folder}] {(item.get('desc') or '')[:40]}")
        try:
            dur = float(item.get("duration") or 0)
            info = do_images(item, outdir, a) if dur <= 0 else do_video(item, outdir, a)
            meta = {"aweme_id": aid, "folder": folder, "title": item.get("desc"),
                    "url": item.get("url"), "duration": dur, **info}
            with open(meta_p, "w", encoding="utf-8", newline="\n") as f:
                json.dump(meta, f, ensure_ascii=False, indent=2)
            ok += 1
            log(f"[ok] {aid} → {outdir}")
        except Exception as e:
            fail += 1
            log(f"[fail] {aid}: {type(e).__name__}: {e}")
    log(f"\n[done] 成功 {ok} 条，失败 {fail} 条")
    if fail:
        sys.exit(2)


if __name__ == "__main__":
    main()
