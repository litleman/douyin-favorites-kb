"""把一条素材压成写卡片用的速览，供模型读后写 条目/<id>.md。

用法：
  python 速览.py --id 7668907787153313060
  python 速览.py --limit 5          # 按 ids_all.txt 顺序，取还没有卡片的
  python 速览.py --pending          # 只列还没卡片的 id 清单
"""
import argparse
import json
import os
import re
import sys

W = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(W, "素材")
CARD = os.path.join(W, "条目")
IDS = os.path.join(W, "ids_all.txt")
FAV = os.path.join(os.path.dirname(W), "视频分段取帧", "收藏夹")


def load_folders():
    m = {}
    try:
        for name in os.listdir(FAV):
            p = os.path.join(FAV, name, "items.json")
            if not os.path.isfile(p):
                continue
            j = json.load(open(p, encoding="utf-8"))
            for it in j.get("items", []):
                m[str(it.get("aweme_id"))] = {
                    "folder": j.get("folder") or name,
                    "desc": it.get("desc") or "",
                    "duration": float(it.get("duration") or 0),
                    "author": it.get("author") or "",
                }
    except FileNotFoundError:
        pass
    return m


def clip(s, n):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n] + "…"


def talk_lines(path, limit=70):
    out, seen = [], set()
    if not os.path.isfile(path):
        return out
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line.startswith("- `"):
            continue
        m = re.match(r"- `([^`]+)`\s*(.*)", line)
        if not m:
            continue
        t, text = m.group(1), m.group(2).strip()
        key = re.sub(r"[^\w]", "", text)[:20]
        if not text or key in seen:
            continue
        seen.add(key)
        out.append(f"[{t}] {clip(text, 160)}")
        if len(out) >= limit:
            break
    return out


def frame_lines(path, limit=45):
    """frames.md 里只有 OCR 出来的行，挑信息量大的。"""
    out, seen = [], set()
    if not os.path.isfile(path):
        return out
    cur = ""
    for line in open(path, encoding="utf-8"):
        line = line.rstrip()
        if line.startswith("## "):
            cur = line[3:].strip()
            continue
        s = line.strip("- ").strip()
        if len(s) < 6:
            continue
        key = re.sub(r"[^\w]", "", s)[:18]
        if key in seen:
            continue
        seen.add(key)
        out.append(f"[{cur}] {clip(s, 140)}")
        if len(out) >= limit:
            break
    return out


def digest(aid, folders):
    d = os.path.join(SRC, aid)
    meta = {}
    mp = os.path.join(d, "meta.json")
    if os.path.isfile(mp):
        try:
            meta = json.load(open(mp, encoding="utf-8"))
        except Exception:
            meta = {}
    info = folders.get(aid, {})
    print("=" * 70)
    print(f"ID={aid}  夹={info.get('folder','?')}  时长大致={info.get('duration',0):.0f}s  作者={clip(info.get('author',''), 20)}")
    print(f"标题={clip(info.get('desc',''), 200)}")
    if meta:
        print(f"meta={ {k: meta[k] for k in meta if k in ('kind','frames','duration','images','empty_pages')} }")
    tl = talk_lines(os.path.join(d, "talk.md"))
    fl = frame_lines(os.path.join(d, "frames.md"))
    pg = os.path.join(d, "pages.md")
    print(f"--- 台词 {len(tl)} 条 ---")
    for x in tl:
        print(x)
    if fl:
        print(f"--- 画面 OCR {len(fl)} 行 ---")
        for x in fl:
            print(x)
    if os.path.isfile(pg):
        print("--- 图文 pages.md 前 40 行 ---")
        for i, line in enumerate(open(pg, encoding="utf-8")):
            if i >= 40:
                break
            print(clip(line, 160))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", action="append")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pending", action="store_true")
    a = ap.parse_args()

    order = [x.strip() for x in open(IDS, encoding="utf-8") if x.strip()] if os.path.isfile(IDS) else []
    have = {d for d in os.listdir(SRC) if os.path.isdir(os.path.join(SRC, d))} if os.path.isdir(SRC) else set()
    carded = {os.path.splitext(f)[0] for f in os.listdir(CARD)} if os.path.isdir(CARD) else set()

    if a.pending:
        todo = [x for x in order if x in have and x not in carded]
        print("\n".join(todo))
        print(f"# pending={len(todo)} have={len(have)} carded={len(carded)}", file=sys.stderr)
        return

    folders = load_folders()
    ids = a.id or [x for x in order if x in have and x not in carded][: a.limit or 1]
    for aid in ids:
        digest(aid, folders)


if __name__ == "__main__":
    main()
