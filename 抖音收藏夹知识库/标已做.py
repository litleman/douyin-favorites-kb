#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""标已做：把做过的条目写进 反馈.json 的 verdict=用（页面上显示「已用」＝已做）。

用法（在知识库根目录）：
    python -X utf8 标已做.py 7703448701800418569 7702498667021749514
    python -X utf8 标已做.py --note "已装到 desktop profile" 7703448701800418569
    python -X utf8 标已做.py --undo 7703448701800418569        # 撤销标记

口径（与驾驶舱/简报/检索共用同一份 反馈.json）：
- 用      = 已做（卡片上显示「已用」）。简报头条不再推，驾驶舱默认整条隐藏，检索仍能查到。
- 沉淀    = 沉下去（同样隐藏、不推，但检索能查到）。
- 不用    = 判过没用（隐藏、不推、检索也不返回）。
- 收藏待用 = 想做没做（仍进简报推送，7 天冷却）。

写入是原子的（.tmp + rename），并且保留 `_说明`/`_作用`/`示例` 三个说明键。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FEEDBACK = ROOT / "反馈.json"
CARDS = ROOT / "条目"


def load() -> dict:
    if not FEEDBACK.exists():
        return {"_说明": "每条目的表态：用 / 收藏待用 / 沉淀 / 不用；空串＝撤销。"}
    with FEEDBACK.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def save(doc: dict) -> None:
    tmp = FEEDBACK.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, FEEDBACK)


def main() -> int:
    ap = argparse.ArgumentParser(description="把做过的条目标成「已做」（反馈.json 里 verdict=用）")
    ap.add_argument("ids", nargs="*", help="aweme_id，可一次多个")
    ap.add_argument("--note", default="", help="备注，写进 反馈.json 的 note 字段")
    ap.add_argument("--undo", action="store_true", help="撤销标记（verdict 置空）")
    ap.add_argument("--verdict", default="用", choices=["用", "沉淀", "不用", "收藏待用"], help="默认 用＝已做")
    args = ap.parse_args()

    if not args.ids:
        ap.print_help()
        return 2

    doc = load()
    today = date.today().isoformat()
    marked, missing = [], []
    for raw in args.ids:
        aid = str(raw).strip().lstrip("\ufeff")
        if not aid.isdigit():
            missing.append(f"{aid}（不是纯数字 id）")
            continue
        if not (CARDS / f"{aid}.md").exists():
            missing.append(f"{aid}（条目/{aid}.md 不存在）")
            continue
        if args.undo:
            if aid in doc:
                doc[aid] = {"verdict": "", "when": today, "note": args.note}
        else:
            doc[aid] = {"verdict": args.verdict, "when": today, "note": args.note}
        marked.append(aid)

    save(doc)

    label = "撤销" if args.undo else f"标为「{args.verdict}」"
    print(f"[ok] {label} {len(marked)} 条：{' '.join(marked) if marked else '（无）'}")
    if missing:
        print(f"[warn] 跳过 {len(missing)} 条：" + "；".join(missing), file=sys.stderr)
    if not args.undo:
        print("[hint] 驾驶舱刷新后这几条默认隐藏；点筛选条「已做」可翻出来。简报头条不会再推。")
    return 0 if marked else 1


if __name__ == "__main__":
    raise SystemExit(main())
