# -*- coding: utf-8 -*-
"""预筛：对新增条目做便宜的五维打分，决定「采 / 人工确认 / 跳过」。

依据 工作流视图/优化设计方案.md §4（价值预筛设计）：
    五个维度各 0–2 分：相关性 / 新颖性 / 可执行性 / 证据潜力 / 重复度（2=库里没有先例）。
    总分 ≥6 正常采集；4–5 人工确认；≤3 只记 skip_low_value，不启动 OCR/ASR。
    **R0 硬闸门：相关性 0 直接跳过**（唯一例外：可外部核验的项目类 → 人工确认），
    否则健康/玄学这类无关内容会靠「如何/教程」白拿分。
    项目/软件类（仓库、插件、工具）即使分数不高，只要与当前工作相关，也进人工确认。

预筛只用便宜信号（收藏夹名、desc 文本、时长、与已有卡片的文本重合），
**不调 ASR、不读画面、不联网**——它存在的意义就是别为低价值条目前置烧 GPU。

用法：
    python 预筛.py --file 新增.txt        # 常规：给 增量.py 的清单打分
    python 预筛.py --ids <id1,id2>
    python 预筛.py --sample 20            # 抽查：从已采条目里随机 20 条算分（验证口径）
    python 预筛.py --json                 # 打印 JSON

写出：
    预筛.json            结构化结果（每条的五个维度、理由、路由）
    预筛表.md            人读的表格（抽查用）
    预筛_queued.txt      route=采集 的 id
    预筛_待确认.txt      route=人工确认 的 id
    预筛_跳过.txt        route=跳过 的 id
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "素材")
CARD = os.path.join(HERE, "条目")
FAV = os.path.join(os.path.dirname(HERE), "视频分段取帧", "收藏夹")
OUT_JSON = os.path.join(HERE, "预筛.json")
OUT_MD = os.path.join(HERE, "预筛表.md")
OFF_TOPIC_FILE = os.path.join(HERE, "预筛_无关夹.txt")
OFF_TOPIC_DEFAULT = ("健康", "医学", "中医", "养生", "玄学", "星座", "佛教", "道教", "情感",
                     "美食", "穿搭", "育儿", "宠物", "旅行", "家居", "健身", "运动", "搞笑",
                     "娱乐", "影视", "舞蹈", "音乐", "生活")

REL_STRONG = ("agent", "智能体", "mcp", "claude", "codex", "deepseek", "harness", "llm",
              "大模型", "prompt", "上下文", "论文", "投稿", "审稿", "开题", "github",
              "开源", "知识库", "检索", "rag", "cursor", "模型", "插件", "dsh")
REL_MED = ("工具", "软件", "教程", "学习", "设置", "配置", "自动化", "脚本",
           "统计", "写作", "windows", "python", "arxiv", "pdf", "效率", "工作流")
CORE_FOLDERS = ("科技", "论文", "ai科研绘图", "纵横-参考", "编程", "工具", "电脑", "学术")
PROJECT = ("github", "开源", "仓库", "repo", "插件", "工具", "软件", "项目", "cli", "安装", "harness")
ACTION = ("步骤", "命令", "代码", "脚本", "配置", "安装", "设置项", "参数", "快捷键", "命令")
ADVICE = ("推荐", "技巧", "建议", "经验", "心得", "注意", "教程", "清单", "方法", "如何", "怎么")
EVIDENCE = ("github", "http", "arxiv", "文档", "官网", "论文", "官方", "链接", "源码")


def load_items() -> dict:
    m = {}
    try:
        names = os.listdir(FAV)
    except OSError:
        return m
    for name in names:
        p = os.path.join(FAV, name, "items.json")
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                j = json.load(fh)
        except (OSError, ValueError):
            continue
        for it in j.get("items", []):
            m[str(it.get("aweme_id"))] = {
                "folder": j.get("folder") or name,
                "desc": (it.get("desc") or "").strip(),
                "duration": float(it.get("duration") or 0),
            }
    return m


def load_off_topic() -> tuple:
    """无关收藏夹清单（软配置，用户可改）。缺失时按内置默认写一份出来。"""
    kws, exact = [], []
    if not os.path.isfile(OFF_TOPIC_FILE):
        with open(OFF_TOPIC_FILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# 预筛用的「无关收藏夹」清单：命中的条目一律判相关性 0 → 跳过。\n")
            fh.write("# 一行一个关键词，按收藏夹名子串匹配；`=名称` 表示精确匹配。\n")
            fh.write("# 这份清单只管「值不值得前置采集」，不改知识库边界（边界永远看 排除.txt）。\n")
            for w in OFF_TOPIC_DEFAULT:
                fh.write(w + "\n")
    try:
        with open(OFF_TOPIC_FILE, encoding="utf-8") as fh:
            for ln in fh:
                s = ln.strip().lstrip("\ufeff")
                if not s or s.startswith("#"):
                    continue
                if s.startswith("="):
                    exact.append(s[1:].strip())
                else:
                    kws.append(s)
    except OSError:
        pass
    return kws, exact


def is_off_topic(folder: str, off: tuple) -> bool:
    kws, exact = off
    name = (folder or "").strip()
    if not name:
        return False
    return name in exact or any(k and k in name for k in kws)


def grams(s: str, n: int = 3) -> set:
    s = re.sub(r"[\s\W_]+", "", s.lower())
    return {s[i:i + n] for i in range(max(0, len(s) - n + 1))}


def card_texts() -> list:
    """已写卡片的【标题+收藏夹】，用于便宜去重（不看正文，避免把长文当重复）。"""
    out = []
    try:
        names = [n for n in os.listdir(CARD) if n.endswith(".md") and not n.startswith("_")]
    except OSError:
        return out
    for n in names:
        try:
            with open(os.path.join(CARD, n), encoding="utf-8") as fh:
                head = fh.read(1200)
        except OSError:
            continue
        lines = head.split("\n## ", 1)[0]
        title = lines.splitlines()[0].lstrip("# ").strip() if lines else ""
        out.append((n[:-3], title))
    return out


def score(aid: str, item: dict, refs: list, descs: list = (), off: tuple = ([], [])) -> dict:
    desc = item.get("desc", "")
    low = desc.lower()
    dur = item.get("duration") or 0
    folder = item.get("folder", "")

    reasons = []

    # 1) 相关性（先过无关夹闸门）
    rel = 0
    if is_off_topic(folder, off):
        reasons.append(f"相关性0 收藏夹「{folder}」在 预筛_无关夹.txt 里")
    else:
        hit = [k for k in REL_STRONG if k in low]
        if hit:
            rel = 2
            reasons.append(f"相关性2 命中 {hit[:3]}")
        elif folder in CORE_FOLDERS or any(k in low for k in REL_MED):
            rel = 1
            reasons.append("相关性1 泛相关")
        else:
            reasons.append("相关性0 未见项目关键词")

    # 2) 新颖性（与已有卡片标题的 3-gram 重合）
    g = grams(desc)
    best, best_id = 0.0, ""
    for cid, title in refs:
        if cid == aid:
            continue
        gt = grams(title)
        if not g or not gt:
            continue
        j = len(g & gt) / len(g | gt)
        if j > best:
            best, best_id = j, cid
    if best >= 0.5:
        nov = 0
        reasons.append(f"新颖性0 与 {best_id} 重合 {best:.2f}")
    elif best >= 0.3:
        nov = 1
        reasons.append(f"新颖性1 与 {best_id} 相近 {best:.2f}")
    else:
        nov = 2
        reasons.append("新颖性2 无相近卡")

    # 3) 可执行性
    if any(k in low for k in ACTION):
        ex = 2
        reasons.append("可执行2 有步骤/命令")
    elif any(k in low for k in ADVICE):
        ex = 1
        reasons.append("可执行1 有建议")
    else:
        ex = 0
        reasons.append("可执行0 纯观点")

    # 4) 证据潜力
    eh = [k for k in EVIDENCE if k in low]
    if eh:
        ev = 2
        reasons.append(f"证据2 可外部核验 {eh[:2]}")
    elif dur > 0 or "图文" in low:
        ev = 1
        reasons.append("证据1 有素材但无外链")
    else:
        ev = 0
        reasons.append("证据0 纯文字")

    # 5) 重复度（与【已采条目的 desc】比近重复；0 = 已有同卡，2 = 没有先例）
    best_rep, best_rep_id = 0.0, ""
    for did, ddesc in descs:
        if did == aid:
            continue
        gd = grams(ddesc)
        if not g or not gd:
            continue
        j = len(g & gd) / len(g | gd)
        if j > best_rep:
            best_rep, best_rep_id = j, did
    if best_rep >= 0.6:
        rep = 0
        reasons.append(f"重复度0 与已采 {best_rep_id} 近重复 {best_rep:.2f}")
    elif best_rep >= 0.35:
        rep = 1
        reasons.append(f"重复度1 与已采 {best_rep_id} 部分重合 {best_rep:.2f}")
    else:
        rep = 2
        reasons.append("重复度2 库里没有先例")

    total = rel + nov + ex + ev + rep
    is_project = any(k in low for k in PROJECT)
    # R0：与当前工作无关的内容不进入重型采集（唯一例外：可外部核验的项目类，降级人工确认）
    if rel == 0:
        if ev == 2 and is_project:
            route = "人工确认"
            reasons.append("R0 无关但可外部核验的项目类 → 人工确认")
        else:
            route = "跳过"
            reasons.append("R0 与当前工作无关，不采集")
    elif total >= 6:
        route = "采集"
    elif total >= 4:
        route = "人工确认"
    elif is_project and rel >= 1:
        route = "人工确认"
        reasons.append("项目类降级为人工确认")
    else:
        route = "跳过"

    return {
        "id": aid,
        "folder": folder,
        "desc": desc[:80],
        "dims": {"相关性": rel, "新颖性": nov, "可执行性": ex, "证据潜力": ev, "重复度": rep},
        "total": total,
        "route": route,
        "reasons": reasons,
    }


def write_list(path: str, ids: list) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(ids) + ("\n" if ids else ""))


def build(ids: list, items: dict) -> list:
    refs = card_texts()
    off = load_off_topic()
    descs = [(aid, it["desc"]) for aid, it in items.items()
             if it.get("desc") and os.path.isdir(os.path.join(SRC, aid))]
    return [score(a, items.get(a, {"folder": "?", "desc": "", "duration": 0}), refs, descs, off)
            for a in ids]


def render_md(rows: list) -> str:
    L = [f"# 预筛表 · {dt.date.today():%Y-%m-%d}\n",
         "> 五维各 0–2 分；≥6 采集 / 4–5 人工确认 / ≤3 跳过。R0：相关性 0 直接跳过（项目类且可外部核验 → 人工确认）。\n",
         "| id | 收藏夹 | 内容 | 相关 | 新颖 | 执行 | 证据 | 重复 | 总 | 路由 | 理由 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        d = r["dims"]
        L.append(f"| `{r['id']}` | {r['folder']} | {r['desc'][:26]} | {d['相关性']} | {d['新颖性']} | "
                 f"{d['可执行性']} | {d['证据潜力']} | {d['重复度']} | **{r['total']}** | {r['route']} | "
                 f"{'；'.join(r['reasons'])} |")
    L.append("")
    return "\n".join(L)


def upsert_store(rows: list) -> int:
    """把这一轮的五维分并进 `预筛分.json`（跨轮累积），返回累积后的条数。

    为什么另存一份：`预筛.json` 是"这一轮跑了哪几条"的报告，每次 `--file` 都整体覆盖，
    而 priority 需要历史条目的维度。2026-12-02 实测：重跑一次 5 条→1 条后，
    其余条目的 min 全变中性分，推荐顺序跟着漂。
    """
    path = os.path.join(HERE, "预筛分.json")
    store: dict = {}
    try:
        with open(path, encoding="utf-8-sig") as fh:
            old = json.load(fh)
        if isinstance(old.get("items"), dict):
            store = old["items"]
    except (OSError, ValueError):
        store = {}
    for r in rows:
        store[r["id"]] = {"dims": r["dims"], "total": r["total"],
                          "route": r["route"], "folder": r["folder"],
                          "at": dt.date.today().isoformat()}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"updated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                   "count": len(store), "items": store}, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    os.replace(tmp, path)
    return len(store)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="", help="id 清单文件（增量.py 写的 新增.txt）")
    ap.add_argument("--ids", default="", help="逗号分隔的 id")
    ap.add_argument("--sample", type=int, default=0, help="从已采条目随机抽 N 条做口径抽查")
    ap.add_argument("--rebuild", action="store_true", help="按收藏夹全量重算五维分，写 预筛分.json（不动 预筛.json）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    ids = []
    explicit = True
    if a.rebuild:
        items = load_items()
        ids = sorted(items)
        rows = build(ids, items)
        print(f"[ok] 预筛分.json 累积 {upsert_store(rows)} 条（全量 {len(ids)} 条重算）")
        return 0
    if a.file:
        with open(a.file, encoding="utf-8") as fh:
            ids = [ln.strip().lstrip("\ufeff") for ln in fh if ln.strip()]
    elif a.ids:
        ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    elif a.sample:
        explicit = False
        pool = [n for n in os.listdir(SRC) if n.isdigit()] if os.path.isdir(SRC) else []
        random.seed(7)
        ids = random.sample(sorted(pool), min(a.sample, len(pool)))
    else:
        ap.error("给 --file / --ids / --sample 之一")

    items = load_items()
    rows = build(ids, items)

    data = {"generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": "file" if a.file else ("ids" if a.ids else "sample"),
            "count": len(rows),
            "routes": {k: len([r for r in rows if r["route"] == k]) for k in ("采集", "人工确认", "跳过")},
            "items": rows}
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render_md(rows))
    upsert_store(rows)

    if explicit:
        write_list(os.path.join(HERE, "预筛_queued.txt"), [r["id"] for r in rows if r["route"] == "采集"])
        write_list(os.path.join(HERE, "预筛_待确认.txt"), [r["id"] for r in rows if r["route"] == "人工确认"])
        write_list(os.path.join(HERE, "预筛_跳过.txt"), [r["id"] for r in rows if r["route"] == "跳过"])

    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    print(f"预筛 {len(rows)} 条：" + " / ".join(f"{k} {v}" for k, v in data["routes"].items()))
    for r in rows:
        print(f"  {r['total']:>2} {r['route']:<4} {r['id']} [{r['folder']}] {r['desc'][:30]}")
    print(f"[ok] {OUT_JSON}")
    print(f"[ok] {OUT_MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
