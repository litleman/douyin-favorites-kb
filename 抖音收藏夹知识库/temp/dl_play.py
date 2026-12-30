"""取流补片：detail 接口给 play_addr，直链下载写 素材/<id>/full.mp4。

用法：python -X utf8 temp/dl_play.py <aweme_id>
背景见 AGENTS.md 3.1：详情页嗅流只给开头几秒时，改走 detail 接口的直链。
"""
import json
import os
import subprocess
import sys

import requests

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "视频分段取帧")))

import browser_fetch as bf  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

AID = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "素材", AID)
OUT = os.path.join(OUT_DIR, "full.mp4")

JS = """async (aid) => {
  const u = 'https://www-hj.douyin.com/aweme/v1/web/aweme/detail/?aweme_id='
          + aid + '&aid=6383&device_platform=webapp';
  const r = await fetch(u, {credentials: 'include'});
  const raw = await r.text();
  let j = null;
  try { j = JSON.parse(raw); } catch (e) { return {ok:false, raw:raw.slice(0,200)}; }
  const d = j && j.aweme_detail;
  if (!d) return {ok:false, raw:raw.slice(0,200)};
  const v = d.video || {};
  return {ok:true, duration_ms: v.duration || 0, urls: ((v.play_addr||{}).url_list||[]).slice(0,3)};
}"""

bf.ensure_cdp(bf.CDP_DEFAULT)
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp(bf.CDP_DEFAULT)
    page = b.contexts[0].new_page()
    page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=45000)
    info = page.evaluate(JS, AID)
    page.close()

if not info.get("ok"):
    print("[fail] detail 无内容:", json.dumps(info, ensure_ascii=False)[:300])
    sys.exit(2)

os.makedirs(OUT_DIR, exist_ok=True)
hdr = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://www.douyin.com/",
    "Accept": "*/*",
}
ok = False
for i, u in enumerate(info["urls"], 1):
    try:
        with requests.get(u, headers=hdr, stream=True, timeout=60) as r:
            r.raise_for_status()
            tmp = OUT + ".part"
            n = 0
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    if chunk:
                        f.write(chunk)
                        n += len(chunk)
        os.replace(tmp, OUT)
        print(f"[ok] url#{i} 下载 {n/1048576:.1f} MB → {OUT}")
        ok = True
        break
    except Exception as e:  # noqa: BLE001
        print(f"[warn] url#{i} 失败: {e}")

if not ok:
    sys.exit(3)

try:
    d = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", OUT],
        capture_output=True, text=True, timeout=60,
    )
    got = float(d.stdout.strip() or 0)
    print(f"[info] 实际时长 {got:.1f}s ｜ 应 {info['duration_ms']/1000:.1f}s")
except Exception as e:  # noqa: BLE001
    print("[warn] ffprobe 取不到时长:", e)
