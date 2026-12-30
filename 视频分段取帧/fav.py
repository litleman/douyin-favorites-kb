# -*- coding: utf-8 -*-
"""抓抖音收藏夹（按文件夹分组，只读）。

只读：在用户已登录的 Edge 页面里发请求、拿 JSON，不落 cookie、不改用户数据。

- 收藏夹：collects/list → 每个夹 collects/video/list，写 `收藏夹/<夹名>/items.json`
- **收藏视频总表**（2026-12-23 用户纠正）：`aweme/listcollection` 按收藏时间倒序
  返回全部「收藏→视频」，逐条 count=1 取响应 cursor（该条收藏时间，微秒），
  写 `收藏夹/收藏总表/items.json`。知识库新增以总表为准，分夹清单只用于给卡片标夹名。
- **只认收藏状态**：aweme/favorite 是点赞不是收藏，默认不跑，只留 `--with-default`
  作探测；其条目不进总表、不进知识库。

用法：
    python fav.py                       # 抓全部收藏夹 → 收藏夹\\<夹名>\\items.json
    python fav.py --dry-run             # 同上（本工具默认就是只抓列表，不下载）
    python fav.py --only 论文            # 只抓指定夹（可多次）
    python fav.py --max-per-folder 50   # 每夹最多取 50 条
    python fav.py --cdp http://127.0.0.1:9222
    python fav.py --no-default          # 兼容旧调用（默认已不抓 aweme/favorite）
    python fav.py --with-default        # 仅探测：额外抓 aweme/favorite（不进知识库）

输出 items.json：
    {"folder": "论文", "collects_id": "...", "total": 12, "fetched": 12,
     "items": [{"aweme_id", "desc", "duration", "author", "create_time", "url"}]}
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

from browser_fetch import CDP_DEFAULT, ensure_cdp

PAGE_URL = "https://www.douyin.com/user/self?showTab=favorite_collection&showSubTab=favorite_folder"
TOTAL_URL = "https://www.douyin.com/user/self?showTab=favorite_collection&showSubTab=favorite_video"
TOTAL_NAME = "收藏总表"

# 默认收藏（点星没进收藏夹的条目）——接口 aweme/favorite，无夹名。
DEFAULT_NAME = "默认收藏"
DEFAULT_DAYS = 14

# 9222 常被桌面壳的临时 WebView2 档案占着（每次重启换档案 → 掉登录），
# 所以走专用档案时用另一个端口；见 增量.py 顶部注释。
PROFILE = os.environ.get(
    "DOUYIN_EDGE_PROFILE", os.path.join(os.environ.get("LOCALAPPDATA", ""), "EdgeCdp"))

# 页面内翻页：所有请求都在同源页面里发，靠浏览器自身的登录态与签名环境。
JS_PAGE = r"""
async (args) => {
  const { path, extra, count, limit, sleep } = args;
  const base = 'https://www.douyin.com/aweme/v1/web/';
  const q = 'device_platform=webapp&aid=6383&channel=channel_pc_web&pc_client_type=1'
    + '&version_code=190500&version_name=19.5.0&cookie_enabled=true&platform=PC'
    + '&browser_language=zh-CN&browser_platform=Win32&browser_name=Edge&browser_version=158.0.0.0';
  const out = [];
  let cursor = 0;
  let guard = 0;
  for (;;) {
    const url = base + path + '?' + q + '&' + extra + '&count=' + count + '&cursor=' + cursor;
    // 接口会偶发 status_code 4（限流/风控），退避重试而不是整轮作废
    let j = null;
    for (let attempt = 0; attempt < 4; attempt++) {
      const r = await fetch(url, { credentials: 'include' });
      if (!r.ok) throw new Error('HTTP ' + r.status + ' for ' + path);
      j = await r.json();
      if (j.status_code === 0) break;
      if (attempt === 3) throw new Error('status_code ' + j.status_code + ' for ' + path
        + ' (cursor=' + cursor + ', count=' + count + ')');
      await new Promise(r => setTimeout(r, 1500 * (attempt + 1)));
    }
    const list = j.collects_list || j.aweme_list || [];
    for (const it of list) out.push(it);
    if (!j.has_more) break;
    if (list.length === 0) break;          // 防御：has_more 骗人时别死循环
    if (limit && out.length >= limit) { out.length = limit; break; }
    if (++guard > 200) break;              // 硬上限，防止接口异常导致无限翻页
    cursor += list.length;
    await new Promise(r => setTimeout(r, sleep));
  }
  return out;
}
"""


# 收藏→视频 总表：count=1 逐条走，响应 cursor 就是本条收藏时间（微秒）。
JS_LISTCOLLECTION = r"""
async (args) => {
  const { base, sleep, limit } = args;
  const q = 'device_platform=webapp&aid=6383&channel=channel_pc_web&pc_client_type=1'
    + '&version_code=190500&version_name=19.5.0&cookie_enabled=true&platform=PC'
    + '&browser_language=zh-CN&browser_platform=Win32&browser_name=Edge&browser_version=158.0.0.0';
  const out = [];
  let cursor = 0;
  let empty = 0;
  for (let i = 0; i < 1500; i++) {
    let j = null;
    for (let attempt = 0; attempt < 4; attempt++) {
      const r = await fetch(base + '?' + q, { method: 'POST', credentials: 'include',
        headers: {'content-type': 'application/x-www-form-urlencoded'},
        body: 'count=1&cursor=' + cursor });
      if (!r.ok) throw new Error('HTTP ' + r.status + ' for listcollection');
      const t = await r.text();
      try { j = JSON.parse(t); } catch (e) { j = {status_code: -1, raw: t.slice(0, 120)}; }
      if (j.status_code === 0) break;
      if (attempt === 3) throw new Error('status_code ' + j.status_code + ' for listcollection');
      await new Promise(r => setTimeout(r, 1500 * (attempt + 1)));
    }
    const it = (j.aweme_list || [])[0];
    const next = Number(j.cursor || 0);
    // 接口偶发空页但 has_more=1 且 cursor 前进（2026-12-23 实测），继续走下一游标
    if (it) { out.push({ it, collect_time_us: next }); empty = 0; }
    else empty++;
    if (!j.has_more || !next || next === cursor || empty > 40) break;
    if (limit && out.length >= limit) break;
    cursor = next;
    await new Promise(r => setTimeout(r, sleep));
  }
  return out;
}
"""


JS_FAV = r"""
async (args) => {
  const { secUser, stop, count, sleep } = args;
  const base = 'https://www.douyin.com/aweme/v1/web/aweme/favorite/?';
  const q = 'device_platform=webapp&aid=6383&channel=channel_pc_web&pc_client_type=1'
    + '&version_code=190500&version_name=19.5.0&cookie_enabled=true&platform=PC'
    + '&browser_language=zh-CN&browser_platform=Win32&browser_name=Edge&browser_version=158.0.0.0';
  const out = [];
  let cursor = 0;
  let watermark = 0;
  let pages = 0;
  for (let i = 0; i < 300; i++) {
    const url = base + q + '&sec_user_id=' + encodeURIComponent(secUser)
      + '&max_cursor=' + cursor + '&min_cursor=0&cut_version=1&count=' + count
      + '&publish_video_strategy_type=2';
    let j = null;
    for (let attempt = 0; attempt < 4; attempt++) {
      const r = await fetch(url, { credentials: 'include' });
      if (!r.ok) throw new Error('HTTP ' + r.status + ' for aweme/favorite');
      j = await r.json();
      if (j.status_code === 0) break;
      if (attempt === 3) throw new Error('status_code ' + j.status_code + ' for aweme/favorite');
      await new Promise(r => setTimeout(r, 1500 * (attempt + 1)));
    }
    const list = j.aweme_list || [];
    const next = Number(j.max_cursor || 0);
    if (!list.length) break;
    // 列表按收藏时间倒序：max_cursor = 本页最旧一条的收藏时间（毫秒），也是下一页的起点。
    // 第一页永远合并（防止边界漂移漏新收藏）；后面只收整页都晚于水位 stop 的页。
    const last = !j.has_more || next === 0 || next === cursor;
    const take = i === 0 || next > stop || (last && cursor > stop);
    if (take) {
      for (const it of list) out.push(it);
      pages++;
      if (next > watermark) watermark = next;
    }
    if (last || next <= stop) break;
    cursor = next;
    await new Promise(r => setTimeout(r, sleep));
  }
  return { items: out, pages, watermark };
}
"""


def safe_name(name: str) -> str:
    """夹名当目录名：去掉 Windows 非法字符。"""
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", (name or "").strip())
    s = s.strip(" .")
    return s[:60] or "未命名"


def _slim(item: dict) -> dict:
    """只留用得上的字段，避免把整包 aweme 结构塞进 items.json。"""
    video = item.get("video") or {}
    author = item.get("author") or {}
    return {
        "aweme_id": str(item.get("aweme_id") or ""),
        "desc": (item.get("desc") or "").strip(),
        "duration": round(float(video.get("duration") or 0) / 1000.0, 3),
        "author": author.get("nickname") or "",
        "create_time": item.get("create_time"),
        "url": f"https://www.douyin.com/video/{item.get('aweme_id')}",
    }


def fetch_all(page, only: list[str], limit: int, per_folder: int, sleep_ms: int) -> list[dict]:
    folders = page.evaluate(JS_PAGE, {"path": "collects/list/", "extra": "", "count": 20,
                                      "limit": 0, "sleep": sleep_ms})
    print(f"[info] 收藏夹 {len(folders)} 个", file=sys.stderr)
    picked = []
    for f in folders:
        name = f.get("collects_name") or ""
        if only and name not in only:
            continue
        picked.append({
            "name": name,
            "collects_id": str(f.get("collects_id_str") or f.get("collects_id") or ""),
            "total": int(f.get("total_number") or 0),
        })
    if only:
        missing = [n for n in only if n not in {p["name"] for p in picked}]
        if missing:
            print(f"[warn] 未找到收藏夹：{'、'.join(missing)}", file=sys.stderr)

    result = []
    for i, f in enumerate(picked, 1):
        cap = min(per_folder, limit) if limit else per_folder
        print(f"[info] ({i}/{len(picked)}) {f['name']}（{f['total']} 条，取 {cap or '全部'}）", file=sys.stderr)
        items = page.evaluate(JS_PAGE, {"path": "collects/video/list/",
                                        "extra": f"collects_id={f['collects_id']}",
                                        "count": 10, "limit": cap, "sleep": max(sleep_ms, 600)})
        slim = [_slim(x) for x in items if x.get("aweme_id")]
        result.append({**f, "fetched": len(slim), "items": slim})
    return result


def write_out(root: str, folders: list[dict]) -> None:
    os.makedirs(root, exist_ok=True)
    index = []
    for f in folders:
        dirname = safe_name(f["name"])
        d = os.path.join(root, dirname)
        os.makedirs(d, exist_ok=True)
        payload = {"folder": f["name"], "collects_id": f["collects_id"],
                   "total": f["total"], "fetched": f["fetched"], "items": f["items"]}
        with open(os.path.join(d, "items.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        index.append({"folder": f["name"], "dir": dirname, "total": f["total"], "fetched": f["fetched"]})
        print(f"[done] {dirname}/items.json  {f['fetched']} 条")
    with open(os.path.join(root, "index.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"folders": index}, fh, ensure_ascii=False, indent=2)


def _slim_total(row: dict) -> dict:
    it = row["it"]
    d = _slim(it)
    us = row.get("collect_time_us") or 0
    d["collect_time"] = datetime.datetime.fromtimestamp(us / 1_000_000).strftime("%Y-%m-%d %H:%M:%S") if us else ""
    d["collect_time_us"] = us
    return d


def fetch_total(page, root: str, sleep_ms: int, limit: int) -> dict:
    """抓「收藏→视频」总表（按收藏时间倒序，含未分夹收藏）。"""
    captured = []

    def _watch(req):
        if "/aweme/listcollection" in req.url:
            captured.append(req.url)

    page.on("request", _watch)
    try:
        page.goto(TOTAL_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(4500)
        base = captured[0].split("?")[0] if captured else "https://www.douyin.com/aweme/v1/web/aweme/listcollection/"
        rows = page.evaluate(JS_LISTCOLLECTION, {"base": base, "sleep": max(sleep_ms, 300),
                                                 "limit": limit})
    finally:
        page.remove_listener("request", _watch)
    slim = [_slim_total(r) for r in rows if r.get("it", {}).get("aweme_id")]
    print(f"[info] 收藏视频总表：{len(slim)} 条（aweme/listcollection）", file=sys.stderr)
    return {"folder": TOTAL_NAME, "collects_id": "", "source": "aweme/listcollection",
            "total": len(slim), "fetched": len(slim), "items": slim}


def write_total(root: str, payload: dict) -> None:
    d = os.path.join(root, TOTAL_NAME)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "items.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    ip = os.path.join(root, "index.json")
    try:
        with open(ip, encoding="utf-8") as fh:
            idx = json.load(fh)
    except Exception:  # noqa: BLE001
        idx = {"folders": []}
    idx["all_collected"] = {"total": payload["total"], "fetched": payload["fetched"],
                            "source": payload["source"]}
    with open(ip, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=2)
    print(f"[done] {TOTAL_NAME}/items.json  {payload['fetched']} 条")


def read_default(root: str) -> tuple[list[dict], int]:
    """读已存的默认收藏累计清单与水位游标（毫秒）。"""
    p = os.path.join(root, DEFAULT_NAME, "items.json")
    if not os.path.isfile(p):
        return [], 0
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as e:  # noqa: BLE001
        print(f"[warn] {DEFAULT_NAME}/items.json 读取失败（{e}），按空处理", file=sys.stderr)
        return [], 0
    return list(data.get("items") or []), int(data.get("watermark") or 0)


def fetch_default(page, root: str, sleep_ms: int, days: int, sec_uid: str) -> dict:
    old, wm = read_default(root)
    stop = wm or int((time.time() - days * 86400) * 1000)
    res = page.evaluate(JS_FAV, {"secUser": sec_uid, "stop": stop, "count": 18,
                                 "sleep": max(sleep_ms, 500)})
    fresh = [_slim(x) for x in (res.get("items") or []) if x.get("aweme_id")]
    seen = {str(it.get("aweme_id")) for it in old}
    merged = list(old)
    added = 0
    for it in fresh:
        if it["aweme_id"] not in seen:
            merged.append(it)
            seen.add(it["aweme_id"])
            added += 1
    new_wm = max(stop, int(res.get("watermark") or 0))
    print(f"[info] {DEFAULT_NAME}：本次取 {len(fresh)} 条，新增 {added} 条，累计 {len(merged)} 条",
          file=sys.stderr)
    return {"folder": DEFAULT_NAME, "collects_id": "", "source": "aweme/favorite",
            "total": len(merged), "fetched": len(merged), "watermark": new_wm,
            "items": merged, "added": added}


def write_default(root: str, payload: dict) -> None:
    d = os.path.join(root, DEFAULT_NAME)
    os.makedirs(d, exist_ok=True)
    data = {k: v for k, v in payload.items() if k != "added"}
    with open(os.path.join(d, "items.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    ip = os.path.join(root, "index.json")
    try:
        with open(ip, encoding="utf-8") as fh:
            idx = json.load(fh)
    except Exception:  # noqa: BLE001
        idx = {"folders": []}
    folders = [f for f in idx.get("folders", []) if f.get("folder") != DEFAULT_NAME]
    folders.append({"folder": DEFAULT_NAME, "dir": DEFAULT_NAME,
                    "total": payload["total"], "fetched": payload["fetched"]})
    idx["folders"] = folders
    with open(ip, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=2)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="抓抖音收藏夹（只读）")
    ap.add_argument("--out", default="收藏夹", help="输出根目录（默认 收藏夹）")
    ap.add_argument("--cdp", default=CDP_DEFAULT, help="Edge 调试地址")
    ap.add_argument("--only", action="append", default=[], help="只抓指定收藏夹，可重复")
    ap.add_argument("--max-per-folder", type=int, default=0, help="每夹最多取多少条（0=全部）")
    ap.add_argument("--limit", type=int, default=0, help="总量上限（0=不限）")
    ap.add_argument("--sleep-ms", type=int, default=350, help="翻页间隔毫秒，别把接口打太快")
    ap.add_argument("--default-days", type=int, default=DEFAULT_DAYS,
                    help="首次抓默认收藏时往前看几天（之后按水位增量）")
    ap.add_argument("--no-default", action="store_true", help="兼容旧调用（默认已不抓）")
    ap.add_argument("--with-default", action="store_true",
                    help="仅探测：额外抓 aweme/favorite（用户确认那是点赞，不是收藏，不进知识库）")
    ap.add_argument("--dry-run", action="store_true", help="只打印，不写文件")
    ap.add_argument("--no-total", action="store_true", help="跳过收藏视频总表（默认抓）")
    a = ap.parse_args(argv)
    want_default = a.with_default and not a.no_default

    from playwright.sync_api import sync_playwright

    ensure_cdp(a.cdp, user_data=PROFILE)
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(a.cdp)
        ctx = browser.contexts[0]
        page = ctx.new_page()
        sec = {"uid": ""}

        def _watch(req):
            # 页面自己加载默认收藏时就用当前登录账号的 sec_user_id 发了 aweme/favorite 请求，
            # 从这里拿，别写死账号、也别从别处猜。
            if not sec["uid"] and "/aweme/favorite/" in req.url:
                m = re.search(r"[?&]sec_user_id=([^&]+)", req.url)
                if m:
                    sec["uid"] = m.group(1)

        if want_default:
            page.on("request", _watch)
        default = None
        total = None
        try:
            page.goto(PAGE_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
            folders = fetch_all(page, a.only, a.limit, a.max_per_folder, a.sleep_ms)
            if not a.no_total and not a.only and not a.limit:
                total = fetch_total(page, a.out, a.sleep_ms, 0)
            if want_default:
                deadline = time.time() + 8
                while not sec["uid"] and time.time() < deadline:
                    page.wait_for_timeout(500)
                if not sec["uid"]:
                    print("[warn] 没等到页面的默认收藏请求（sec_user_id 未取到），跳过默认收藏",
                          file=sys.stderr)
                else:
                    default = fetch_default(page, a.out, a.sleep_ms, a.default_days, sec["uid"])
        finally:
            page.close()   # 只关自己开的页，绝不 close 用户的浏览器

    if a.dry_run:
        for f in folders:
            print(f"{f['name']}（{f['total']} 条，抓到 {f['fetched']}）")
            for it in f["items"][:3]:
                print(f"   - {it['duration']:>7.1f}s  {it['desc'][:50]}")
        if total:
            print(f"{TOTAL_NAME}（{total['total']} 条，按收藏时间倒序）")
            for it in total["items"][:3]:
                print(f"   - {it.get('collect_time','')}  {it['desc'][:50]}")
        if default:
            print(f"{DEFAULT_NAME}（累计 {default['total']} 条，本次新增 {default['added']}）")
            for it in default["items"][:3]:
                print(f"   - {it['duration']:>7.1f}s  {it['desc'][:50]}")
        return 0

    write_out(a.out, folders)
    n_folders = sum(f["fetched"] for f in folders)
    print(f"[done] {len(folders)} 个收藏夹，共 {n_folders} 条 → {a.out}")
    if total is not None:
        write_total(a.out, total)
    if default is not None:
        write_default(a.out, default)
        print(f"[done] {DEFAULT_NAME}/items.json  {default['fetched']} 条（本次新增 {default['added']} 条）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())