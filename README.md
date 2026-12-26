# trading-ideas

交易想法、Pine Script 研读和读书笔记。附带一个 GitHub Pages 静态站当 UI：

👉 https://yingliupabot.github.io/reading/

## 给贡献者（Muse、Claude 和以后来的）

- 动手前先读 [`AGENT.md`](AGENT.md)，规则只有这一份正本。每天挖点子的，再读 [`trading-ideas/RULES-daily-hunt.md`](trading-ideas/RULES-daily-hunt.md)。
- 规则改过什么，看 `AGENT.md` 开头的「规则改动记录」。最近一次是 2026-12-25：测过的点子只有四种结论，初筛高分、初筛及格、初筛不及格、不打分。
- 提交前跑 `npm run dupes`，没过不许提交。重复的内容、没按现行标准判的新点子，都会在这里被拦下。

<!-- README-INDEX:START -->
## 📊 统计

- **已发布笔记**: 17 篇（交易研读 14 篇 + 读书笔记 3 篇）
- **点子库**: 1398 条（初筛高分 2 · 初筛及格 10 · 初筛不及格 1110 · 不打分 139 · 还没测 137）
- **高分和及格**: NQ 纽约时段噪声区突破（Zarattini et al. 2024）（初筛高分，OMS 没过）、QQQ 持有 + TQQQ 5 分钟 ORB 精选版（Aziz & Zarattini）（初筛及格）、快 alpha 执行叠加的日内趋势策略 SPY（Concretum）（初筛及格）、NAS100 5 分钟趋势（Darthh / NasdaqBacktests）：EMA + 效率比 + 噪声带日内趋势（初筛及格）、HAA-Gated Triplet（BestFolio / Baltassar）（初筛及格）、TFAA三重资产配置：TIP金丝雀开关+Global10动量前6最小方差（36月协方差收缩50%、单票≤25%）（初筛及格）、QQQ每月第三周五开盘做空收盘平（到期日当日）（初筛及格）、KH-002 TIP 门控跨资产轮动（Tactfolio @koryhoang）（初筛及格）、QQQ 噪声区日内动量（Zarattini, Aziz & Barbon，作者 2024-08 用在 QQQ 上的同一套规则）（初筛高分，OMS 没过）、PhotonTest Classic ETF Portfolio 五规则复合（Leverage=1 版）（初筛及格）、美债月末最后 3 天 IEF（Hartley & Schwarz 2019）（初筛及格）、商品 basis-momentum 和偏度各一半（r944、r945 的抢救版）（初筛及格）
- **读书笔记**: 《逃不开的经济周期》已发布 3 / 33 章
- **世界地图词条**: 37 条
- **最后更新**: 2026-12-26（以 catalog.json 为准；见下方自动同步）

## 🗂️ 按类别浏览

| 类别 | 篇数 |
| --- | ---: |
| 交易研读 | 14 篇 |
| 读书笔记 | 3 篇 |
| 点子库（全部状态，见 trading-ideas/ideas/） | 1398 条 |

## 📑 文章列表

