// Host half: serves the knowledge-base snapshot for the client page.
import { promises as fs } from 'node:fs';
import path from 'node:path';

const NAME = 'view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81';
const ROUTE = '/api/view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81';
const FEEDBACK_FILE = '反馈.json';
const SHORT_TITLE_FILE = '短标题.json';
const VERDICTS = ['用', '收藏待用', '沉淀', '不用'];
const KB_DIRNAME = '抖音收藏夹知识库';
const BUILD_ID = '__BUILD_ID__';

// Static reference figures of the collection itself (from the collection index,
// not derivable from 条目/ 素材/). The three counters below are live.
const COLLECTION_REFERENCE = { folders: 53, items: 235, videos: 197, images: 38 };

export const inject = ['webServer'];
export const name = NAME;

const KEY_RE = /^[-*]\s*(来源|收藏夹|类型|价值|素材|标题|作者|时长|证据等级|形式|采集于)\s*[:：]\s*(.+)$/;

function stripEmphasis(value) {
  return String(value == null ? '' : value)
    .replace(/\*\*/g, '')
    .replace(/`/g, '')
    .trim();
}

function splitParts(value) {
  return String(value || '')
    .split(/[｜|]/)
    .map((part) => part.trim())
    .filter(Boolean);
}

function parseCollection(value) {
  const out = { folder: '', duration: '', pageLabel: '', collectedAt: '' };
  for (const part of splitParts(value)) {
    const duration = /时长\s*([0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?)/.exec(part);
    if (duration) {
      out.duration = duration[1];
      continue;
    }
    const pages = /图文[^0-9]*([0-9]+)\s*页/.exec(part);
    if (pages) {
      out.pageLabel = '图文 ' + pages[1] + ' 页';
      continue;
    }
    const date = /采集于\s*([0-9]{4}-[0-9]{2}-[0-9]{2})/.exec(part);
    if (date) {
      out.collectedAt = date[1];
      continue;
    }
    if (!out.folder) out.folder = stripEmphasis(part);
  }
  return out;
}

function parseTypeAndValue(rawType, rawValue) {
  const types = [];
  let value = stripEmphasis(rawValue);
  for (const part of splitParts(rawType)) {
    const valueMatch = /^价值\s*[:：]\s*(.*)$/.exec(part);
    if (valueMatch) {
      if (!value) value = stripEmphasis(valueMatch[1]);
      continue;
    }
    const typeMatch = /^类型\s*[:：]\s*(.*)$/.exec(part);
    types.push(stripEmphasis(typeMatch ? typeMatch[1] : part));
  }
  return { typeLabel: types.filter(Boolean).join(' + '), valueLabel: value };
}

function formatDuration(seconds) {
  const total = Math.round(Number(seconds));
  if (!Number.isFinite(total) || total <= 0) return '';
  const minutes = Math.floor(total / 60);
  const rest = total % 60;
  return String(minutes).padStart(2, '0') + ':' + String(rest).padStart(2, '0');
}

function parseCard(text, id) {
  const lines = String(text || '').split(/\r?\n/);
  let headerEnd = lines.length;
  for (let i = 0; i < lines.length; i += 1) {
    if (/^##\s+/.test(lines[i])) {
      headerEnd = i;
      break;
    }
  }

  let title = '';
  const fields = {};
  for (let i = 0; i < headerEnd; i += 1) {
    const line = lines[i];
    if (!title) {
      const heading = /^#\s+(.+?)\s*$/.exec(line.trim());
      if (heading) {
        title = heading[1];
        continue;
      }
    }
    const match = KEY_RE.exec(line.trim());
    if (!match) continue;
    const key = match[1];
    const value = match[2].trim();
    if (!value) continue;
    fields[key] = fields[key] ? fields[key] + ' ' + value : value;
  }

  const collection = parseCollection(fields['收藏夹'] || '');
  const typed = parseTypeAndValue(fields['类型'] || '', fields['价值'] || '');
  const source = /(https?:\/\/\S+)/.exec(fields['来源'] || '');
  const bodyText = lines.slice(headerEnd).join('\n').trim();

  return {
    id,
    title,
    folder: collection.folder,
    duration: collection.duration,
    pageLabel: collection.pageLabel,
    collectedAt: collection.collectedAt,
    typeLabel: typed.typeLabel,
    valueLabel: typed.valueLabel,
    url: source ? source[1] : '',
    materials: fields['素材'] || '',
    author: stripEmphasis(fields['作者'] || ''),
    form: stripEmphasis(fields['形式'] || ''),
    evidence: (fields['证据等级'] || '').trim().slice(0, 1).toUpperCase(),
    summary: insideSummary(bodyText),
    body: bodyText,
  };
}

function insideSummary(body) {
  const text = String(body || '');
  if (!text) return '';
  const lines = text.split(/\r?\n/);
  let start = -1;
  for (let i = 0; i < lines.length; i += 1) {
    if (/^##\s*一句话/.test(lines[i].trim())) {
      start = i + 1;
      break;
    }
  }
  const pick = (from) => {
    for (let i = from; i < lines.length; i += 1) {
      const line = lines[i].trim();
      if (!line) continue;
      if (/^#{1,6}\s/.test(line)) return '';
      const plain = stripEmphasis(line.replace(/^[-*>+]\s*/, ''))
        .replace(/\*+/g, '')
        .replace(/^[_~]+|[_~]+$/g, '')
        .trim();
      if (plain) return plain;
    }
    return '';
  };
  let summary = start >= 0 ? pick(start) : '';
  if (!summary) {
    for (let i = 0; i < lines.length; i += 1) {
      if (/^##\s/.test(lines[i].trim())) {
        summary = pick(i + 1);
        break;
      }
    }
  }
  if (summary.length > 110) summary = summary.slice(0, 108) + '…';
  return summary;
}

// 卡片的价值档，决定同一收藏夹里谁排前面。档位顺序是"该不该动手"，不是"好不好"。
const VALUE_ORDER = [
  ['立即', 0],
  ['马上', 0],
  ['值得知道', 1],
  ['收藏待用', 2],
  ['暂不使用', 2],
  ['不要照做', 3],
  ['只留一句', 4],
  ['没关系', 4],
];

function valueRank(label) {
  const text = String(label || '');
  for (const pair of VALUE_ORDER) {
    if (text.indexOf(pair[0]) >= 0) return pair[1];
  }
  return text ? 5 : 6;
}

// 价值档的短标签：卡片里的长句（「值得装，但先等 Windows 侧两个 bug」）在格子里
// 放不下，短标签只说档位，长判断留在卡片正文里。
const VALUE_TAGS = { 0: '立即可做', 1: '值得知道', 2: '收藏待用', 3: '不要照做', 4: '只留一句' };

function valueTag(label) {
  const text = stripEmphasis(label);
  if (!text) return '未标注';
  const rank = valueRank(text);
  if (VALUE_TAGS[rank]) return VALUE_TAGS[rank];
  const head = text.split(/[—（(，,；;：:]/)[0].trim();
  if (head && head.length <= 8) return head;
  return '其他';
}

// 时间线的日期口径（口径写在 README「时间线的日期口径」一节）：
// ① 收藏总表的 collect_time（什么时候收进收藏夹，最准）
// ② 卡片头部的「采集于」
// ③ aweme_id 高 32 位反推的作品发布时间（兜底）
// 收藏总表在知识库外面（工作区里的 视频分段取帧/收藏夹/），从知识库根往上找。
async function findCollectionTimes(root) {
  const map = new Map();
  let dir = root;
  for (let depth = 0; depth < 4; depth += 1) {
    const file = path.join(dir, '视频分段取帧', '收藏夹', '收藏总表', 'items.json');
    const raw = await readJson(file);
    if (raw && Array.isArray(raw.items)) {
      for (const row of raw.items) {
        const id = String((row && row.aweme_id) || '').trim();
        const time = String((row && row.collect_time) || '').trim();
        if (id && time) map.set(id, time.slice(0, 10));
      }
      if (map.size) return map;
    }
    const parent = path.dirname(dir);
    if (!parent || parent === dir) break;
    dir = parent;
  }
  return map;
}

async function readShortTitles(root) {
  const raw = await readJson(path.join(root, SHORT_TITLE_FILE));
  const map = new Map();
  if (raw && typeof raw === 'object' && raw.map && typeof raw.map === 'object') {
    for (const [id, value] of Object.entries(raw.map)) {
      const text = typeof value === 'string' ? value.trim() : '';
      if (text) map.set(String(id), text);
    }
  }
  return map;
}

// aweme_id 的高 32 位是秒级时间戳。统一按 UTC+8 折算年月日，和采集脚本同一口径。
function publishedDate(id) {
  try {
    const guess = Number(BigInt(String(id)) >> 32n);
    if (!(guess > 1000000000 && guess < 2000000000)) return '';
    const shifted = new Date(guess * 1000 + 8 * 3600 * 1000);
    const pad = (value) => String(value).padStart(2, '0');
    return (
      shifted.getUTCFullYear() +
      '-' +
      pad(shifted.getUTCMonth() + 1) +
      '-' +
      pad(shifted.getUTCDate())
    );
  } catch {
    return '';
  }
}

// 一条卡片的日期与它的来源。三个口径按可信度排：收藏总表 > 卡片「采集于」> 作品发布时间。
function timelineDate(card, id, collectTimes) {
  const collected = collectTimes.get(String(id));
  if (collected) return { date: collected, dateSource: '收藏时间' };
  const fromCard = String((card && card.collectedAt) || '').trim().slice(0, 10);
  if (/^\d{4}-\d{2}-\d{2}$/.test(fromCard)) return { date: fromCard, dateSource: '采集于' };
  const guess = publishedDate(id);
  if (guess) return { date: guess, dateSource: '发布时间' };
  return { date: '', dateSource: '' };
}

function monthLabel(month) {
  const match = /^(\d{4})-(\d{2})$/.exec(month);
  if (!match) return '日期未标注';
  return match[1] + ' 年 ' + Number(match[2]) + ' 月';
}

async function readText(filePath) {
  try {
    return await fs.readFile(filePath, 'utf8');
  } catch {
    return '';
  }
}

async function readJson(filePath) {
  try {
    return JSON.parse(await fs.readFile(filePath, 'utf8'));
  } catch {
    return null;
  }
}

// 状态.json 由知识库根目录的 状态.py 生成（只读扫描）。它给每条素材一条
// 「完整 / 部分 / 空 + flags」，缺这一项就退化成"只有卡片"，页面照样能开。
async function readState(root) {
  const raw = await readJson(path.join(root, '状态.json'));
  const byId = new Map();
  const meta = { generatedAt: '', todoCount: 0, prescreen: null, sourceStatus: {}, sourceFlags: {} };
  if (!raw || typeof raw !== 'object') return { byId, meta };
  for (const row of Array.isArray(raw.items) ? raw.items : []) {
    if (row && row.id) byId.set(String(row.id), row);
  }
  meta.generatedAt = typeof raw.generated_at === 'string' ? raw.generated_at : '';
  meta.todoCount = Number(raw.todo_count) || 0;
  meta.prescreen = raw.prescreen || null;
  meta.sourceStatus = raw.source_status || {};
  meta.sourceFlags = raw.source_flags || {};
  return { byId, meta };
}

// 「下一步」只回答一件事：这条现在卡在哪个动作上。顺序即优先级。
function nextStepOf(info) {
  if (!info.carded) return '写卡';
  if (info.status === '空') return '重采或标不可得';
  if (info.status === '部分') return info.flags.length ? '补采：' + info.flags.join('·') : '补采';
  if (!info.evidence) return '补证据等级';
  if (!info.verdict) return '等你表态';
  if (info.verdict === '收藏待用') return '已排期';
  return '已闭环';
}

async function safeReaddir(dir) {
  try {
    return await fs.readdir(dir, { withFileTypes: true });
  } catch {
    return [];
  }
}

async function isKnowledgeBase(dir) {
  try {
    const stat = await fs.stat(path.join(dir, '条目'));
    if (!stat.isDirectory()) return false;
    const materials = await fs.stat(path.join(dir, '素材'));
    return materials.isDirectory();
  } catch {
    return false;
  }
}

async function probeBase(base) {
  if (!base) return null;
  const candidates = [base, path.join(base, KB_DIRNAME)];
  for (const candidate of candidates) {
    if (await isKnowledgeBase(candidate)) return candidate;
  }
  let current = base;
  for (let depth = 0; depth < 3; depth += 1) {
    const parent = path.dirname(current);
    if (!parent || parent === current) break;
    current = parent;
    const candidate = path.join(current, KB_DIRNAME);
    if (await isKnowledgeBase(candidate)) return candidate;
  }
  return null;
}

function candidateBases(ctx, config) {
  const bases = [];
  const push = (value) => {
    if (typeof value === 'string' && value.trim()) bases.push(value.trim());
  };
  if (config && typeof config === 'object') push(config.kbRoot);
  try {
    const workingDirectory = ctx.get ? ctx.get('workingDirectory') : null;
    if (workingDirectory) {
      push(workingDirectory.defaultDirectory);
      const current = typeof workingDirectory.get === 'function' ? workingDirectory.get() : '';
      push(current);
    }
  } catch {
    /* service unavailable in this composition */
  }
  try {
    const registry = ctx.get ? ctx.get('workspaceRegistry') : null;
    const list = registry && typeof registry.list === 'function' ? registry.list() : [];
    for (const workspace of list || []) {
      if (workspace) push(workspace.path || workspace.directory || '');
    }
  } catch {
    /* service unavailable in this composition */
  }
  push(process.cwd());
  return bases;
}

async function resolveRoot(ctx, config) {
  for (const base of candidateBases(ctx, config)) {
    const found = await probeBase(base);
    if (found) return found;
  }
  return null;
}

async function readMaterials(dir) {
  const materials = new Map();
  for (const entry of await safeReaddir(dir)) {
    if (!entry.isDirectory()) continue;
    const meta = await readJson(path.join(dir, entry.name, 'meta.json'));
    const pages = Array.isArray(meta && meta.pages) ? meta.pages.length : 0;
    materials.set(entry.name, {
      id: entry.name,
      meta,
      pages,
      dir: path.join(dir, entry.name),
    });
  }
  return materials;
}

async function buildSnapshot(ctx, config) {
  const root = await resolveRoot(ctx, config);
  if (!root) {
    return {
      ok: false,
      error:
        '没有找到「' +
        KB_DIRNAME +
        '」目录（需要同时含 条目/ 与 素材/）。可在插件配置里用 kbRoot 指定知识库路径。',
      searchedFrom: candidateBases(ctx, config).slice(0, 6),
    };
  }

  const cardsDir = path.join(root, '条目');
  const materialsDir = path.join(root, '素材');
  const materials = await readMaterials(materialsDir);
  const feedback = await readFeedback(root);
  const state = await readState(root);
  const collectTimes = await findCollectionTimes(root);
  const shortTitles = await readShortTitles(root);
  const infoFor = (id) => {
    const row = state.byId.get(id) || {};
    return {
      status: row.status || '',
      flags: row.flags || [],
      evidence: row.evidence || '',
      verdict: (feedback[id] && feedback[id].verdict) || '',
    };
  };
  const cards = [];

  for (const entry of await safeReaddir(cardsDir)) {
    if (!entry.isFile()) continue;
    if (!/\.(md|markdown)$/i.test(entry.name)) continue;
    // 下划线开头的文件是脚手架（`_模板.md`），不是条目，计入会把卡片数多算一张。
    if (entry.name.startsWith('_')) continue;
    const id = entry.name.replace(/\.(md|markdown)$/i, '');
    const filePath = path.join(cardsDir, entry.name);
    const parsed = parseCard(await readText(filePath), id);
    const material = materials.get(id);
    cards.push(
      normalizeItem(
        parsed,
        material,
        '条目/' + entry.name,
        true,
        infoFor(id),
        timelineDate(parsed, id, collectTimes),
        shortTitles.get(id) || '',
      ),
    );
  }

  const cardIds = new Set(cards.map((item) => item.id));
  const pending = [];
  for (const material of materials.values()) {
    if (cardIds.has(material.id)) continue;
    const meta = material.meta || {};
    pending.push(
      normalizeItem(
        {
          id: material.id,
          title: stripEmphasis(meta.title || material.id),
          folder: stripEmphasis(meta.folder || ''),
          duration: formatDuration(meta.duration),
          pageLabel: meta.kind === 'image' && material.pages ? '图文 ' + material.pages + ' 页' : '',
          collectedAt: '',
          typeLabel: '',
          valueLabel: '',
          url: typeof meta.url === 'string' ? meta.url : '',
          body: '',
        },
        material,
        '素材/' + material.id,
        false,
        infoFor(material.id),
        timelineDate({ collectedAt: '' }, material.id, collectTimes),
        shortTitles.get(material.id) || '',
      ),
    );
  }

  const items = cards.concat(pending);

  // 时间线：按「收到的那天」分月分天，不按收藏夹分。
  const byMonth = new Map();
  for (const item of items) {
    const month = (item.date || '未标注').slice(0, 7);
    if (!byMonth.has(month)) byMonth.set(month, new Map());
    const days = byMonth.get(month);
    const day = item.date || '未标注';
    if (!days.has(day)) days.set(day, []);
    days.get(day).push(item);
  }

  const months = Array.from(byMonth.entries())
    .map(([month, days]) => {
      const dayList = Array.from(days.entries())
        .map(([date, dayItems]) => ({
          date,
          items: dayItems.sort((left, right) => {
            // 同一天：已建卡在前，再按价值档（立即做 > 值得知道 > 收藏待用 > 不要照做 > 只留一句）。
            if (!!left.card !== !!right.card) return left.card ? -1 : 1;
            if (left.valueRank !== right.valueRank) return left.valueRank - right.valueRank;
            return left.id < right.id ? 1 : left.id > right.id ? -1 : 0;
          }),
        }))
        .sort((left, right) => (left.date < right.date ? 1 : left.date > right.date ? -1 : 0));
      return {
        month,
        label: monthLabel(month),
        days: dayList,
        count: dayList.reduce((sum, day) => sum + day.items.length, 0),
        dayCount: dayList.length,
      };
    })
    .sort((left, right) => (left.month < right.month ? 1 : left.month > right.month ? -1 : 0));

  const collected = materials.size;
  const cardCount = cards.length;

  // 页头那排数字：状态.py 的口径（全部素材）与卡片视角的口径分开记，
  // 免得两处对不上时又要翻脚本。
  const flowCounts = { 完整: 0, 部分: 0, 空: 0, 无卡: 0, 未评级: 0, 待核实: 0, 待表态: 0, 可沉淀: 0 };
  for (const item of items) {
    const f = item.flow;
    if (!item.card) flowCounts.无卡 += 1;
    if (f.status && flowCounts[f.status] !== undefined) flowCounts[f.status] += 1;
    if (item.card && !f.evidence) flowCounts.未评级 += 1;
    // 待核实只收"已知有问题"的：等级 D，或采集不完整又没评级。
    // 老卡普遍没评级，全算进来会让这个筛选等于"全部"，反而没人用。
    if (item.card && (f.evidence === 'D' || (!f.evidence && f.status && f.status !== '完整'))) flowCounts.待核实 += 1;
    if (!f.verdict) flowCounts.待表态 += 1;
    if (item.card && (f.verdict === '' || f.verdict === '收藏待用') && /沉淀|只留一句|值得知道/.test(item.valueLabel || '')) {
      flowCounts.可沉淀 += 1;
    }
  }

  return {
    ok: true,
    buildId: BUILD_ID,
    root,
    generatedAt: new Date().toISOString(),
    counts: {
      collected,
      cards: cardCount,
      pending: Math.max(0, collected - cardCount),
    },
    reference: COLLECTION_REFERENCE,
    flow: {
      counts: flowCounts,
      stateGeneratedAt: state.meta.generatedAt,
      todoCount: state.meta.todoCount,
      prescreen: state.meta.prescreen,
      sourceStatus: state.meta.sourceStatus,
      sourceFlags: state.meta.sourceFlags,
    },
    months,
    feedback,
  };
}

function normalizeItem(card, material, relativePath, hasCard, info = {}, timeline = {}, shortTitle = '') {
  const meta = (material && material.meta) || {};
  // 采集脚本写的 kind 是 images / video（不是 image）。
  const kind = meta.kind === 'images' ? 'image' : meta.kind === 'video' ? 'video' : card.pageLabel ? 'image' : 'video';
  const duration = card.duration || formatDuration(meta.duration);
  const pageLabel = card.pageLabel || (kind === 'image' && material && material.pages ? '图文 ' + material.pages + ' 页' : '');
  const flow = {
    status: info.status || '',
    flags: Array.isArray(info.flags) ? info.flags : [],
    evidence: card.evidence || info.evidence || '',
    verdict: info.verdict || '',
    carded: hasCard,
  };
  return {
    id: card.id,
    title: card.title || stripEmphasis(meta.title) || card.id,
    shortTitle: shortTitle || '',
    folder: card.folder || stripEmphasis(meta.folder) || '',
    kind,
    duration: kind === 'image' ? pageLabel || duration : duration,
    pageLabel,
    collectedAt: card.collectedAt,
    date: timeline.date || '',
    dateSource: timeline.dateSource || '',
    typeLabel: card.typeLabel,
    valueLabel: card.valueLabel,
    valueTag: valueTag(card.valueLabel),
    author: card.author || '',
    form: card.form || '',
    url: card.url || (typeof meta.url === 'string' ? meta.url : ''),
    card: hasCard,
    path: relativePath,
    cardPath: hasCard ? relativePath : '',
    materialPath: material ? '素材/' + material.id : '',
    summary: card.summary || stripEmphasis(meta.desc || '') || '',
    valueRank: valueRank(card.valueLabel),
    body: card.body,
    flow: {
      status: flow.status,
      flags: flow.flags,
      evidence: flow.evidence,
      verdict: flow.verdict,
      next: nextStepOf(flow),
    },
  };
}

function sendJson(response, statusCode, payload) {
  const body = JSON.stringify(payload);
  response.statusCode = statusCode;
  response.setHeader('content-type', 'application/json; charset=utf-8');
  response.setHeader('cache-control', 'no-store');
  response.setHeader('content-length', Buffer.byteLength(body));
  response.end(body);
}

// 反馈表：`反馈.json` 里除了 aweme_id 还有 `_说明`/`_作用`/`示例` 三个说明键，读写都要留着。
async function readFeedback(root) {
  const raw = await readJson(path.join(root, FEEDBACK_FILE));
  const out = {};
  if (raw && typeof raw === 'object') {
    for (const [key, value] of Object.entries(raw)) {
      if (key.startsWith('_') || key === '示例') continue;
      if (!/^\d{6,}$/.test(key)) continue;
      if (!value || typeof value !== 'object') continue;
      const verdict = VERDICTS.includes(value.verdict) ? value.verdict : '';
      if (!verdict) continue;
      out[key] = {
        verdict,
        when: typeof value.when === 'string' ? value.when : '',
        note: typeof value.note === 'string' ? value.note : '',
      };
    }
  }
  return out;
}

function today() {
  const now = new Date();
  const pad = (n) => String(n).padStart(2, '0');
  return now.getFullYear() + '-' + pad(now.getMonth() + 1) + '-' + pad(now.getDate());
}

// 写回时先读原文件、只改目标 id，再整体原子替换（.tmp + rename），
// 免得写一半崩掉把别人手工填的历史 verdict 全丢了。
async function writeFeedback(root, id, verdict, note) {
  const file = path.join(root, FEEDBACK_FILE);
  let doc = (await readJson(file)) || {};
  if (typeof doc !== 'object' || Array.isArray(doc)) doc = {};
  if (!verdict) {
    delete doc[id];
  } else {
    doc[id] = { verdict, when: today(), note: typeof note === 'string' ? note : '' };
  }
  const tmp = file + '.tmp';
  await fs.writeFile(tmp, JSON.stringify(doc, null, 2) + '\n', 'utf8');
  await fs.rename(tmp, file);
  return readFeedback(root);
}

async function readBody(request, limit = 64 * 1024) {
  const chunks = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > limit) throw new Error('body too large');
    chunks.push(chunk);
  }
  const text = Buffer.concat(chunks).toString('utf8');
  return text ? JSON.parse(text) : {};
}

export function apply(ctx, config) {
  const webServer = (ctx.get ? ctx.get('webServer') : null) || ctx.webServer;
  if (!webServer || typeof webServer.register !== 'function') {
    if (ctx.logger && typeof ctx.logger.warn === 'function') {
      ctx.logger.warn('[' + NAME + '] webServer service unavailable; snapshot route not registered');
    }
    return;
  }

  ctx.effect(() => {
    const dispose = webServer.register({
      kind: 'prefix',
      path: ROUTE,
      handler: async (request, response) => {
        const method = String((request && request.method) || 'GET').toUpperCase();
        try {
          const url = new URL((request && request.url) || '/', 'http://localhost');
          if (url.pathname === ROUTE + '/feedback') {
            if (method !== 'POST') {
              sendJson(response, 405, { ok: false, error: 'method not allowed' });
              return;
            }
            const root = await resolveRoot(ctx, config);
            if (!root) {
              sendJson(response, 404, { ok: false, error: 'knowledge base not found' });
              return;
            }
            const body = await readBody(request);
            const id = String(body.id || '').trim();
            const verdict = String(body.verdict || '').trim();
            if (!/^\d{6,}$/.test(id)) {
              sendJson(response, 400, { ok: false, error: 'bad id' });
              return;
            }
            if (verdict && !VERDICTS.includes(verdict)) {
              sendJson(response, 400, { ok: false, error: 'bad verdict', allowed: VERDICTS });
              return;
            }
            const feedback = await writeFeedback(root, id, verdict, body.note);
            sendJson(response, 200, { ok: true, id, verdict: verdict || null, feedback });
            return;
          }
          if (method !== 'GET' && method !== 'HEAD') {
            sendJson(response, 405, { ok: false, error: 'method not allowed' });
            return;
          }
          if (url.pathname === ROUTE || url.pathname === ROUTE + '/' || url.pathname === ROUTE + '/snapshot') {
            sendJson(response, 200, await buildSnapshot(ctx, config));
            return;
          }
          sendJson(response, 404, { ok: false, error: 'not found' });
        } catch (error) {
          sendJson(response, 500, {
            ok: false,
            error: error && error.message ? error.message : String(error),
          });
        }
      },
    });
    return () => {
      try {
        dispose();
      } catch {
        /* already disposed */
      }
    };
  }, NAME + ': snapshot route');

  if (ctx.logger && typeof ctx.logger.info === 'function') {
    ctx.logger.info('[' + NAME + '] snapshot route ' + ROUTE + ' ready (build ' + BUILD_ID + ')');
  }
}

export default { name: NAME, inject, apply };
