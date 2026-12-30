# -*- coding: utf-8 -*-
"""库/ 的证据体检：逐条看「这条判断有没有出处，是不是只有一处」。

为什么要有这个脚本：`库/` 里的每一条都该是"能拿去用"的结论，而一条结论最怕的是
"只有一条视频这么说"或"我自己推的但写成了事实"。两类都是错的，但错法不同：
前者要补第二来源，后者要标「推测」。人工看过一遍会漏，所以做成机械检查。

判定：一行算一条"主张"（列表项 / 表格行 / 引用块），从中抽出
  ① `条目/<aweme_id>` 形式的卡片引用   ② 外部链接 http(s)://
  - 两者都为 0 → `[无据]`（必须补，或标推测）
  - 只有 1 个不同来源 → `[单源]`（要么补第二个，要么标「单源，未交叉验证」）
  - ≥2 个不同来源 → 通过

用法：
    python temp/check_lib.py            # 只报告
    python temp/check_lib.py --strict   # 有 [无据] 时退出码 2（给定时任务用）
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
CLAIM_RE = re.compile(r"^\s*(?:[-*+]\s+|\d+\.\s+|\|\s*)")
# 出处声明：`> 来源：…` / `> 全篇来源：…` / `> 本节来源：…`
PROV_RE = re.compile(r"^>\s*(?:全篇|本节)?\s*来源\s*[:：]\s*(.+)$")
# 元信息行（不是主张，不该要求出处）
META_RE = re.compile(r"^>\s*(领域|维护方式|最近更新|状态|用途)\s*[:：]")


def sources(line: str) -> set[str]:
    s = {"card:" + m.group(1) for m in CARD_RE.finditer(line)}
    s |= {"url:" + m.group(0) for m in URL_RE.finditer(line)}
    return s


def iter_claims(path: str):
    """产出 (起始行号, 文本)。**一个"主张"＝一个空行分隔的块**，不是单行。

    为什么按块：我写库的格式是「一句结论 + 下面一行（来源：条目/…）」，
    按单行判会把这一大堆结论全判成无据（实测 318 条里 273 条是这么误报的）。
    表格行则单独成块——表格每行自成一件事。
    """
    in_code = False
    buf: list[str] = []
    start = 0

    def flush():
        nonlocal buf, start
        if buf:
            text = " ".join(buf)
            if len(text) >= 8:
                yield_ = (start, text)
                buf = []
                return yield_
        buf = []
        return None

    with open(path, encoding="utf-8") as f:
        for no, raw in enumerate(f, 1):
            line = raw.rstrip("\n")
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            stripped = line.strip()
            if not stripped:
                got = flush()
                if got:
                    yield got
                continue
            if stripped.startswith("#"):
                continue
            if re.match(r"^\|[\s:|-]+\|\s*$", stripped):
                continue
            # 表格行：一行一块
            if stripped.startswith("|"):
                got = flush()
                if got:
                    yield got
                cell = re.sub(r"^\|\s*", "", stripped).strip()
                cell = re.sub(r"\|\s*$", "", cell).strip()
                if len(cell) >= 8:
                    yield no, cell
                continue
            if not buf:
                start = no
            buf.append(stripped)
    got = flush()
    if got:
        yield got


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="库/ 证据体检")
    ap.add_argument("--strict", action="store_true", help="有 [无据] 时退出码 2")
    a = ap.parse_args(argv)

    if not os.path.isdir(LIB):
        print(f"[fail] 找不到 {LIB}", file=sys.stderr)
        return 1

    files = []
    for base, _dirs, names in os.walk(LIB):
        for n in sorted(names):
            if n.lower().endswith((".md", ".markdown")) and n.lower() != "readme.md":
                files.append(os.path.join(base, n))
    files.sort()

    total = noev = single = ok = 0
    problems: list[str] = []
    for path in files:
        rel = os.path.relpath(path, ROOT)
        # 文件级出处声明（`> 全篇来源：…` / `> 来源：…`）
        file_src: set[str] = set()
        with open(path, encoding="utf-8") as f:
            for ln in f:
                m = PROV_RE.match(ln.strip())
                if m:
                    file_src |= sources(m.group(1))
                    break
        rows = []
        for no, text in iter_claims(path):
            if META_RE.match(text.strip()):
                continue
            total += 1
            own = sources(text)
            src = own | file_src
            if not src:
                noev += 1
                rows.append(f"  [无据] {rel}:{no}  {text[:60]}")
                problems.append(f"{rel}:{no}")
            elif len(src) == 1:
                single += 1
                rows.append(f"  [单源] {rel}:{no}  {text[:60]}")
            else:
                ok += 1
        if rows:
            print(f"== {rel} ==")
            print("\n".join(rows))

    print()
    print(f"--- 主张 {total} 条：有据多源 {ok} ｜ 单源 {single} ｜ 无据 {noev} ---")
    if a.strict and noev:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
