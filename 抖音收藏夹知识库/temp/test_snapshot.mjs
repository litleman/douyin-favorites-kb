// 用一个假 ctx 跑插件 host 的 snapshot 路由，验证时间线与 flow 字段真的出得来。
// 跑法：node temp/test_snapshot.mjs（在知识库根目录，或任意目录——路径按脚本位置推）。
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const kb = path.resolve(here, '..');
const pluginSrc = path.resolve(
  here,
  '..',
  '..',
  'plugin',
  'kb-cockpit',
  'src',
  'host.js',
);

const host = await import(pathToFileURL(pluginSrc).href);

let handler = null;
const webServer = {
  register(spec) {
    handler = spec.handler;
    return () => {};
  },
};
const ctx = {
  get: (name) => (name === 'webServer' ? webServer : null),
  effect: (fn) => fn(),
  logger: { warn: (m) => console.log('[warn]', m) },
};

host.apply(ctx, { kbRoot: kb });
if (!handler) {
  console.error('[fail] 没有注册到 handler');
  process.exit(1);
}

let payload = null;
const response = {
  statusCode: 0,
  headers: {},
  setHeader(k, v) {
    this.headers[k] = v;
  },
  end(body) {
    payload = JSON.parse(body);
  },
};

await handler({ method: 'GET', url: '/api/view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81/snapshot' }, response);

const items = [];
for (const month of payload.months || []) {
  for (const day of month.days || []) items.push(...day.items);
}
const withFlow = items.filter((it) => it.flow && it.flow.next);
const nexts = {};
for (const it of items) nexts[it.flow.next.split('：')[0]] = (nexts[it.flow.next.split('：')[0]] || 0) + 1;

console.log('ok        =', payload.ok);
console.log('counts    =', JSON.stringify(payload.counts));
console.log('flow      =', JSON.stringify(payload.flow && payload.flow.counts));
console.log('stateAt   =', payload.flow && payload.flow.stateGeneratedAt);
console.log('months    =', (payload.months || []).length, 'items =', items.length, 'withFlow =', withFlow.length);
console.log('next      =', JSON.stringify(nexts));

const bySource = {};
for (const it of items) bySource[it.dateSource || '无日期'] = (bySource[it.dateSource || '无日期'] || 0) + 1;
console.log('dateSrc   =', JSON.stringify(bySource));

const top = (payload.months || []).slice(0, 3).map((m) => m.label + '(' + m.count + '条/' + m.dayCount + '天)');
console.log('topMonths =', top.join('  '));

const dated = items.filter((it) => it.date);
const sorted = dated.every((it, i) => i === 0 || dated[i - 1].date >= it.date);
console.log('dateDesc  =', sorted);

const preferred = ['7705520898169720091', '7712853855332339817'];
const sample =
  preferred.map((id) => items.find((it) => it.id === id)).find(Boolean) || items[0];
console.log(
  'sample    =',
  JSON.stringify(
    sample && {
      id: sample.id,
      date: sample.date,
      dateSource: sample.dateSource,
      short: sample.shortTitle,
      valueTag: sample.valueTag,
      card: sample.cardPath,
      material: sample.materialPath,
      flow: sample.flow,
    },
  ),
);

const problems = [];
if (!payload.ok) problems.push('snapshot not ok');
if (!items.length) problems.push('no items');
if (withFlow.length !== items.length) problems.push('部分条目缺 flow.next');
if (!(payload.flow && payload.flow.stateGeneratedAt)) problems.push('没读到 状态.json 的 generated_at');
if (!sample || !sample.cardPath || !sample.materialPath) problems.push('cardPath/materialPath 缺失');
if (!sorted) problems.push('日期不是倒序');
if (!dated.length) problems.push('没有任何条目拿到日期');
console.log(problems.length ? '[fail] ' + problems.join('; ') : '[ok] snapshot 字段齐全');
process.exit(problems.length ? 1 : 0);
