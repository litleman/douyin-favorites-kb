"""browser_fetch.py — 用已开调试端口的浏览器嗅探网页里的音视频直链，供 ffmpeg 切片。

为什么需要它：抖音等站点的 <video src> 是 blob:（MSE），yt-dlp 拿不到直链，
但播放器实际会 fetch 带签名的裸流 URL。附着到用户自己正在用的浏览器
（保留登录态，不用扫码）监听这些请求是最稳的取流方式。

用法：
    python browser_fetch.py <页面URL> [--json] [--cdp http://127.0.0.1:9222]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

CDP_DEFAULT = "http://127.0.0.1:9222"

# 只有这些站点的直链需要浏览器嗅探（<video> 是 blob:，必须靠监听请求拿签名 URL）
BROWSER_ONLY_HOSTS = (
    "douyin.com", "iesdouyin.com", "ixigua.com",
    "xiaohongshu.com", "kuaishou.com", "weibo.com",
)

# ffmpeg 的 -headers 参数总长上限是 4KB，留一点余量
HDR_BUDGET = 3800
_HDR_KEYS = ("referer", "user-agent", "cookie", "origin")

# cookie 的重要性排序：抖音/小红书取流只需要登录态与风控 token，
# 把整串 cookie 塞进 -headers 会超 4KB 被 ffmpeg 截断，反而失效。
COOKIE_PRIORITY = (
    "ttwid", "msToken", "s_v_web_id", "sessionid", "sessionid_ss",
    "sid_tt", "odin_tt", "passport_csrf_token", "UIFID",
    "__ac_nonce", "__ac_signature", "tt_scid", "tt_webid",
)


def wants_browser(url: str) -> bool:
    """这个站点是不是必须用浏览器嗅探才能拿到直链。"""
    netloc = urlparse(url).netloc.lower()
    return any(h in netloc for h in BROWSER_ONLY_HOSTS)


def find_ffmpeg() -> str:
    """找 ffmpeg：优先用 dsh-video-reader 自带的，其次 PATH。

    单独放一份在这里只是为了让 browser_fetch.py 能独立运行；
    主要调用方（watch_video.py）自己有更完整的实现。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    for rel in (
        os.path.join("..", "dsh-video-reader", "tools", "win32-x64", "ffmpeg.exe"),
        os.path.join("tools", "win32-x64", "ffmpeg.exe"),
    ):
        p = os.path.abspath(os.path.join(here, rel))
        if os.path.isfile(p):
            return p
    got = shutil.which("ffmpeg")
    if got:
        return got
    raise RuntimeError("找不到 ffmpeg，请安装或确认 dsh-video-reader/tools 存在")


def _edge_exe() -> str:
    """Edge 可执行文件路径；找不到返回空串。"""
    for env, default in (
        ("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        ("ProgramFiles", r"C:\Program Files"),
    ):
        base = os.environ.get(env) or default
        p = os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe")
        if os.path.isfile(p):
            return p
    return ""


def cdp_alive(cdp: str = CDP_DEFAULT) -> bool:
    """调试端口是不是活着。"""
    try:
        import urllib.request

        # 必须绕开系统代理：http_proxy 存在时 urllib 会把回环地址也发给代理，
        # 代理对 127.0.0.1:9333 回 404，端口明明开着却被判「没开」（2026-12-26 实测）。
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(cdp.rstrip("/") + "/json/version", timeout=2) as r:
            return b"webSocketDebuggerUrl" in r.read()
    except Exception:  # noqa: BLE001 - 端口没开就是「不可用」
        return False


def _edge_running() -> int:
    """返回正在运行的 msedge 进程数；tasklist 中文系统的编码不可靠，只数关键字。"""
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq msedge.exe", "/NH"],
            capture_output=True,
        )
        return r.stdout.count(b"msedge.exe")
    except Exception:  # noqa: BLE001
        return 0


