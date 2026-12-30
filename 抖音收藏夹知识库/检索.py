#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""检索.py —— 知识库的按需问答检索层。

用法：
    python -X utf8 检索.py 沙箱 权限
    python -X utf8 检索.py --value 立即可做 模型调优
    python -X utf8 检索.py --all 路由表          # 连素材（talk.md / frames.md / pages.md）一起搜
    python -X utf8 检索.py --json 上下文压缩      # 给程序用

排序规则：标题命中 ×3，`## 一句话` 段命中 ×2，正文命中 ×1；
    条目优先于素材，同分时价值高的在前。
只读，不联网，不写任何文件。
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CARD_DIR = os.path.join(ROOT, "条目")
LIB_DIR = os.path.join(ROOT, "库")
SRC_DIR = os.path.join(ROOT, "素材")

VALUE_RANK = {"立即可做": 3, "收藏待用": 2, "值得知道": 1, "低价值": 0}
# 反馈只调排序，不改事实：用过的更可能是"我真正要的"，沉淀过的已经进 库/，
# 判过没用的直接不返回（否则每次搜索结果都被它占位）。
FB_WEIGHT = {"用": 2, "收藏待用": 1, "沉淀": -2}
DROPPED = {"n": 0}

HEAD_RE = re.compile(r"^[-*]\s*(来源|收藏夹|类型|价值|素材|标题|作者|时长)\s*[:：]\s*(.+)$")


