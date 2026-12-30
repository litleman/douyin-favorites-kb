# -*- coding: utf-8 -*-
"""按 排除.txt 把"不进知识库"的收藏夹条目归档。

做两件事：
  1. 条目/<id>.md      -> 归档_剔除/条目/<id>.md
  2. 素材/<id>/        -> 归档_剔除/素材/<id>/
并把这批 id 追加进 排除记录.txt（人看的账本）。

默认 --dry-run，只打印计划；--apply 才真搬。搬动不是删除，随时可以搬回来。
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARDS = os.path.join(HERE, "条目")
MATS = os.path.join(HERE, "素材")
ARCH = os.path.join(HERE, "归档_剔除")
HEAD = re.compile(r"^[-*]\s*(收藏夹|标题)\s*[:：]\s*(.+)$")


def keywords():
    """规则统一来自 `exclude_rules.py`（`=` 精确、其余子串），不要在脚本里另写一套。"""
    sys.path.insert(0, HERE)
    import exclude_rules
    return exclude_rules.load()


def card_folder(path):
    meta = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            if ln.startswith("## "):
                break
            m = HEAD.match(ln.strip())
            if m:
                meta[m.group(1)] = m.group(2).strip()
    folder = re.split(r"[｜|]", meta.get("收藏夹", ""))[0].strip()
    return folder, meta.get("标题", "")


def plan():
    sys.path.insert(0, HERE)
    import exclude_rules
    rules = exclude_rules.load()
    rows = []
    for fn in sorted(os.listdir(CARDS)):
        if not fn.endswith(".md") or fn.startswith("_"):
            continue
        path = os.path.join(CARDS, fn)
        folder, title = card_folder(path)
        if exclude_rules.is_excluded(folder, rules):
            rows.append((fn[:-3], folder, title, exclude_rules.reason(folder, rules)))
    return rows


def move(src, dst_dir):
    os.makedirs(dst_dir, exist_ok=True)
    shutil.move(src, os.path.join(dst_dir, os.path.basename(src)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()

    rows = plan()
    if not rows:
        print("[ok] 没有命中的卡片")
        return 0

    total = len([f for f in os.listdir(CARDS) if f.endswith(".md") and not f.startswith("_")])
    print(f"将归档 {len(rows)} 张卡片，保留 {total - len(rows)} 张")
    by_kw = {}
    for aid, folder, title, kw in rows:
        by_kw.setdefault(folder, 0)
        by_kw[folder] += 1
    for folder, n in sorted(by_kw.items(), key=lambda x: -x[1]):
        print(f"  {n:3d}  {folder}")

    if not a.apply:
        print("\n[dry-run] 加 --apply 才会真搬")
        for aid, folder, title, kw in rows:
            print(f"  {aid}  {folder}  {title[:30]}")
        return 0

    os.makedirs(os.path.join(ARCH, "条目"), exist_ok=True)
    os.makedirs(os.path.join(ARCH, "素材"), exist_ok=True)
    log = os.path.join(HERE, "排除记录.txt")
    moved_card = moved_mat = 0
    with open(log, "a", encoding="utf-8") as fh:
        for aid, folder, title, kw in rows:
            card = os.path.join(CARDS, aid + ".md")
            if os.path.isfile(card):
                move(card, os.path.join(ARCH, "条目"))
                moved_card += 1
            mat = os.path.join(MATS, aid)
            if os.path.isdir(mat):
                move(mat, os.path.join(ARCH, "素材"))
                moved_mat += 1
            fh.write(f"{aid}\t{folder}\t{kw}\t{title}\n")
    print(f"[ok] 归档卡片 {moved_card} 张、素材 {moved_mat} 条 -> {ARCH}")
    print(f"[ok] 账本 -> {log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
