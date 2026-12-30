# -*- coding: utf-8 -*-
"""状态：只读扫描全库，输出「这一轮到底发生了什么」的结构化指标。

设计依据：工作流视图/优化设计方案.md §7（监控指标）。
本脚本只读素材 / 条目 / 收藏夹 / 反馈 / 待处理，唯一的写操作是 `状态.json`，
不改卡片、不改素材、不联网。

用法：
    python 状态.py            # 打印摘要，并写 状态.json
    python 状态.py --json     # 只打印 JSON（便于管道）
    python 状态.py --quiet    # 只打印一行结论（给定时任务用）

统计口径（与 AGENTS.md 5.2 对齐，四类「内容没拿到」分开计）：
    完整      = 有转写或有页文字，且帧数/页数够
    部分      = 拿到了但缺东西：帧数过少 / 无转写 / 纯文字帖 / desc 被截断
    空        = 素材目录在，但既没有转写也没有画面/页文字
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "素材")
CARD = os.path.join(HERE, "条目")
BRIEF = os.path.join(HERE, "简报")
FB = os.path.join(HERE, "反馈.json")
OUT = os.path.join(HERE, "状态.json")
FAV = os.path.join(os.path.dirname(HERE), "视频分段取帧", "收藏夹")

sys.path.insert(0, HERE)
import exclude_rules  # noqa: E402  排除规则的唯一实现

TRUNC_MARKS = ("版本过低", "升级后可展示全部信息")


# ---------- 小工具 ----------

def looks_mojibake(s: str) -> bool:
    """『绉戞妧』这类 UTF-8 被当 GBK 写过的字符串，反向解码后是正常中文。"""
    if not s:
        return False
    try:
        fixed = s.encode("gbk").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return False
    return fixed != s and bool(re.search(r"[\u4e00-\u9fff]", fixed))


def unmojibake(s: str) -> str:
    if not looks_mojibake(s):
        return s
    try:
        return s.encode("gbk").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def read_text(path: str) -> str:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def count_files(d: str, exts=(".jpg", ".png", ".jpeg", ".webp")) -> int:
    try:
        return sum(1 for n in os.listdir(d) if n.lower().endswith(exts))
    except OSError:
        return 0


def card_header(aid: str) -> dict:
    """只读卡片头部 `- 键：值`，取收藏夹 / 类型 / 价值。"""
    text = read_text(os.path.join(CARD, aid + ".md"))
    if not text:
        return {}
    head = text.split("\n## ", 1)[0]
    out = {}
    for ln in head.splitlines():
        m = re.match(r"^[-*]\s*(收藏夹|类型|价值|证据等级)\s*[:：]\s*(.+)$", ln.strip())
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2).strip()
    return out


# ---------- 收藏夹与差集 ----------

def load_items() -> dict:
    """aweme_id -> {folder, desc, duration, fav_folder}"""
    items = {}
    try:
        names = os.listdir(FAV)
    except OSError:
        return items
    for name in names:
        p = os.path.join(FAV, name, "items.json")
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                j = json.load(fh)
        except (OSError, ValueError):
            continue
        folder = j.get("folder") or name
        for it in j.get("items", []):
            aid = str(it.get("aweme_id"))
            items[aid] = {
                "folder": folder,
                "desc": (it.get("desc") or "").strip(),
                "duration": float(it.get("duration") or 0),
            }
    return items


def unavailable() -> set:
    out = set()
    for ln in read_text(os.path.join(HERE, "不可得.txt")).splitlines():
        s = ln.lstrip("\ufeff").split()[0] if ln.strip() else ""
        if s.isdigit():
            out.add(s)
    return out


def archived_ids() -> set:
    """归档_剔除/条目/ 里的 id 不算新增（夹名与真实夹名不一致时靠这道兜底）。"""
    out = set()
    d = os.path.join(HERE, "归档_剔除", "条目")
    try:
        for n in os.listdir(d):
            if n.endswith(".md") and n[:-3].isdigit():
                out.add(n[:-3])
    except OSError:
        pass
    return out


# ---------- 素材完整度 ----------

def source_state(aid: str, item: dict | None) -> dict:
    d = os.path.join(SRC, aid)
    meta_path = os.path.join(d, "meta.json")
    meta = {}
    if os.path.isfile(meta_path):
        try:
            with open(meta_path, encoding="utf-8") as fh:
                meta = json.load(fh)
        except (OSError, ValueError):
            meta = {}

    desc = (meta.get("desc") or meta.get("title") or (item or {}).get("desc") or "")
    duration = float(meta.get("duration") or (item or {}).get("duration") or 0)
    frames = count_files(os.path.join(d, "frames"))
    pages = count_files(os.path.join(d, "pages"))
    talk = read_text(os.path.join(d, "talk.md"))
    pages_txt = read_text(os.path.join(d, "pages.md"))
    talk_chars = len(re.sub(r"\s", "", talk))
    pages_chars = len(re.sub(r"\s", "", pages_txt))
    truncated = any(m in desc for m in TRUNC_MARKS)

    flags = []
    if truncated:
        flags.append("desc截断")

    if duration <= 0:
        kind = "图文" if (pages or pages_chars) else ("文字帖" if desc else "未知")
    else:
        kind = "视频"

    if kind == "视频":
        if talk_chars == 0 and frames < 5:
            status = "空"
            flags.append("无转写且无画面")
        else:
            status = "完整"
            if frames < 5:
                status = "部分"
                flags.append("帧数过少")
            if talk_chars == 0:
                status = "部分"
                flags.append("无转写")
    else:
        if pages_chars == 0 and frames == 0:
            status = "部分" if desc else "空"
            flags.append("纯文字帖" if desc else "无正文无图")
        elif pages_chars == 0:
            status = "部分"
            flags.append("只有图无文字")
        else:
            status = "完整"

    folder = unmojibake(meta.get("folder") or "")
    hdr = card_header(aid)
    display_folder = hdr.get("收藏夹", "").split("｜")[0].strip() or folder or (item or {}).get("folder", "?")

    return {
        "id": aid,
        "kind": kind,
        "status": status,
        "flags": flags,
        "folder": display_folder,
        "duration": round(duration, 1),
        "frames": frames,
        "pages": pages,
        "talk_chars": talk_chars,
        "pages_chars": pages_chars,
        "desc_truncated": truncated,
        "meta_mojibake": looks_mojibake(meta.get("folder") or ""),
        "carded": bool(hdr),
        # 驾驶舱（P3）要的三项，取卡片头部；没卡或旧卡就是空串。
        "evidence": (hdr.get("证据等级") or "").strip()[:1].upper(),
        "type": hdr.get("类型", ""),
        "value": hdr.get("价值", ""),
    }


# ---------- 卡片 / 反馈 / 待处理 / 简报 ----------

def cards() -> list:
    try:
        names = sorted(n for n in os.listdir(CARD) if n.endswith(".md") and not n.startswith("_"))
    except OSError:
        return []
    return [n[:-3] for n in names]


def feedback() -> dict:
    try:
        with open(FB, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def todo_count() -> int:
    """待处理.md「## 当前」一节里未结案的条目数。

    只数 `## 当前` 到下一个 `## ` 之间的行——早期版本数全文任何 `- ` 行，
    把「规则」3 条和「已知非失败项」4 条也算成待处理，实测报出 7 条假账（2026-12-01）。
    """
    text = read_text(os.path.join(HERE, "待处理.md"))
    m = re.search(r"^##\s*当前\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if not m:
        return 0
    section = m.group(1)
    unchecked = len(re.findall(r"^\s*-\s*\[\s\]", section, re.M))
    bullets = len([ln for ln in section.splitlines()
                   if ln.strip().startswith("- ") and "（空" not in ln and "（无" not in ln])
    return max(unchecked, bullets)


def brief_stat() -> dict:
    try:
        names = sorted(n for n in os.listdir(BRIEF) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", n))
    except OSError:
        return {"latest": "", "headlines": 0, "has_empty_head": False}
    if not names:
        return {"latest": "", "headlines": 0, "has_empty_head": False}
    latest = names[-1][:-3]
    text = read_text(os.path.join(BRIEF, names[-1]))
    body = text.split("## 头条", 1)[-1].split("\n## ", 1)[0]
    heads = len(re.findall(r"^###\s+\d+\.", body, re.M))
    return {
        "latest": latest,
        "headlines": heads,
        "has_empty_head": "（待填）" in body or "头条留空" in body,
    }


# ---------- 汇总 ----------

def prescreen_stat() -> dict:
    """读 预筛.json：本轮预筛跑了没有、分了几条、路由分布。"""
    try:
        with open(os.path.join(HERE, "预筛.json"), encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        return {"ran": False, "text": "本轮未跑预筛（无 预筛.json）"}
    r = j.get("routes") or {}
    return {
        "ran": True,
        "at": j.get("generated_at", ""),
        "count": j.get("count", 0),
        "routes": r,
        "text": (f"{j.get('generated_at', '?')} 打分 {j.get('count', 0)} 条"
                 f"（采 {r.get('采集', 0)} / 确认 {r.get('人工确认', 0)} / 跳过 {r.get('跳过', 0)}）"),
    }


def build() -> dict:
    items = load_items()
    rules = exclude_rules.load()
    gone = unavailable()
    archived = archived_ids()
    card_ids = cards()
    card_set = set(card_ids)
    fb = feedback()

    collected = []
    try:
        collected = [n for n in os.listdir(SRC) if os.path.isdir(os.path.join(SRC, n)) and n.isdigit()]
    except OSError:
        pass

    excluded = [a for a, it in items.items() if exclude_rules.is_excluded(it["folder"], rules)]
    new = [a for a in items if a not in set(collected) and a not in gone
           and a not in set(excluded) and a not in archived]

    states = [source_state(a, items.get(a)) for a in sorted(collected)]
    status_count = {"完整": 0, "部分": 0, "空": 0}
    flag_count: dict[str, int] = {}
    for s in states:
        status_count[s["status"]] = status_count.get(s["status"], 0) + 1
        for f in s["flags"]:
            flag_count[f] = flag_count.get(f, 0) + 1

    verdict = {"用": 0, "收藏待用": 0, "沉淀": 0, "不用": 0, "未表态": 0}
    for aid in card_ids:
        v = (fb.get(aid) or {}).get("verdict") or "未表态"
        verdict[v if v in verdict else "未表态"] += 1

    with_evidence = 0
    for aid in card_ids:
        if card_header(aid).get("证据等级"):
            with_evidence += 1

    return {
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "items_total": len(items),
        "collected_total": len(collected),
        "unavailable_total": len(gone),
        "excluded_total": len(excluded),
        "archived_total": len(archived),
        "new_total": len(new),
        "new_ids": sorted(new),
        "source_status": status_count,
        "source_flags": dict(sorted(flag_count.items(), key=lambda kv: -kv[1])),
        "source_without_card": len([s for s in states if not s["carded"]]),
        "cards_total": len(card_ids),
        "cards_with_evidence": with_evidence,
        "meta_mojibake": len([s for s in states if s["meta_mojibake"]]),
        "verdict": verdict,
        "todo_count": todo_count(),
        "brief": brief_stat(),
        "prescreen": prescreen_stat(),
        # items 是全量逐条状态（驾驶舱 P3 用），samples 保留给"只看异常"的旧用法。
        "items": states,
        "samples": [s for s in states if s["status"] != "完整"][:12],
    }


def summary(st: dict) -> str:
    v = st["verdict"]
    b = st["brief"]
    flags = " · ".join(f"{k} {n}" for k, n in st["source_flags"].items()) or "无"
    lines = [
        f"收藏 {st['items_total']} · 已采 {st['collected_total']} · 不可得 {st['unavailable_total']}"
        f" · 排除 {st['excluded_total']} · 归档 {st['archived_total']} · 差集 {st['new_total']}",
        f"素材 {st['collected_total']} 条：完整 {st['source_status']['完整']} · 部分 {st['source_status']['部分']}"
        f" · 空 {st['source_status']['空']}　（{flags}）",
        f"卡片 {st['cards_total']} 张：带证据等级 {st['cards_with_evidence']} · 素材无卡 {st['source_without_card']}"
        f" · meta 乱码 {st['meta_mojibake']}",
        f"反馈：用 {v['用']} / 收藏待用 {v['收藏待用']} / 沉淀 {v['沉淀']} / 不用 {v['不用']} / 未表态 {v['未表态']}",
        f"待处理 {st['todo_count']} 条 · 最新简报 {b['latest'] or '无'}（头条 {b['headlines']} 条）",
        f"预筛：{st['prescreen']['text']}",
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    st = build()
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    if a.json:
        print(json.dumps(st, ensure_ascii=False, indent=2))
        return 0
    if a.quiet:
        v = st["verdict"]
        print(f"收藏 {st['items_total']} · 已采 {st['collected_total']} · 差集 {st['new_total']}"
              f" · 卡片 {st['cards_total']} · 待处理 {st['todo_count']} · 未表态 {v['未表态']}")
        return 0
    print(summary(st))
    print(f"[ok] {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