def load_fb():
    """读 反馈.json（用/收藏待用/沉淀/不用），只挑纯数字 id。"""
    try:
        with open(os.path.join(ROOT, "反馈.json"), "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in doc.items():
        if k.isdigit() and isinstance(v, dict):
            out[k] = v.get("verdict", "")
    return out


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def card_meta(text):
    """解析卡片头部的 - 键：值 字段（只解析第一个 ## 之前）。"""
    head = text.split("\n## ", 1)[0]
    meta = {}
    for line in head.splitlines():
        m = HEAD_RE.match(line.strip())
        if m:
            meta.setdefault(m.group(1), m.group(2).strip())
    title = ""
    for line in head.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    return title, meta


def one_line(text):
    """取 `## 一句话` 段的第一段正文。"""
    m = re.search(r"##\s*一句话\s*\n+(.+)", text)
    return m.group(1).strip() if m else ""


def value_of(meta):
    raw = meta.get("价值", "")
    for k in VALUE_RANK:
        if k in raw:
            return k
    return ""


def snippets(text, terms, limit=2, width=110):
    """按行找命中，返回去重后的上下文片段。"""
    out = []
    seen = set()
    for line in text.splitlines():
        s = line.strip()
        if len(s) < 4 or s.startswith("|") or s.startswith("```"):
            continue
        low = s.lower()
        if not any(t.lower() in low for t in terms):
            continue
        key = s[:40]
        if key in seen:
            continue
        seen.add(key)
        out.append(s[:width] + ("…" if len(s) > width else ""))
        if len(out) >= limit:
            break
    return out


def score_text(text, title, terms):
    score = 0
    low_title = (title or "").lower()
    for t in terms:
        tl = t.lower()
        if tl in low_title:
            score += 3
        if tl in one_line(text).lower():
            score += 2
        score += low_title.count(tl) * 0
    body = text.lower()
    for t in terms:
        score += body.count(t.lower())
    return score


def collect_cards(terms):
    hits = []
    fb = load_fb()
    if not os.path.isdir(CARD_DIR):
        return hits
    for name in sorted(os.listdir(CARD_DIR)):
        if not name.endswith(".md") or name.startswith("_"):
            continue
        path = os.path.join(CARD_DIR, name)
        text = read_text(path)
        title, meta = card_meta(text)
        sc = score_text(text, title, terms)
        if sc <= 0:
            continue
        aid = name[:-3]
        verdict = fb.get(aid, "")
        if verdict == "不用":
            DROPPED["n"] += 1
            continue
        sc += FB_WEIGHT.get(verdict, 0)
        hits.append({
            "kind": "card",
            "id": aid,
            "path": os.path.relpath(path, ROOT),
            "title": title,
            "folder": meta.get("收藏夹", "").split("｜")[0].strip(),
            "type": meta.get("类型", ""),
            "value": value_of(meta),
            "verdict": verdict,
            "score": sc,
            "points": snippets(text, terms, limit=3),
        })
    return hits


def collect_lib(terms):
    hits = []
    if not os.path.isdir(LIB_DIR):
        return hits
    for dirpath, _dirs, files in os.walk(LIB_DIR):
        for name in sorted(files):
            if not name.endswith(".md") or name == "README.md":
                continue
            path = os.path.join(dirpath, name)
            text = read_text(path)
            title = ""
            for line in text.splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
            sc = score_text(text, title, terms)
            if sc <= 0:
                continue
            hits.append({
                "kind": "lib",
                "id": os.path.splitext(name)[0],
                "path": os.path.relpath(path, ROOT),
                "title": title or name,
                "folder": os.path.relpath(dirpath, LIB_DIR),
                "type": "库",
                "value": "立即可做",
                "score": sc + 2,  # 库是沉淀过的结论，略微加权
                "points": snippets(text, terms, limit=3),
            })
    return hits


def collect_src(terms):
    hits = []
    if not os.path.isdir(SRC_DIR):
        return hits
    for aid in sorted(os.listdir(SRC_DIR)):
        d = os.path.join(SRC_DIR, aid)
        if not os.path.isdir(d):
            continue
        total, points = 0, []
        for fn in ("talk.md", "frames.md", "pages.md"):
            p = os.path.join(d, fn)
            if not os.path.isfile(p):
                continue
            text = read_text(p)
            sc = sum(text.lower().count(t.lower()) for t in terms)
            if sc:
                total += sc
                points.extend(f"[{fn}] " + s for s in snippets(text, terms, limit=1))
        if total:
            hits.append({
                "kind": "src",
                "id": aid,
                "path": os.path.relpath(d, ROOT),
                "title": (points[0] if points else aid)[:80],
                "folder": "",
                "type": "素材",
                "value": "",
                "score": total,
                "points": points[:3],
            })
    return hits


def render(hits, terms, limit):
    lines = [f"# 检索：{' '.join(terms)}", ""]
    if DROPPED["n"]:
        lines.append(f"（已按反馈隐藏 {DROPPED['n']} 条判过「不用」的条目）")
        lines.append("")
    if not hits:
        lines.append("没有命中。换个词，或去掉 `--value` 限制；素材没搜是因为没加 `--all`。")
        return "\n".join(lines)
    cards = [h for h in hits if h["kind"] == "card"][:limit]
    libs = [h for h in hits if h["kind"] == "lib"][:limit]
    srcs = [h for h in hits if h["kind"] == "src"][:max(3, limit // 2)]

    if libs:
        lines.append("## 库（沉淀过的结论）")
        lines.append("")
        for h in libs:
            lines.append(f"- **{h['title']}** — `{h['path']}`（分 {h['score']}）")
            for p in h["points"]:
                lines.append(f"    - {p}")
        lines.append("")
    if cards:
        lines.append("## 条目（单条视频/图文的判断）")
        lines.append("")
        for h in cards:
            tag = f" ｜ {h['folder']}" if h["folder"] else ""
            val = f" ｜ 价值 {h['value']}" if h["value"] else ""
            st = f" ｜ {h['verdict']}" if h.get("verdict") else ""
            lines.append(f"- **{h['title']}** — `{h['path']}`{tag}{val}{st}（分 {h['score']}）")
            for p in h["points"]:
                lines.append(f"    - {p}")
        lines.append("")
    if srcs:
        lines.append("## 素材（原始台词/画面文字）")
        lines.append("")
        for h in srcs:
            lines.append(f"- `{h['path']}`（命中 {h['score']} 次）")
            for p in h["points"]:
                lines.append(f"    - {p}")
        lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="知识库按需检索")
    ap.add_argument("terms", nargs="+", help="关键词，可多个（空格分隔，任一命中即算）")
    ap.add_argument("--all", action="store_true", help="连素材一起搜（talk.md/frames.md/pages.md）")
    ap.add_argument("--value", default="", help="只保留含该价值档的条目，如 立即可做")
    ap.add_argument("--limit", type=int, default=8, help="每类最多显示几条（默认 8）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--quiet", action="store_true", help="只输出计数")
    args = ap.parse_args()

    terms = [t for t in args.terms if t.strip()]
    DROPPED["n"] = 0
    hits = collect_cards(terms) + collect_lib(terms)
    if args.all:
        hits += collect_src(terms)
    if args.value:
        hits = [h for h in hits if args.value in (h.get("value") or "") or h["kind"] == "lib"]

    hits.sort(key=lambda h: (-h["score"], -VALUE_RANK.get(h.get("value") or "", 0), h["kind"]))

    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0
    if args.quiet:
        n_card = sum(1 for h in hits if h["kind"] == "card")
        n_lib = sum(1 for h in hits if h["kind"] == "lib")
        n_src = sum(1 for h in hits if h["kind"] == "src")
        print(f"条目 {n_card} / 库 {n_lib} / 素材 {n_src}")
        return 0

    print(render(hits, terms, args.limit))
    return 0 if hits else 3


if __name__ == "__main__":
    sys.exit(main())
