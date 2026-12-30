#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""发布树泄露扫描：推送公开仓前必须跑，命中即退出码 2。

用法（在发布树根目录）：
    python -X utf8 "抖音收藏夹知识库/temp/check_publish_leaks.py" .

扫「文本类文件」，按形态规则找五类东西：
  1. 别人机器上的磁盘路径（OCR 退化后的各种变体）
  2. 邮箱 / 手机号 / API 令牌 / Bearer 头
  3. 内网地址（他人靶机；回环地址不算，那是本机）
  4. 演示默认口令
  5. 本机绝对路径

规则本体在 temp/publish_mask.py（与 build_publish.py 共用），改一处两边同时生效。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish_mask  # noqa: E402

# 默认扫描当前工作目录（按 README 的用法在发布树根目录运行）。
PUB = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()

TEXT_EXT = {".md", ".py", ".mjs", ".js", ".json", ".yml", ".yaml", ".txt", ".tsv", ".html", ".css"}
SKIP_DIRS = {"node_modules", "__pycache__", ".git", "assets"}
# 规则定义文件自带这些形态字面量，扫描时跳过（它们不是泄露）
SELF_FILES = {
    "build_publish.py", "check_publish_leaks.py", "publish_mask.py",
    "trim_publish.py",
}


def main() -> int:
    files = 0
    total = 0
    by_rule: dict[str, int] = {}
    examples: list[str] = []
    for p in sorted(PUB.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        rel = p.relative_to(PUB)
        if p.name in SELF_FILES:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        files += 1
        for rule, sample in publish_mask.scan_text(text):
            total += 1
            by_rule[rule] = by_rule.get(rule, 0) + 1
            if len(examples) < 40:
                examples.append(f"{rel}  [{rule}]  {sample}")
    print(f"扫描 {files} 个文本文件，命中 {total} 处")
    for rule, n in sorted(by_rule.items(), key=lambda kv: -kv[1]):
        print(f"  {rule:<12} {n}")
    for e in examples:
        print("  " + e)
    if total:
        print("\n[FAIL] 发布树仍有泄露，先修脱敏规则再重建")
        return 2
    print("\n[ok] 发布树无泄露")
    return 0


if __name__ == "__main__":
    sys.exit(main())