def ensure_cdp(cdp: str = CDP_DEFAULT, restart: bool = True,
               user_data: str = "") -> None:
    """确保调试端口可用；不可用且允许时，用同一个用户目录重启 Edge（登录态保留）。

    注意：必须复用同一个 --user-data-dir，否则等于新装浏览器，抖音会要求重新登录。
    坑：Edge 是单实例的——taskkill 之后只要还剩一个进程，新起的命令行会被它接管，
    --remote-debugging-port 直接被忽略、端口永远不开。所以必须等进程真的清零再启动。

    `user_data` 不给就用系统的 Edge 默认档案；但 Edge 158 起自带默认档案会**直接忽略**
    --remote-debugging-port（端口不起），所以需要登录态的自动化要传一个专用档案目录
    （实测 `%LOCALAPPDATA%\\EdgeCdp`，cookie 重启后仍在）。
    """
    if cdp_alive(cdp):
        return
    exe = _edge_exe()
    port = "9222"
    m = re.search(r":(\d{2,5})", cdp)
    if m:
        port = m.group(1)
    user_data = user_data or os.path.join(
        os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data")
    if not restart or not exe:
        raise RuntimeError(
            "浏览器调试端口不可用：" + cdp
            + "\n先关掉 Edge，再用下面这条命令启动（登录态会保留）：\n  \""
            + exe + "\" --remote-debugging-port=" + port
            + " --user-data-dir=\"" + user_data + "\""
              " --restore-last-session")

    print(f"[info] 调试端口没开，正在用档案 {user_data} 启动 Edge")

    def _start(kill: bool) -> None:
        if kill:
            # 只有「同一档案已有 Edge 在跑、新命令行被接管」时才需要清场；
            # 专档启动时先把用户自己的 Edge 一起杀掉是没必要的。
            subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"],
                           capture_output=True)
            for _ in range(15):
                if _edge_running() == 0:
                    break
                time.sleep(1)
        args = [
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data}",
            "--restore-last-session",
            "--no-first-run",
            "--no-default-browser-check",
            "about:blank",
        ]
        quoted = ",".join("'" + a + "'" for a in args)
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             f"Start-Process -FilePath '{exe}' -ArgumentList {quoted}"],
            capture_output=True,
        )

    last = ""
    for attempt, kill in ((1, False), (2, True)):
        _start(kill)
        for _ in range(20):
            if cdp_alive(cdp):
                return
            time.sleep(0.5)
        last = f"第 {attempt} 次启动后端口仍不可用"
        if attempt == 1:
            print("[info] 第一次启动没起来，清掉 Edge 进程再试一次")
    raise RuntimeError(f"重启后调试端口仍然不可用：{cdp}（{last}）")


def _classify(url: str) -> str | None:
    """按 URL 特征判断 audio / video；认不出返回 None。"""
    low = url.lower()
    path = urlparse(low).path
    # 埋点/日志接口里也可能带 mime_type=video 之类的字样，直接排除
    if re.search(r"/(log|logs|api|report|monitor|collect|track)/", path):
        return None
    m = re.search(r"-1-(\d+)\.m4s", low)
    if any(s in low for s in ("mime_type=audio", "/media-audio",
                              "audio_mp4", "audio/mp4")):
        return "audio"
    if any(s in low for s in ("mime_type=video", "/media-video",
                              "video_mp4", "video/mp4")):
        return "video"
    # B 站的 DASH：-1-302.m4s 是音频，-1-30080.m4s 是视频
    if "-1-" in low and ".m4s" in low:
        if m and m.group(1) == "302":
            return "audio"
        return "video"
    if path.endswith((".m4a", ".mp3", ".aac")):
        return "audio"
    if path.endswith((".mp4", ".webm", ".m3u8", ".mkv")):
        return "video"
    return None


def _safe_eval(page, script: str, default=None, tries: int = 3, gap: float = 0.8):
    """page.evaluate 的兜底版：页面正在跳转会抛
    `Execution context was destroyed, most likely because of a navigation`，
    这类错误只影响元数据，等上下文重建后重试即可，不要让它整条失败。
    """
    last: Exception | None = None
    for _ in range(tries):
        try:
            return page.evaluate(script)
        except Exception as err:  # noqa: BLE001 - 任何 evaluate 失败都退回默认值
            last = err
            try:
                page.wait_for_load_state("domcontentloaded", timeout=5000)
            except Exception:
                pass
            time.sleep(gap)
    if default is not None:
        return default
    raise RuntimeError(f"page.evaluate 连续 {tries} 次失败：{last}")


