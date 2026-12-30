"""临时探针：抖音 detail 接口能不能给出该作品的权威取流地址。

为什么需要：`/video/<id>` 页会连播/预加载，靠监听请求嗅流会抓到别的作品
（`7708347567288995123` 两次抓到的都是另一条 23 分钟的片子）。
detail 接口是按 aweme_id 点名的，理论上不会拿错。
"""
import json
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "视频分段取帧")))

import browser_fetch as bf  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

AID = sys.argv[1] if len(sys.argv) > 1 else "7708347567288995123"

JS = """async (aid) => {
  const u = 'https://www-hj.douyin.com/aweme/v1/web/aweme/detail/?aweme_id='
          + aid + '&aid=6383&device_platform=webapp';
  const r = await fetch(u, {credentials: 'include'});
  const raw = await r.text();
  let j = null;
  try { j = JSON.parse(raw); } catch (e) { return {ok:false, status:r.status, raw:raw.slice(0,200)}; }
  const d = j && j.aweme_detail;
  if (!d) return {ok:false, status:r.status, raw:raw.slice(0,200)};
  const v = d.video || {};
  const pa = (v.play_addr || {});
  const urls = (pa.url_list || []).slice(0, 2);
  return {
    ok: true,
    desc: (d.desc || '').slice(0, 60),
    duration: v.duration || 0,           // 毫秒
    has_audio_track: !!v.play_addr_h264,
    play_urls: urls,
    play_uri: pa.uri || '',
    bit_rate: (v.bit_rate || []).slice(0, 3).map(b => ({
      gear: b.gear_name, quality: b.quality_type,
      fps: b.FPS, size: b.bit_rate,
      url: ((b.play_addr || {}).url_list || [''])[0].slice(0, 120),
    })),
  };
}"""

bf.ensure_cdp(bf.CDP_DEFAULT)
with sync_playwright() as p:
    b = p.chromium.connect_over_cdp(bf.CDP_DEFAULT)
    ctx = b.contexts[0]
    page = ctx.new_page()
    page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=45000)
    info = page.evaluate(JS, AID)
    print(json.dumps(info, ensure_ascii=False, indent=2)[:3000])
    page.close()
