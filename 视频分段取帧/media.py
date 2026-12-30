"""抖音图文作品（相册）抓取：逐页下载 + 逐页 OCR。

图文作品的 aweme 里 `media_type == 2`、`images[]` 非空、`video.duration == 0`。
视频类条目不要走这里。
"""
from __future__ import annotations

import io
import logging
import os
import re
import warnings

import requests

os.environ.setdefault("GLOG_minloglevel", "3")
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")
PAGE_REFERER = "https://www.douyin.com/"
OCR_WIDTH = 1080          # 缩到这个宽度再识别：2160 宽要 49 秒/页，1080 只要 1.6 秒
_DET_JS = """async (id) => {
  const u = `https://www-hj.douyin.com/aweme/v1/web/aweme/detail/?aweme_id=${id}&aid=6383&device_platform=webapp`;
  const r = await fetch(u, { credentials: 'include' });
  // 抖音风控会返回纯文本 "Blocked by ..."，直接 r.json() 会抛
  // SyntaxError: Unexpected token 'B' —— 必须先取文本再试解析
  const raw = await r.text();
  let j;
  try { j = JSON.parse(raw); }
  catch (e) { return {ok: false, blocked: true, status: r.status, raw: raw.slice(0, 200)}; }
  const d = j.aweme_detail || {};
  const imgs = d.images || [];
  return {
    ok: r.status === 200 && j.status_code === 0,
    desc: d.desc || '',
    media_type: d.media_type,
    images: imgs.map(im => (im.url_list || [])[0]).filter(Boolean),
    cover: (d.video && d.video.cover && (d.video.cover.url_list || [])[0]) || null,
    duration: (d.video && d.video.duration) || 0,
    author: (d.author && d.author.nickname) || '',
    stats: d.statistics ? {digg: d.statistics.digg_count, comment: d.statistics.comment_count}
                        : null,
  };
}"""

_ocr = None


def fetch_detail(page, aweme_id: str, retries: int = 4) -> dict:
    """在已登录页面里读 aweme detail。page 由调用方提供并负责关闭。

    抖音风控会间歇性返回纯文本 "Blocked by ..."（status 200 但不是 JSON），
    实测与条目无关、过几秒就恢复，所以这里退避重试而不是判这条失效。
    """
    import time
    delay = 5.0
    last = None
    for i in range(retries):
        try:
            r = page.evaluate(_DET_JS, aweme_id)
        except Exception as e:                      # 页面被导航掉等情况
            last = f"{type(e).__name__}: {str(e)[:160]}"
        else:
            if not r.get("blocked"):
                return r
            last = f"被风控拦下（HTTP {r.get('status')}）：{r.get('raw', '')[:120]}"
        if i < retries - 1:
            print(f"    [warn] detail 第 {i + 1} 次失败，{delay:.0f} 秒后重试——{last}")
            time.sleep(delay)
            delay *= 2
    raise RuntimeError(f"detail 连续 {retries} 次失败：{last}")


def _headers() -> dict:
    return {"User-Agent": UA, "Referer": PAGE_REFERER}


def download_pages(images: list[str], outdir: str, timeout: int = 60,
                   retries: int = 3) -> tuple[list[tuple[int, str]], list[int]]:
    """把每张图下载并转成 jpg，返回 [(页号, 路径)] 与缺页页号列表。

    图文作品的每一页都是内容的一部分，缺页＝内容缺失，不能静默跳过：每页重试
    3 次（间隔 2s/4s），仍失败就把页号记进 missing，由 pages.md 写明缺第几页
    （2026-12-05 起；此前失败只 print 一句然后 continue，page 编号还会跟着错位）。
    """
    import time

    from PIL import Image

    d = os.path.join(outdir, "pages")
    os.makedirs(d, exist_ok=True)
    got: list[tuple[int, str]] = []
    missing: list[int] = []
    for i, url in enumerate(images, 1):
        dst = os.path.join(d, f"page_{i:02d}.jpg")
        if os.path.exists(dst) and os.path.getsize(dst) > 1024:
            got.append((i, dst))
            continue
        ok = False
        for k in range(retries):
            try:
                r = requests.get(url, headers=_headers(), timeout=timeout)
            except Exception as e:  # noqa: BLE001 网络抖动也算可重试
                print(f"    [warn] 第 {i} 页第 {k + 1} 次请求异常：{e}")
            else:
                if r.status_code == 200 and len(r.content) >= 512:
                    im = Image.open(io.BytesIO(r.content)).convert("RGB")
                    im.save(dst, "JPEG", quality=88)
                    got.append((i, dst))
                    ok = True
                    break
                print(f"    [warn] 第 {i} 页第 {k + 1} 次下载失败：HTTP {r.status_code} {len(r.content)}B")
            if k < retries - 1:
                time.sleep(2 * (k + 1))
        if not ok:
            missing.append(i)
    return got, missing