def sniff(url: str, cdp: str = CDP_DEFAULT, wait: float = 25.0,
          headless_wait: float = 3.0) -> dict:
    """打开 url（复用已有标签页），等播放器发出媒体请求，返回直链与请求头。

    返回 dict：video / audio / referer / user_agent / cookie_header /
              title / final_url / duration
    """
    from playwright.sync_api import sync_playwright

    found: dict[str, str] = {}
    # 锁定的时机：**凑齐 video+audio 的那一刻就锁定，后面再来的一律不要**。
    # 为什么不是"后来居上"：抖音页面在正片播放时会**预加载下一个作品**，
    # 跳到下一条之后 `found[kind]=u` 会把目标视频的直链覆盖成别人的。
    # 实测 `7708347567288995123`（题目"科研选题 Skill"）抓回来的画面全是另一条
    # "虐猫谣言"视频，就是因为这个覆盖。"先到先用"也不会拿到预览片段——
    # 正片是页面第一个真正播放的轨道。
    locked = False

    def on_request(req):
        nonlocal locked
        if locked:
            return
        u = req.url
        kind = _classify(u)
        if kind:
            # HLS 的 .ts 是真分片，跳过；B 站的 .m4s 是整条 DASH 流，要留
            if re.search(r"\.ts(\?|$)", u, re.I):
                return
            found[kind] = u
            if "video" in found and "audio" in found:
                locked = True

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(cdp)
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()

        page = None
        created = False
        for pg in ctx.pages:
            if pg.url.rstrip("/") == url.rstrip("/"):
                page = pg
                break
        if page is None:
            page = ctx.new_page()
            created = True

        # 只监听目标页：挂到 ctx 上会把用户其它标签页（比如后台还在播的抖音）
        # 的请求一起收进来，拿到的直链跟当前站点完全无关。
        page.on("request", on_request)
        try:
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=45000)
            except Exception as err:
                first = str(err).strip().splitlines()[0][:200]
                raise RuntimeError(
                    f"打不开页面（网络不通或被墙）：{url}\n{first}") from None
            time.sleep(headless_wait)

            # 很多站点懒加载，页面打开后要真的 play 才会发媒体请求
            try:
                page.evaluate("""() => {
                    const v = document.querySelector('video');
                    if (v) { v.muted = true; const r = v.play(); if (r) r.catch(()=>{}); }
                }""")
            except Exception:
                pass

            deadline = time.time() + wait
            while time.time() < deadline:
                if found.get("video") and found.get("audio"):
                    break
                time.sleep(0.5)

            title = page.title()
            final_url = page.url
            # 有些页取到流之后会自己跳走，一跳就把执行上下文毁了，
            # 紧接着的 evaluate 全报 Execution context was destroyed。
            ua = _safe_eval(page, "() => navigator.userAgent", "")
            try:
                page_dur = float(_safe_eval(
                    page,
                    "() => { const v = document.querySelector('video');"
                    " return v && isFinite(v.duration) ? v.duration : 0; }",
                    0) or 0)
            except (TypeError, ValueError):
                page_dur = 0.0
            cookies = ctx.cookies()
        finally:
            try:
                page.remove_listener("request", on_request)
            except Exception:
                pass
            if created:
                try:
                    page.close()
                except Exception:
                    pass

    host = urlparse(url).netloc
    domain = host.split(":")[0]
    pairs = [f"{c['name']}={c['value']}" for c in cookies
             if c.get("name")
             and (domain.endswith(c.get("domain", "").lstrip("."))
                  or c.get("domain", "").lstrip(".").endswith(domain))]
    # CDN 普遍校验 Referer：B 站要求是视频页地址（不是根域），抖音同域即可，
    # 统一用页面的最终地址最稳。
    referer = final_url or f"{urlparse(url).scheme}://{urlparse(url).netloc}/"

    if not found:
        raise RuntimeError(
            "没嗅到任何媒体直链。可能原因：页面需要点击播放、需要登录，"
            "或调试端口里没有可用的浏览器。\n"
            f"请确认 {urlparse(cdp).netloc or cdp}/json/version 可访问。")

    return {
        "video": found.get("video", ""),
        "audio": found.get("audio", ""),
        "referer": referer,
        "user_agent": ua,
        "cookie_header": "; ".join(pairs),
        "title": title,
        "final_url": final_url,
        "duration": page_dur,
    }


def _pick_cookies(cookie_header: str, budget: int = HDR_BUDGET) -> str:
    """按重要性挑选 cookie，总长不超过 budget 字节。"""
    kv = []
    for part in (cookie_header or "").split(";"):
        part = part.strip()
        if "=" in part:
            name = part.split("=", 1)[0].strip()
            kv.append((name, part))
    order = {k: i for i, k in enumerate(COOKIE_PRIORITY)}
    kv.sort(key=lambda kv: (order.get(kv[0], len(COOKIE_PRIORITY)), -len(kv[1])))
    picked: list[str] = []
    used = 0
    for _name, text in kv:
        add = len(text.encode("utf-8")) + 2
        if used + add > budget:
            continue
        picked.append(text)
        used += add
    return "; ".join(picked)


