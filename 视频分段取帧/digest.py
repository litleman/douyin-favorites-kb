# -*- coding: utf-8 -*-
"""把 learn.py 读过的条目汇总成一张表，供人工/模型做主题归纳。

不改动学习产物，只读 note.md / talk.md，产出：
    <root>/汇总.tsv        每条一行：夹、id、时长、标题、开场几句台词
    <root>/知识整理/汇总.md  同一内容的 Markdown（按收藏夹分组）

用法：
    python digest.py                 # 生成汇总
    python digest.py --only 科技      # 只看某些夹
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from learn import read_items, entry_dir, short_title, is_done  # noqa: E402


def first_lines(d: str, n: int = 3) -> list[str]:
    """从 talk.md 取开场 n 句台词（去掉时间戳）。"""
    p = os.path.join(d, "talk.md")
    out: list[str] = []
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line.startswith("- `"):
                    continue
                # - `00:12–00:16` 正文
                parts = line.split("`", 2)
                text = parts[2].strip(" –-") if len(parts) > 2 else line
                if text:
                    out.append(text)
                if len(out) >= n:
                    break
    except OSError:
        pass
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="收藏夹")
    ap.add_argument("--only", action="append", default=[], help="只统计指定收藏夹，可重复")
    ap.add_argument("--lines", type=int, default=3, help="每条取几句台词（默认 3）")
    a = ap.parse_args(argv)

    root = a.root
    if not os.path.isdir(root):
        print(f"[err] 找不到 {root}，先跑 fav.py")
        return 1

    rows: list[dict] = []
    for f in read_items(root, a.only):
        for it in f["items"]:
            d = entry_dir(f["dir"], it)
            if not is_done(d):
                continue
            rows.append({
                "folder": f["folder"],
                "aweme": str(it.get("aweme_id") or ""),
                "dir": d,
                "title": short_title(it.get("desc"), 60),
                "dur": float(it.get("duration") or 0),
                "author": it.get("author") or "",
                "lines": first_lines(d, a.lines),
                "has_talk": os.path.exists(os.path.join(d, "talk.md")),
            })

    if not rows:
        print("[info] 没有已读条目")
        return 0

    tsv = os.path.join(root, "汇总.tsv")
    with open(tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write("folder\taweme\tduration\ttitle\tlines\n")
        for r in rows:
            lines = " / ".join(r["lines"]).replace("\t", " ")
            f.write(f"{r['folder']}\t{r['aweme']}\t{r['dur']:.0f}\t{r['title']}\t{lines}\n")

    # Markdown 版：按夹分组，方便直接翻
    md_dir = os.path.join(root, "知识整理")
    os.makedirs(md_dir, exist_ok=True)
    by_folder: dict[str, list[dict]] = {}
    for r in rows:
        by_folder.setdefault(r["folder"], []).append(r)
    out = ["# 已读条目汇总", "",
           f"共 {len(rows)} 条（{len(by_folder)} 个收藏夹）。台词最多 {a.lines} 句。", ""]
    for folder in sorted(by_folder):
        items = by_folder[folder]
        out.append(f"## {folder}（{len(items)} 条）")
        out.append("")
        for r in items:
            dur = f"{r['dur']:.0f}s" if r["dur"] else "?"
            out.append(f"- **{r['title']}**（{dur}）")
            if r["lines"]:
                out.append(f"  - {' / '.join(r['lines'])}")
            rel = os.path.relpath(r["dir"], root).replace("\\", "/")
            out.append(f"  - `{rel}`")
        out.append("")
    md = os.path.join(md_dir, "汇总.md")
    with open(md, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    print(f"[done] {len(rows)} 条 → {tsv}")
    print(f"       {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())