"""ndm.py — 把直链丢给 Neat Download Manager 下载，等完成后再拿回本地文件。

NDM 常驻在 ws://127.0.0.1:10007/download，协议是分行文本（从它的浏览器扩展
bg.js 里逆出来的）：

    1:<method>\r\n2:<url>\r\n6:<type>\r\n7:<length>\r\n8:<mime>\r\n
    以及若干普通请求头行：Referer: / Cookie: / User-Agent: ...

不用模拟点击，直接发消息就能建任务；NDM 多线程下载比 ffmpeg 单线程快得多。
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import time
from urllib.parse import unquote

WS = "ws://127.0.0.1:10007/download"
SUBPROTO = "neatextension.v1"
DB = os.path.join(os.environ.get("APPDATA", ""), "NeatDM", "NeatDB.db")


def send(url: str, headers: dict | None = None, ltype: str = "media",
         filesize: int = 0, mime: str = "video/mp4",
         ws: str = WS, timeout: float = 8.0) -> None:
    """把一个下载任务推给 NDM（立即返回，不等下载完）。"""
    from websocket import create_connection

    conn = create_connection(ws, subprotocols=[SUBPROTO], timeout=timeout)
    try:
        conn.settimeout(1.2)
        try:                      # 握手后服务端会先发几行状态，读掉避免干扰
            while True:
                conn.recv()
        except Exception:
            pass
        lines = ["1:GET", f"2:{url}", f"6:{ltype}", f"7:{filesize}", f"8:{mime}"]
        for k, v in (headers or {}).items():
            if v:
                lines.append(f"{k}: {v}")
        conn.send("\r\n".join(lines) + "\r\n")
        conn.settimeout(2.0)
        try:
            conn.recv()
        except Exception:
            pass
    finally:
        conn.close()


def _snapshot() -> list[dict]:
    """复制一份数据库再读，避免和 NDM 抢锁。"""
    if not os.path.exists(DB):
        return []
    tmp = os.path.join(tempfile.gettempdir(), "neatcopy_read.db")
    try:
        shutil.copy2(DB, tmp)
        con = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True, timeout=3)
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute(
            "SELECT id,url,filename,ltype,filesize,status,folderpath FROM downloads "
            "ORDER BY id DESC LIMIT 80")]
        con.close()
        return rows
    except Exception:
        return []


def wait_done(urls: list[str], timeout: float = 600.0,
              poll: float = 1.0) -> list[dict]:
    """等这些 url 对应的任务全部 Complete，返回对应记录（含本地完整路径）。"""
    pending = {u: None for u in urls}
    deadline = time.time() + timeout
    while time.time() < deadline:
        rows = _snapshot()
        for u in list(pending):
            if pending[u]:
                continue
            for r in rows:
                if r["url"] == u and r["status"] == "Complete":
                    pending[u] = r
                    break
        if all(pending.values()):
            break
        time.sleep(poll)
    missing = [u for u, r in pending.items() if not r]
    if missing:
        raise RuntimeError(f"NDM 超时未完成 {len(missing)} 个任务（{timeout:g}s）")
    out = []
    for u, r in pending.items():
        name = unquote(r.get("filename") or "")
        folder = r.get("folderpath") or os.path.join(os.path.expanduser("~"), "Downloads")
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            # folderpath 有时不落库，退回去 Downloads 里找
            alt = os.path.join(os.path.expanduser("~"), "Downloads", name)
            path = alt if os.path.exists(alt) else path
        out.append({"path": path, "record": r})
    return out


def download(urls: list[str], headers: dict | None = None,
             ltype: str = "media", timeout: float = 600.0) -> list[dict]:
    """推任务 + 等完成，返回每条流的本地文件路径。"""
    for u in urls:
        send(u, headers=headers, ltype=ltype)
        time.sleep(0.3)
    return wait_done(urls, timeout=timeout)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("usage: python ndm.py <url> [<url> ...]")
        raise SystemExit(2)
    for item in download(sys.argv[1:]):
        print(item["path"], os.path.getsize(item["path"]) if os.path.exists(item["path"]) else "MISSING")