def http_headers(st: dict) -> dict:
    """给 requests / NDM 用的完整头（没有 4KB 限制）。"""
    h = {}
    if st.get("referer"):
        h["Referer"] = st["referer"]
    if st.get("user_agent"):
        h["User-Agent"] = st["user_agent"]
    if st.get("cookie_header"):
        h["Cookie"] = st["cookie_header"]
    return h


def ffmpeg_headers(st: dict) -> str:
    """拼 ffmpeg -headers 需要的多行头，总长压在 ffmpeg 的 4KB 上限以内。"""
    lines = []
    if st.get("referer"):
        lines.append("Referer: " + st["referer"])
    if st.get("user_agent"):
        lines.append("User-Agent: " + st["user_agent"])
    out = "\r\n".join(lines)
    cookie = st.get("cookie_header") or ""
    if cookie:
        room = HDR_BUDGET - len((out + "\r\nCookie: \r\n").encode("utf-8"))
        picked = _pick_cookies(cookie, max(0, room))
        if picked:
            out = out + "\r\nCookie: " + picked
    return (out + "\r\n").strip()


def _probe_duration(ffmpeg: str, path: str) -> float:
    """用 ffprobe 拿时长；拿不到返回 0。"""
    probe = os.path.join(os.path.dirname(ffmpeg), "ffprobe.exe")
    if not os.path.isfile(probe):
        probe = os.path.join(os.path.dirname(ffmpeg), "ffprobe")
        if not os.path.isfile(probe):
            probe = shutil.which("ffprobe") or ""
    if not probe:
        return 0.0
    try:
        r = subprocess.run(
            [probe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path],
            capture_output=True, text=True, encoding="utf-8", errors="ignore")
        return float(r.stdout.strip())
    except (ValueError, OSError):
        return 0.0


def _slice_cmd(ffmpeg, hdr, inputs, st, start, length, dst, copy=True):
    cmd = [ffmpeg, "-y", "-v", "error"]
    if hdr:
        cmd += ["-headers", hdr]
    for u in inputs:
        cmd += ["-ss", f"{start:.3f}", "-i", u]
    if len(inputs) == 2:
        # 音视频分离：抖音的短视频 audio 字段常为空（音频混在 video 那条里），
        # 所以两路都要写成可选 map，否则单输入时会切出哑片。
        cmd += ["-map", "0:v:0", "-map", "1:a:0"] if not st else \
               ["-map", "0:v:0?", "-map", "1:a:0?"]
    else:
        cmd += ["-map", "0:v:0?", "-map", "0:a:0?"]
    cmd += ["-t", f"{length:.3f}"]
    if copy:
        cmd += ["-c", "copy"]
    else:
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k"]
    cmd.append(dst)
    return cmd


def slice_streams(st: dict, dst: str, start: float = 0.0, end: float = 20.0,
                  ffmpeg: str = "") -> None:
    """把嗅到的流按 start..end 切成一个本地 mp4（音视频分离时自动合流）。

    远端 seek 靠不住：`-c copy` 只能从关键帧起切，DASH 的 GOP 十几秒；更麻烦的是
    有些 CDN（B 站 upos）在深位置直接给不出可用数据。发现切出来的明显短了就
    退回"整片下载 + 本地精确裁"——慢一点，但时间轴一定对。
    """
    ffmpeg = ffmpeg or find_ffmpeg()
    length = max(0.1, float(end) - float(start))
    hdr = ffmpeg_headers(st)
    inputs = [u for u in (st.get("video"), st.get("audio")) if u]
    if not inputs:
        raise RuntimeError("没有可用的流地址")
    r = subprocess.run(_slice_cmd(ffmpeg, hdr, inputs, st, start, length, dst),
                       capture_output=True, text=True, encoding="utf-8",
                       errors="ignore")
    err = (r.stderr or "").strip()
    if r.returncode != 0:
        if "403" in err or "Forbidden" in err:
            raise RuntimeError(
                "直链 403：请求头（Cookie/Referer/UA）不匹配或链接已过期。\n" + err[-800:])
        raise RuntimeError("ffmpeg 切片失败：\n" + (err[-800:] or "未知错误"))
    got = _probe_duration(ffmpeg, dst)
    if got and got < length * 0.5 and (end - start) > 4.0:
        print(f"[info] 远端 seek 不可靠（要 {length:.0f}s 只切到 {got:.1f}s），"
              "改为整片下载后本地裁剪", file=sys.stderr)
        full = dst + ".full.mp4"
        download_full(st, full, ffmpeg)
        cut_local(full, dst, start, end, ffmpeg)
        try:
            os.remove(full)
        except OSError:
            pass


