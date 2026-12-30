# -*- coding: utf-8 -*-
"""把 简报/YYYY-MM-DD.md 渲染成一张报纸版式的 PNG。

用法：python -X utf8 temp/brief_img.py [YYYY-MM-DD]
产物：简报/YYYY-MM-DD.png（同目录，和 md 并列）
"""
import html as H
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "简报"

FONT_STACK = '"Source Han Serif SC","Noto Serif CJK SC","SimSun",serif'
SANS = '"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif'


def clean(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s or "")
    s = s.replace("**", "").replace("`", "")
    s = re.sub("[\U0001F300-\U0001FAFF\u2728\u2764\u2705\u2b50\ufe0f]", "", s)
    s = re.sub(r"\s*→\s*卡片\s*$", "", s)
    return re.sub(r"[ \t]+", " ", s).strip()


def parse(md: str):
    date = ""
    m = re.search(r"# 每日简报\s*·\s*(\d{4}-\d{2}-\d{2})", md)
    if m:
        date = m.group(1)
    # 头条
    heads = []
    hm = re.search(r"## 头条(.*?)(?:\n## |\Z)", md, re.S)
    if hm:
        body = hm.group(1)
        for chunk in re.split(r"\n###\s+", body)[1:]:
            lines = [l.strip() for l in chunk.strip().splitlines() if l.strip()]
            if not lines:
                continue
            title = clean(re.sub(r"^\d+\.\s*", "", lines[0]))
            story = {"title": title, "what": "", "learn": "", "act": "", "id": ""}
            for ln in lines[1:]:
                # 三段式（2026-12-07 起）：视频讲了什么 / 我能学到什么 / 怎么收获。
                # 旧简报仍是「是什么 / 为何跟你有关 / 建议」，按标签关键词兼容，别让老 md 出空图。
                c = re.search(r"条目/(\d+)\.md", ln)
                if c:
                    story["id"] = c.group(1)
                if not ln.startswith("- **") or ln.count("**") < 2:
                    continue
                lab, val = ln.split("**", 2)[1], ln.split("**", 2)[2]
                val = clean(val.lstrip("：: ").strip())
                if any(k in lab for k in ("视频讲了什么", "讲了什么", "是什么", "内容")):
                    story["what"] = val
                elif any(k in lab for k in ("我能学到什么", "学到什么", "可复用")):
                    story["learn"] = val
                elif any(k in lab for k in ("怎么收获", "收获", "建议", "动作")):
                    story["act"] = val
            heads.append(story)
    # 库存
    inv = []
    im = re.search(r"## 库存变动(.*?)(?:\n## |\Z)", md, re.S)
    if im:
        for ln in im.group(1).splitlines():
            ln = ln.strip()
            if ln.startswith("- "):
                inv.append(clean(ln[2:]))
    # 等你表态
    pend = []
    pm = re.search(r"## 等你表态(.*?)(?:\n## |\Z)", md, re.S)
    if pm:
        for ln in pm.group(1).splitlines():
            ln = ln.strip()
            if ln.startswith("- [ ]"):
                t = clean(re.sub(r"\s+→.*$", "", ln[5:]))
                if len(t) > 46:
                    t = t[:46] + "…"
                pend.append(t)
    # 待处理：md 里只写"有几条"，具体条目去 待处理.md 的「当前」拿
    dm = re.search(r"## 待处理(.*?)(?:\n## |\Z)", md, re.S)
    todo = []
    if dm:
        for ln in dm.group(1).splitlines():
            ln = ln.strip()
            if ln.startswith("- "):
                todo.append(clean(ln[2:]))
    if not todo:
        tp = ROOT / "待处理.md"
        if tp.exists():
            t = tp.read_text(encoding="utf-8")
            cm = re.search(r"## 当前(.*?)(?:\n## |\Z)", t, re.S)
            if cm:
                for ln in cm.group(1).splitlines():
                    ln = ln.strip()
                    if ln.startswith("- "):
                        x = clean(ln[2:])
                        if len(x) > 60:
                            x = x[:60] + "…"
                        todo.append(x)
    return date, heads, inv, pend, todo


def stat_cells(inv):
    """从库存条目里抽四个大数字。"""
    txt = " ".join(inv)
    def grab(pat, default="—"):
        m = re.search(pat, txt)
        return m.group(1) if m else default
    return [
        ("今日采集", grab(r"新增素材[：:]\s*(\d+)"), "条"),
        ("新写卡片", grab(r"新写卡片[：:]\s*(\d+)"), "张"),
        ("全库卡片", grab(r"全库卡片[：:]\s*(\d+)"), "张"),
        ("待你表态", grab(r"待你表态[：:]\s*(\d+)"), "张"),
    ]


def esc(s):
    return H.escape(s or "")


