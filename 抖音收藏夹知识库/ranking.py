# -*- coding: utf-8 -*-
"""优先级与卡片头部的唯一实现（简报.py / 推荐.py / temp 测试共用）。

为什么单独成文件：`简报.py`（头条排序）与 `推荐.py`（双池推荐）要算同一个 priority 分、
同一套证据等级权重与冷却规则。各写一份就会像 AGENTS.md 第 12 条那样「一改两边一起坏」，
第 33 条又要求改公式必须能跑测试——公式只留这一处，测试 import 它。
"""
from __future__ import annotations

import datetime as dt
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CARD = os.path.join(HERE, "条目")
PRE_JSON = os.path.join(HERE, "预筛.json")     # 最近一轮预筛的报告（会被每轮 --file 整体覆盖）
PRE_STORE = os.path.join(HERE, "预筛分.json")  # 跨轮累积的 id → 五维分（priority 的正式来源）

# 证据等级 → 权重（A 一手一致 / B 旁证 / C 弱或单源 / D 未核实）；旧卡没有等级按 1 算。
LEVEL_W = {"A": 4, "B": 3, "C": 2, "D": 1}
COOLDOWN_DAYS = 7  # 「收藏待用」7 天内不重复推

_HEAD_CACHE: dict[str, dict] = {}


def card_head(aid: str) -> dict:
    """卡片头部 `- 键：值`（到第一个 `## ` 为止）。带缓存：推荐.py 会扫全库。"""
    if aid in _HEAD_CACHE:
        return _HEAD_CACHE[aid]
    out: dict[str, str] = {}
    try:
        with open(os.path.join(CARD, aid + ".md"), encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("## "):
                    break
                s = ln.strip()
                if not s.startswith(("- ", "* ")):
                    continue
                m = re.match(r"^[-*]\s*([^:：]+?)\s*[:：]\s*(.+)$", s)
                if m and m.group(1).strip() not in out:
                    out[m.group(1).strip()] = m.group(2).strip()
    except OSError:
        pass
    _HEAD_CACHE[aid] = out
    return out


def card_level(aid: str) -> str:
    """证据等级 A–D；旧卡没有返回空串。"""
    return (card_head(aid).get("证据等级") or "").strip()[:1].upper()


def card_folder(aid: str) -> str:
    """卡片头部 `- 收藏夹：` 是重分类后的主题，比 items.json 里的旧夹名更准。"""
    return (card_head(aid).get("收藏夹") or "").strip()


def card_date(aid: str) -> dt.date | None:
    """采集日期：优先卡片头部 `- 采集于：`，缺了退回文件 mtime（P0 之前的老卡没有这一行）。"""
    s = (card_head(aid).get("采集于") or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    try:
        return dt.date.fromtimestamp(os.path.getmtime(os.path.join(CARD, aid + ".md")))
    except OSError:
        return None


def cooldown_left(aid: str, fb: dict) -> int:
    """「收藏待用」在 COOLDOWN_DAYS 天内不再进头条；返回还剩几天（0 = 可以推）。"""
    v = fb.get(aid) or {}
    if v.get("verdict") != "收藏待用":
        return 0
    try:
        d = dt.date.fromisoformat(str(v.get("when") or "")[:10])
    except ValueError:
        return 0
    return max(0, COOLDOWN_DAYS - (dt.date.today() - d).days)


def load_pre(path: str | None = None) -> dict:
    """id -> {"dims": {…}}，priority 的输入。

    优先读 `预筛分.json`（跨轮累积、只增不改历史条目的判定），退回 `预筛.json`。
    **为什么不直接用 预筛.json**：那是"这一轮跑了哪几条"的报告，每次 `预筛.py --file` 整体覆盖——
    2026-12-02 实测重跑一次（5 条 → 1 条），其余条目的维度全丢，`impeccable` 的 priority 从 18 掉到 12，
    推荐顺序随之漂移。优先级分数不能挂在会覆盖的运行报告上。
    """
    import json

    def _read(p):
        try:
            with open(p, encoding="utf-8-sig") as fh:
                j = json.load(fh)
        except (OSError, ValueError):
            return {}
        if isinstance(j.get("items"), list):
            return {r["id"]: r for r in j["items"] if isinstance(r, dict) and r.get("id")}
        if isinstance(j.get("items"), dict):  # 预筛分.json 的形状
            return {k: v for k, v in j["items"].items() if k.isdigit() and isinstance(v, dict)}
        return {k: v for k, v in j.items() if k.isdigit() and isinstance(v, dict)}

    if path:
        return _read(path)
    store = _read(PRE_STORE)
    if store:
        return store
    return _read(PRE_JSON)


def priority(aid: str, fb: dict, pre: dict) -> tuple[int, int, str]:
    """排序分：相关性×4 + 新颖性×3 + 可执行性×2 + 证据等级×2 − 重复度×3 − 已处理×5。

    维度取自 预筛分.json（没预筛过的按中性 1 分），证据等级取自卡片头部（A4/B3/C2/D1），
    「收藏待用」冷却中视为已处理一次，再减 5。返回 (分数, 剩余冷却天数, 证据等级)。
    """
    d = (pre.get(aid) or {}).get("dims") or {}
    rel = d.get("相关性", 1)
    nov = d.get("新颖性", 1)
    ex = d.get("可执行性", 1)
    rep = d.get("重复度", 1)
    lvl = card_level(aid)
    ev = LEVEL_W.get(lvl, 1)
    left = cooldown_left(aid, fb)
    score = rel * 4 + nov * 3 + ex * 2 + ev * 2 - rep * 3 - (5 if left > 0 else 0)
    return score, left, lvl