# 抖音长文（media_type=43）的正文只在文章页 DOM 里：/note/<id> 会 302 到 /article/<id>，
# detail 接口的 desc 只有标题+话题。取"不含页脚/侧栏噪声的最长文本块"。
_ART_JS = """() => {
  const noise = ['京ICP备', '京公网安备', '用户服务协议', '隐私政策', '推荐视频', '下载客户端',
                 '网络谣言', '广告投放', '友情链接', '站点地图', '电子营业执照', '信息网络传播',
                 '广播电视节目制作', '增值电信业务', '网络文化经营', '互联网宗教', '违法和不良信息',
                 '全部评论', '留下你的精彩评论'];
  const bad = (t) => noise.some((k) => t.includes(k));
  const cands = [];
  document.querySelectorAll('div, article, section').forEach((el) => {
    const t = (el.innerText || '').trim();
    if (t.length < 120 || t.length > 40000) return;
    if (bad(t)) return;
    cands.push(t);
  });
  if (!cands.length) return '';
  cands.sort((a, b) => b.length - a.length);
  return cands[0];
}"""


def fetch_article(page, aweme_id: str, wait_ms: int = 6000) -> str:
    """打开 /article/<id>，取正文纯文本（失败返回空串，由调用方决定怎么记）。"""
    url = f"https://www.douyin.com/article/{aweme_id}"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(wait_ms)
        raw = page.evaluate(_ART_JS) or ""
    except Exception as e:  # noqa: BLE001 页面跳走/超时都不该让整条失败
        print(f"    [warn] 文章页取正文失败：{e}")
        return ""
    return _clean_article(raw)


_ART_UI = re.compile(r"^(关注|已关注|举报|发布时间[:：].*|阅读需要.*|发布.*|分享.*|\d+|\d{1,2}:\d{2})$")


def _clean_article(text: str) -> str:
    """去掉文章页里混进来的 UI 行（日期、关注按钮、阅读时长、点赞数）。"""
    out = []
    for line in (text or "").splitlines():
        s = line.strip()
        if not s:
            if out and out[-1] != "":
                out.append("")
            continue
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            continue
        if _ART_UI.match(s):
            continue
        out.append(s)
    return "\n".join(out).strip()


def _get_ocr():
    global _ocr
    if _ocr is None:
        logging.getLogger("paddlex").setLevel(logging.ERROR)
        warnings.filterwarnings("ignore")
        from paddleocr import PaddleOCR
        _ocr = PaddleOCR(lang="ch",
                         text_detection_model_name="PP-OCRv5_mobile_det",
                         text_recognition_model_name="PP-OCRv5_mobile_rec",
                         use_doc_orientation_classify=False,
                         use_doc_unwarping=False,
                         use_textline_orientation=False)
    return _ocr


def _clean_lines(pairs: list[tuple[str, float]], min_score: float = 0.5) -> list[str]:
    """去掉低分与噪声行。

    录屏画面里混着大量 UI 碎片（单个字母、光标旁边的半拉字），
    置信度低、长度 1 的行基本都不是内容，留着会淹没真正的文字。
    """
    out: list[str] = []
    for text, score in pairs:
        t = (text or "").strip()
        if not t or score < min_score:
            continue
        core = "".join(ch for ch in t if ch.isalnum())
        if len(core) < 2:  # 只剩一个字符的，几乎都是噪声
            continue
        if out and out[-1] == t:  # 同一帧里重复识别的同一行
            continue
        out.append(t)
    return out


def ocr_page(path: str, width: int = OCR_WIDTH) -> list[str]:
    """识别一页，返回按行排好的文字。"""
    from PIL import Image

    im = Image.open(path)
    if im.width > width:
        tmp = path + ".small.png"
        small = im.copy()
        small.thumbnail((width, width * 20), Image.LANCZOS)
        small.save(tmp)
        target = tmp
    else:
        target = path
    try:
        res = _get_ocr().predict(target)
        pairs: list[tuple[str, float]] = []
        for r in res:
            data = r.json.get("res", r.json) if hasattr(r, "json") else {}
            texts = data.get("rec_texts") or []
            scores = data.get("rec_scores") or []
            for i, t in enumerate(texts):
                s = float(scores[i]) if i < len(scores) else 1.0
                pairs.append((t, s))
        return _clean_lines(pairs)
    finally:
        if target != path and os.path.exists(target):
            os.remove(target)


