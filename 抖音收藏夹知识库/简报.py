"""生成每日简报骨架：把"今天新增了什么"统计好，头条留空等模型写。

用法：
  python 简报.py                 # 生成 简报/YYYY-MM-DD.md
  python 简报.py --date 2026-11-27
  python 简报.py --since 2       # 统计最近 2 天（默认 1 天 = 今天）
  python 简报.py --stats-only    # 只生成 简报/_统计_YYYY-MM-DD.md（机器统计，可重复覆盖）

只读本地文件，不联网。真正的判断与头条由模型写进生成的骨架里。
--stats-only 把「库存变动」这类可机械核对的数单独落一个文件，人工头条写主文件：
  两者分开后，重跑统计不会覆盖已经写完的头条（旧版只能靠"文件已存在就跳过"保护）。
"""
import argparse
import datetime as dt
import json
import os
import sys

W = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(W, "素材")
CARD = os.path.join(W, "条目")
OUT = os.path.join(W, "简报")
FAV = os.path.join(os.path.dirname(W), "视频分段取帧", "收藏夹")
FB = os.path.join(W, "反馈.json")
PRE = os.path.join(W, "预筛.json")

# 优先级公式、证据等级权重、冷却、卡片头部解析只在 ranking.py 实现一份：
# 简报（头条排序）与 推荐（双池推荐）必须用同一套口径（AGENTS.md 第 12、33、42 条）。
from ranking import card_folder, card_level, cooldown_left, priority  # noqa: E402,F401


def load_items():
    """aweme_id -> {folder, desc, duration}"""
    m = {}
    try:
        names = os.listdir(FAV)
    except FileNotFoundError:
        return m
    for name in names:
        p = os.path.join(FAV, name, "items.json")
        if not os.path.isfile(p):
            continue
        try:
            j = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        for it in j.get("items", []):
            m[str(it.get("aweme_id"))] = {
                "folder": j.get("folder") or name,
                "desc": (it.get("desc") or "").strip(),
                "duration": float(it.get("duration") or 0),
            }
    return m


def load_feedback():
    try:
        return json.load(open(FB, encoding="utf-8"))
    except Exception:
        return {}


def load_prescreen():
    """id -> 预筛结果（含 dims）。没有预筛过的条目返回空 dict。"""
    try:
        j = json.load(open(PRE, encoding="utf-8"))
    except Exception:
        return {}
    return {it.get("id"): it for it in j.get("items", []) if it.get("id")}


def flat(s, n):
    """描述常带换行和 hashtag，压成一行再截断，避免破坏 markdown 列表。"""
    s = " ".join((s or "").split())
    return s[:n]


def mtime_day(path):
    return dt.date.fromtimestamp(os.path.getmtime(path))


def scan(since_days):
    today = dt.date.today()
    lo = today - dt.timedelta(days=since_days - 1)
    items = load_items()
    fb = load_feedback()

    collected, carded = [], []
    for aid in os.listdir(SRC):
        meta = os.path.join(SRC, aid, "meta.json")
        if os.path.isfile(meta) and lo <= mtime_day(meta) <= today:
            collected.append(aid)
    for fn in os.listdir(CARD):
        if not fn.endswith(".md") or fn.startswith("_"):
            continue
        p = os.path.join(CARD, fn)
        if lo <= mtime_day(p) <= today:
            carded.append(fn[:-3])

    def kind(aid):
        d = items.get(aid, {}).get("duration") or 0
        return "图文" if d <= 0 else "视频"

    vids = [a for a in collected if kind(a) == "视频"]
    imgs = [a for a in collected if kind(a) == "图文"]
    pending = [a for a in carded if (fb.get(a) or {}).get("verdict") in (None, "", "收藏待用")]
    pre = load_prescreen()
    cand = [a for a in carded if (fb.get(a) or {}).get("verdict") not in ("不用", "沉淀", "用")]
    cand.sort(key=lambda a: priority(a, fb, pre)[0], reverse=True)
    cooling = [a for a in cand if cooldown_left(a, fb) > 0]

    # 反馈统计：以全部卡片为分母，回答"我给了多少、用了多少、堆了多少"
    all_cards = [fn[:-3] for fn in os.listdir(CARD) if fn.endswith(".md") and not fn.startswith("_")]
    verdict = {"用": 0, "收藏待用": 0, "沉淀": 0, "不用": 0, "未表态": 0}
    for aid in all_cards:
        v = (fb.get(aid) or {}).get("verdict") or "未表态"
        verdict[v if v in verdict else "未表态"] += 1
    return {
        "date": today, "since": lo, "items": items, "collected": collected,
        "carded": carded, "videos": len(vids), "images": len(imgs), "todo": pending,
        "verdict": verdict, "all_cards": len(all_cards), "fb": fb,
        "pre": pre, "cand": cand, "cooling": cooling,
    }


def stat_lines(st):
    """库存变动：纯统计，任何时候都能从磁盘重算，单独成文件也不会误导人。"""
    v = st["verdict"]
    L = []
    L.append(f"- 新增素材：{len(st['collected'])} 条（视频 {st['videos']} / 图文 {st['images']}）")
    L.append(f"- 新写卡片：{len(st['carded'])} 张")
    L.append(f"- 待你表态：{len(st['todo'])} 张卡在 `反馈.json` 里还没有 verdict")
    L.append(f"- 头条候选：{len(st.get('cand', []))} 条（「收藏待用」冷却中 {len(st.get('cooling', []))} 条）")
    L.append(f"- 全库卡片：{st['all_cards']} 张（用 {v['用']} / 收藏待用 {v['收藏待用']} / "
             f"沉淀 {v['沉淀']} / 不用 {v['不用']} / 未表态 {v['未表态']}）")
    return L


