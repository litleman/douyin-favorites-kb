"""检查 库/ 与 条目/ 里引用的条目路径是否还存在（防改名造成死链）。

用法：python temp/check_links.py [--quiet]

背景：条目文件名是 aweme_id，改过一次名就会让所有引用它的地方变死链。
`check_cards.py` 只看卡片内容与素材是否正确，不看这些交叉引用。
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 匹配 条目/<数字>.md 与 素材/<数字>（两种引用都会写进卡片与库文件）
LINK_RE = re.compile(r"(?:条目|素材)[/\\](\d{6,})(?:\.md)?")


def targets() -> list[str]:
    out = []
    for sub in ("库", "条目"):
        d = os.path.join(ROOT, sub)
        if not os.path.isdir(d):
            continue
        for dirpath, _dirnames, filenames in os.walk(d):
            for fn in filenames:
                if fn.lower().endswith(".md"):
                    out.append(os.path.join(dirpath, fn))
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    files = targets()
    bad: list[tuple[str, int, str, str]] = []
    total_links = 0

    for path in files:
        rel = os.path.relpath(path, ROOT)
        try:
            with open(path, encoding="utf-8") as f:
                for lineno, line in enumerate(f, 1):
                    for m in LINK_RE.finditer(line):
                        aid = m.group(1)
                        total_links += 1
                        card = os.path.join(ROOT, "条目", aid + ".md")
                        mat = os.path.join(ROOT, "素材", aid)
                        # 条目引用只要求卡片存在；素材引用只要求素材目录存在
                        is_card = "条目" in m.group(0) or m.group(0).startswith("条目")
                        ok = os.path.isfile(card) if is_card else os.path.isdir(mat)
                        if not ok:
                            bad.append((rel, lineno, aid, m.group(0)))
        except UnicodeDecodeError:
            print(f"[skip] {rel} 不是 UTF-8", file=sys.stderr)

    if not a.quiet:
        print(f"扫描 {len(files)} 个文件，发现 {total_links} 处条目/素材引用")
    if bad:
        for rel, lineno, aid, raw in bad:
            print(f"[死链] {rel}:{lineno}  {raw}  （{aid} 不存在）")
        print(f"--- 死链 {len(bad)} 处 ---")
        return 2
    if not a.quiet:
        print("--- 死链 0 处 ---")
    return 0


if __name__ == "__main__":
    sys.exit(main())
