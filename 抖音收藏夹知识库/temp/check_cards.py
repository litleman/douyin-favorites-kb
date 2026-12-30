# -*- coding: utf-8 -*-
"""校验 条目/*.md：
1) 驾驶舱解析约束（首段 ## 之前的 `- 键：值` 行，KEY_RE）；
2) 写卡规矩（类型与价值必须分两行、必须有判断与"跟我有什么关系"两节）；
3) 漏信息自查（有素材的卡，是否真的引用了素材里的台词/画面证据）。
用法：python temp/check_cards.py [--strict]
  --strict 时，缺"核实与判断"或"跟我有什么关系"也算问题。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = os.path.join(ROOT, "条目")
SRC = os.path.join(ROOT, "素材")
KEY_RE = re.compile(
    r"^[-*]\s*(来源|收藏夹|类型|价值|素材|标题|作者|时长)\s*[:：]\s*(.+)$"
)
NEED = ["来源", "收藏夹", "类型", "价值"]
SECTIONS = ["核实与判断", "跟我有什么关系"]
STRICT = "--strict" in sys.argv

bad = 0
warn = 0
total = 0


def src_lines(aid):
    """返回该条目素材里可核对的文本行（台词 / 画面 OCR / 图文正文）。"""
    d = os.path.join(SRC, aid)
    if not os.path.isdir(d):
        return None
    lines = []
    for fn in ("talk.md", "frames.md", "pages.md"):
        p = os.path.join(d, fn)
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip().lstrip("-*` ").strip()
                # 只留含中文、长度 >= 6 的实义行
                if len(ln) >= 6 and re.search(r"[\u4e00-\u9fff]", ln):
                    lines.append(ln)
    return lines or None


for name in sorted(os.listdir(CARDS)):
    if not name.endswith(".md") or name.startswith("_"):
        continue
    total += 1
    aid = name[:-3]
    path = os.path.join(CARDS, name)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    head = text.split("\n## ", 1)[0]
    keys = {}
    for lineno, line in enumerate(head.splitlines(), 1):
        m = KEY_RE.match(line.strip())
        if m:
            raw = m.group(2)
            # 驾驶舱会把 "A ｜ 时长 x ｜ 作者 y" 这种合写当作一个值
            keys.setdefault(m.group(1), (raw, lineno))

    missing = [k for k in NEED if k not in keys]
    if missing:
        bad += 1
        print(f"[缺字段] {name} 缺 {missing}（头部到第 {len(head.splitlines())} 行为止）")
        continue
    if not keys["收藏夹"][0].strip():
        bad += 1
        print(f"[空值] {name}:{keys['收藏夹'][1]} 收藏夹为空")
        continue
    # 规矩：类型与价值不能写在同一行（驾驶舱只认单行键值）
    if "类型" in keys and re.search(r"价值\s*[:：]", keys["类型"][0]):
        bad += 1
        print(f"[合写] {name}:{keys['类型'][1]} 类型与价值写在同一行")
        continue

    lacks = [s for s in SECTIONS if f"## {s}" not in text]
    if lacks:
        if STRICT:
            bad += 1
            print(f"[缺章节] {name} 缺 {lacks}")
        else:
            warn += 1
            print(f"[提示] {name} 缺 {lacks}")

    # 漏信息自查：卡片里引的原文，能不能在素材里找到（容忍 OCR 错字，用 4-gram 重合率）
    lines = src_lines(aid)
    if lines is None:
        continue
    blob = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", "\n".join(lines))
    grams = {blob[i:i + 4] for i in range(len(blob) - 3)}
    # 只把「」/“”（真正的原文引用）当作引用；**…** 是我自己的强调，不算引用。
    # 另外认一种更常用的写法：带时间戳的引用块 `> [00:12–00:15] "原文…"`，
    # 这类行整行都是素材原话，取时间戳之后的部分去核对。
    quotes = re.findall(r"[“「]([^”」]{10,})[”」]", text)
    for m in re.finditer(r"^>\s*\[?\d{1,2}:\d{2}[^\]]*\]?\s*(.+)$", text, re.M):
        seg = m.group(1)
        seg = re.sub(r"[*_`]", "", seg).strip().strip("“”「」\"'")
        if len(seg) >= 10:
            quotes.append(seg)
    hit = 0
    for q in quotes:
        core = re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", q)
        if len(core) < 10:
            continue
        gs = [core[i:i + 4] for i in range(len(core) - 3)]
        if not gs:
            continue
        ratio = sum(1 for g in gs if g in grams) / len(gs)
        if ratio >= 0.5:
            hit += 1
    if quotes and hit == 0:
        warn += 1
        # 报到行：第一处引用所在的物理行号（便于直接跳过去改）
        first = quotes[0][:20]
        lineno = next(
            (i for i, ln in enumerate(text.splitlines(), 1) if first and first in ln),
            0,
        )
        where = f"{name}:{lineno}" if lineno else name
        print(f"[无引用] {where} 卡片里没有任何一句原文能在素材里对上（4-gram 重合 <50%）")

print(f"--- 卡片 {total} 张，问题 {bad} 张，提示 {warn} 张 ---")
sys.exit(1 if bad else 0)
