# 收藏夹驾驶舱（按时间排序）

左侧栏一个「抖音收藏夹」入口 + 一个独立主区面板：按「收到的那天」排成一条月历砖时间线，
点有数字的日子看当天收了什么，点开看卡片正文。

版式取自 `设计重画_时间线` 的 B 版（月历砖），配色与字体自带（`--pod-*` token + 自带的 Fusion Pixel 12px 像素字体），
不继承宿主的 `--dsw-alias-*`，因此在深浅两种外观下都不会白底白字。

## 数据来源

Host 半在运行时解析知识库根目录（`config.kbRoot` → `workingDirectory.defaultDirectory` → `workspaceRegistry.list()` 各条 path → `process.cwd()`，每层向上探 3 层，命中条件是同时存在 `条目/` 与 `素材/` 两个目录），直接读磁盘：

- `条目/<aweme_id>.md`：卡片正文与头部字段（`来源` / `收藏夹` / `类型` / `价值` / `素材` / `形式` / `采集于` / `证据等级`）。
- `素材/<aweme_id>/meta.json`：标题、时长、类型、原视频链接；`素材/` 下没有卡片的目录会作为「待建卡」条目出现。
- `状态.json`（由知识库根目录的 `状态.py` 生成，只读）：每条素材的采集完整度与 flags。
- `反馈.json`：四个反馈按钮的判定（`用` / `收藏待用` / `沉淀` / `不用`）。
- `短标题.json`（知识库根目录，`{ "map": { "<aweme_id>": "<短标题>" } }`）：卡片在时间线上的短标题。

## 时间线的日期口径

三个来源按可信度排，取第一个能取到的：

1. **收藏时间** —— 收藏总表 `视频分段取帧/收藏夹/收藏总表/items.json` 的 `collect_time`（什么时候收进收藏夹，最准）。
   该表在知识库外面，Host 半从知识库根往上探 4 层去找。
2. **采集于** —— 卡片头部的 `采集于` 字段。
3. **发布时间** —— 由 `aweme_id` 的高 32 位反推（统一按 UTC+8 折算），兜底。

拿不到日期的归到「未标注」月块，卡片仍然显示，只是日期写成「日期不详」。
对外只精确到「年-月-日」。

## 顶栏与筛选

- 顶栏数字全部实时推导：全库条数 = 已建卡 + 待建卡；已隐藏 = 判定为「用/沉淀/不用」的条目数。
- 筛选条：全部 / 待核实 / 待表态 / 可沉淀 / 已做。同一套筛选口径同时管左边的月历砖和右边的卡片列。
- 「已做」默认隐藏（点「已做」才翻出来看）；筛选后右侧卡列不会漏出被过滤掉的条目。

## 结构

- `dist/index.js` — Host 半：注册 `GET /api/view-b9bc4dcc-dd4a-4056-a7f6-01c7f83e5f81/snapshot` 返回快照（含 `months` 时间线）。
- `dist/client.js` — Client 半：`sidebar.panellist` 图标入口（id 即 main panel key `knowledge-cockpit`）与 `main` 面板组件。
- `src/` — 两者源码；`build.mjs` 由源码生成 `dist/` 并自检。
- `assets/` — 4 款 Fusion Pixel 12px woff2（OFL-1.1，附 `OFL.txt`）。客户端按 `/plugins/dsh-kb-cockpit/assets/<file>` 引用，
  这条路由要求 `package.json` 的 `exports` 里声明 `"./assets/*": "./assets/*"`，且**改完要重启 DSH** 才生效。
- `locale/*.json` — 插件标题与描述；`icon.svg` — 侧栏图标。

## 构建

```powershell
node build.mjs
```

构建会写入 `dist/`，然后校验 Host 导出、Client 的 `__ModuleLoader__` 工厂、两个 slot 注册（`sidebar.panellist` 的 id 必须等于 `main` 的 key）、`exports` 与 `cordis.patch.yml` 结构；任一项不通过即失败。

## 验收三步

1. `node --check src/host.js`、`node --check src/client.js`
2. 插件目录 `node build.mjs` → 必须看到 `build ok`
3. 知识库根目录 `node temp/test_snapshot.mjs` → 必须 `[ok] snapshot 字段齐全`（items 与 withFlow 数量相等、日期倒序、cardPath/materialPath 非空）

**注意**：`dist/` 重建只换客户端 bundle，宿主侧代码在 DSH 进程内存里；`src/host.js` 改完要重启 DSH 才生效。

## 安装

本包按 DSH bundle 约定提供 `package.json` 的 `dsh.bundle.patch` 与 `cordis.patch.yml`，安装时由插件管理器插入一个 Loader 条目（id 前缀为包名），卸载时随包一并移除。