def _http_get(url: str, path: str, headers: dict, timeout: int = 120) -> int:
    """用 requests 把整条 URL 落盘，返回字节数。"""
    import requests

    written = 0
    with requests.get(url, headers=headers, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(path, "wb") as fh:
            for chunk in r.iter_content(262144):
                fh.write(chunk)
                written += len(chunk)
    return written


def download_full(st: dict, dst: str, ffmpeg: str = "") -> None:
    """下载整片（音视频分离时下载两条再本地合流）。

    必须用 requests 落盘再让 ffmpeg 读本地文件：B 站的 m4s 直接喂给 ffmpeg
    （http 输入）只会吐出前 20 秒，同一 URL 用 requests 却能拿到完整的 10 MB。
    """
    ffmpeg = ffmpeg or find_ffmpeg()
    hdr = http_headers(st)
    inputs = [u for u in (st.get("video"), st.get("audio")) if u]
    if not inputs:
        raise RuntimeError("没有可用的流地址")
    tmpdir = dst + ".parts"
    os.makedirs(tmpdir, exist_ok=True)
    local: list[str] = []
    errs: list[str] = []
    for i, u in enumerate(inputs):
        p = os.path.join(tmpdir, f"{i}.tmp.mp4")
        try:
            _http_get(u, p, hdr)
            local.append(p)
        except Exception as err:  # noqa: BLE001 - 一路失败要能说清是哪一路
            errs.append(f"分流 {i} 失败（{err}）")
    try:
        if len(local) == len(inputs):
            if len(local) == 1:
                os.replace(local[0], dst)
            else:
                cmd = [ffmpeg, "-y", "-v", "error"]
                for p in local:
                    cmd += ["-i", p]
                cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c", "copy", dst]
                r = subprocess.run(cmd, capture_output=True, text=True,
                                   encoding="utf-8", errors="ignore")
                if r.returncode != 0:
                    raise RuntimeError(
                        "合流失败：\n" + (r.stderr or "").strip()[-800:])
        else:
            raise RuntimeError("；".join(errs) or "下载分流失败")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def cut_local(src: str, dst: str, t0: float, t1: float, ffmpeg: str = "") -> None:
    """本地精确裁剪（输出侧 seek，不受 GOP 影响）。"""
    ffmpeg = ffmpeg or find_ffmpeg()
    length = max(0.1, float(t1) - float(t0))
    cmd = [ffmpeg, "-y", "-v", "error", "-i", src,
           "-ss", f"{float(t0):.3f}", "-t", f"{length:.3f}",
           "-map", "0:v:0?", "-map", "0:a:0?", "-c", "copy", dst]
    r = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="ignore")
    if r.returncode != 0:
        raise RuntimeError("本地裁剪失败：\n" + (r.stderr or "").strip()[-800:])


def _cli() -> None:
    ap = argparse.ArgumentParser(description="嗅探网页音视频直链")
    ap.add_argument("url")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--cdp", default=CDP_DEFAULT)
    ap.add_argument("--wait", type=float, default=25.0)
    ap.add_argument("--out", help="若给出，则直接切片/整片下载到这个文件")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=20.0)
    ap.add_argument("--full", action="store_true", help="下整片（忽略 --start/--end）")
    args = ap.parse_args()

    try:
        st = sniff(args.url, cdp=args.cdp, wait=args.wait)
    except Exception as err:  # noqa: BLE001 - CLI 要给人话
        print("[err] " + str(err), file=sys.stderr)
        sys.exit(2)

    if args.json:
        print(json.dumps(st, ensure_ascii=False, indent=2))
    else:
        print("title:", st.get("title"))
        print("video:", (st.get("video") or "-")[:160])
        print("audio:", (st.get("audio") or "-")[:160])

    if not args.out:
        return

    from watch_video import find_ffmpeg as _find_ffmpeg

    ff = _find_ffmpeg()
    full = bool(args.full)
    try:
        if full:
            download_full(st, args.out, ff)
        else:
            try:
                slice_streams(st, args.out, args.start, args.end, ff)
            except RuntimeError:
                print("[warn] 直读切片失败，改为整片落盘后本地裁剪", file=sys.stderr)
                tmp = args.out + ".full.mp4"
                download_full(st, tmp, ff)
                cut_local(tmp, args.out, args.start, args.end, ff)
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        if os.path.exists(args.out):
            print("saved:", os.path.getsize(args.out), "bytes")
    except Exception as err:  # noqa: BLE001
        print("[err] " + str(err), file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    _cli()
