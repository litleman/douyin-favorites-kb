# -*- coding: utf-8 -*-
"""项目驱动知识索引：按项目看已有卡片（只读）。

用法（知识库根目录）：
    python -X utf8 项目.py list
    python -X utf8 项目.py show agent-memory-fusion
    python -X utf8 项目.py check
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "项目索引.json"
CARDS = ROOT / "条目"


def load():
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    projects = data.get("projects") or {}
    return projects


def card_title(cid: str) -> str:
    p = CARDS / f"{cid}.md"
    if not p.exists():
        return "<卡片缺失>"
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return cid


def one_line(cid: str) -> str:
    p = CARDS / f"{cid}.md"
    if not p.exists():
        return ""
    t = p.read_text(encoding="utf-8")
    m = re.search(r"^## 一句话\s*\n+(.+?)\n", t, re.M)
    s = m.group(1).strip() if m else ""
    s = re.sub(r"\*\*|\s+", " ", s)
    return s[:90]


def cmd_list(projects):
    print(f"项目 {len(projects)} 个：")
    for name, info in projects.items():
        ids = info.get("cards") or []
        missing = [i for i in ids if not (CARDS / f"{i}.md").exists()]
        flag = f" 缺 {len(missing)} 张" if missing else ""
        print(f"- {name}（{len(ids)} 张{flag}）：{info.get('desc', '')}")


def cmd_show(projects, name):
    if name not in projects:
        print(f"[未知项目] {name}；可选：{', '.join(projects)}")
        return 2
    info = projects[name]
    print(f"# {name} — {info.get('desc', '')}")
    for cid in info.get("cards") or []:
        print(f"- {cid} {card_title(cid)}")
        line = one_line(cid)
        if line:
            print(f"    {line}")
    return 0


def cmd_check(projects):
    errs = []
    all_ids = {p.stem for p in CARDS.glob("*.md")} - {"_模板"}
    mapped = set()
    for name, info in projects.items():
        for cid in info.get("cards") or []:
            if cid not in all_ids:
                errs.append(f"{name}: 卡片不存在 {cid}")
            mapped.add(cid)
    for e in errs:
        print("[错]", e)
    print(f"项目 {len(projects)} 个；已覆盖卡片 {len(mapped)}/{len(all_ids)}；未归项目 {len(all_ids - mapped)} 张")
    return 2 if errs else 0


def main(argv):
    projects = load()
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "list":
        cmd_list(projects)
        return 0
    if cmd == "show" and len(argv) >= 3:
        return cmd_show(projects, argv[2])
    if cmd == "check":
        return cmd_check(projects)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
