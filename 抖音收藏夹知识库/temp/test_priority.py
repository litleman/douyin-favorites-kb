# -*- coding: utf-8 -*-
"""P2 验收：四种反馈档位对头条候选的影响（不写任何真实文件，只在内存里造样例）。"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import 简报 as B  # noqa: E402

CARD = [n[:-3] for n in os.listdir(os.path.join(HERE, "条目"))
        if n.endswith(".md") and not n.startswith("_")]
AID = "7705520898169720091" if "7705520898169720091" in CARD else CARD[0]
today = dt.date.today()

cases = {
    "未表态": {},
    "收藏待用·今天": {"verdict": "收藏待用", "when": today.isoformat()},
    "收藏待用·8 天前": {"verdict": "收藏待用",
                       "when": (today - dt.timedelta(days=8)).isoformat()},
    "用": {"verdict": "用", "when": (today - dt.timedelta(days=2)).isoformat()},
    "沉淀": {"verdict": "沉淀", "when": (today - dt.timedelta(days=2)).isoformat()},
    "不用": {"verdict": "不用", "when": (today - dt.timedelta(days=2)).isoformat()},
}

fail = 0
base = None
for name, rec in cases.items():
    fb = {AID: rec} if rec else {}
    score, left, lvl = B.priority(AID, fb, {})
    kept = rec.get("verdict") not in ("不用", "沉淀", "用")
    if base is None:
        base = score
    ok = True
    if name == "未表态":
        ok = kept and left == 0
    elif name.startswith("收藏待用·今天"):
        ok = kept and left > 0 and score == base - 5
    elif name.startswith("收藏待用·8"):
        ok = kept and left == 0 and score == base
    else:
        ok = not kept
    fail += 0 if ok else 1
    print(f"{'[ok]  ' if ok else '[FAIL]'} {name:<10} 进候选={kept} 冷却剩余={left} 分={score} 证据={lvl or '-'}")

print(f"结论：{'全部符合定义' if fail == 0 else f'{fail} 个样例不符合定义'}")
sys.exit(1 if fail else 0)