def build(date, heads, inv, pend, todo, page_no=1, page_total=1, start_idx=0, total_heads=0):
    cells = stat_cells(inv)
    # 报头副标题的「今日新增卡」要用库存里的真实卡片数，不能拿头条条数顶
    # （2026-12-04：4 张新卡、3 条头条时印成「今日新增卡 3 张」，与下方数字格自相矛盾）
    cards = next((v for k, v, _ in cells if k == "新写卡片"), None) or len(heads)
    total_heads = total_heads or len(heads)
    # 一页放不下就出第二页（2026-12-07 用户要求：当天所有新增都要报道，版面不够就加页）
    page_suffix = f"　·　第 {page_no} 页 / 共 {page_total} 页" if page_total > 1 else ""
    cell_html = "".join(
        f'<div class="cell"><div class="k">{esc(k)}</div><div class="v">{esc(v)}<span>{esc(u)}</span></div></div>'
        for k, v, u in cells
    )
    stories = []
    for i, s in enumerate(heads):
        card = f'<div class="card-id">卡片 {esc(s["id"])}</div>' if s["id"] else ""
        # 三段各自独立：旧简报只有 what/act，缺的那段直接不渲染，别印出空小标题
        blocks = []
        if s["what"]:
            blocks.append(f'<p class="tag">视频讲了什么</p>\n          <p class="what">{esc(s["what"])}</p>')
        if s["learn"]:
            blocks.append(f'<p class="tag">我能学到什么</p>\n          <p>{esc(s["learn"])}</p>')
        if s["act"]:
            blocks.append(f'<p class="tag">怎么收获</p>\n          <p>{esc(s["act"])}</p>')
        sep = "\n          "
        solo = " solo" if len(heads) == 1 else ""
        stories.append(f"""
        <article class="story{' lead' if i == 0 and page_no == 1 else ''}{solo}">
          <div class="kicker"><span>第 {start_idx + i + 1} 条</span>{card}</div>
          <h2>{esc(s['title'])}</h2>
          {sep.join(blocks)}
        </article>""")
    inv_html = "".join(f"<li>{esc(x)}</li>" for x in inv[:6]) or "<li>—</li>"
    pend_html = "".join(f"<li>{esc(x)}</li>" for x in pend) or "<li>今天没有待表态的事。</li>"
    todo_html = "".join(f"<li>{esc(x)}</li>" for x in todo) or "<li>无。</li>"
    # 底栏只印在最后一页，前几页纯放头条
    fold_html = ""
    if page_no == page_total:
        fold_html = (f'<div class="fold">\n'
                     f'    <div class="box"><h3>库存与计分</h3><ul>{inv_html}</ul></div>\n'
                     f'    <div class="box"><h3>等你表态</h3><ul>{pend_html}</ul></div>\n'
                     f'    <div class="box"><h3>待处理</h3><ul>{todo_html}</ul></div>\n'
                     f'  </div>')
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; background:#f4f1ea; font-family:{FONT_STACK}; color:#1c1a17; }}
  .paper {{ width:1400px; margin:0 auto; padding:44px 52px 36px; background:#fbf9f4;
            box-shadow:0 1px 0 rgba(0,0,0,.04); }}
  .topline {{ display:flex; justify-content:space-between; align-items:baseline;
             font-family:{SANS}; font-size:12px; letter-spacing:.22em; color:#6b6459;
             border-bottom:1px solid #1c1a17; padding-bottom:8px; }}
  .masthead {{ text-align:center; padding:18px 0 10px; border-bottom:3px double #1c1a17; }}
  .masthead h1 {{ margin:0; font-size:76px; letter-spacing:.06em; font-weight:700; }}
  .masthead .en {{ font-family:{SANS}; font-size:11px; letter-spacing:.55em; color:#6b6459; margin-top:6px; }}
  .masthead .sub {{ font-family:{SANS}; font-size:13px; color:#4a443b; margin-top:10px; letter-spacing:.08em; }}
  .stats {{ display:flex; border-bottom:1px solid #1c1a17; }}
  .cell {{ flex:1; padding:14px 0; text-align:center; border-right:1px solid #cdc6b8; }}
  .cell:last-child {{ border-right:0; }}
  .cell .k {{ font-family:{SANS}; font-size:11px; letter-spacing:.3em; color:#6b6459; }}
  .cell .v {{ font-size:38px; font-weight:700; line-height:1.15; margin-top:2px; }}
  .cell .v span {{ font-size:14px; font-weight:400; margin-left:4px; color:#4a443b; }}
  .grid {{ display:grid; grid-template-columns:1.04fr 1fr 1fr; gap:0; }}
  .story {{ padding:22px 24px 8px; border-right:1px solid #cdc6b8; }}
  .story:last-child {{ border-right:0; padding-right:0; }}
  .story:first-child {{ padding-left:0; }}
  /* 本页只有一条时不要挤在半栏里：整版两栏流式排版，标题跨栏 */
  .story.solo {{ column-count:2; column-gap:48px; border-right:0; padding-right:0; }}
  .story.solo h2, .story.solo .kicker {{ column-span:all; }}
  .story.solo p.tag {{ break-after:avoid; }}
  .kicker {{ display:flex; justify-content:space-between; align-items:baseline;
            font-family:{SANS}; font-size:10.5px; letter-spacing:.28em; color:#8a2c1f;
            text-transform:uppercase; }}
  .story h2 {{ font-size:24px; line-height:1.34; margin:10px 0 12px; font-weight:700; }}
  .story.lead h2 {{ font-size:30px; }}
  .what {{ font-size:15.5px; line-height:1.72; color:#2a261f; }}
  .tag {{ font-family:{SANS}; font-size:10.5px; letter-spacing:.3em; color:#8a2c1f; margin:14px 0 2px; }}
  .story p {{ margin:6px 0; }}
  .story p:not(.what):not(.tag) {{ font-size:14.5px; line-height:1.68; color:#3a352c; }}
  .card-id {{ letter-spacing:.08em; color:#6b6459; }}
  .fold {{ display:grid; grid-template-columns:1fr 1fr 1fr; border-top:1px solid #1c1a17; margin-top:14px; }}
  .box {{ padding:16px 24px 6px; border-right:1px solid #cdc6b8; }}
  .box:last-child {{ border-right:0; padding-right:0; }}
  .box:first-child {{ padding-left:0; }}
  .box h3 {{ margin:0 0 8px; font-family:{SANS}; font-size:12px; letter-spacing:.3em; color:#8a2c1f; font-weight:600; }}
  .box ul {{ margin:0; padding-left:16px; }}
  .box li {{ font-size:13.5px; line-height:1.65; color:#3a352c; margin:3px 0; }}
  .foot {{ margin-top:18px; border-top:3px double #1c1a17; padding-top:10px;
           display:flex; justify-content:space-between; font-family:{SANS}; font-size:11px;
           letter-spacing:.16em; color:#6b6459; }}
</style></head>
<body><div class="paper">
  <div class="topline"><span>收藏夹知识库 · 每日简报</span><span>第 {date} 期</span></div>
  <div class="masthead">
    <h1>收藏夹日报</h1>
    <div class="en">DOUYIN FAVORITES DAILY</div>
    <div class="sub">{date}　今日新增卡 {cards} 张　·　头条 {total_heads} 条{page_suffix}　·　数据截至 {date} 08:30</div>
  </div>
  <div class="stats">{cell_html}</div>
  <div class="grid" style="grid-template-columns:repeat({max(1, len(heads))},1fr)">{''.join(stories)}</div>
  {fold_html}
  <div class="foot"><span>数据源：简报/{date}.md · 状态.json · 反馈.json</span><span>由 简报.py + temp/brief_img.py 生成</span></div>
</div></body></html>"""


def main():
    day = sys.argv[1] if len(sys.argv) > 1 else None
    if not day:
        mds = sorted(BRIEF.glob("20*.md"), key=lambda p: p.name)
        if not mds:
            sys.exit("简报目录里没有 md")
        day = mds[-1].stem
    md_path = BRIEF / f"{day}.md"
    md = md_path.read_text(encoding="utf-8")
    date, heads, inv, pend, todo = parse(md)
    date = date or day
    # 每页最多放几条头条：默认 3（三栏各一条长文刚好一版）；一页装不下自动续页，
    # 生成 简报/<date>.png、简报/<date>-p2.png、-p3.png…（2026-12-07 用户要求：当天新增全都要报道）
    per = max(1, int(os.environ.get("BRIEF_PER_PAGE", "3")))
    chunks = [heads[i:i + per] for i in range(0, len(heads), per)] or [[]]
    outs = []
    from playwright.sync_api import sync_playwright
    scale = int(os.environ.get("BRIEF_SCALE", "4"))
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        for idx, chunk in enumerate(chunks):
            page_no = idx + 1
            out = BRIEF / (f"{day}.png" if page_no == 1 else f"{day}-p{page_no}.png")
            tmp = BRIEF / f"_tmp_{day}_{page_no}.html"
            tmp.write_text(
                build(date, chunk, inv, pend, todo, page_no, len(chunks), idx * per, len(heads)),
                encoding="utf-8")
            pg = b.new_page(viewport={"width": 1400, "height": 1200}, device_scale_factor=scale)
            pg.goto(tmp.as_uri())
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(out), full_page=True)
            pg.close()
            tmp.unlink(missing_ok=True)
            outs.append(out)
        b.close()
    for out in outs:
        try:
            from PIL import Image
            w, h = Image.open(out).size
            kb = out.stat().st_size // 1024
            print(f"[ok] {out}  {w}x{h}px  {kb} KB  (scale={scale})")
        except Exception:
            print(f"[ok] {out}")
    if len(outs) > 1:
        print(f"[info] 共 {len(outs)} 页：头条 {len(heads)} 条，每页 {per} 条")


if __name__ == "__main__":
    main()
