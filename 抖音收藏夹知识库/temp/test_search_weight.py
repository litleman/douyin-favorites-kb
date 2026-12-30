# -*- coding: utf-8 -*-
"""检索.py 的反馈加权自测（P2 的检索侧，2026-11-30）。

不碰真实知识库：把 检索.CARD_DIR / ROOT 指到临时目录，造 4 张同类卡片与反馈，
验证「用 +2 / 收藏待用 +1 / 沉淀 −2 / 不用 直接不返回」。

跑法：python -X utf8 temp/test_search_weight.py
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import 检索  # noqa: E402

BODY = """# 测试卡 {id}

- 来源：https://example.com/{id}
- 收藏夹：科技
- 类型：工具
- 价值：值得知道
- 素材：素材/{id}

## 一句话

这条讲 harness 的上下文压缩。

## 它到底说了什么

harness 的压缩边界要保留路径与签名。
"""


def make_card(folder, aid):
    with open(os.path.join(folder, aid + ".md"), "w", encoding="utf-8") as fh:
        fh.write(BODY.format(id=aid))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="kb-search-test-")
    try:
        cards = os.path.join(tmp, "条目")
        os.makedirs(cards)
        for aid in ("900000000000000001", "900000000000000002", "900000000000000003", "900000000000000004"):
            make_card(cards, aid)
        with open(os.path.join(tmp, "反馈.json"), "w", encoding="utf-8") as fh:
            fh.write(
                '{"_说明": "x", "900000000000000001": {"verdict": "用", "when": "2026-11-30"},'
                ' "900000000000000002": {"verdict": "收藏待用", "when": "2026-11-30"},'
                ' "900000000000000003": {"verdict": "沉淀", "when": "2026-11-30"},'
                ' "900000000000000004": {"verdict": "不用", "when": "2026-11-30"}}'
            )

        检索.ROOT = tmp
        检索.CARD_DIR = cards
        检索.DROPPED["n"] = 0

        hits = 检索.collect_cards(["harness"])
        by_id = {h["id"]: h["score"] for h in hits}
        problems = []

        base = by_id.get("900000000000000002")
        if base is None:
            problems.append("收藏待用的卡没返回")
        for aid, expect, name in (
            ("900000000000000001", 1, "用"),
            ("900000000000000003", -3, "沉淀"),
        ):
            got = by_id.get(aid)
            want = (base or 0) + expect
            if got != want:
                problems.append(f"{name} 的加权不对：得到 {got}，应为 base{base}+{expect}={want}")
        if "900000000000000004" in by_id:
            problems.append("「不用」的卡应该被隐藏，却还在结果里")
        if 检索.DROPPED["n"] != 1:
            problems.append(f"隐藏计数应为 1，实际 {检索.DROPPED['n']}")

        print("分数：", by_id, "隐藏：", 检索.DROPPED["n"])
        if problems:
            for p in problems:
                print("[fail]", p)
            return 1
        print("[ok] 用 +2 / 收藏待用 +1 / 沉淀 −2 / 不用隐藏 —— 全部符合定义")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