| 标题 | 日期 | 分类 |
| --- | --- | --- |
| [AQR Century 分资产因子 Intl Stock Selection Momentum 月频多空](trading-ideas/factors/aqr-century-intl-stock-selection-momentum/) | 2026-12-20 | 交易研读 |
| [AQR Century 分资产因子 Intl Stock Selection Multi-style 月频多空](trading-ideas/factors/aqr-century-intl-stock-selection-multi-style/) | 2026-12-20 | 交易研读 |
| [追涨杀跌到底亏在哪：Emma 模拟器十年回测细读（两份报告合并）](trading-ideas/papers/emma-simulator/) | 2026-12-12 | 交易研读 |
| [ShortInterest：做空比率截面多空（Dechow et al. 2001）](trading-ideas/factors/shortinterest/) | 2026-12-10 | 交易研读 |
| [SmileSlope：个股期权波动率微笑斜率截面多空（Yan 2011）](trading-ideas/options/smileslope/) | 2026-12-05 | 交易研读 |
| [《逃不开的经济周期》第 3 章 · 金钱梦之队](读书笔记/逃不开的经济周期/03-金钱梦之队/) | 2026-10-12 | 读书笔记 |
| [《逃不开的经济周期》第 2 章 · 现金支付危机](读书笔记/逃不开的经济周期/02-现金支付危机/) | 2026-10-08 | 读书笔记 |
| [条件式多因子 volatility management（自研）](trading-ideas/portfolio/conditional-volmanage/) | 2026-09-25 | 交易研读 |
| [BTC MVRV估值择时](trading-ideas/crypto/btc-mvrv-timing/) | 2026-09-24 | 交易研读 |
| [Prop Trading 到底有多少种？一张赚钱模式地图](trading-ideas/industry/prop-trading-firms/) | 2026-09-21 | 交易研读 |
| [《逃不开的经济周期》第 1 章 · 密西西比泡沫破裂](读书笔记/逃不开的经济周期/01-密西西比泡沫/) | 2026-09-19 | 读书笔记 |
| [Close-Near-Low 均值回归策略研读](trading-ideas/reddit-strategies/close-near-low/) | 2026-09-18 | 交易研读 |
| [Empirical Asset Pricing via Machine Learning 研读](trading-ideas/papers/ml-asset-pricing-gu-kelly-xiu-2020/) | 2026-09-18 | 交易研读 |
| [Returns to Buying Winners and Selling Losers 研读](trading-ideas/papers/momentum-jegadeesh-titman-1993/) | 2026-09-18 | 交易研读 |
| [OHLC 之外：散户可用的数据源地图](trading-ideas/data-sources/beyond-ohlc/) | 2026-09-18 | 交易研读 |
| [Volume Delta Footprint Map 研读](trading-ideas/tradingview-pine-scripts/volume-delta-footprint/) | 2026-09-17 | 交易研读 |
| [Intrabar Profile 研读](trading-ideas/tradingview-pine-scripts/intrabar-profile/) | 2026-09-17 | 交易研读 |

> 点子库全表（含不及格的原因）在网站的点子库页，不在上面这张表里重复：见 `trading-ideas/ideas/`（网站：Trading Ideas → 点子库）。
<!-- README-INDEX:END -->

## 🔄 自动同步

这张表不是手写的。发布新笔记时，跑 `node scripts/build-readme.js`，它读 `trading-ideas/ideas/catalog.json`（点子库唯一真相源）重新生成上面 `📊 统计` 与 `📑 文章列表` 两节（`<!-- README-INDEX:START -->` / `<!-- README-INDEX:END -->` 之间），其余章节不动。脚本随本 README 一起提交在 `scripts/build-readme.js`，下次发笔记（包括主聊那批待发布的 staged diff）时重跑一次即可，README 不会因此变旧。

## 目录

- `trading-ideas/` — 交易研读：Pine Script 源码 + HTML 分析、策略回测、论文、数据源、组合
- `读书笔记/` — 读书笔记（绘本连载）
 - `读blog/` — 每日阅读
- `世界地图/` — 世界历史时间轴（互动地图，JS 前端）
- `index.html` / `notes.html` — 静态站首页与读书笔记目录（GitHub Pages）

## 加一个词条

```bash
mkdir -p 词条/1637-郁金香狂热
$EDITOR 词条/1637-郁金香狂热/meta.json
npm run index          # 重新生成 世界地图/词条.js
npm run shot -- 世界地图/index.html   # 想看效果
```

`status` 标 `点亮` / `在读` / `想读`。不懂的先标「想读」，地球上会显示成虚线圈 —— 看得见自己还没走到哪儿，比只看得见走过的地方重要。

也可以在世界地图页面右下角点「✎ 词条」直接改状态，导出后粘回文件。

## 说明

纯学习记录，不构成投资建议。
