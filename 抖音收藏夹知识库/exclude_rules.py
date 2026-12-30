# -*- coding: utf-8 -*-
"""排除清单的唯一实现：`排除.txt` 怎么读、怎么判。

`增量.py`（每日巡检）与 `temp/apply_exclusions.py`（归档已有卡片）都调这里，
避免两处各写一套匹配规则、越走越偏。

语法（一行一条）：
  - `# ...`         注释，忽略
  - `=名称`         精确匹配收藏夹名（给"论文（挂错夹，实为工控）"这类会和别的名字撞车的用）
  - `关键词`        子串匹配收藏夹名（`游戏` 能命中 `游戏资源` 与 `情侣手柄游戏`）
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "排除.txt")


def load(path: str = DEFAULT):
    """返回 (关键词列表, 精确名单列表)。"""
    kws: list[str] = []
    exact: list[str] = []
    if not os.path.isfile(path):
        return kws, exact
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = line.lstrip("\ufeff").strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("="):
                name = s[1:].strip()
                if name:
                    exact.append(name)
            else:
                kws.append(s)
    return kws, exact


def is_excluded(folder: str, rules=None) -> bool:
    kws, exact = rules if rules is not None else load()
    if folder in exact:
        return True
    return any(k in folder for k in kws)


def reason(folder: str, rules=None) -> str:
    """命中的是哪条规则（写账本用）。"""
    kws, exact = rules if rules is not None else load()
    if folder in exact:
        return "=" + folder
    for k in kws:
        if k in folder:
            return k
    return ""