def build_stats(st):
    L = [f"# 自动统计 · {st['date']:%Y-%m-%d}\n"]
    L.append(f"> 统计窗口：{st['since']:%Y-%m-%d} 至 {st['date']:%Y-%m-%d}｜本文件由 `简报.py --stats-only` 生成，可重复覆盖\n")
    L.append("## 库存变动\n")
    L.extend(stat_lines(st))
    L.append("")
    # 「今天不只统计新增，还要各推荐两条」：正文由 推荐.py 生成（三条件闸门 + 双池排序），
    # 单独成节放进可重复覆盖的统计文件，定时任务跑 --stats-only 就自动带上。
    try:
        import 推荐  # noqa: PLC0415  局部导入，避免与 ranking 的模块级依赖成环
        L.append(推荐.section(st["date"]))
    except Exception as e:  # 推荐坏了不能让统计文件写不出来
        L.append(f"## 今日推荐\n\n- 生成失败：`{type(e).__name__}: {e}`\n")
    return "\n".join(L)


def build(st, since_days):
    items = st["items"]
    L = []
    L.append(f"# 每日简报 · {st['date']:%Y-%m-%d}\n")
    L.append(f"> 统计窗口：{st['since']:%Y-%m-%d} 至 {st['date']:%Y-%m-%d}\n")
    L.append("## 头条\n")
    # 头条候选剔掉「不用」「沉淀」和「用」：用过的再推一遍等于让你重复劳动。
    # 顺序按 priority（相关性×4 + 新颖性×3 + 可执行性×2 + 证据等级×2 − 重复度×3 − 已处理×5）。
    cand = st.get("cand")
    if cand is None:
        cand = [a for a in st["carded"] if (st.get("fb", {}).get(a) or {}).get("verdict") not in ("不用", "沉淀", "用")]
        cand.sort(key=lambda a: priority(a, st.get("fb", {}), st.get("pre", {}))[0], reverse=True)
    if cand:
        L.append("<!-- 每条新卡都要写一条头条（三段式：视频讲了什么 / 我能学到什么 / 怎么收获），不再限制 3 条；"
                 "一页放不下会按每页 3 条自动续页（brief_img.py 出 <日期>.png、<日期>-p2.png…） -->\n")
        for aid in cand[:12]:
            it = items.get(aid, {})
            title = flat(it.get("desc"), 60) or aid
            score, left, lvl = priority(aid, st.get("fb", {}), st.get("pre", {}))
            tag = f"priority {score}"
            if lvl:
                tag += f"｜证据 {lvl}"
            if left > 0:
                tag += f"｜收藏待用冷却 {left} 天"
            L.append(f"- `{aid}` ［{card_folder(aid) or it.get('folder', '?')}］{title} "
                     f"（{tag}）→ [卡片](条目/{aid}.md)")
        L.append("")
    else:
        L.append("（本期没有新卡，头条留空。）\n")

    L.append("## 值得一看（一句话，不展开）\n\n（待填）\n")
    L.append("## 库存变动\n")
    L.extend(stat_lines(st))
    L.append("- 领域沉淀：（待填：`库/` 下新增或改写了哪几节）")
    L.append("")
    L.append("## 今日空档\n\n（今天如果没有值得推的东西，在这里写实话：为什么它们都不够格。）\n")
    if st["todo"]:
        L.append("## 等你表态\n")
        for aid in st["todo"][:20]:
            it = items.get(aid, {})
            L.append(f"- [ ] `{aid}` ［{card_folder(aid) or it.get('folder', '?')}］{flat(it.get('desc'), 40)} → [卡片](条目/{aid}.md)")
        L.append("")
    # 每日自动化任务的固定动作之一：沉淀池捞 2 条、正常池捞 2 条（三条件闸门 + 双池排序）。
    try:
        import 推荐  # noqa: PLC0415  局部导入，避免与 ranking 的模块级依赖成环
        L.append(推荐.section(st["date"]))
    except Exception as e:  # 推荐坏了不能让简报写不出来
        L.append(f"## 今日推荐\n\n- 生成失败：`{type(e).__name__}: {e}`\n")
    L.append("## 待处理\n")
    L.append("单条失效、需要人工判断的事记在 [待处理.md](待处理.md)，这里只说一下有几条。\n")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="")
    ap.add_argument("--since", type=int, default=1)
    ap.add_argument("--stats-only", action="store_true",
                    help="只写 简报/_统计_<日期>.md（可重复覆盖），不碰人工头条")
    a = ap.parse_args()
    st = scan(max(1, a.since))
    if a.date:
        st["date"] = dt.date.fromisoformat(a.date)
    os.makedirs(OUT, exist_ok=True)

    if a.stats_only:
        p = os.path.join(OUT, f"_统计_{st['date']:%Y-%m-%d}.md")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(build_stats(st))
        print(f"[ok] {p}")
        print(f"     素材 {len(st['collected'])} / 卡片 {len(st['carded'])} / 待表态 {len(st['todo'])}")
        return 0

    p = os.path.join(OUT, f"{st['date']:%Y-%m-%d}.md")
    if os.path.isfile(p):
        print(f"[skip] {p} 已存在，不覆盖（要重写先删掉它；只更新统计用 --stats-only）", file=sys.stderr)
        return 1
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build(st, a.since))
    print(f"[ok] {p}")
    print(f"     素材 {len(st['collected'])} / 卡片 {len(st['carded'])} / 待表态 {len(st['todo'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
