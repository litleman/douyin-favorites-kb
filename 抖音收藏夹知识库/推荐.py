# -*- coding: utf-8 -*-
"""今日推荐：三条件闸门 + 双池各捞 2 条。

三条件（用户 2026-12-02 指定，缺一条就沉淀下去）：
  ① 我推荐          → priority 分（公式见 ranking.py，与简报头条同一套）
  ② 确认 DSH 缺这个状态 → `已具备.json` 里的 dsh：缺 / 已有 / 无关
  ③ 做好后能经常用到 → `已具备.json` 里的 reuse：高 / 中 / 低

②③ 有意不交给脚本猜：脚本只读 `已具备.json` 里的人工判定（谁判的、什么时候判的都写在里面）。
没判过的条目不进推荐——宁缺毋滥，会在输出里单列「还没判 N 条」，不假装它够格。

两个池（都来自同一份 `反馈.json`，不另建清单）：
  沉淀池 = verdict 为「沉淀」的条目，按 priority 倒序；
           这类当初被沉下去，现在条件可能变了，所以每天捞最推荐的 2 条回来看一眼。
  正常池 = 未表态 / 收藏待用，**先按采集日期倒序，同一天内再按 priority 倒序**
           （用户要求：先时间排序，再做推荐性排序）。

用法：
  python -X utf8 推荐.py            # 打印
  python -X utf8 推荐.py --write    # 额外写 推荐/YYYY-MM-DD.md
  python -X utf8 推荐.py --json     # 结构化输出（给下游/驾驶舱）
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import ranking  # noqa: E402
from ranking import card_date, card_folder, card_level, priority  # noqa: E402

CARD = os.path.join(HERE, "条目")
FB = os.path.join(HERE, "反馈.json")
PRE = os.path.join(HERE, "预筛.json")
GATES = os.path.join(HERE, "已具备.json")
HIST = os.path.join(HERE, "推荐历史.json")
OUT = os.path.join(HERE, "推荐")

MIN_SCORE = 6      # ① 达不到这条线的不算「我推荐」
TOP_N = 2          # 每个池每天捞几条
RECO_COOLDOWN_DAYS = 7  # 推过的 7 天内不再推（否则每天都是同两条）
RECO_PENALTY = 10       # 冷却中扣多少分；池子不够时会自然让位回高分老条目

SEDIMENT = "沉淀"
HIDDEN = ("用", "不用", SEDIMENT)  # 「用」＝已做，「不用」＝判过没用，两者都不进推荐
REUSE_BONUS = {"高": 2, "中": 1, "低": 0}  # ③ 复用度进排序分：越常用越靠前


# ---------- 读盘 ----------

def _load(path: str, default):
    # 带 BOM 的写法（PowerShell 5.1 的 Out-File -Encoding UTF8 就会加）必须容忍：
    # 否则 json 解析失败会静默退化成 {}，冷却与三条件判定全部失效而看不出来（AGENTS.md 第 2 条同类坑）。
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def feedback() -> dict:
    return _load(FB, {})


def prescreen() -> dict:
    """id -> 五维分。读 `预筛分.json`（跨轮累积）；`PRE` 被指到别处时（测试夹具）读那一个。"""
    if os.path.abspath(PRE) == os.path.abspath(ranking.PRE_JSON):
        return ranking.load_pre()
    return ranking.load_pre(PRE)


def gates() -> dict:
    """id -> {dsh, reuse, why, checked}；三个说明键（`_` 开头）自动跳过。"""
    j = _load(GATES, {})
    return {k: v for k, v in j.items() if not k.startswith("_") and isinstance(v, dict)}


def cards() -> list[str]:
    try:
        return sorted(n[:-3] for n in os.listdir(CARD)
                      if n.endswith(".md") and not n.startswith("_"))
    except OSError:
        return []


def history() -> dict:
    """推荐历史：id -> {last, count}。用来避免每天推同两条。"""
    j = _load(HIST, {})
    return {k: v for k, v in j.items() if not k.startswith("_") and isinstance(v, dict)}


def reco_left(aid: str, hist: dict, today: dt.date) -> int:
    """距上次被推荐还有几天冷却（0 = 没推过、已过期，或就是今天推的）。

    同一天不罚分：`推荐.py --write` 会先把今天的推荐写进历史，随后 `简报.py` 再算一遍，
    若当天也算冷却，统计文件里就会出现「−冷却 10＝推荐分 0」这种自相矛盾的数。
    """
    last = str((hist.get(aid) or {}).get("last") or "")[:10]
    try:
        d = dt.date.fromisoformat(last)
    except ValueError:
        return 0
    if d >= today:
        return 0
    return max(0, RECO_COOLDOWN_DAYS - (today - d).days)


def card_title(aid: str) -> str:
    """卡片第一行 `# 标题`；没有就退 id。"""
    try:
        with open(os.path.join(CARD, aid + ".md"), encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith("# "):
                    return ln[2:].strip()
    except OSError:
        pass
    return aid


# ---------- 闸门与排序 ----------

def verdict_of(aid: str, fb: dict) -> str:
    return ((fb.get(aid) or {}).get("verdict") or "").strip()


def gate_state(aid: str, fb: dict, pre: dict, gt: dict,
               hist: dict, today: dt.date) -> dict:
    """算一条的三条件结论：pass / fail，卡在哪一条，以及排序分 rank。"""
    score, left, lvl = priority(aid, fb, pre)
    g = gt.get(aid) or {}
    dsh = (g.get("dsh") or "").strip()
    reuse = (g.get("reuse") or "").strip()
    bonus = REUSE_BONUS.get(reuse, 0)
    rleft = reco_left(aid, hist, today)
    rank_score = score + bonus - (RECO_PENALTY if rleft > 0 else 0)
    reasons = []
    if score < MIN_SCORE:
        reasons.append(f"①推荐分 {score} < {MIN_SCORE}")
    if not dsh:
        reasons.append("②DSH 现状未判")
    elif dsh != "缺":
        reasons.append(f"②DSH {dsh}")
    if not reuse:
        reasons.append("③复用度未判")
    elif reuse == "低":
        reasons.append("③复用度低")
    return {
        "id": aid,
        "score": score,
        "rank": rank_score,
        "bonus": bonus,
        "reco_left": rleft,
        "cooldown": left,
        "level": lvl,
        "date": (card_date(aid) or dt.date.min).isoformat(),
        "folder": card_folder(aid),
        "title": card_title(aid),
        "verdict": verdict_of(aid, fb),
        "dsh": dsh,
        "reuse": reuse,
        "why": (g.get("why") or "").strip(),
        "checked": (g.get("checked") or "").strip(),
        "pass": not reasons,
        "reasons": reasons,
    }


def rank(date: dt.date | None = None) -> dict:
    """返回 {'sediment': [...], 'normal': [...], 'blocked': [...], 'unjudged': [...]}。"""
    date = date or dt.date.today()
    fb, pre, gt, hist = feedback(), prescreen(), gates(), history()
    rows = [gate_state(a, fb, pre, gt, hist, date) for a in cards()]

    sediment = [r for r in rows if r["verdict"] == SEDIMENT]
    normal = [r for r in rows if r["verdict"] not in HIDDEN]

    # 沉淀池：推荐性排序（同分时新的在前）
    sediment.sort(key=lambda r: (r["rank"], r["date"]), reverse=True)
    # 正常池：先时间排序，同一天内再按推荐性排序（用户 2026-12-02 指定）
    normal.sort(key=lambda r: (r["date"], r["rank"]), reverse=True)

    sed_pass = [r for r in sediment if r["pass"]]
    nor_pass = [r for r in normal if r["pass"]]
    # 冷却中的优先让位：先取 7 天内没推过的；不够 2 条才拿冷却中的补，并在行内标「冷却中重推」。
    # 只靠扣分不够——正常池是时间优先，同一个日期桶里扣完分还是那几条，于是每天都推同两条。
    def pick(rows: list[dict]) -> list[dict]:
        fresh = [r for r in rows if r["reco_left"] == 0]
        stale = [r for r in rows if r["reco_left"] > 0]
        out = (fresh + stale)[:TOP_N]
        for r in out:
            r["topup"] = r["reco_left"] > 0
        return out

    blocked = [r for r in rows if not r["pass"] and r["dsh"] and r["dsh"] != "缺"]
    unjudged = [r for r in rows if not r["pass"] and not r["dsh"] and r["verdict"] not in HIDDEN]
    return {
        "sediment": pick(sed_pass),
        "sediment_total": len(sediment),
        "normal": pick(nor_pass),
        "normal_total": len(normal),
        "blocked": blocked,
        "unjudged": unjudged,
        "sediment_pool_head": sediment[:12],
        "normal_pool_head": normal[:12],
    }


# ---------- 渲染 ----------

def _flat(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"


def _one(r: dict, i: int, pool: str, fb: dict) -> list[str]:
    tag = f"priority {r['score']}"
    if r["bonus"] or r["reco_left"]:
        tag += f"＋复用 {r['bonus']}"
        if r["reco_left"]:
            tag += f"−冷却 {RECO_PENALTY}"
        tag += f"＝推荐分 {r['rank']}"
    if r["level"]:
        tag += f"｜证据 {r['level']}"
    tag += f"｜DSH {r['dsh'] or '未判'}｜复用 {r['reuse'] or '未判'}"
    L = [f"{i}. **{_flat(r['title'], 56)}**｜`{r['id']}`｜［{r['folder'] or '?'}］｜{r['date']}｜{tag}"]
    if pool == "sediment":
        note = ((fb.get(r["id"]) or {}).get("note") or "").strip()
        L.append(f"   - 当初为什么沉下去：{note or '（反馈.json 没写原因）'}")
        if r["why"]:
            L.append(f"   - 现在为什么值得再看：{r['why']}")
    elif r["why"]:
        L.append(f"   - 为什么值得做：{r['why']}")
    if r.get("topup"):
        L.append(f"   - 冷却中还推：池里合格条目不够 {TOP_N} 条，这条 {r['reco_left']} 天后才会「解冻」")
    L.append(f"   - [卡片](条目/{r['id']}.md)")
    return L


def section(date: dt.date | None = None) -> str:
    """生成「## 今日推荐」一节（简报统计与 推荐/<日期>.md 共用）。"""
    date = date or dt.date.today()
    fb = feedback()
    rk = rank(date)
    L = [f"## 今日推荐（三条件闸门）\n"]
    L.append("> 三条件：① 我推荐（priority ≥ %d）② 确认 DSH 缺这个状态 ③ 做好后能经常用到｜"
             "②③ 读 `已具备.json` 的人工判定，脚本不猜" % MIN_SCORE)
    L.append("> 排序：正常池**先按采集日期倒序、同一天内按推荐分倒序**；沉淀池按推荐分倒序\n")
    L.append("> 推荐分 = priority ＋ 复用加权（高 +2／中 +1）− 冷却 %d（%d 天内推过就扣）\n"
             % (RECO_PENALTY, RECO_COOLDOWN_DAYS))
    L.append("> 冷却中的先让位：池里还有没推过的合格条目时，轮不到它；不够 %d 条才补，并在行内标「冷却中还推」。\n" % TOP_N)

    for pool, key, name in (("sediment", "sediment_total", "沉淀池"),
                            ("normal", "normal_total", "正常池")):
        L.append(f"### {name} · 最推荐 {len(rk[pool])} 条（池内 {rk[key]} 条）\n")
        if rk[pool]:
            for i, r in enumerate(rk[pool], 1):
                L.extend(_one(r, i, pool, fb))
        else:
            L.append("（这个池今天没有过闸门的条目；原因见下面两节，不是没东西可推。）")
        L.append("")

    if rk["blocked"]:
        L.append(f"### 三条件不过、该沉下去（{len(rk['blocked'])} 条）\n")
        for r in rk["blocked"][:12]:
            L.append(f"- `{r['id']}`｜{_flat(r['title'], 40)}｜差在：{'；'.join(r['reasons'])}"
                     f"｜[卡片](条目/{r['id']}.md)")
        if len(rk["blocked"]) > 12:
            L.append(f"- ……其余 {len(rk['blocked']) - 12} 条见 `推荐.py --json`")
        L.append("")

    if rk["unjudged"]:
        L.append(f"### 还没判 ②③ 的（{len(rk['unjudged'])} 条，不会进推荐）\n")
        L.append("> 想让它有机会进推荐：在 `已具备.json` 里补 `{\"dsh\": \"缺\", \"reuse\": \"高\", \"why\": \"…\"}`。\n")
        for r in rk["unjudged"][:8]:
            L.append(f"- `{r['id']}`｜{r['date']}｜{_flat(r['title'], 40)}｜priority {r['score']}")
        if len(rk["unjudged"]) > 8:
            L.append(f"- ……按时间倒序还有 {len(rk['unjudged']) - 8} 条")
        L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="")
    ap.add_argument("--write", action="store_true", help="写 推荐/YYYY-MM-DD.md")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    date = dt.date.fromisoformat(a.date) if a.date else dt.date.today()

    if a.json:
        rk = rank(date)
        slim = {k: (v if not isinstance(v, list) else
                    [{kk: rr[kk] for kk in ("id", "title", "score", "level", "date", "dsh", "reuse")}
                     for rr in v])
                for k, v in rk.items()}
        print(json.dumps(slim, ensure_ascii=False, indent=2))
        return 0

    text = section(date)
    if a.write:
        os.makedirs(OUT, exist_ok=True)
        p = os.path.join(OUT, f"{date:%Y-%m-%d}.md")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"# 今日推荐 · {date:%Y-%m-%d}\n\n" + text.replace("## 今日推荐（三条件闸门）\n", "", 1).lstrip())
        print(f"[ok] {p}")
        _save_history(date, rank(date))   # 只有真写出去才算「推荐过」，避免只预览就进冷却
    print(text)
    return 0


def _save_history(date: dt.date, rk: dict) -> None:
    """把今天推出的 id 记进 推荐历史.json（last/count），下次按冷却转下一位。"""
    j = _load(HIST, {})
    if not isinstance(j, dict):
        j = {}
    for r in list(rk["sediment"]) + list(rk["normal"]):
        prev = j.get(r["id"]) if isinstance(j.get(r["id"]), dict) else {}
        same_day = str(prev.get("last") or "")[:10] == date.isoformat()
        j[r["id"]] = {"last": date.isoformat(),
                      "count": int(prev.get("count") or 0) + (0 if same_day else 1)}
    j["_说明"] = "id -> {last, count}：最近一次被推荐进简报/推荐.md 的日期与累计次数。冷却 %d 天内不重复推。" % RECO_COOLDOWN_DAYS
    j["_作用"] = "推荐.py 读这张表算冷却；只有 --write 真写出文件时才更新，单跑预览不会污染。"
    tmp = HIST + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(j, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, HIST)
    print(f"[ok] 推荐历史更新 {len(rk['sediment']) + len(rk['normal'])} 条")


if __name__ == "__main__":
    sys.exit(main())
