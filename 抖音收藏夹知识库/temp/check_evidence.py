# -*- coding: utf-8 -*-
"""check_evidence：校验卡片是否写了「证据等级」与「证据缺口」。

依据 工作流视图/优化设计方案.md §4（证据等级）与 §5（写卡六问）：
每张卡必须能回答「它凭什么可信」，所以头部要有 `- 证据等级：A/B/C/D`，
正文要有 `## 证据缺口` 一节，无缺口写「无缺口」。

旧卡不追溯：默认只把 `--since` 之后改动的卡片算作「必须合规」。
不给 --since 时全库只报告数量，不判失败（`--all` 才把全库当合规范围）。

用法：
    python temp/check_evidence.py                 # 统计全库覆盖情况，退出码恒 0
    python temp/check_evidence.py --since 2026-11-30 --strict   # 新卡缺项即退出码 1
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.dirname(HERE)
CARD = os.path.join(W, "条目")

LEVEL_RE = re.compile(r"^\s*[-*]\s*证据等级\s*[:：]\s*([ABCD])\b")
GAP_HEAD = re.compile(r"^##\s*证据缺口\s*$", re.M)


def read(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def gap_body(text: str) -> str:
    """取 ## 证据缺口 到下一个 ## 之间的正文（去空白）。"""
    m = GAP_HEAD.search(text)
    if not m:
        return ""
    rest = text[m.end():]
    nxt = re.search(r"^##\s", rest, re.M)
    body = rest[: nxt.start()] if nxt else rest
    return body.strip()


def check_one(path):
    text = read(path)
    level = ""
    for ln in text.splitlines():
        m = LEVEL_RE.match(ln)
        if m:
            level = m.group(1)
            break
    body = gap_body(text)
    problems = []
    if not level:
        problems.append("缺 `- 证据等级：`")
    if not body or body.startswith("<"):
        problems.append("缺 `## 证据缺口` 正文（无缺口也要写「无缺口」）")
    return level, body, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="", help="YYYY-MM-DD；只把这一天之后改动的卡片算合规范围")
    ap.add_argument("--all", action="store_true", help="全库卡片都算合规范围（不追溯旧卡时不要用）")
    ap.add_argument("--strict", action="store_true", help="合规范围内的卡片有问题即退出码 1")
    a = ap.parse_args(argv)

    since = None
    if a.since:
        since = dt.date.fromisoformat(a.since)

    try:
        names = sorted(n for n in os.listdir(CARD) if n.endswith(".md") and not n.startswith("_"))
    except OSError:
        print("找不到 条目/")
        return 2

    levels = {"A": 0, "B": 0, "C": 0, "D": 0, "": 0}
    gaps = {"无缺口": 0, "有缺口": 0, "缺章节": 0}
    must, failing = 0, []
    for n in names:
        p = os.path.join(CARD, n)
        level, body, problems = check_one(p)
        levels[level] += 1
        if not body:
            gaps["缺章节"] += 1
        elif body.startswith("无缺口"):
            gaps["无缺口"] += 1
        else:
            gaps["有缺口"] += 1

        in_scope = a.all
        if since:
            in_scope = in_scope or dt.date.fromtimestamp(os.path.getmtime(p)) >= since
        if in_scope:
            must += 1
            if problems:
                failing.append((n[:-3], problems))

    print(f"证据等级：A {levels['A']} / B {levels['B']} / C {levels['C']} / D {levels['D']} / 未写 {levels['']}")
    print(f"证据缺口：无缺口 {gaps['无缺口']} / 有缺口 {gaps['有缺口']} / 缺章节 {gaps['缺章节']}")
    if must:
        print(f"合规范围：{must} 张卡（{'全库' if a.all else f'mtime>={a.since}'}），不合规 {len(failing)} 张")
        for aid, probs in failing[:20]:
            print(f"  [{aid}] " + "；".join(probs))
    else:
        print("合规范围：0 张（未给 --since/--all，仅统计）")

    if a.strict and failing:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
