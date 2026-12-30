# -*- coding: utf-8 -*-
"""清理上周及之前生成的简报（报纸图 + 文稿）。

2026-12-08 用户指定：每周一清理上周及之前；先是只清报纸图，当天追加「文稿也删」。
删的是 简报/ 下这三类同日产物：
  ① <日期>.png、<日期>-p<页>.png（报纸图）
  ② <日期>.md（文稿底稿）
  ③ _统计_<日期>.md（当日统计，正文随文稿一起走，留下就是孤儿）
不碰：_模板.md、条目/、素材/、库/、收藏夹/、状态.json、任何日志。
"""
import os
import re
import sys
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "简报")
LOG = os.path.join(HERE, "日志清理.txt")
PATS = (
    re.compile(r"^(\d{4}-\d{2}-\d{2})(?:-p\d+)?\.png$", re.I),
    re.compile(r"^(\d{4}-\d{2}-\d{2})\.md$", re.I),
    re.compile(r"^_统计_(\d{4}-\d{2}-\d{2})\.md$", re.I),
)


def day_of(name: str):
    for pat in PATS:
        m = pat.match(name)
        if m:
            return dt.date.fromisoformat(m.group(1))
    return None


def main(dry: bool = False) -> int:
    cutoff = dt.date.today() - dt.timedelta(days=dt.date.today().weekday())
    hit, freed = [], 0
    for name in sorted(os.listdir(DIR)):
        day = day_of(name)
        if day is None or day >= cutoff:
            continue
        path = os.path.join(DIR, name)
        size = os.path.getsize(path)
        hit.append((name, size))
        freed += size
        if not dry:
            os.remove(path)
    kept = len([n for n in os.listdir(DIR) if day_of(n) is not None])
    if dry:  # dry-run 没真删，报的数要减掉"将删"的
        kept -= len(hit)
    head = "[dry-run] " if dry else ""
    print(f"{head}清理截止：本周一 {cutoff}（更早的都删）")
    for name, size in hit:
        print(f"{head}{'将删' if dry else '已删'} 简报/{name}  {size/1024:,.0f} KB")
    print(f"{head}共 {len(hit)} 个 / {freed/1024/1024:.1f} MB；保留 {kept} 个当日产物（本周）")
    if not dry:
        stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{stamp} 截止 {cutoff} 删 {len(hit)} 个 / {freed/1024/1024:.1f} MB（图+文稿+统计）："
                    f"{'、'.join(n for n, _ in hit) or '无'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(dry="--dry-run" in sys.argv))
