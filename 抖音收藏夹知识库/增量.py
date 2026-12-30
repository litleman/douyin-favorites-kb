# -*- coding: utf-8 -*-
"""增量：抓收藏夹 → 对比 素材/ → 输出新增清单（默认只报告，不改动任何数据）。

用法：
    python 增量.py                 # 抓最新收藏夹，列出新增条目
    python 增量.py --diff-only     # 不联网，只按现有 items.json 对比
    python 增量.py --collect       # 抓到新增后立刻调 采集.py 采集素材
    python 增量.py --quiet         # 只打印结论行（给定时任务用）

退出码：0 无新增 / 2 有新增 / 1 出错 / 3 --diff-only 的缓存太旧（看不到新收藏）
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FAV_DIR = os.path.join(os.path.dirname(HERE), "视频分段取帧")
FAV = os.path.join(FAV_DIR, "收藏夹")
PY = sys.executable

# 收藏夹接口要登录态。**不要用 9222**：那个端口被 zongheng 桌面壳的 msedgewebview2 占着，
# 它挂在 %TEMP%\tmpXXXX\EBWebView 这种一次性档案上，壳一重启就换档案 → 又变成「用户未登录」。
# 这里固定用专用 Edge 档案 + 9333：cookie 持久，实测重启浏览器后仍登录（sessionid 有效期 59 天）。
CDP = os.environ.get("DOUYIN_CDP", "http://127.0.0.1:9333")
EDGE_PROFILE = os.environ.get(
    "DOUYIN_EDGE_PROFILE", os.path.join(os.environ.get("LOCALAPPDATA", ""), "EdgeCdp"))


def load_items(root: str) -> dict[str, dict]:
    """扫 收藏夹/*/items.json → {aweme_id: {folder, desc, duration, author, url}}"""
    out: dict[str, dict] = {}
    if not os.path.isdir(root):
        return out
    for name in sorted(os.listdir(root)):
        p = os.path.join(root, name, "items.json")
        if not os.path.isfile(p) or name == "收藏总表":
            continue
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        for it in data.get("items") or []:
            aid = str(it.get("aweme_id") or "").strip()
            if not aid or aid in out:
                continue
            out[aid] = {
                "folder": data.get("folder") or name,
                "desc": (it.get("desc") or "").strip(),
                "duration": float(it.get("duration") or 0),
                "author": it.get("author") or "",
                "url": it.get("url") or f"https://www.douyin.com/video/{aid}",
            }
    return out


def load_total(root: str, folder_items: dict[str, dict]) -> dict[str, dict]:
    """以「收藏→视频」总表为新增基准（2026-12-23 用户指定：只看收藏视频总表，不按分夹比对）。

    分夹清单只用来给卡片标夹名；总表里有、任何夹里都没有的条目标「未分夹」，
    因此 排除.txt 的夹名规则只对真实夹生效，不会误伤未分夹收藏。
    """
    p = os.path.join(root, "收藏总表", "items.json")
    if not os.path.isfile(p):
        return folder_items
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for it in data.get("items") or []:
        aid = str(it.get("aweme_id") or "").strip()
        if not aid or aid in out:
            continue
        base = folder_items.get(aid)
        out[aid] = {
            "folder": base["folder"] if base else "未分夹",
            "desc": (it.get("desc") or (base or {}).get("desc") or "").strip(),
            "duration": float(it.get("duration") or (base or {}).get("duration") or 0),
            "author": it.get("author") or (base or {}).get("author") or "",
            "url": it.get("url") or f"https://www.douyin.com/video/{aid}",
            "collect_time": it.get("collect_time") or "",
            "collect_time_us": it.get("collect_time_us") or 0,
        }
    return out


def collected(root: str) -> set[str]:
    """素材/<id>/meta.json 存在 = 已采集完成（采集.py 最后才写 meta）。"""
    s: set[str] = set()
    if not os.path.isdir(root):
        return s
    for name in os.listdir(root):
        if os.path.isfile(os.path.join(root, name, "meta.json")):
            s.add(name)
    return s


def unavailable(path: str) -> set[str]:
    """读 不可得.txt：这些条目已查明拿不到（作品下架等），不要每次当新增。

    为什么单独一个文件而不是解析 待处理.md：待处理.md 是给人看的、常改格式，
    这里需要的是机器能稳定读的一行一个 id。
    """
    s: set[str] = set()
    if not os.path.isfile(path):
        return s
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.lstrip("\ufeff").strip()
            if not line or line.startswith("#"):
                continue
            aid = line.split()[0]
            if aid.isdigit():
                s.add(aid)
    return s


def archived_ids() -> set[str]:
    """已经归档到 `归档_剔除/条目/` 的 id。

    为什么还要这一步：排除规则按"收藏夹名"匹配，但有些卡片的夹名与真实收藏夹不一致
    （实测 `7522056593555803433` 卡片写在「论文（挂错夹，实为工控）」，数据里其实在「论文」），
    或者以后手工归档过几张。**归档过的不该再当"新增"重新采一遍**，所以按归档目录兜底。
    """
    d = os.path.join(HERE, "归档_剔除", "条目")
    if not os.path.isdir(d):
        return set()
    return {f[:-3] for f in os.listdir(d) if f.endswith(".md")}


def excluded(items: dict) -> list[str]:
    """按 排除.txt 挑出"不进知识库"的条目 id。

    规则与 `temp/apply_exclusions.py` 共用 `exclude_rules.py`（`=` 精确、其余子串），
    不要在两边各写一套匹配逻辑。
    """
    try:
        import exclude_rules
    except Exception:  # noqa: BLE001 — 缺文件就当没有排除清单，不能因此中断巡检
        return []
    rules = exclude_rules.load()
    return [aid for aid, it in items.items()
            if exclude_rules.is_excluded(it["folder"], rules)]


def refresh_fav(timeout: int = 1800) -> int:
    """调 fav.py 重新抓收藏夹（只读，不改素材）。"""
    # 先确保 9333 上有用专用档案的 Edge：没开就自己拉起来，登录态在档案里，不打扰用户。
    sys.path.insert(0, FAV_DIR)
    from browser_fetch import ensure_cdp  # noqa: PLC0415
    try:
        ensure_cdp(CDP, user_data=EDGE_PROFILE)
    except Exception as e:  # noqa: BLE001
        print(f"[fail] 起不来调试浏览器：{e}", file=sys.stderr)
        return 1
    cmd = [PY, "-X", "utf8", os.path.join(FAV_DIR, "fav.py"), "--out", FAV, "--cdp", CDP]
    print(f"[info] 抓收藏夹：fav.py（{CDP}）", file=sys.stderr)
    try:
        r = subprocess.run(cmd, cwd=FAV_DIR, timeout=timeout,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        print("[fail] fav.py 超时", file=sys.stderr)
        return 1
    tail = (r.stdout or b"").decode("utf-8", "replace").strip().splitlines()[-6:]
    for line in tail:
        print("  " + line, file=sys.stderr)
    return 0 if r.returncode == 0 else 1


def staleness_hours(root: str) -> float:
    """收藏夹缓存有多久没刷新（小时）。--diff-only 看不到今天的收藏，必须能暴露这件事。"""
    newest = 0.0
    if not os.path.isdir(root):
        return 1e9
    for name in os.listdir(root):
        p = os.path.join(root, name, "items.json")
        if os.path.isfile(p):
            newest = max(newest, os.path.getmtime(p))
    if not newest:
        return 1e9
    return (time.time() - newest) / 3600.0


def prescreen(listfile: str) -> dict:
    """跑 预筛.py 给新增打分；返回 {queued:[...], confirmed:[...], skipped:{id:理由}}。

    预筛失败不阻断主流程：返回 {} 时调用方按"全量采集"处理（宁可多采，不可漏采）。
    """
    script = os.path.join(HERE, "预筛.py")
    if not os.path.isfile(script):
        print("[warn] 没找到 预筛.py，跳过预筛", file=sys.stderr)
        return {}
    r = subprocess.run([PY, "-X", "utf8", script, "--file", listfile], cwd=HERE,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        print("[warn] 预筛.py 退出码 %d，按全量采集处理" % r.returncode, file=sys.stderr)
        return {}
    out = {}
    qfile = os.path.join(HERE, "预筛_queued.txt")
    try:
        with open(qfile, encoding="utf-8") as fh:
            out["queued"] = [ln.strip() for ln in fh if ln.strip()]
    except OSError:
        out["queued"] = []
    try:
        with open(os.path.join(HERE, "预筛.json"), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        data = {"items": []}
    out["confirmed"] = [x["id"] for x in data.get("items", []) if x.get("route") == "人工确认"]
    out["skipped"] = {}
    for x in data.get("items", []):
        if x.get("route") == "跳过":
            rs = x.get("reasons") or []
            why = next((s for s in rs if s.startswith(("R0", "重复度0"))), rs[-1] if rs else "")
            out["skipped"][x["id"]] = why
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="检测收藏夹新增")
    ap.add_argument("--diff-only", action="store_true", help="不联网，只对比现有 items.json")
    ap.add_argument("--collect", action="store_true", help="把新增写进 新增.txt 并调用 采集.py")
    ap.add_argument("--queued", action="store_true",
                    help="先跑 预筛.py，只采集 route=采集 的条目（低价值记 skip_low_value）")
    ap.add_argument("--prescreen-only", action="store_true", help="只预筛写清单，不调 采集.py")
    ap.add_argument("--all", action="store_true",
                    help="预筛只打分不拦人：新增全部采集（2026-12-07 用户指定，配合 --collect）")
    ap.add_argument("--quiet", action="store_true", help="只打印结论行")
    a = ap.parse_args(argv)

    if not a.diff_only:
        rc = refresh_fav()
        if rc:
            print("[fail] 抓收藏夹失败，本次不做增量判断", file=sys.stderr)
            return 1
    else:
        # --diff-only 不联网，因此永远看不到今天新收藏的东西。若缓存超过 20 小时，
        # 就明确报"这份差集是旧的"，否则定时任务会每天安安静静地认为"无新增"。
        age = staleness_hours(FAV)
        if age > 20.0:
            print(
                f"[warn] 收藏夹缓存已 {age:.0f} 小时未刷新，--diff-only 看不到新收藏；"
                "要查真实新增请跑 `python 增量.py`（不带 --diff-only）",
                file=sys.stderr,
            )
            return 3

    items = load_total(FAV, load_items(FAV))
    done = collected(os.path.join(HERE, "素材"))
    gone = unavailable(os.path.join(HERE, "不可得.txt"))
    skipped = set(excluded(items)) | archived_ids()
    new = [aid for aid in items
           if aid not in done and aid not in gone and aid not in skipped]
    # 按收藏时间倒序（总表有 collect_time_us）；旧口径按夹名+时长
    new.sort(key=lambda x: (items[x].get("collect_time_us") or 0,
                            items[x]["folder"], items[x]["duration"]), reverse=True)

    print(f"收藏 {len(items)} 条 ｜ 已采集 {len(done)} 条 ｜ 不可得 {len(gone)} 条 "
          f"｜ 按 排除.txt 过滤 {len(skipped)} 条 ｜ 新增 {len(new)} 条")
    for aid in new:
        it = items[aid]
        kind = "图文" if it["duration"] <= 0 else f"{int(it['duration'])}s"
        print(f"  + {aid}  [{it['folder']}] {kind}  {it.get('collect_time','')}  {it['desc'][:40]}")

    if not new:
        return 0

    listfile = os.path.join(HERE, "新增.txt")
    with open(listfile, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(new) + "\n")

    ids_file = listfile
    if a.queued or a.prescreen_only or a.all:
        ps = prescreen(listfile)
        if ps:
            for aid, why in ps["skipped"].items():
                print(f"  [skip_low_value] {aid}  {why}")
            for aid in ps["confirmed"]:
                print(f"  [待确认] {aid}  预筛判为人工确认，未自动采集")
            print(f"[info] 预筛：采集 {len(ps['queued'])} 条 ｜ 人工确认 {len(ps['confirmed'])} 条 "
                  f"｜ 跳过 {len(ps['skipped'])} 条")
            if a.all:
                # 2026-12-07 用户指定：所有新增都要采（视频/图文/长文一视同仁），
                # 预筛只保留打分（更新 预筛分.json 供排序），不再当闸门。
                print("[info] --all：预筛只打分不拦人，新增全部送采集")
                ids_file = listfile
            else:
                ids_file = os.path.join(HERE, "预筛_queued.txt")
                if a.prescreen_only:
                    return 2
                if not ps["queued"]:
                    print("[info] 预筛后没有需要采集的条目")
                    return 2

    if a.collect:
        cmd = [PY, "-X", "utf8", os.path.join(HERE, "采集.py"), "--ids-file", ids_file]
        print(f"[info] 采集新增：采集.py --ids-file {os.path.basename(ids_file)}", file=sys.stderr)
        r = subprocess.run(cmd, cwd=HERE)
        if r.returncode not in (0, 2):
            print(f"[fail] 采集.py 退出码 {r.returncode}", file=sys.stderr)
            return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
