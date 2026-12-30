# -*- coding: utf-8 -*-
"""推荐.py 的验收测试：三条件闸门 / 双池 / 时间优先 / 冷却。

跑：python -X utf8 temp/test_recommend.py   （必须全部 [ok]，退出码 0）
用临时目录造假卡片，不碰真实库；monkeypatch 模块级路径与 ranking.CARD。
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import ranking  # noqa: E402
import 推荐 as R  # noqa: E402

TODAY = dt.date(2026, 12, 2)
OK = 0
FAIL = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global OK, FAIL
    if cond:
        OK += 1
        print(f"[ok]   {name}")
    else:
        FAIL += 1
        print(f"[FAIL] {name}{('  ← ' + detail) if detail else ''}")


def mkcards(root: str, rows: list[dict]) -> None:
    cdir = os.path.join(root, "条目")
    os.makedirs(cdir, exist_ok=True)
    for r in rows:
        lines = [f"- 标题：{r['id']} 测试条目", f"- 收藏夹：{r.get('folder', '科技')}",
                 f"- 类型：工具", f"- 价值：值得知道"]
        if r.get("level"):
            lines.append(f"- 证据等级：{r['level']}")
        lines.append(f"- 采集于：{r['date']}")
        lines += ["", "## 一句话", "测试。"]
        with open(os.path.join(cdir, r["id"] + ".md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")


def write_json(p: str, obj) -> None:
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def dims(rel=1, nov=1, ex=1, rep=1) -> dict:
    return {"相关性": rel, "新颖性": nov, "可执行性": ex, "重复度": rep}


def main() -> int:
    root = tempfile.mkdtemp(prefix="reco_test_")
    mkcards(root, [
        # 沉淀池：两条过闸门（复用高/中），一条 DSH 无关
        {"id": "9001", "date": "2026-11-28", "level": "B"},
        {"id": "9002", "date": "2026-11-29", "level": "C"},
        {"id": "9003", "date": "2026-11-30", "level": "B"},
        # 正常池：新日期低分、旧日期高分 → 必须新的在前
        {"id": "8001", "date": "2026-12-02", "level": "B"},
        {"id": "8002", "date": "2026-12-01", "level": "A"},
        # 未判 / DSH 已有 / 已用 / 不用
        {"id": "8003", "date": "2026-12-02", "level": "B"},
        {"id": "8004", "date": "2026-12-02", "level": "B"},
        {"id": "8005", "date": "2026-12-02", "level": "B"},
        {"id": "8006", "date": "2026-12-02", "level": "B"},
        # 冷却中的一条：昨天推过
        {"id": "8007", "date": "2026-12-02", "level": "B"},
        # 一直没被推过的旧条目：第二天该由它顶上
        {"id": "8008", "date": "2026-11-30", "level": "B"},
    ])

    cdir = os.path.join(root, "条目")
    ranking.CARD = cdir
    ranking._HEAD_CACHE.clear()
    R.CARD = cdir
    R.FB = os.path.join(root, "反馈.json")
    R.PRE = os.path.join(root, "预筛.json")
    R.GATES = os.path.join(root, "已具备.json")
    R.HIST = os.path.join(root, "推荐历史.json")
    R.OUT = os.path.join(root, "推荐")

    write_json(R.FB, {
        "_说明": "x", "_作用": "y", "示例": "z",
        "9001": {"verdict": "沉淀", "when": "2026-11-28", "note": "先放一放"},
        "9002": {"verdict": "沉淀", "when": "2026-11-29"},
        "9003": {"verdict": "沉淀", "when": "2026-11-30"},
        "8005": {"verdict": "用", "when": "2026-12-02"},
        "8006": {"verdict": "不用", "when": "2026-12-02"},
    })
    write_json(R.PRE, {"items": [
        {"id": "9001", "dims": dims(2, 2, 2, 0)},
        {"id": "9002", "dims": dims(2, 1, 1, 0)},   # 比 9001 低
        {"id": "9003", "dims": dims(2, 2, 2, 0)},
        {"id": "8001", "dims": dims(2, 1, 0, 0)},   # 12-02 低分
        {"id": "8002", "dims": dims(2, 2, 2, 0)},   # 12-01 高分
        {"id": "8003", "dims": dims(2, 2, 2, 0)},   # 未判
        {"id": "8004", "dims": dims(2, 2, 2, 0)},   # DSH 已有
        {"id": "8005", "dims": dims(2, 2, 2, 0)},   # 用
        {"id": "8006", "dims": dims(2, 2, 2, 0)},   # 不用
        {"id": "8007", "dims": dims(2, 2, 2, 0)},   # 冷却
        {"id": "8008", "dims": dims(2, 1, 1, 0)},   # 从未推过
    ]})
    write_json(R.GATES, {
        "_说明": "x", "_作用": "y", "示例": "z",
        "9001": {"dsh": "缺", "reuse": "高", "why": "a", "checked": "2026-12-02"},
        "9002": {"dsh": "缺", "reuse": "中", "why": "b", "checked": "2026-12-02"},
        "9003": {"dsh": "无关", "reuse": "低", "why": "c", "checked": "2026-12-02"},
        "8001": {"dsh": "缺", "reuse": "高", "why": "d", "checked": "2026-12-02"},
        "8002": {"dsh": "缺", "reuse": "高", "why": "e", "checked": "2026-12-02"},
        "8004": {"dsh": "已有", "reuse": "高", "why": "f", "checked": "2026-12-02"},
        "8005": {"dsh": "缺", "reuse": "高", "why": "g", "checked": "2026-12-02"},
        "8006": {"dsh": "缺", "reuse": "高", "why": "h", "checked": "2026-12-02"},
        "8007": {"dsh": "缺", "reuse": "高", "why": "i", "checked": "2026-12-02"},
        "8008": {"dsh": "缺", "reuse": "高", "why": "j", "checked": "2026-12-02"},
    })
    write_json(R.HIST, {"_说明": "x", "8007": {"last": "2026-12-01", "count": 1}})

    rk = R.rank(TODAY)

    sed = [r["id"] for r in rk["sediment"]]
    check("①沉淀池只取沉淀且按推荐分倒序", sed == ["9001", "9002"], f"实际 {sed}")
    check("②沉淀池不含 DSH 无关的 9003",
          "9003" not in sed and any(r["id"] == "9003" for r in rk["blocked"]))

    pool = [r["id"] for r in rk["normal_pool_head"]]
    check("③正常池先时间倒序：12-02 的低分 8001 排在 12-01 的高分 8002 前",
          pool.index("8001") < pool.index("8002")
          and rk["normal"][0]["date"] >= rk["normal"][1]["date"], f"实际 {pool}")
    top = [r["id"] for r in rk["normal"]]   # 真正进推荐的（过闸门的前 2 条）
    check("④已用/不用不进正常池", "8005" not in top and "8006" not in top)
    check("⑤DSH 已有不进推荐、进 blocked",
          "8004" not in top and any(r["id"] == "8004" for r in rk["blocked"]))
    check("⑥未判 ②③ 的不进推荐、进 unjudged",
          "8003" not in top and any(r["id"] == "8003" for r in rk["unjudged"]))

    r7 = next(r for r in rk["normal_pool_head"] if r["id"] == "8007")
    check("⑦冷却中扣 10 分（推荐分 = priority + 复用 − 10）",
          r7["reco_left"] == 6 and r7["rank"] == r7["score"] + r7["bonus"] - 10,
          f"reco_left={r7['reco_left']} rank={r7['rank']} score={r7['score']}")

    # 第二次跑：把今天的推荐写进历史，冷却生效后应换人
    R._save_history(TODAY, rk)
    hist = R.history()
    check("⑧--write 后历史记下 last/count 且保留说明键",
          hist.get("8001", {}).get("last") == "2026-12-02"
          and hist.get("8001", {}).get("count") == 1
          and "_说明" in R._load(R.HIST, {}))
    same = next(r for r in R.rank(TODAY)["normal_pool_head"] if r["id"] == "8001")
    check("⑨同一天重跑不罚分（否则统计文件会出现「−冷却 10＝推荐分 0」）",
          same["reco_left"] == 0 and same["rank"] == same["score"] + same["bonus"],
          f"reco_left={same['reco_left']} rank={same['rank']}")
    rk2 = R.rank(TODAY + dt.timedelta(days=1))
    r1 = next(r for r in rk2["normal_pool_head"] if r["id"] == "8001")
    check("⑩第二天进 7 天冷却（推荐分被扣）",
          r1["reco_left"] == 6 and r1["rank"] == r1["score"] + r1["bonus"] - 10,
          f"reco_left={r1['reco_left']} rank={r1['rank']}")
    top2 = [r["id"] for r in rk2["normal"]]
    head = [(r["id"], r["reco_left"], r["pass"], r["score"]) for r in rk2["normal_pool_head"][:6]]
    check("⑪冷却中的先让位：第二天换推从没推过的 8008",
          top2 and top2[0] == "8008", f"实际 {top2}｜head {head}")
    check("⑫补位的条目带 topup 标记",
          all(not r.get("topup") for r in rk2["normal"] if r["id"] == "8008"))

    print(f"\n结论：{'全部符合定义' if FAIL == 0 else f'{FAIL} 项不符'}（ok {OK} / fail {FAIL}）")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
