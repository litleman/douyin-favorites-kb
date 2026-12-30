# -*- coding: utf-8 -*-
"""把收藏夹里每条视频读成「能看的笔记」。

数据源是 fav.py 产出的 <root>/<夹名>/items.json。对每条视频调用
watch_video.py（同一套取流/转写/取帧实现），在条目目录里生成
talk.md / index.md / segments.json / frames/，再补 meta.json 与 note.md。

状态记在 <root>/state.json：
    done     有台词或索引，视为完成
    failed   失败，保留原因，加 --retry 才重跑
    running  上次被中断，下次当 failed 处理（自动重试一次）
    skip     图文/无时长等不该读的条目

用法：
    python learn.py --only 论文 --max-per-folder 3      # 先拿一个夹小批试
    python learn.py --folder 科技                        # 整个夹
    python learn.py --retry                              # 只重跑失败的
    python learn.py --list                               # 只看进度，不跑
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, "watch_video.py")
PY = sys.executable


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def short_title(desc: str, n: int = 40) -> str:
    """标题只要第一行、去掉 hashtag，再截断——抖音 desc 常带整段正文。"""
    import re
    first = (desc or "").split("\n")[0]
    first = re.sub(r"#\S+", " ", first)
    first = re.sub(r"\s+", " ", first).strip(" .，,、-")
    if len(first) > n:
        first = first[:n].rstrip(" .，,、-")
    return first or "（无标题）"


def safe_name(name: str) -> str:
    import re
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", (name or "").strip())
    s = s.strip(" .")[:40] or "未命名"
    return s


def entry_dir(folder_dir: str, item: dict) -> str:
    """一个视频一个目录：aweme_id 前缀保证唯一，后面跟可读标题。"""
    tag = safe_name(item.get("desc") or "")[:24].strip(" .")   # 截断后可能又落个尾随空格，Windows 会吞掉导致路径对不上
    return os.path.join(folder_dir, f"{item['aweme_id']}_{tag}" if tag else str(item["aweme_id"]))


def has_text(path: str) -> bool:
    try:
        if os.path.getsize(path) < 8:
            return False
        with open(path, encoding="utf-8", errors="replace") as f:
            return "- `" in f.read(4096)
    except OSError:
        return False


def is_done(d: str) -> bool:
    return (has_text(os.path.join(d, "talk.md"))
            or os.path.isfile(os.path.join(d, "pages.md"))
            or os.path.isfile(os.path.join(d, "index.md")))


@contextlib.contextmanager
def open_page():
    """连一次登录态 Edge，给图文条目共用；只关自己开的 page，不关浏览器。"""
    from browser_fetch import CDP_DEFAULT, ensure_cdp
    from playwright.sync_api import sync_playwright

    ensure_cdp(CDP_DEFAULT)
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(CDP_DEFAULT)
        page = browser.contexts[0].new_page()
        try:
            page.goto("https://www.douyin.com/user/self", wait_until="domcontentloaded",
                      timeout=60000)
            page.wait_for_timeout(2000)
            yield page
        finally:
            page.close()


def load_state(root: str) -> dict:
    p = os.path.join(root, "state.json")
    try:
        with open(p, encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st.get("items"), dict):
            return st
    except (OSError, ValueError):
        pass
    return {"items": {}}


def save_state(root: str, state: dict) -> None:
    p = os.path.join(root, "state.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def read_items(root: str, only: list[str]) -> list[dict]:
    """遍历 <root>/*/items.json，按夹分组。"""
    out = []
    for name in sorted(os.listdir(root)):
        d = os.path.join(root, name)
        p = os.path.join(d, "items.json")
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if only and data.get("folder") not in only and name not in only:
            continue
        out.append({"dir": d, "name": name, "folder": data.get("folder") or name,
                    "items": data.get("items") or []})
    return out


def run_one(url: str, outdir: str, extra: list[str]) -> tuple[bool, str]:
    os.makedirs(outdir, exist_ok=True)
    argv = [PY, "-X", "utf8", ENTRY, url, "--out", outdir, *extra]
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run(argv, cwd=HERE, env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=3600)
    except subprocess.TimeoutExpired:
        return False, "超过 3600 秒未完成"
    if r.returncode == 0:
        return True, ""
    tail = [ln for ln in (r.stderr or r.stdout or "").strip().splitlines() if ln.strip()]
    return False, (tail[-1][:200] if tail else f"退出码 {r.returncode}")


def write_note(d: str, item: dict, folder: str) -> None:
    """note.md 是唯一入口：正文 + 摘录 + 指向 talk.md / pages.md / index.md。"""
    talk_p = os.path.join(d, "talk.md")
    pages_p = os.path.join(d, "pages.md")
    index_p = os.path.join(d, "index.md")
    lines = []
    try:
        with open(talk_p, encoding="utf-8", errors="replace") as f:
            body = f.read().strip().splitlines()
        lines = [ln for ln in body if ln.startswith("- `")][:6]
    except OSError:
        pass
    excerpt = []
    try:
        with open(pages_p, encoding="utf-8", errors="replace") as f:
            txt = f.read()
        _, _, tail = txt.partition("## 逐页文字")
        excerpt = [x.strip() for x in tail.splitlines()
                   if x.strip() and not x.strip().startswith("#")][:8]
    except OSError:
        pass
    talk_ok = has_text(talk_p)
    pages_ok = os.path.isfile(pages_p)
    dur = float(item.get("duration") or 0)
    if dur > 0:
        kind_line = f"- 时长：{dur:.1f}s"
    else:
        pdir = os.path.join(d, "pages")
        npages = len([x for x in os.listdir(pdir) if x.endswith(".jpg")]) if os.path.isdir(pdir) else 0
        kind_line = f"- 类型：图文作品（{npages} 页，正文见 pages.md）" if npages else "- 类型：图文作品"
    desc = (item.get("desc") or "").strip()
    head = [
        f"# {short_title(item.get('desc'), 60)}",
        "",
        f"- 收藏夹：{folder}",
        f"- 作者：{item.get('author') or '-'}",
        kind_line,
        f"- 链接：{item.get('url')}",
        "",
    ]
    if desc and desc != short_title(desc, 60):
        cut = desc.endswith("…") or "版本过低" in desc
        head += ["## 作品正文", "", desc
                 + ("\n\n（抖音接口只给截断版，完整内容看下面的逐页文字）" if cut else ""), ""]
    if pages_ok:
        head += ["## 逐页文字（节选，全文见 pages.md）", "",
                 *(excerpt or ["（识别不出文字，看 pages/ 里的原图）"]), ""]
    elif not talk_ok:
        head += ["## 开场台词", "", "（无台词：这条没有音轨，或全是背景音乐）", ""]
    else:
        head += ["## 开场台词", "", *lines, ""]
    head += ["## 细读", ""]
    if talk_ok:
        head.append("- 全文台词：[talk.md](talk.md)")
    if pages_ok:
        head.append("- 逐页文字全文：[pages.md](pages.md)")
        head.append("- 每页原图：`pages/`（page_01.jpg 起）")
    if os.path.isfile(index_p):
        head.append("- 分段 + 截图：[index.md](index.md)")
    with open(os.path.join(d, "note.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(head).rstrip() + "\n")


def write_folder_list(folder_dir: str, folder: str, rows: list[dict]) -> None:
    out = [f"# {folder}", "", f"共 {len(rows)} 条。", "",
           "| # | 状态 | 标题 | 时长 | 笔记 |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        title = short_title(r.get("desc"), 28).replace("|", "/")
        done = r["status"] == "done" and r.get("dirname")
        link = f"[{r['aweme_id']}]({r['dirname']}/note.md)" if done else "-"
        dur = f"{r.get('duration') or 0:.0f}s"
        out.append(f"| {i} | {r['status']} | {title} | {dur} | {link} |")
    with open(os.path.join(folder_dir, "清单.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def write_index(root: str, folders: list[dict]) -> None:
    total = sum(f["total"] for f in folders)
    done = sum(f["done"] for f in folders)
    out = ["# 收藏夹阅读总览", "", f"共 {len(folders)} 个收藏夹、{total} 条视频，已读 {done} 条。", "",
           "| 收藏夹 | 条数 | 已读 | 清单 |", "|---|---|---|---|"]
    for f in folders:
        out.append(f"| {f['folder']} | {f['total']} | {f['done']} | [清单]({f['dirname']}/清单.md) |")
    km = os.path.join(root, "知识整理", "知识地图.md")
    if os.path.exists(km):
        out += ["", "## 二次整理", "",
                "- [知识地图](知识整理/知识地图.md)：跨收藏夹的主题归纳",
                "- [汇总](知识整理/汇总.md)：每条一行（跑 `python digest.py` 生成）"]
    with open(os.path.join(root, "索引.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def refresh_index(root: str, items_state: dict) -> None:
    """不管这次只跑了哪几个夹，都把全部夹的清单/索引刷一遍。"""
    folders = []
    for f in read_items(root, []):
        rows = []
        for it in f["items"]:
            aweme = str(it.get("aweme_id") or "")
            st = items_state.get(aweme) or {}
            d = entry_dir(f["dir"], it)
            status = st.get("status") or ("done" if is_done(d) else "todo")
            rows.append({**it, "status": status, "dirname": os.path.basename(d)})
        write_folder_list(f["dir"], f["folder"], rows)
        folders.append({"folder": f["folder"], "dirname": os.path.basename(f["dir"]),
                        "total": len(rows), "done": sum(1 for r in rows if r["status"] == "done")})
    write_index(root, folders)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="把收藏夹读成笔记")
    ap.add_argument("--root", default="收藏夹", help="fav.py 的输出根目录")
    ap.add_argument("--folder", action="append", default=[], help="只跑指定收藏夹，可重复")
    ap.add_argument("--only", action="append", default=[], help="同 --folder")
    ap.add_argument("--max-per-folder", type=int, default=0, help="每夹最多跑几条（0=全部）")
    ap.add_argument("--retry", action="store_true", help="重跑 failed 的条目")
    ap.add_argument("--force", action="store_true", help="无视状态，全部重跑")
    ap.add_argument("--list", action="store_true", help="只打印进度")
    ap.add_argument("--refresh-notes", action="store_true",
                    help="只按现有产物重写所有 note.md / 清单 / 索引，不重新取流")
    ap.add_argument("--frames", type=int, default=10, help="每条最多取几帧（默认 10）")
    ap.add_argument("--images-only", action="store_true", help="只处理图文作品（逐页下载 + OCR）")
    ap.add_argument("--videos-only", action="store_true", help="只处理视频，跳过图文作品")
    ap.add_argument("--preset", default="detail", choices=["outline", "detail"])
    ap.add_argument("--model", default="", help="whisper 模型，空则用脚本默认")
    ap.add_argument("--lang", default="zh", help="转写语言（默认 zh，抖音收藏基本是中文）")
    a = ap.parse_args(argv)

    root = a.root if os.path.isabs(a.root) else os.path.join(HERE, a.root)
    if not os.path.isdir(root):
        print(f"[err] 没找到 {root}，先跑 fav.py", file=sys.stderr)
        return 1

    state = load_state(root)
    items_state = state["items"]
    folders = read_items(root, a.folder or a.only)
    if not folders:
        print("[err] 没有匹配的收藏夹", file=sys.stderr)
        return 1

    extra = ["--max-frames", str(a.frames), "--preset", a.preset, "--lang", a.lang]
    if a.model:
        extra += ["--model", a.model]

    # 先算计划，再动手
    plan = []
    for f in folders:
        cap = a.max_per_folder
        for idx, it in enumerate(f["items"]):
            if cap and idx >= cap:
                break
            aweme = str(it.get("aweme_id") or "")
            if not aweme:
                continue
            d = entry_dir(f["dir"], it)
            st = items_state.get(aweme) or {}
            status = st.get("status") or ""
            if a.force:
                status = ""
            elif status == "running":
                status = "failed"      # 上次被杀，当失败重试一次
            elif status == "done" and not is_done(d):
                status = ""            # 目录被删/没写全，重做
            if not status and is_done(d) and not a.force:
                status = "done"
            plan.append({"folder": f, "item": it, "aweme": aweme, "dir": d,
                         "dirname": os.path.basename(d), "status": status})
            if status == "done" and not items_state.get(aweme):
                items_state[aweme] = {"status": "done", "dir": d, "folder": f["folder"],
                                      "desc": it.get("desc") or "", "duration": it.get("duration")}

    # 进度总览
    for f in folders:
        rows = [p for p in plan if p["folder"] is f]
        f["total"] = len(rows)
        f["done"] = sum(1 for p in rows if p["status"] == "done")
        f["dirname"] = os.path.basename(f["dir"])
    todo = [p for p in plan if p["status"] != "done" and (p["status"] != "failed" or a.retry)]
    if a.images_only:
        todo = [p for p in todo if float(p["item"].get("duration") or 0) <= 0]
    if a.videos_only:
        todo = [p for p in todo if float(p["item"].get("duration") or 0) > 0]
    print(f"[info] 计划 {len(plan)} 条，待读 {len(todo)} 条（已读 {len(plan) - len(todo) - sum(1 for p in plan if p['status'] == 'failed' and not a.retry)} 条）")
    for f in folders:
        print(f"       {f['folder']}：{f['done']}/{f['total']}")

    if a.list:
        refresh_index(root, items_state)
        return 0
    if a.refresh_notes:
        n = 0
        for f in read_items(root, []):
            for it in f["items"]:
                d = entry_dir(f["dir"], it)
                if is_done(d):
                    write_note(d, it, f["folder"])
                    n += 1
        refresh_index(root, items_state)
        print(f"[info] 重写 {n} 条 note.md 与全部清单/索引")
        return 0
    if not todo:
        print("[info] 没有要读的条目")
        refresh_index(root, items_state)
        return 0

    ok = fail = 0
    need_page = any(float(p["item"].get("duration") or 0) <= 0 for p in todo)
    stack = contextlib.ExitStack()
    page = None
    t0 = time.time()
    try:
        if need_page:
            print("[info] 有图文作品要逐页读，连接已登录的 Edge…")
            page = stack.enter_context(open_page())
        for i, p in enumerate(todo, 1):
            it, d, aweme = p["item"], p["dir"], p["aweme"]
            dur = float(it.get("duration") or 0)
            title = (it.get("desc") or aweme).split("\n")[0][:40]
            print(f"\n[{i}/{len(todo)}] {p['folder']['folder']} · {dur:.0f}s · {title}")
            if dur <= 0:
                items_state[aweme] = {"status": "running", "dir": d, "folder": p["folder"]["folder"],
                                      "desc": it.get("desc") or "", "duration": 0,
                                      "kind": "images", "updated": now()}
                save_state(root, state)
                t1 = time.time()
                try:
                    if page is None:
                        raise RuntimeError("没有可用的浏览器页面，无法读图文")
                    import media
                    got = media.grab(page, it, d)
                    items_state[aweme].update({"status": "done", "updated": now(),
                                               "secs": round(time.time() - t1, 1),
                                               "images": got["images"],
                                               "empty_pages": got["empty_pages"]})
                    items_state[aweme].pop("error", None)
                    write_note(d, it, p["folder"]["folder"])
                    ok += 1
                    print(f"       [ok] 图文 {got['images']} 页，空页 {got['empty_pages']}，"
                          f"{time.time()-t1:.1f}s")
                except Exception as e:
                    items_state[aweme].update({"status": "failed", "updated": now(),
                                               "error": str(e)[:200]})
                    fail += 1
                    print(f"       [fail] {str(e)[:140]}")
                save_state(root, state)
                continue
            items_state[aweme] = {"status": "running", "dir": d, "folder": p["folder"]["folder"],
                                  "desc": it.get("desc") or "", "duration": dur, "updated": now()}
            save_state(root, state)
            t1 = time.time()
            good, err = run_one(it.get("url") or f"https://www.douyin.com/video/{aweme}", d, extra)
            cost = time.time() - t1
            if good and is_done(d):
                ok += 1
                write_note(d, it, p["folder"]["folder"])
                items_state[aweme].update({"status": "done", "updated": now(), "secs": round(cost, 1)})
                items_state[aweme].pop("error", None)
                print(f"       [ok] {cost:.1f}s")
            elif good:
                fail += 1
                items_state[aweme].update({"status": "failed", "updated": now(),
                                           "error": "跑完但没有台词/索引产物"})
                print("       [fail] 跑完但没产物")
            else:
                fail += 1
                items_state[aweme].update({"status": "failed", "updated": now(), "error": err})
                print(f"       [fail] {err}")
            save_state(root, state)
    except KeyboardInterrupt:
        print("\n[info] 已中断，进度已保存；下次运行会重试 running/failed 条目")
        save_state(root, state)
        return 130
    except Exception:
        traceback.print_exc()
        save_state(root, state)
        return 1
    finally:
        stack.close()

    # 收尾：写清单与索引
    for f in folders:
        rows = []
        for p in [x for x in plan if x["folder"] is f]:
            st = items_state.get(p["aweme"]) or {}
            rows.append({**p["item"], "status": st.get("status") or ("done" if is_done(p["dir"]) else "todo"),
                         "dirname": p["dirname"]})
        write_folder_list(f["dir"], f["folder"], rows)
        f["done"] = sum(1 for r in rows if r["status"] == "done")
    refresh_index(root, items_state)

    cost = time.time() - t0
    print(f"\n[done] 成功 {ok} 条，失败 {fail} 条，用时 {cost/60:.1f} 分钟")
    print(f"       清单：{os.path.join(root, '索引.md')}")
    return 0 if fail == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())