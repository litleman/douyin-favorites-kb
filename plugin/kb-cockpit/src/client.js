// Client half: sidebar entry + main panel page for the knowledge-base cockpit.
// 版式取自「设计重画_时间线」的 B 版（月历砖）：左列月历砖按收到的时间排，右列看当天收了什么。
// 配色与字体自带（--pod-* + 插件自己的像素字体），不继承宿主的 --dsw-alias-*，
// 否则宿主切深浅外观时这页会白底白字。
(function () {
  'use strict';

  window.__ModuleLoader__.load({
    id: 'dsh-kb-cockpit',
    factory(require) {
      const React = require('react');
      const h = React.createElement;
      const { useEffect, useMemo, useState } = React;

      const PLUGIN = 'dsh-kb-cockpit';
      const PANEL_ID = 'knowledge-cockpit';
      const SNAPSHOT_URL = '/api/view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81/snapshot';
      const FEEDBACK_URL = '/api/view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81/feedback';
      const BUILD_ID = '__BUILD_ID__';
      // 字体走插件自己的资产路由：/plugins/<包名>/assets/<文件>。
      const ASSET_BASE = 'plugins/dsh-kb-cockpit/assets/';

      let layoutService = null;

      const CSS = `
@font-face{font-family:'FusionPixel';src:url('/plugins/dsh-kb-cockpit/assets/fusion-pixel-12px-proportional-zh-hans.woff2') format('woff2'),url('${ASSET_BASE}fusion-pixel-12px-proportional-zh-hans.woff2') format('woff2');font-weight:400 700;font-display:swap}
@font-face{font-family:'FusionPixel';src:url('/plugins/dsh-kb-cockpit/assets/fusion-pixel-12px-proportional-latin.woff2') format('woff2'),url('${ASSET_BASE}fusion-pixel-12px-proportional-latin.woff2') format('woff2');font-weight:400 700;font-display:swap;unicode-range:U+0000-00FF,U+2000-206F,U+2190-21BB,U+2500-257F,U+25A0-25FF}
@font-face{font-family:'FusionPixelMono';src:url('/plugins/dsh-kb-cockpit/assets/fusion-pixel-12px-monospaced-zh-hans.woff2') format('woff2'),url('${ASSET_BASE}fusion-pixel-12px-monospaced-zh-hans.woff2') format('woff2');font-weight:400 700;font-display:swap}
@font-face{font-family:'FusionPixelMono';src:url('/plugins/dsh-kb-cockpit/assets/fusion-pixel-12px-monospaced-latin.woff2') format('woff2'),url('${ASSET_BASE}fusion-pixel-12px-monospaced-latin.woff2') format('woff2');font-weight:400 700;font-display:swap;unicode-range:U+0000-00FF,U+2000-206F,U+2190-21BB,U+2500-257F,U+25A0-25FF}

.kbv-root{
  --pod-ground:#182029;--pod-panel:#222d39;--pod-panel-2:#27333f;
  --pod-ink:#e4ebf1;--pod-muted:#93a3b3;--pod-accent:#5fd3c4;
  --pod-green:#7bd88f;--pod-amber:#f0b64a;--pod-gray:#6c7a88;
  --pod-line:#33424f;--pod-line-strong:#4a5c6b;--pod-line-soft:#2b3742;
  --pod-on-solid:#241c06;--pod-focus:#f0b64a;--pod-scroll-thumb:#44586a;
  display:flex;flex-direction:column;height:100%;min-height:0;
  background:var(--pod-ground);color:var(--pod-ink);
  font-family:'FusionPixel','Noto Sans SC','Microsoft YaHei',sans-serif;
  font-size:16px;line-height:24px;
  -webkit-font-smoothing:none;font-smooth:never;
}
.kbv-root *{box-sizing:border-box}
.kbv-root ::selection{background:var(--pod-accent);color:var(--pod-on-solid)}
.kbv-root *{caret-color:var(--pod-ink)}
.kbv-root :focus-visible{outline:3px solid var(--pod-focus);outline-offset:2px}
.kbv-root *{scrollbar-color:var(--pod-scroll-thumb) transparent;scrollbar-width:thin}
.kbv-root ::-webkit-scrollbar{width:12px;height:12px}
.kbv-root ::-webkit-scrollbar-track{background:transparent}
.kbv-root ::-webkit-scrollbar-thumb{background:var(--pod-scroll-thumb);border:3px solid var(--pod-ground)}

/* ---- 页头 ---- */
.kbv-head{display:flex;align-items:center;gap:16px;flex-wrap:wrap;padding:12px 20px;border-bottom:2px solid var(--pod-line-strong);background:var(--pod-panel);flex-shrink:0}
.kbv-title{margin:0;font-size:24px;line-height:32px;letter-spacing:.08em;color:var(--pod-ink)}
.kbv-sub{color:var(--pod-muted);font-size:16px;line-height:24px}
.kbv-head-right{margin-left:auto;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
.kbv-counts{display:flex;gap:10px;align-items:baseline;font-size:16px;color:var(--pod-muted)}
.kbv-counts b{color:var(--pod-accent);font-size:20px;font-family:'FusionPixelMono',ui-monospace,monospace}
.kbv-btn{appearance:none;border:2px solid var(--pod-line-strong);background:var(--pod-panel-2);color:var(--pod-ink);padding:4px 14px;font:inherit;font-size:16px;line-height:24px;cursor:pointer}
.kbv-btn:hover{background:var(--pod-ground);border-color:var(--pod-ink)}
.kbv-btn:disabled{opacity:.55;cursor:default}
.kbv-btn-primary{background:var(--pod-ink);color:var(--pod-panel-2);border-color:var(--pod-ink)}
.kbv-btn-primary:hover{background:var(--pod-accent);border-color:var(--pod-accent);color:var(--pod-on-solid)}

/* ---- 筛选条 ---- */
.kbv-filterbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:10px 20px;border-bottom:2px solid var(--pod-line-strong);background:var(--pod-panel-2);flex-shrink:0}
.kbv-filter{border:1px solid var(--pod-line-strong);background:transparent;color:var(--pod-muted);padding:2px 14px;font:inherit;font-size:16px;line-height:24px;cursor:pointer;white-space:nowrap}
.kbv-filter:hover{color:var(--pod-ink);background:var(--pod-panel)}
.kbv-filter.is-on{background:var(--pod-ink);color:var(--pod-panel-2);border-color:var(--pod-ink);font-weight:600}
.kbv-filter-note{color:var(--pod-muted);font-size:14px;line-height:22px}

/* ---- 两栏 ---- */
.kbv-main{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) minmax(380px,520px)}
.kbv-left{min-height:0;overflow:auto;padding:16px 20px 48px}
.kbv-right{min-height:0;overflow:auto;border-left:2px solid var(--pod-line-strong);background:var(--pod-panel);padding:14px 18px 48px}
.kbv-right h2{margin:0;font-size:20px;line-height:28px;color:var(--pod-ink)}
.kbv-right-sub{display:block;color:var(--pod-muted);font-size:16px;line-height:24px;margin:4px 0 12px}
@media (max-width:900px){.kbv-main{grid-template-columns:minmax(0,1fr)}.kbv-right{border-left:0;border-top:2px solid var(--pod-line-strong)}}

/* ---- 折叠时间线：一次只展开一个月，其余收成一行 ---- */
.kbv-note{margin:0 0 16px;color:var(--pod-muted);font-size:15px;line-height:24px}
.kbv-year{margin:22px 0 8px;font-size:16px;line-height:24px;color:var(--pod-muted);letter-spacing:.08em;border-bottom:1px solid var(--pod-line);padding-bottom:5px}
.kbv-mrow{display:flex;align-items:center;gap:12px;width:100%;background:transparent;border:0;border-bottom:1px solid var(--pod-line-soft);color:var(--pod-ink);padding:8px 8px;font:inherit;font-size:16px;line-height:24px;text-align:left;cursor:pointer}
.kbv-mrow:hover{background:var(--pod-panel);color:var(--pod-accent)}
.kbv-mrow.is-open{background:var(--pod-panel);color:var(--pod-ink)}
.kbv-mrow-caret{display:inline-flex;color:var(--pod-muted);transition:transform .16s cubic-bezier(.16,1,.3,1)}
.kbv-mrow.is-open .kbv-mrow-caret{transform:rotate(90deg);color:var(--pod-accent)}
@media (prefers-reduced-motion: reduce){.kbv-mrow-caret{transition:none}}
.kbv-mrow-name{flex:0 0 auto}
.kbv-mrow-count{color:var(--pod-muted);font-size:14px;line-height:20px;font-family:'FusionPixelMono',ui-monospace,monospace;flex:0 0 auto}
/* 折叠行右端的当月密度条：一天一格，格越高那天收得越多 */
.kbv-mrow-spark{flex:0 1 auto;display:flex;align-items:flex-end;justify-content:flex-start;gap:3px;height:28px;min-width:0;overflow:hidden}
.kbv-mrow-spark i{flex:0 0 6px;background:var(--pod-line);display:block}
.kbv-mrow-spark i.on{background:var(--pod-accent)}
.kbv-mrow-spark i.hot{background:var(--pod-amber)}

/* ---- 月历砖 ---- */
.kbv-month{border:2px solid var(--pod-line-strong);background:var(--pod-panel);margin-bottom:18px}
.kbv-month-head{display:flex;align-items:center;gap:12px;padding:8px 10px;border-bottom:2px solid var(--pod-line-strong);background:var(--pod-panel-2)}
.kbv-month-head h3{margin:0;font-size:18px;line-height:26px;color:var(--pod-ink)}
.kbv-month-count{color:var(--pod-muted);font-size:14px;line-height:20px;font-family:'FusionPixelMono',ui-monospace,monospace}
.kbv-month-now{color:var(--pod-accent);border:1px solid var(--pod-accent);padding:0 6px;font-size:14px;line-height:20px}
.kbv-week,.kbv-days{display:grid;grid-template-columns:repeat(7,1fr);gap:4px;padding:8px 10px}
.kbv-week{padding-bottom:4px}
.kbv-week span{text-align:center;font-size:14px;line-height:20px;color:var(--pod-muted)}
.kbv-days{padding-top:0}
.kbv-day{border:1px solid var(--pod-line);background:var(--pod-panel-2);color:var(--pod-ink);min-height:62px;padding:4px 5px;display:flex;flex-direction:column;align-items:flex-start;gap:2px;overflow:hidden;font:inherit;text-align:left;cursor:pointer}
.kbv-day.is-blank{background:transparent;border-color:transparent;cursor:default}
.kbv-day.is-empty{background:transparent;border-style:dotted;border-color:var(--pod-line-soft);cursor:default}
.kbv-day.is-empty .kbv-day-num{color:var(--pod-gray)}
.kbv-day.has{border-color:var(--pod-accent)}
.kbv-day.done .kbv-day-dots i{background:var(--pod-line)}
.kbv-day:hover{background:var(--pod-ground);border-color:var(--pod-ink)}
.kbv-day.sel{background:var(--pod-accent);border-color:var(--pod-accent)}
.kbv-day.sel .kbv-day-num,.kbv-day.sel .kbv-day-count{color:var(--pod-on-solid)}
.kbv-day.sel .kbv-day-dots i{background:var(--pod-on-solid)}
.kbv-day-num{font-size:14px;line-height:18px;font-family:'FusionPixelMono',ui-monospace,monospace;color:var(--pod-muted)}
.kbv-day-count{font-size:14px;line-height:18px;font-family:'FusionPixelMono',ui-monospace,monospace;color:var(--pod-accent)}
.kbv-day-dots{display:flex;gap:3px;flex-wrap:wrap}
.kbv-day-dots i{width:5px;height:5px;background:var(--pod-accent);display:block}

/* ---- 卡片 ---- */
.kbv-card{border:2px solid var(--pod-line-strong);background:var(--pod-panel-2);padding:12px 14px 14px;margin-bottom:16px}
.kbv-card-head{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap}
.kbv-card-titles{min-width:0;flex:1 1 240px}
.kbv-card-short{margin:0;font-size:18px;line-height:26px;color:var(--pod-ink)}
.kbv-card-sub{margin:3px 0 0;font-size:14px;line-height:20px;color:var(--pod-muted)}
.kbv-chips{display:flex;gap:6px;flex-wrap:wrap}
.kbv-chip{border:1px solid var(--pod-line-strong);background:var(--pod-panel);color:var(--pod-ink);padding:0 7px;font-size:14px;line-height:22px;white-space:nowrap}
.kbv-chip-value{border-color:var(--pod-green);color:var(--pod-green)}
.kbv-chip-evi-a{border-color:var(--pod-green);color:var(--pod-green)}
.kbv-chip-evi-c{border-color:var(--pod-muted);color:var(--pod-muted)}
.kbv-chip-evi-d{border-color:var(--pod-accent);color:var(--pod-accent)}
.kbv-chip-warn{border-color:var(--pod-amber);color:var(--pod-amber)}
.kbv-chip-muted{color:var(--pod-muted)}
.kbv-card-use{margin:10px 0 0;display:flex;gap:8px;align-items:baseline}
.kbv-card-use-tag{flex:0 0 auto;border:1px solid var(--pod-accent);color:var(--pod-accent);font-size:14px;line-height:20px;padding:0 6px}
.kbv-card-use-text{font-size:16px;line-height:24px;color:var(--pod-ink)}
.kbv-card-foot{display:flex;gap:12px;align-items:center;justify-content:space-between;margin-top:10px;flex-wrap:wrap}
.kbv-facts{display:flex;gap:6px;flex-wrap:wrap;color:var(--pod-muted);font-size:14px;line-height:22px}
.kbv-facts span+span::before{content:" · ";color:var(--pod-gray)}
.kbv-fb{display:flex;gap:6px;flex-wrap:wrap}
.kbv-fb-btn{border:1px solid var(--pod-line-strong);background:transparent;color:var(--pod-muted);padding:1px 10px;font:inherit;font-size:14px;line-height:22px;cursor:pointer;white-space:nowrap}
.kbv-fb-btn:hover{color:var(--pod-ink);background:var(--pod-panel)}
.kbv-fb-btn[disabled]{opacity:.5;cursor:progress}
.kbv-fb-btn.is-on{color:var(--pod-on-solid);background:var(--pod-ink);border-color:var(--pod-ink)}
.kbv-fb-btn.is-on.is-use{background:var(--pod-green);border-color:var(--pod-green)}
.kbv-fb-btn.is-on.is-later{background:var(--pod-amber);border-color:var(--pod-amber)}
.kbv-fb-btn.is-on.is-sink{background:var(--pod-muted);border-color:var(--pod-muted)}
.kbv-fb-btn.is-on.is-drop{background:var(--pod-accent);border-color:var(--pod-accent)}
.kbv-expand{display:flex;gap:8px;align-items:center;margin-top:10px;background:none;border:0;color:var(--pod-muted);font:inherit;font-size:14px;line-height:22px;cursor:pointer;padding:0}
.kbv-expand:hover{color:var(--pod-ink)}
.kbv-expand .kbv-ico{transition:transform .16s cubic-bezier(.16,1,.3,1)}
.kbv-expand .kbv-ico.is-open{transform:rotate(90deg)}
@media (prefers-reduced-motion: reduce){.kbv-expand .kbv-ico{transition:none}}
.kbv-detail{margin-top:10px;border-top:1px solid var(--pod-line);padding-top:10px}
.kbv-md{font-size:16px;line-height:26px;color:var(--pod-ink)}
.kbv-md h2{font-size:17px;line-height:24px;color:var(--pod-accent);border-bottom:1px solid var(--pod-line);padding-bottom:3px;margin:14px 0 6px}
.kbv-md h3{font-size:16px;line-height:24px;color:var(--pod-accent);border-bottom:1px solid var(--pod-line);padding-bottom:3px;margin:14px 0 6px}
.kbv-md h4{font-size:16px;line-height:24px;color:var(--pod-accent);border-bottom:1px solid var(--pod-line);padding-bottom:3px;margin:14px 0 6px}
.kbv-md p{margin:8px 0}
.kbv-md ul,.kbv-md ol{margin:8px 0;padding-left:26px}
.kbv-md li{margin:3px 0}
.kbv-md strong{color:var(--pod-ink)}
.kbv-md code{background:var(--pod-ground);border:1px solid var(--pod-line);padding:0 4px;font-size:14px;font-family:'FusionPixelMono',ui-monospace,monospace}
.kbv-md pre{background:var(--pod-ground);border:1px solid var(--pod-line);padding:10px 12px;overflow:auto;margin:10px 0}
.kbv-md pre code{background:none;border:0;padding:0}
.kbv-md table{border-collapse:collapse;margin:10px 0;font-size:14px;width:100%;display:block;overflow-x:auto}
.kbv-md th,.kbv-md td{border:1px solid var(--pod-line);padding:5px 8px;text-align:left;vertical-align:top}
.kbv-md th{background:var(--pod-panel);color:var(--pod-ink);font-weight:600;white-space:nowrap}
.kbv-md a{color:var(--pod-accent);text-decoration:underline;text-underline-offset:3px}
.kbv-link{display:inline-block;margin-top:10px;color:var(--pod-accent);font-size:14px;line-height:22px;text-decoration:underline;text-underline-offset:3px}
.kbv-path{margin-top:8px;color:var(--pod-gray);font-size:14px;line-height:20px;word-break:break-all}

/* ---- 悬停提示 ---- */
.kbv-tip{position:fixed;z-index:60;max-width:420px;background:var(--pod-panel-2);border:2px solid var(--pod-line-strong);box-shadow:inset 0 0 0 2px var(--pod-line-soft),4px 4px 0 rgba(0,0,0,.22);padding:8px 10px;pointer-events:none}
.kbv-tip-head{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--pod-line);padding-bottom:4px;margin-bottom:6px}
.kbv-tip-date{font-size:14px;line-height:20px;color:var(--pod-muted)}
.kbv-tip-count{font-size:14px;line-height:20px;color:var(--pod-accent)}
.kbv-tip-list{list-style:none;margin:0;padding:0}
.kbv-tip-item{display:flex;gap:8px;align-items:baseline;line-height:24px}
.kbv-tip-dot{width:6px;height:6px;background:var(--pod-accent);flex:0 0 auto;transform:translateY(-4px)}
.kbv-tip-text{font-size:16px;line-height:24px;color:var(--pod-ink)}
.kbv-tip-empty{color:var(--pod-muted);font-size:16px;line-height:24px}

/* ---- 状态区 ---- */
.kbv-empty{border:1px dashed var(--pod-line-strong);padding:24px;text-align:center;color:var(--pod-muted);font-size:16px;line-height:26px}
.kbv-state-error{border-color:var(--pod-accent);color:var(--pod-ink);text-align:left}
.kbv-state-title{color:var(--pod-ink);font-weight:600;margin:0 0 8px;font-size:18px;line-height:26px}
.kbv-state-detail{margin:0 0 14px;font-size:16px;line-height:24px;word-break:break-word}
.kbv-skel{height:72px;border:2px solid var(--pod-line);background:var(--pod-panel);margin:0 0 10px;animation:kbv-pulse 1.4s ease-in-out infinite}
@keyframes kbv-pulse{0%,100%{opacity:1}50%{opacity:.55}}
@media (prefers-reduced-motion: reduce){.kbv-skel{animation:none}}
.kbv-foot{flex-shrink:0;padding:7px 20px;border-top:1px solid var(--pod-line);color:var(--pod-gray);font-size:14px;line-height:20px}
`;

      const DONE = ['用', '沉淀', '不用'];
      const WEEK = ['日', '一', '二', '三', '四', '五', '六'];
      const FILTERS = ['全部', '待核实', '待表态', '可沉淀', '已做'];

      function plain(text) {
        return String(text == null ? '' : text)
          .replace(/`([^`]+)`/g, '$1')
          .replace(/\*\*([^*]+)\*\*/g, '$1')
          .replace(/\*([^*]+)\*/g, '$1')
          .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
          .trim();
      }

      // 卡片正文按「## 小节」切开；时间线要的是每节的第一句，不是整段。
      function sectionsOf(body) {
        const out = {};
        let cur = null;
        let buf = [];
        const flush = () => {
          if (cur && out[cur] === undefined) out[cur] = buf.join('\n').trim();
        };
        String(body || '')
          .split(/\r?\n/)
          .forEach((line) => {
            const m = /^#{2,3}\s+(.+?)\s*$/.exec(line);
            if (m) {
              flush();
              cur = m[1];
              buf = [];
              return;
            }
            if (cur) buf.push(line);
          });
        flush();
        return out;
      }

      function firstMeaningful(text) {
        const lines = plain(text).split('\n');
        for (let i = 0; i < lines.length; i += 1) {
          const t = lines[i].replace(/^[-*+]\s+/, '').replace(/^\d+[.)]\s+/, '').trim();
          if (t && t.indexOf('|') !== 0) return t;
        }
        return '';
      }

      function weekday(dateStr) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) return '';
        const d = new Date(dateStr + 'T00:00:00+08:00');
        return WEEK[d.getDay()];
      }

      function monthLabel(month) {
        const m = /^(\d{4})-(\d{2})$/.exec(month);
        return m ? m[1] + ' 年 ' + Number(m[2]) + ' 月' : '日期未标注';
      }

      function monthDays(month) {
        const m = /^(\d{4})-(\d{2})$/.exec(month);
        if (!m) return 30;
        return new Date(Date.UTC(Number(m[1]), Number(m[2]), 0)).getUTCDate();
      }

      function evidenceTone(level) {
        const text = String(level || '').toUpperCase();
        if (text === 'A') return ' kbv-chip-evi-a';
        if (text === 'C') return ' kbv-chip-evi-c';
        if (text === 'D') return ' kbv-chip-evi-d';
        return ' kbv-chip-muted';
      }

      // 筛选口径与宿主统计口径一致：已做/沉淀/不用默认藏起来，其它档只看没做过的。
      function matchFilter(item, filter, verdict) {
        if (filter === '已做') return DONE.indexOf(verdict) >= 0;
        if (DONE.indexOf(verdict) >= 0) return false;
        const flow = item.flow || {};
        if (filter === '待核实') {
          return !!item.card && (flow.evidence === 'D' || (!flow.evidence && !!flow.status && flow.status !== '完整'));
        }
        if (filter === '待表态') return !verdict;
        if (filter === '可沉淀') {
          return (
            !!item.card &&
            (!verdict || verdict === '收藏待用') &&
            /沉淀|只留一句|值得知道/.test(item.valueLabel || '')
          );
        }
        return true;
      }

      const INLINE_RE = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)\s]+\))/g;
      function renderInline(text, keyBase) {
        const source = String(text == null ? '' : text);
        const out = [];
        let last = 0;
        let index = 0;
        let match;
        INLINE_RE.lastIndex = 0;
        while ((match = INLINE_RE.exec(source))) {
          if (match.index > last) out.push(source.slice(last, match.index));
          const token = match[0];
          const key = keyBase + '-i' + index;
          if (token.startsWith('**')) {
            out.push(h('strong', { key }, token.slice(2, -2)));
          } else if (token.startsWith('`')) {
            out.push(h('code', { key }, token.slice(1, -1)));
          } else {
            const link = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(token);
            if (link) {
              out.push(h('a', { key, href: link[2], target: '_blank', rel: 'noreferrer noopener' }, link[1]));
            } else {
              out.push(token);
            }
          }
          last = match.index + token.length;
          index += 1;
        }
        if (last < source.length) out.push(source.slice(last));
        return out.length ? out : [source];
      }

      function isTableSeparator(row) {
        const cells = row
          .replace(/^\|/, '')
          .replace(/\|$/, '')
          .split('|')
          .map((cell) => cell.trim())
          .filter(Boolean);
        return cells.length > 0 && cells.every((cell) => /^:?-{2,}:?$/.test(cell));
      }

      function splitTableRow(row) {
        return row
          .replace(/^\|/, '')
          .replace(/\|$/, '')
          .split('|')
          .map((cell) => cell.trim());
      }

      function renderMarkdown(source, keyBase) {
        const lines = String(source || '').split(/\r?\n/);
        const blocks = [];
        let index = 0;

        while (index < lines.length) {
          const line = lines[index].trim();
          if (!line) {
            index += 1;
            continue;
          }
          const key = keyBase + '-b' + blocks.length;

          if (/^```/.test(line)) {
            const buffer = [];
            index += 1;
            while (index < lines.length && !/^```/.test(lines[index].trim())) {
              buffer.push(lines[index]);
              index += 1;
            }
            index += 1;
            blocks.push(h('pre', { key }, h('code', null, buffer.join('\n'))));
            continue;
          }

          const heading = /^(#{1,6})\s+(.+)$/.exec(line);
          if (heading) {
            const level = Math.min(Math.max(heading[1].length, 2), 4);
            blocks.push(h('h' + level, { key }, renderInline(heading[2], key)));
            index += 1;
            continue;
          }

          if (/^\|/.test(line)) {
            const rows = [];
            while (index < lines.length && /^\|/.test(lines[index].trim())) {
              rows.push(lines[index].trim());
              index += 1;
            }
            const header = rows.length ? splitTableRow(rows[0]) : [];
            const body = rows.slice(1).filter((row) => !isTableSeparator(row)).map(splitTableRow);
            blocks.push(
              h(
                'table',
                { key },
                h('thead', null, h('tr', null, header.map((cell, i) => h('th', { key: 'th' + i }, renderInline(cell, key + 'th' + i))))),
                h(
                  'tbody',
                  null,
                  body.map((row, rowIndex) =>
                    h(
                      'tr',
                      { key: 'tr' + rowIndex },
                      row.map((cell, cellIndex) => h('td', { key: 'td' + cellIndex }, renderInline(cell, key + 'tr' + rowIndex + '-' + cellIndex))),
                    ),
                  ),
                ),
              ),
            );
            continue;
          }

          const bullet = /^[-*+]\s+(.+)$/.exec(line);
          const ordered = /^\d+[.)]\s+(.+)$/.exec(line);
          if (bullet || ordered) {
            const items = [];
            while (index < lines.length) {
              const candidate = lines[index].trim();
              if (!candidate) {
                index += 1;
                continue;
              }
              const bulletMatch = /^[-*+]\s+(.+)$/.exec(candidate);
              const orderedMatch = /^\d+[.)]\s+(.+)$/.exec(candidate);
              if (ordered ? !orderedMatch : !bulletMatch) break;
              items.push(ordered ? orderedMatch[1] : bulletMatch[1]);
              index += 1;
            }
            blocks.push(
              h(
                ordered ? 'ol' : 'ul',
                { key },
                items.map((item, itemIndex) => h('li', { key: 'li' + itemIndex }, renderInline(item, key + 'li' + itemIndex))),
              ),
            );
            continue;
          }

          const paragraph = [];
          while (index < lines.length) {
            const candidate = lines[index].trim();
            if (
              !candidate ||
              /^#{1,6}\s/.test(candidate) ||
              /^```/.test(candidate) ||
              /^\|/.test(candidate) ||
              /^[-*+]\s+/.test(candidate) ||
              /^\d+[.)]\s+/.test(candidate)
            ) {
              break;
            }
            paragraph.push(candidate);
            index += 1;
          }
          if (!paragraph.length) {
            index += 1;
            continue;
          }
          blocks.push(h('p', { key }, renderInline(paragraph.join(' '), key)));
        }

        return blocks.length ? blocks : h('p', { className: 'kbv-muted' }, '这张卡的正文是空的。');
      }

      async function fetchSnapshot(signal) {
        const response = await fetch(SNAPSHOT_URL + '?ts=' + Date.now(), {
          signal,
          cache: 'no-store',
          headers: { accept: 'application/json' },
        });
        let payload = null;
        try {
          payload = await response.json();
        } catch {
          payload = null;
        }
        if (!response.ok) {
          throw new Error((payload && payload.error) || 'HTTP ' + response.status);
        }
        if (!payload || payload.ok !== true) {
          throw new Error((payload && payload.error) || '快照数据无效');
        }
        return payload;
      }

      function formatStamp(iso) {
        if (!iso) return '';
        const date = new Date(iso);
        if (Number.isNaN(date.getTime())) return String(iso);
        const pad = (value) => String(value).padStart(2, '0');
        return (
          date.getFullYear() +
          '-' +
          pad(date.getMonth() + 1) +
          '-' +
          pad(date.getDate()) +
          ' ' +
          pad(date.getHours()) +
          ':' +
          pad(date.getMinutes()) +
          ':' +
          pad(date.getSeconds())
        );
      }

      function SidebarIcon(props) {
        const size = props && typeof props.size === 'number' ? props.size : 20;
        const active = !!(props && props.active);
        return h(
          'svg',
          {
            width: size,
            height: size,
            viewBox: '0 0 24 24',
            fill: 'none',
            'aria-hidden': 'true',
            focusable: 'false',
            style: { opacity: active ? 1 : 0.78 },
          },
          h('path', {
            d: 'M5 5.6A2.6 2.6 0 0 1 7.6 3H19v18H7.6A2.6 2.6 0 0 1 5 18.4V5.6Z',
            stroke: 'currentColor',
            strokeWidth: 1.5,
            strokeLinejoin: 'round',
          }),
          h('path', { d: 'M8.7 3v18', stroke: 'currentColor', strokeWidth: 1.2, opacity: 0.55 }),
          h('path', {
            d: 'M11.8 8.4h4.4M11.8 12h4.4M11.8 15.6h2.6',
            stroke: 'currentColor',
            strokeWidth: 1.4,
            strokeLinecap: 'round',
          }),
        );
      }

      // 图标统一用一条 1.5px 描边的自绘 SVG：Unicode 符号在不同字体下粗细形状都不一样。
      function Icon(props) {
        const common = {
          width: 10,
          height: 10,
          viewBox: '0 0 10 10',
          'aria-hidden': 'true',
          className: props.className,
        };
        const stroke = {
          fill: 'none',
          stroke: 'currentColor',
          'stroke-width': 1.5,
          'stroke-linecap': 'round',
          'stroke-linejoin': 'round',
        };
        if (props.name === 'arrow') {
          return h('svg', common, h('path', Object.assign({ d: 'M2.6 7.4 L7.4 2.6 M4.1 2.6 L7.4 2.6 L7.4 5.9' }, stroke)));
        }
        return h('svg', common, h('path', Object.assign({ d: 'M3.4 1.8 L6.6 5 L3.4 8.2' }, stroke)));
      }

      // 折叠行右端的展开箭头：16px 画布、1.5px 描边，和别的图标同一套笔画。
      function CaretIcon() {
        return h(
          'svg',
          {
            width: 16,
            height: 16,
            viewBox: '0 0 16 16',
            'aria-hidden': 'true',
            focusable: 'false',
            fill: 'none',
            stroke: 'currentColor',
            'stroke-width': 1.5,
            'stroke-linecap': 'round',
            'stroke-linejoin': 'round',
          },
          h('path', { d: 'M5.5 3 L10.5 8 L5.5 13' }),
        );
      }

      const VERDICTS = ['用', '收藏待用', '沉淀', '不用'];
      const VERDICT_TONE = { 用: 'use', 收藏待用: 'later', 沉淀: 'sink', 不用: 'drop' };
      const VERDICT_LABEL = { 用: '已用', 收藏待用: '待用', 沉淀: '沉淀', 不用: '不用' };
      const VERDICT_HINT = {
        用: '已采用：这条我已经在做',
        收藏待用: '想做但还没做',
        沉淀: '沉下去：不再推，需要时能查到',
        不用: '判过没用，不再提',
      };

      function FeedbackBar(props) {
        const current = props.current || '';
        return h(
          'span',
          { className: 'kbv-fb', role: 'group', 'aria-label': '标记这条对我有没有用（写进 反馈.json）' },
          VERDICTS.map((verdict) =>
            h(
              'button',
              {
                key: verdict,
                type: 'button',
                title: VERDICT_HINT[verdict] || verdict,
                className: 'kbv-fb-btn' + (current === verdict ? ' is-on is-' + VERDICT_TONE[verdict] : ''),
                'aria-pressed': current === verdict ? 'true' : 'false',
                disabled: props.busy ? true : undefined,
                onClick: (event) => {
                  event.preventDefault();
                  event.stopPropagation();
                  props.onPick(current === verdict ? '' : verdict);
                },
              },
              VERDICT_LABEL[verdict] || verdict,
            ),
          ),
        );
      }

      function CardBody(props) {
        const sections = props.sections;
        const order = ['它到底说了什么', '原文说了什么（提炼想法、做法与推荐）', '视频说了什么', '关键信息提炼'];
        const used = {};
        const blocks = [];
        order.forEach((name) => {
          if (sections[name]) {
            used[name] = true;
            blocks.push(h('h4', { key: 'h-' + name }, name));
            blocks.push(h('div', { className: 'kbv-md-text', key: 't-' + name }, plain(sections[name])));
          }
        });
        Object.keys(sections).forEach((name) => {
          if (used[name]) return;
          if (name === '一句话' || name === '跟我有什么关系') return;
          blocks.push(h('h4', { key: 'h-' + name }, name));
          blocks.push(h('div', { className: 'kbv-md-text', key: 't-' + name }, plain(sections[name])));
        });
        if (!blocks.length) blocks.push(h('p', { className: 'kbv-muted' }, '这张卡的正文是空的。'));
        return h('div', { className: 'kbv-md' }, blocks);
      }

      function CardRow(props) {
        const item = props.item;
        const open = props.open;
        const sections = props.sections;
        const useText = firstMeaningful(sections['跟我有什么关系'] || '') || firstMeaningful(sections['一句话'] || '');
        const flow = item.flow || {};
        const facts = [];
        if (item.author) facts.push(item.author);
        if (item.form) facts.push(item.form);
        if (item.folder && item.folder !== '未分夹') facts.push(item.folder);
        if (item.duration) facts.push(item.duration);
        return h(
          'article',
          { className: 'kbv-card' },
          h(
            'div',
            { className: 'kbv-card-head' },
            h(
              'div',
              { className: 'kbv-card-titles' },
              h('h3', { className: 'kbv-card-short' }, item.shortTitle || item.title || item.id),
              item.title && item.title !== item.shortTitle
                ? h('p', { className: 'kbv-card-sub' }, item.title)
                : null,
            ),
            h(
              'div',
              { className: 'kbv-chips' },
              item.typeLabel ? h('span', { className: 'kbv-chip' }, item.typeLabel) : null,
              item.valueTag ? h('span', { className: 'kbv-chip kbv-chip-value' }, item.valueTag) : null,
              flow.evidence ? h('span', { className: 'kbv-chip' + evidenceTone(flow.evidence) }, '证据 ' + flow.evidence) : null,
              flow.status && flow.status !== '完整'
                ? h('span', { className: 'kbv-chip kbv-chip-warn', title: (flow.flags || []).join(' · ') }, flow.status)
                : null,
              item.card ? null : h('span', { className: 'kbv-chip kbv-chip-warn' }, '待建卡'),
            ),
          ),
          useText
            ? h(
                'p',
                { className: 'kbv-card-use' },
                h('span', { className: 'kbv-card-use-tag' }, sections['跟我有什么关系'] ? '怎么用' : '一句话'),
                h('span', { className: 'kbv-card-use-text' }, useText),
              )
            : null,
          h(
            'div',
            { className: 'kbv-card-foot' },
            h(
              'div',
              { className: 'kbv-facts' },
              facts.map((fact, index) => h('span', { key: 'f' + index }, fact)),
              flow.next ? h('span', { title: (flow.flags || []).join(' · ') }, '下一步：' + flow.next) : null,
            ),
            h(FeedbackBar, {
              current: props.verdict,
              busy: props.fbBusy,
              onPick: (verdict) => props.onVerdict(item.id, verdict),
            }),
          ),
          h(
            'button',
            {
              type: 'button',
              className: 'kbv-expand',
              'aria-expanded': open ? 'true' : 'false',
              onClick: props.onToggle,
            },
            h(Icon, { name: 'caret', className: 'kbv-ico' + (open ? ' is-open' : '') }),
            open ? '收起正文' : '展开正文',
          ),
          open
            ? h(
                'div',
                { className: 'kbv-detail' },
                item.card ? h(CardBody, { sections }) : h('p', { className: 'kbv-muted' }, '素材已经采集，卡片还没建 —— 待处理。'),
                item.url
                  ? h(
                      'a',
                      { className: 'kbv-link', href: item.url, target: '_blank', rel: 'noreferrer noopener' },
                      '打开抖音原片',
                    )
                  : null,
                item.cardPath ? h('div', { className: 'kbv-path' }, item.cardPath) : null,
                item.materialPath ? h('div', { className: 'kbv-path' }, item.materialPath) : null,
              )
            : null,
        );
      }

      function DayCell(props) {
        const { date, day, items, selected, onPick, onHover, onLeave } = props;
        const done = items.length > 0 && items.every((item) => DONE.indexOf(props.verdictOf(item)) >= 0);
        const cls =
          'kbv-day' + (items.length ? ' has' : ' is-empty') + (done ? ' done' : '') + (selected ? ' sel' : '');
        return h(
          'button',
          {
            type: 'button',
            className: cls,
            'aria-label': date + '，' + items.length + ' 条',
            'aria-pressed': selected ? 'true' : 'false',
            onClick: () => onPick(date),
            onMouseEnter: (event) => onHover(date, items, event.currentTarget),
            onMouseLeave: onLeave,
            onFocus: (event) => onHover(date, items, event.currentTarget),
            onBlur: onLeave,
          },
          h('span', { className: 'kbv-day-num' }, props.dayNumber),
          items.length ? h('span', { className: 'kbv-day-count' }, items.length + ' 条') : null,
          items.length
            ? h(
                'span',
                { className: 'kbv-day-dots', 'aria-hidden': 'true' },
                items.slice(0, 6).map((item, index) => h('i', { key: 'd' + index })),
              )
            : null,
        );
      }

      // 折叠行：一个月一行摘要，右端是当月的密度条（一天一格，格高＝当天条数）。
      // 点它才展开月历砖；同一时刻只展开一个月。
      function MonthFoldRow(props) {
        const month = props.month;
        const total = monthDays(month);
        const byDate = props.byDate || {};
        const parts = month.split('-');
        const year = Number(parts[0]);
        const mon = Number(parts[1]);
        const counts = [];
        let max = 0;
        for (let dnum = 1; dnum <= total; dnum += 1) {
          const date =
            year + '-' + (mon < 10 ? '0' + mon : String(mon)) + '-' + (dnum < 10 ? '0' + dnum : String(dnum));
          const n = (byDate[date] || []).length;
          counts.push(n);
          if (n > max) max = n;
        }
        return h(
          'button',
          {
            type: 'button',
            className: 'kbv-mrow' + (props.open ? ' is-open' : ''),
            'aria-expanded': props.open ? 'true' : 'false',
            onClick: props.onToggle,
          },
          h('span', { className: 'kbv-mrow-caret' }, h(CaretIcon)),
          h('span', { className: 'kbv-mrow-name' }, monthLabel(month)),
          h('span', { className: 'kbv-mrow-count' }, props.count + ' 条 / ' + props.dayCount + ' 天'),
          h(
            'span',
            { className: 'kbv-mrow-spark', 'aria-hidden': 'true' },
            counts.map((n, index) => {
              const ratio = max > 0 ? n / max : 0;
              const height = n === 0 ? 3 : 4 + Math.round(ratio * 24);
              const tone = n === 0 ? '' : n >= 3 ? ' hot' : ' on';
              return h('i', {
                key: 's' + index,
                className: tone,
                style: { height: height + 'px' },
              });
            }),
          ),
        );
      }

      function MonthTile(props) {
        const month = props.month;
        const items = props.items;
        const cells = [];
        const parts = month.split('-');
        const year = Number(parts[0]);
        const mon = Number(parts[1]);
        const last = new Date(Date.UTC(year, mon, 0)).getUTCDate();
        const firstDow = new Date(Date.UTC(year, mon - 1, 1)).getUTCDay();
        for (let i = 0; i < firstDow; i += 1) {
          cells.push(h('div', { className: 'kbv-day is-blank', key: 'blank' + i }));
        }
        for (let dnum = 1; dnum <= last; dnum += 1) {
          const date = year + '-' + (mon < 10 ? '0' + mon : String(mon)) + '-' + (dnum < 10 ? '0' + dnum : String(dnum));
          const dayItems = items[date] || [];
          cells.push(
            h(DayCell, {
              key: date,
              date,
              dayNumber: String(dnum),
              items: dayItems,
              selected: props.selected === date,
              onPick: props.onPick,
              onHover: props.onHover,
              onLeave: props.onLeave,
              verdictOf: props.verdictOf,
            }),
          );
        }
        return h(
          'section',
          { className: 'kbv-month' },
          h(
            'div',
            { className: 'kbv-month-head' },
            h('h3', null, monthLabel(month)),
            props.isCurrent ? h('span', { className: 'kbv-month-now' }, '本月') : null,
          ),
          h('div', { className: 'kbv-week' }, WEEK.map((w, index) => h('span', { key: 'w' + index }, w))),
          h('div', { className: 'kbv-days' }, cells),
        );
      }

      function CockpitPage() {
        const [snapshot, setSnapshot] = useState(null);
        const [error, setError] = useState('');
        const [busy, setBusy] = useState(true);
        const [nonce, setNonce] = useState(0);
        const [openId, setOpenId] = useState(null);
        const [fbBusyId, setFbBusyId] = useState('');
        const [filter, setFilter] = useState('全部');
        const [selectedDay, setSelectedDay] = useState('');
        const [openMonth, setOpenMonth] = useState('');
        const [tip, setTip] = useState(null);

        useEffect(() => {
          let alive = true;
          const controller = new AbortController();
          setBusy(true);
          fetchSnapshot(controller.signal)
            .then((payload) => {
              if (!alive) return;
              setSnapshot(payload);
              setError('');
              // 默认展开最近收到的那个月，其余月份收成一行摘要。
              const first = payload && payload.months && payload.months.length ? payload.months[0].month : '';
              setOpenMonth((current) => current || first);
            })
            .catch((failure) => {
              if (!alive) return;
              if (failure && failure.name === 'AbortError') return;
              setError(String((failure && failure.message) || failure));
            })
            .finally(() => {
              if (alive) setBusy(false);
            });
          return () => {
            alive = false;
            controller.abort();
          };
        }, [nonce]);

        useEffect(() => {
          if (!tip) return undefined;
          const hide = () => setTip(null);
          const onKey = (event) => {
            if (event.key === 'Escape') hide();
          };
          window.addEventListener('scroll', hide, true);
          window.addEventListener('keydown', onKey);
          return () => {
            window.removeEventListener('scroll', hide, true);
            window.removeEventListener('keydown', onKey);
          };
        }, [tip]);

        const months = (snapshot && snapshot.months) || [];
        const feedback = (snapshot && snapshot.feedback) || {};
        const counts = (snapshot && snapshot.counts) || { collected: 0, cards: 0, pending: 0 };

        const verdictOf = useMemo(
          () => (item) => (feedback[item.id] && feedback[item.id].verdict) || '',
          [feedback],
        );

        const allItems = useMemo(() => {
          const out = [];
          months.forEach((month) => {
            month.days.forEach((day) => {
              day.items.forEach((item) => out.push(item));
            });
          });
          return out;
        }, [months]);

        const hiddenDone = useMemo(
          () => allItems.filter((item) => DONE.indexOf(verdictOf(item)) >= 0).length,
          [allItems, verdictOf],
        );

        // 同一套筛选口径管左边的月历砖和右边的卡片：格子里有数，右栏也得看得见。
        const filteredMonths = useMemo(() => {
          return months
            .map((month) => {
              const byDate = {};
              let count = 0;
              let dayCount = 0;
              month.days.forEach((day) => {
                const kept = day.items.filter((item) => matchFilter(item, filter, verdictOf(item)));
                if (!kept.length) return;
                byDate[day.date] = kept;
                count += kept.length;
                dayCount += 1;
              });
              return { month: month.month, byDate, count, dayCount };
            })
            .filter((month) => month.count > 0);
        }, [months, filter, verdictOf]);

        const paneItems = useMemo(() => {
          if (selectedDay) {
            const out = [];
            months.forEach((month) => {
              month.days.forEach((day) => {
                if (day.date !== selectedDay) return;
                day.items.forEach((item) => {
                  if (matchFilter(item, filter, verdictOf(item))) out.push(item);
                });
              });
            });
            return out;
          }
          const out = [];
          months.forEach((month) => {
            month.days.forEach((day) => {
              day.items.forEach((item) => {
                if (matchFilter(item, filter, verdictOf(item))) out.push(item);
              });
            });
          });
          return out;
        }, [months, selectedDay, filter, verdictOf]);

        const sectionsCache = useMemo(() => {
          const map = {};
          allItems.forEach((item) => {
            map[item.id] = sectionsOf(item.body);
          });
          return map;
        }, [allItems]);

        const markVerdict = async (id, verdict) => {
          setFbBusyId(id);
          try {
            const response = await fetch(FEEDBACK_URL, {
              method: 'POST',
              headers: { 'content-type': 'application/json' },
              body: JSON.stringify({ id, verdict }),
            });
            const payload = await response.json();
            if (!payload || !payload.ok) throw new Error((payload && payload.error) || '反馈写入失败');
            setSnapshot((current) => (current ? { ...current, feedback: payload.feedback || {} } : current));
          } catch (failure) {
            setError(String((failure && failure.message) || failure));
          } finally {
            setFbBusyId('');
          }
        };

        const leavePanel = () => {
          if (layoutService && typeof layoutService.selectPanel === 'function') {
            try {
              layoutService.selectPanel(null);
            } catch {
              /* layout rejected the switch; stay on the page */
            }
          }
        };

        const pickDay = (date) => {
          setSelectedDay((current) => (current === date ? '' : date));
          setOpenId(null);
        };

        const pickFilter = (name) => {
          setFilter(name);
          setSelectedDay('');
          setOpenId(null);
        };

        const showTip = (date, items, node) => {
          if (!items.length) return;
          const rect = node.getBoundingClientRect();
          setTip({ date, items, left: rect.left + rect.width / 2, top: rect.bottom + 8 });
        };

        const content = [];

        content.push(
          h(
            'div',
            { className: 'kbv-head', key: 'head' },
            h('h1', { className: 'kbv-title' }, '收藏夹驾驶舱'),
            h(
              'span',
              { className: 'kbv-sub' },
              '按收藏时间排的月历砖',
              snapshot && snapshot.root ? ' · ' + snapshot.root : '',
              snapshot && snapshot.generatedAt ? ' · 读取于 ' + formatStamp(snapshot.generatedAt) : '',
            ),
            h(
              'div',
              { className: 'kbv-head-right' },
              h(
                'span',
                { className: 'kbv-counts' },
                '全库 ',
                h('b', null, allItems.length),
                ' 条 · 已隐藏 ',
                h('b', null, hiddenDone),
                ' 条',
              ),
              h(
                'button',
                {
                  type: 'button',
                  className: 'kbv-btn',
                  onClick: () => setNonce((value) => value + 1),
                  disabled: busy,
                  title: '重新读取 条目/ 与 素材/',
                },
                busy ? '读取中…' : '刷新',
              ),
              h('button', { type: 'button', className: 'kbv-btn kbv-btn-primary', onClick: leavePanel }, '← 返回会话'),
            ),
          ),
        );

        content.push(
          h(
            'div',
            { className: 'kbv-filterbar', key: 'filters' },
            FILTERS.map((name) =>
              h(
                'button',
                {
                  key: 'filter-' + name,
                  type: 'button',
                  className: 'kbv-filter' + (filter === name ? ' is-on' : ''),
                  'aria-pressed': filter === name ? 'true' : 'false',
                  onClick: () => pickFilter(name),
                },
                name,
              ),
            ),
            h(
              'span',
              { className: 'kbv-filter-note' },
              filter === '全部'
                ? hiddenDone
                  ? '已隐藏已做/沉淀/不用 ' + hiddenDone + ' 条（点「已做」可看）'
                  : '卡片 ' + counts.cards + ' 张 · 素材 ' + counts.collected + ' 条'
                : '筛出 ' + paneItems.length + ' / ' + allItems.length + ' 条',
            ),
          ),
        );

        if (error && !snapshot) {
          content.push(
            h(
              'div',
              { className: 'kbv-main', key: 'error-wrap' },
              h(
                'div',
                { className: 'kbv-left' },
                h(
                  'div',
                  { className: 'kbv-empty kbv-state-error' },
                  h('p', { className: 'kbv-state-title' }, '读不到知识库'),
                  h('p', { className: 'kbv-state-detail' }, error),
                  h('button', { type: 'button', className: 'kbv-btn', onClick: () => setNonce((value) => value + 1) }, '重试'),
                ),
              ),
              h('div', { className: 'kbv-right' }),
            ),
          );
        } else if (!snapshot) {
          content.push(
            h(
              'div',
              { className: 'kbv-main', key: 'skeleton-wrap' },
              h('div', { className: 'kbv-left' }, h('div', { className: 'kbv-skel' }), h('div', { className: 'kbv-skel' })),
              h('div', { className: 'kbv-right' }),
            ),
          );
        } else {
          const left = [];
          left.push(
            h(
              'p',
              { className: 'kbv-note', key: 'note' },
              '左边按「收到的那天」排：一个月一行摘要，点开才显示那月的月历砖，同时只展开一个月。同一天内按卡片价值排（立即可做 → 值得知道 → 收藏待用 → 不要照做 → 只留一句）。日期取自收藏总表的收藏时间，取不到才退回卡片里的采集时间或作品发布时间。',
            ),
          );
          if (error) {
            left.push(h('p', { className: 'kbv-note', key: 'stale' }, '这次刷新失败，下面是上一次读到的内容：' + error));
          }
          if (!filteredMonths.length) {
            left.push(h('div', { className: 'kbv-empty', key: 'empty' }, '这个筛选下没有卡片。切回「全部」看看别的。'));
          } else {
            // 按年分组，组内是折叠行；一次只展开一个月。
            const byYear = [];
            filteredMonths.forEach((month) => {
              const year = month.month.slice(0, 4) === '未标' ? '未标注' : month.month.slice(0, 4);
              let group = byYear.find((entry) => entry.year === year);
              if (!group) {
                group = { year, months: [] };
                byYear.push(group);
              }
              group.months.push(month);
            });
            byYear.forEach((group) => {
              left.push(h('div', { className: 'kbv-year', key: 'year-' + group.year }, group.year + ' 年'));
              group.months.forEach((month) => {
                const open = openMonth === month.month;
                left.push(
                  h(MonthFoldRow, {
                    key: 'fold-' + month.month,
                    month: month.month,
                    byDate: month.byDate,
                    count: month.count,
                    dayCount: month.dayCount,
                    open,
                    onToggle: () => {
                      setOpenMonth(open ? '' : month.month);
                      setSelectedDay('');
                      setOpenId(null);
                    },
                  }),
                );
                if (!open) return;
                left.push(
                  h(MonthTile, {
                    key: 'month-' + month.month,
                    month: month.month,
                    items: month.byDate,
                    count: month.count,
                    dayCount: month.dayCount,
                    isCurrent: filteredMonths[0] && filteredMonths[0].month === month.month,
                    selected: selectedDay,
                    onPick: pickDay,
                    onHover: showTip,
                    onLeave: () => setTip(null),
                    verdictOf,
                  }),
                );
              });
            });
          }

          const right = [];
          if (selectedDay) {
            right.push(h('h2', { key: 'rt' }, selectedDay + ' 星期' + (weekday(selectedDay) || '')));
            right.push(h('span', { className: 'kbv-right-sub', key: 'rs' }, paneItems.length + ' 条'));
          } else {
            right.push(h('h2', { key: 'rt' }, '最近收到的'));
            right.push(
              h('span', { className: 'kbv-right-sub', key: 'rs' }, '当前筛选共 ' + paneItems.length + ' 条，点左边日子看当天'),
            );
          }
          if (!paneItems.length) {
            right.push(h('div', { className: 'kbv-empty', key: 're' }, '这天没有卡片。'));
          } else {
            paneItems.slice(0, 40).forEach((item) => {
              right.push(
                h(CardRow, {
                  key: item.id,
                  item,
                  sections: sectionsCache[item.id] || {},
                  open: openId === item.id,
                  onToggle: () => setOpenId(openId === item.id ? null : item.id),
                  verdict: verdictOf(item),
                  fbBusy: fbBusyId === item.id,
                  onVerdict: markVerdict,
                }),
              );
            });
            if (paneItems.length > 40) {
              right.push(h('div', { className: 'kbv-empty', key: 'rmore' }, '还有 ' + (paneItems.length - 40) + ' 条，点日子分批看'));
            }
          }

          content.push(
            h(
              'div',
              { className: 'kbv-main', key: 'main' },
              h('div', { className: 'kbv-left' }, left),
              h('div', { className: 'kbv-right' }, right),
            ),
          );
        }

        content.push(
          h(
            'div',
            { className: 'kbv-foot', key: 'foot' },
            '抖音收藏夹 · build ' + (snapshot && snapshot.buildId ? snapshot.buildId : BUILD_ID),
          ),
        );

        const tipNode = tip
          ? h(
              'div',
              { className: 'kbv-tip', role: 'tooltip', key: 'tip' },
              h(
                'div',
                { className: 'kbv-tip-head' },
                h('span', { className: 'kbv-tip-date' }, tip.date),
                h('span', { className: 'kbv-tip-count' }, tip.items.length + ' 条'),
              ),
              h(
                'ul',
                { className: 'kbv-tip-list' },
                tip.items.slice(0, 8).map((item) =>
                  h(
                    'li',
                    { className: 'kbv-tip-item', key: item.id },
                    h('span', { className: 'kbv-tip-dot' }),
                    h('span', { className: 'kbv-tip-text' }, item.shortTitle || item.title || item.id),
                  ),
                ),
              ),
            )
          : null;

        return h(
          'div',
          { className: 'kbv-root' },
          h('style', { dangerouslySetInnerHTML: { __html: CSS } }),
          content,
          tipNode,
        );
      }

      function resolveLayout(ctx) {
        if (ctx && ctx.layout) return ctx.layout;
        if (ctx && typeof ctx.get === 'function') {
          try {
            return ctx.get('layout') || null;
          } catch {
            return null;
          }
        }
        return null;
      }

      return {
        name: PLUGIN,
        inject: ['slots', 'layout'],
        apply(ctx) {
          layoutService = resolveLayout(ctx);
          ctx.slots.inject('sidebar.panellist', () =>
            ctx.slots.register(
              {
                name: 'sidebar.panellist',
                id: PANEL_ID,
                order: 40,
                label: () => '抖音收藏夹',
              },
              SidebarIcon,
            ),
          );
          ctx.slots.inject('main', () => ctx.slots.register({ name: 'main', key: PANEL_ID }, CockpitPage));
        },
      };
    },
  });
})();
