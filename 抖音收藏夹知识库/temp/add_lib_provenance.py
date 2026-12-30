# -*- coding: utf-8 -*-
"""给 库/*.md 补「全篇来源」声明（幂等：已有 `> 全篇来源：` 就跳过）。

背景：`库/` 里的每个文件是对多张卡片的二次综合，段落末不一定逐条挂来源。
与其到处补，不如在文件顶部声明"本文件的判断来自这些材料"——
这样 `temp/check_lib.py` 能机械核对"每条主张背后的材料在不在"，人也能一眼看出这个领域靠不靠得住。

用法：
    python temp/add_lib_provenance.py --dry-run   # 只看会改哪些文件
    python temp/add_lib_provenance.py             # 真写
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIB = os.path.join(ROOT, "库")

CARD_RE = re.compile(r"条目[/\\](\d{6,})")
URL_RE = re.compile(r"https?://[^\s)）\]】，,；;]+")
PROV_RE = re.compile(r"^>\s*(?:全篇|本节)?\s*来源\s*[:：]")
ANCHOR_RE = re.compile(r"^>\s*(领域|状态|用途)\s*[:：]")


def build_line(text: str) -> str:
    ids = sorted({m.group(1) for m in CARD_RE.finditer(text)})
    urls = sorted({m.group(0).rstrip("。，,.;") for m in URL_RE.finditer(text)})
    if not ids and not urls:
        return ""
    parts: list[str] = []
    if ids:
        shown = ids if len(ids) <= 6 else ids[:6]
        parts.append("、".join(f"条目/{i}" for i in shown))
        if len(ids) > 6:
            parts.append(f"…共 {len(ids)} 张卡")
    if urls:
        shown_u = urls if len(urls) <= 3 else urls[:3]
        parts.append("、".join(shown_u))
        if len(urls) > 3:
            parts.append(f"…另 {len(urls) - 3} 个外链")
    return "> 全篇来源：" + "｜".join(parts)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    if not os.path.isdir(LIB):
        print(f"[fail] 找不到 {LIB}", file=sys.stderr)
        return 1

    changed = skipped = 0
    for base, _dirs, names in os.walk(LIB):
        for n in sorted(names):
            if not n.lower().endswith((".md", ".markdown")):
                continue
            path = os.path.join(base, n)
            rel = os.path.relpath(path, ROOT)
            with open(path, encoding="utf-8") as f:
                lines = f.read().split("\n")
            if any(PROV_RE.match(ln.strip()) for ln in lines):
                skipped += 1
                continue
            line = build_line("\n".join(lines))
            if not line:
                print(f"[skip] {rel}：没有可引用的卡片或外链")
                continue
            at = None
            for i, ln in enumerate(lines):
                if ANCHOR_RE.match(ln.strip()):
                    at = i + 1
                    break
            if at is None:  # 没有元信息头，就插在第一个标题之后
                for i, ln in enumerate(lines):
                    if ln.startswith("# "):
                        at = i + 1
                        break
            if at is None:
                print(f"[skip] {rel}：找不到插入位置")
                continue
            lines.insert(at, "")
            lines.insert(at + 1, line)
            changed += 1
            print(("[dry] " if a.dry_run else "[ok] ") + rel + "  ← " + line[:80])
            if not a.dry_run:
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(lines))

    print(f"--- 改 {changed} 个文件，跳过 {skipped} 个已声明 ---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