def ocr_pages(paths: list[str]) -> list[tuple[int, list[str]]]:
    return [(i, ocr_page(p)) for i, p in enumerate(paths, 1)]


def write_pages_md(outdir: str, item: dict, info: dict, pages: list[tuple[int, list[str]]],
                   total: int | None = None, missing: list[int] | None = None,
                   body: str | None = None, kind: str = "图文") -> str:
    """把逐页 OCR 结果写成 pages.md（这是图文/长文条目的正文，取代 talk.md）。

    total/missing：作品一共几页、哪几页没拿到——写进头部，避免"少了几页"看起来像"只有这么多"。
    body：长文正文（detail 的 desc 只有标题+话题，正文要从文章页 DOM 取）。
    """
    total = len(pages) if total is None else total
    missing = missing or []
    lines = [f"# {_short(info.get('desc') or item.get('desc') or item.get('aweme_id'))}", ""]
    lines.append(f"- 作者：{info.get('author') or item.get('author') or '-'}")
    lines.append(f"- 类型：{kind}")
    lines.append(f"- 页数：{total}")
    if missing:
        lines.append(f"- 缺页：第 {'、'.join(str(x) for x in missing)} 页（下载重试 3 次仍失败）")
    if info.get("stats"):
        lines.append(f"- 点赞 {info['stats'].get('digg')} / 评论 {info['stats'].get('comment')}")
    desc = (info.get("desc") or item.get("desc") or "").strip()
    if desc:
        lines += ["", "## 作品正文", "", desc]
    if body and body.strip() and body.strip() != desc:
        lines += ["", "## 长文全文（页面 DOM）", "", body.strip()]
    if total:
        lines += ["", "## 逐页文字"]
        for i, texts in pages:
            lines += ["", f"### 第 {i} 页", ""]
            lines += texts if texts else ["（这一页没识别出文字）"]
    p = os.path.join(outdir, "pages.md")
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return p


def _short(desc: str, n: int = 60) -> str:
    first = (desc or "").strip().splitlines()
    t = first[0] if first else ""
    t = re.sub(r"#\S+", " ", t).strip()
    return (t[:n] if t else "（无标题）")


def grab(page, item: dict, outdir: str) -> dict:
    """抓一条图文/长文作品：detail + 全部页 + OCR + pages.md。"""
    aid = item.get("aweme_id") or ""
    os.makedirs(outdir, exist_ok=True)
    info = fetch_detail(page, aid)
    if not info.get("ok"):
        raise RuntimeError(f"detail 接口没返回（aweme_id={aid}）")
    desc = (info.get("desc") or "").strip()
    if not info.get("images"):
        # 两类没有 images 的作品：
        # ① 「纯文字图文」（media_type=43 的一种）：video 是一条静音 mp3，正文在 desc 里；
        # ② 抖音长文/文章（media_type=43，/note/<id> 会 302 到 /article/<id>）：desc 只有标题+话题，
        #    正文必须在文章页 DOM 里取——2026-12-05 实测 7715013707075796584 正文 600+ 字只在页面里。
        body = ""
        if (info.get("media_type") == 43) or len(desc) < 200:
            body = fetch_article(page, aid)
        if len(body) > max(len(desc) + 40, 200):
            with open(os.path.join(outdir, "正文.md"), "w", encoding="utf-8", newline="\n") as f:
                f.write(body + "\n")
            md = write_pages_md(outdir, item, info, [], total=0, body=body, kind="长文")
            return {"kind": "article", "images": 0, "pages_md": md, "empty_pages": 0,
                    "article_len": len(body), "desc_len": len(desc)}
        if len(desc) < 20:
            raise RuntimeError("这条没有图片，也不像图文作品")
        md = write_pages_md(outdir, item, info, [], total=0, kind="纯文字")
        return {"kind": "text", "images": 0, "pages_md": md, "empty_pages": 0,
                "desc_len": len(desc)}
    total = len(info["images"])
    got, missing = download_pages(info["images"], outdir)
    if not got:
        raise RuntimeError(f"{total} 页一张图都没下下来")
    if missing:
        print(f"    [warn] 共 {total} 页，缺第 {missing} 页（已重试 3 次）")
    pages = [(i, ocr_page(p)) for i, p in got]
    empty = sum(1 for _, t in pages if not t)
    md = write_pages_md(outdir, item, info, pages, total=total, missing=missing)
    return {"kind": "images", "images": len(got), "total_pages": total, "missing": missing,
            "pages_md": md, "empty_pages": empty, "desc_len": len(desc)}