# PRE_REGISTER — 点子挖掘日报 r23（2026-11-19 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-19 03:44 PST）
- Pull-check：HEAD `bf6a308`（2026-11-18 读 Blog 轮次，只改 `读blog/index.html`；
  父提交 `5c507b9` = r22 点子库发布 PR #24），live catalog 271 条
  （killed 222 / backlog 37 / published 12），与昨日 `catalog_post.json` 逐条一致，
  无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线已刷新至 2026-11-18 收盘（SPY 730.20）；BTC 至 2026-11-18；
  `^GSPC` caret 问题手工补了 2026-11-18 行。新拉：RSP、NOBL、VBR、VSS、VNQI、
  VCSH、VPL、IWN（2006-01-01→2026-11-18，yfinance 复权价）。
  FRED 已拉：T10Y3M（日频，2006-01-03→2026-11-18）、UNRATE、SAHMREALTIME（月频）。
- 用户待定项未变（截至 11-18 晚）：① Tiingo 免费档实测建号许可（Dogs 三选一）；
  ② cash-and-carry 熊市段测量局限 (a)/(b)；③ r17/r18/r19 已发布 EDGAR 条目是否按
  修复后解析器重算（含 r21 frame 缺陷）；④ TSMOM 与全球季节性是否进 backlog；
  ⑤ Deflated Sharpe 窄版提案；⑥ Supertrend 3D vs PutWrite 二选一。默认：Dogs 仍
  blocked、规则不变、已发布数字不动、两篇论文本轮不测不进库、Supertrend 3D /
  PutWrite 本轮不测。
- Hunting 两路已交回（hunting_routeA.md 8 条、hunting_routeB.md 7 条），
  查重均已做（catalog + lyra 全文 grep）。

## §1. Backlog（37 条）— 全部结构性 blocked，不重测
- p8-credit-spread、r3-attention-reversal、r5-short-interest-crosssection、
  r5-mortgage-homebuilder-rotation、r5-pead-microcap、r6-spy-tlt-relmom、
  r11-dogs-dow、r12-mom-rsi-vix、r12-tqqq-qqq-band、r13-noise-area-nq、
  r15-stacked-trend、r15-fed-model、r17-piotroski-fscore、
  r17-faber-tactical-yield、r17-triple-screen-elder、r18-gpa-long、
  r18-piotroski-f8、r18-move-duration、r19-commodity-carry、r20-shooting-star、
  r20-smc-bos、r20-breakeven-tip、r20-13f-sold、r20-lumber-gold、r21-quant-value、
  r21-lsv-contrarian-value、r21-qqq-qyld-switch、r21-ggc-enhanced、
  r22-orgcap、r22-ipo-short、r22-tqqq-quadrant-stack、r22-chimeric-alloc、
  r22-spinoff（事件层）、r22-illiquid-exspecial、r22-market-extremes、
  r22-activist-13d、r22-stock-split。
- **数据关重测（本轮，2026-11-19 03:55 实测）**：
  - Nasdaq CHRIS：nasdaq.com 连接失败（000），jsdelivr 镜像 404
    → r19-commodity-carry 继续 blocked。
  - Stooq `d/l` 端点：HTTP 200 但返回 JS 验证页（"This site requires JavaScript
    to verify your browser"）→ r20-lumber-gold 继续 blocked。
  - 本轮无 backlog 解 block。

## §2. 通用口径（沿用 r21/r22）
- 成本单边 5bps（每次进/出各计一次）；Sharpe rf=0；基准一律同期 SPY buy-and-hold；
  有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；筛选段前 80% / 留出段后 20%
  （观测数切，lib.split80 作用于收益序列，分割后实际日期在报告里写清）；
  熊市段 = 窗口内 SPY 回撤 ≥20% 的时段合并（lib.bear_mask），日收益 √252；
  legs 口径沿用 r22：月频/日频持仓策略按持有期 entries 计
  （r22-spinoff-csd 单 ETF 月持有 239 腿、r10-halloween 月持有 131 腿、
  r7-permanent-portfolio 月持有×4 腿 = 1052 腿为先例）；
  日内短线策略按实际交易笔数计；**切换次数与 episode 数另行报告**，
  开关类策略须在 notes 里写明独立样本数弱的 caveat。
- 月频策略日收益均匀摊分口径同 r20 §2；执行口径：月末收盘定信号、
  次月首个交易日收盘执行（与 r21 trend-vol-target 一致）；日线策略信号日
  收盘确认、次日开盘执行（除非本节另有写明）。
- 独立复核：本轮从有数字条目中随机抽 1 条，用不 import lib 的独立脚本重算，
  16 项全对才算通过。

## §3. 测试顺序（写死，按优先级）
r23-turtle-soup → r23-eqweight-sp500 → r23-the-strat → r23-sahm-switch →
r23-yield-curve-inversion → r23-sadek-band → r23-div-aristocrats →
r23-golden-butterfly → r23-ict-fvg → r23-jan-barometer → r23-weird-portfolio。
测到合规即停；全 killed 则继续直到 11 条测完。
其余 4 条候选处置见 §3l–§3o（blocked 记 backlog，不硬测）。

### §3a. r23-turtle-soup — Turtle Soup（Raschke & Connors 1996）：做空失败的 20 日突破
- 来源：Raschke & Connors《Street Smarts》；复述
  https://tradesmrt.com/en/strategies/turtle-soup-false-breakout-fade/ 、
  https://www.quantvps.com/blog/turtle-soup-trading-strategy （2026-11-09 更新）。
- 规则（SPY 日线 OHLC，复权价）：
  - 做多触发：当日创 20 日新低，且前一个 20 日低点至少在 4 个交易日之前形成。
    入场价 = 前低 × 1.001（触发线）；信号日收盘确认后，次日起若日内最高价触及
    触发线则按触发线入场（日线近似：次日开盘价 ≥ 触发线则按开盘价入场，
    否则按触发线计——两者取先到者，脚本里写死为次日开盘价与触发线之较大者？
    不，取较小者才符合 buy-stop 逻辑：buy-stop 在触发线上方挂单，成交价为
    触发线或更优。日线无法观测盘中，**定死：次日开盘价若 ≥ 触发线，按触发线
    入场；若开盘价 < 触发线，当日不成交、触发单保留至第 3 个交易日收盘，
    逾期作废**）。
  - 做空触发：镜像（20 日新高 + 前高至少 4 日前 + 前高 × 0.999 触发线）。
  - 止损：做多止损 = 当日新低 × 0.999；做空止损 = 当日新高 × 1.001。
    日线近似：持有期内任一日最低价 < 止损（做多）则按止损价出场，
    最高价 > 止损（做空）则按止损价出场。
  - 了结：入场后第 3 个交易日收盘强制平仓（止损先到先走）。无止盈目标。
  - 同一时间只持一个方向；信号重叠时先到先得，持仓期间新信号忽略。
- 窗口：daily，2006-01-03→2026-11-18（20.9 年，含 2008/2020/2022 熊市）。
  legs = 实际交易笔数。Turtle Soup Plus One 变体不测（只作抢救方向备选）。

### §3b. r23-eqweight-sp500 — 等权 S&P 500（RSP 代理）vs SPY
- 规则：100% 持有 RSP（Invesco S&P 500 Equal Weight ETF），buy-and-hold，
  与同期 SPY buy-and-hold 对比。成本仅首月计一次 5bps。
- 窗口：daily，2006-01-03→2026-11-18（RSP 2003 年成立，数据完整）。
  legs = 月持有 entries（240，r22-spinoff-csd 先例）。

### §3c. r23-the-strat — The Strat（Rob Smith）：K 线 1-2-3 序列系统
- 来源：LuxAlgo 概念页 https://www.luxalgo.com/library/concept/the-strat/
  （明言无独立发表的组合回测）；TradingView 方法介绍。
- 规则（SPY 日线 OHLC，复权价；单时间框架日线版，不做多时间框架叠加）：
  - 每根 K 线编号：1 = 内含线（高 < 前高且低 > 前低）；2U = 只破前高；
    2D = 只破前低；3 = 外包线（同时破前高与前低）。
  - 主测两组信号（两组并成一条策略记账，信号互斥）：
    - 2-2 反转：前一日 2D、当日向上破前日高 → 做多；前一日 2U、当日向下破
      前日低 → 做空。
    - 2-1-2 反转：2D → 1（内含线）→ 向上破内含线高 → 做多；反向做空。
  - 止损：2-2 为前日低/高；2-1-2 为内含线另一端。目标：前一根 K 线极值
    （2-2 为前日低/高方向的目标？定死：做多目标 = 前一日高点，做空目标 =
    前一日低点；2-1-2 做多目标 = 内含线形成前那根 2D 的高点，做空目标 =
    2U 的低点）。日线近似：持有期内任一日触及止损价按止损出场，
    触及目标价按目标出场；超时未到目标则第 5 个交易日收盘强制平仓。
  - 执行：信号日收盘确认突破、次日开盘执行。同一时间只持一个方向。
- 窗口：daily，2006-01-03→2026-11-18。legs = 实际交易笔数。
  3-1-2 组不测（只作抢救方向备选）。

### §3d. r23-sahm-switch — Sahm 规则失业率开关：SPY / SHY 二态择时
- 来源：Claudia Sahm 2019《Recession Ready》；FRED 说明
  https://fred.stlouisfed.org/news/2019/10/fred-adds-sahm-rule-recession-indicators
  （触发：3 个月平均失业率比过去 12 个月最低值高 ≥0.50pp）。
- 规则（月频）：
  - 信号：用 FRED SAHMREALTIME（实时序列，防修正前视）。**防发布滞后前视**：
    月末 m 定信号时只能用 SAHMREALTIME 截至 m-1 月的值（UNRATE 约次月首个
    周五发布）；若该值 ≥ 0.50 → 次月持有 SHY，否则持有 SPY。
  - 执行：月末收盘定信号、次月首个交易日收盘执行。每月最多一动。
- 窗口：monthly，首个持有月 2006-12 → 2026-11（240 个月，20.0 年）。
  含 2008、2020 两次真触发 + 2024-08 一次假警报（缺口 0.53、无 NBER 衰退）。
  legs = 月持有 entries（240）；切换次数与 episode 数（约 3–4 个）另行报告，
  notes 写明独立样本弱。
- 交叉核对：2008 年 2 月前后、2020 年 4 月应触发离场（脚本自检，不作过关条件）。

### §3e. r23-yield-curve-inversion — 10Y–3M 收益率曲线倒挂开关：SPY / SHY 二态择时
- 来源：Estrella & Mishkin 1996（NBER WP 5379）；Harvey 1986/1988。
  口径定死为 10Y–3M（FRED T10Y3M），不用 10Y–2Y。
- 规则（月频）：每月末取 T10Y3M 当月最后一个交易日值；若 < 0 → 次月持有
  SHY，否则持有 SPY。执行：月末收盘定信号、次月首个交易日收盘执行。
- 窗口：monthly，2006-12→2026-11（240 个月）。含 2006–07、2019、2022–24
  三次倒挂 episode；2022-10→2024 年中倒挂约 21 个月（史上最长）期间 SPY
  大涨——该段落在留出段附近，预期为主要死因，照测不回避。
  legs = 月持有 entries（240）；切换次数与 episode 数另行报告。

### §3f. r23-sadek-band — SPY 200 日波段择时 + 离场期轮动袖（Sadek）
- 来源：BestFolio 策略页（2026-10-17）与 11 月批次文章（2026-11-18）
  https://bestfolio.app/blog/seven-new-strategies-november-2026 ；
  自报 1985 起 CAGR 11.6%、Sharpe 0.66（相对现金口径）、MaxDD -37.7%。
- 规则（daily）：
  - 在场：100% SPY。进场：SPY 收盘价 3 日均值 > 200 日均线 × 1.03；
    出场：3 日均值 < 200 日均线 × 0.95（不对称波段 +3% / -5%）。
    信号日收盘确认、次日开盘执行。
  - 离场：持有 8 只基金中按 1/3/6/9 个月收益均值打分最强的 3 只等权，
    每月末重选（只在 picks 变化时交易）；任一 pick 低于其 6 个月均线时
    该仓位转 SHV（国库券代理）。8 只基金映射定死：DBC（大宗商品）、
    GLD（黄金）、AGG（综合债）、TLT（长期国债）、SHY（短期国债）、
    VCSH（短期公司债）、VGK（欧洲）、VPL（太平洋）。
  - **VCSH 代理**：VCSH 始于 2009-11-23，2006–2009-11 段用 SHY 代理该腿，
    notes 写清。DBC 始于 2006-02-06，2006-01 段 8 只基金缺 DBC——
    首个离场袖定在 2006-03 月末（含 DBC 数据完整后），此前若触发离场
    则按 7 只基金选前 3（脚本里写死，不事后改）。
  - 200 日均线预热：SPY 日线自 2006-01-03，首个 200 日均线在 2006-10-13，
    此前默认在场（持有 SPY），不交易。
- 窗口：daily，2006-01-03→2026-11-18。legs = 持仓 entries（每次进场/换袖
  计 1 腿；月持有袖内 entries 按月计，与 r22 口径一致）；切换次数另行报告。

### §3g. r23-div-aristocrats — 股息贵族（NOBL 代理）vs SPY
- 规则：100% 持有 NOBL（ProShares S&P 500 Dividend Aristocrats ETF，
  连续 25 年以上增息），buy-and-hold，与同期 SPY 对比。成本仅首月计一次。
- 窗口：daily，2013-11-01→2026-11-18（NOBL 2013-10-10 上市，13.1 年，
  含 2020、2022 熊市，满足 daily 10–20 年）。legs = 月持有 entries（约 157）。

### §3h. r23-golden-butterfly — Golden Butterfly（Tyler / Portfolio Charts 2015）：五等分静态配置
- 来源：Portfolio Charts 2015；复述 https://tactfolio.com/strategies/golden-butterfly-portfolio
  （2026-10-16 更新）；BestFolio 策略页。
- 规则（月频）：固定权重各 20%：SPY（全市场股票腿）/ VBR（小盘价值）/
  TLT（20 年+国债）/ SHY（1–3 年国债）/ GLD（黄金），每年末最后一个交易日
  收盘再平衡回 20%。不择时、不动量、不止损。成本按年再平衡换手单边 5bps。
- 窗口：monthly，2006-12→2026-11（240 个月，20.0 年；五只 ETF 2006 年全有）。
  legs = 月持有 entries ×5（1200，r7-permanent-portfolio 先例）。

### §3i. r23-ict-fvg — ICT Fair Value Gap 日线版：三 K 线失衡区回踩入场
- 来源：Michael J. Huddleston（ICT）Smart Money Concepts 框架；复述
  https://velotrade.com/blog/fair-value-gap （2026-10-07）、
  https://zmtacademy.com/fair-value-gap-trading-strategy/ （明言“没有一家做过回测”）。
- 规则（SPY 日线 OHLC，复权价；**日线近似版**，非 ICT 原生日内版）：
  - 定义：连续三根日 K 线，第三根最低价 > 第一根最高价 → 看涨 FVG，
    区间 [第一根最高价，第三根最低价]；第三根最高价 < 第一根最低价 →
    看跌 FVG，区间 [第一根最低价，第三根最高价]。中点 CE = 区间 50% 线。
  - 质量过滤（定死）：中间 K 线实体长度 ≥ 过去 20 日平均实体长度 × 1.5；
    且 FVG 形成时 SPY 收盘价在 50 日均线上方（看涨）/ 下方（看跌）。
  - 入场：价格首次回踩进入 FVG 区间并触及 CE → 顺原方向入场；
    日线近似：某日收盘价进入区间且 ≤ CE（看涨）/ ≥ CE（看跌）则次日开盘
    入场；若收盘价穿过 FVG 远端（失效线）则该 FVG 作废、不入场。
  - 止损：FVG 远端外 0.1%（看涨止损 = 第一根最高价 × 0.999，
    看跌止损 = 第一根最低价 × 1.001）；日线近似：持有期内任一日触及按止损价出场。
  - 目标：前一个波段高/低——定死为 FVG 形成前 10 根 K 线的最高高点
    （看涨）/ 最低低点（看跌）；超时 10 个交易日未到目标则收盘强制平仓。
  - 同一时间只持一个方向；同一 FVG 只入场一次。
- 窗口：daily，2006-01-03→2026-11-18。legs = 实际交易笔数。
  notes 须写明：日线版是改编，杀死它不代表日内版也被杀（日内版需分钟线数据，属数据门）。

### §3j. r23-jan-barometer — January Barometer（Yale Hirsch 1972）：一月定全年
- 来源：Yale Hirsch 1972《Stock Trader's Almanac》；复核
  https://edgeormyth.com/tests/january-barometer/ （1971–2025：
  一月上涨后剩余年份平均 +11.5%、一月下跌后 +3.0%；22 个下跌一月中 14 个随后仍上涨）。
- 规则（年频决策、月频持仓）：每年 1 月末，若 SPY 当月总收益 > 0 →
  2 月首个交易日收盘买入 SPY、持有至 12 月 31 日；若 ≤ 0 → 持有 SHY 至
  12 月 31 日。每年只动一次（1 月末决策 + 12 月末了结）。
  First Five Days 早期信号版不测。
- 窗口：2006–2026（21 个一月样本）。legs = SPY 持有月 entries
  （r10-halloween 先例，约 165）；决策次数 21、切换次数另行报告，
  notes 写明独立样本弱（信号 2000 年以来已衰减：15/26）。

### §3k. r23-weird-portfolio — Weird Portfolio 懒人组合（Value Stock Geek）
- 来源：BestFolio 11 月批次文章（2026-11-18）
  https://bestfolio.app/blog/seven-new-strategies-november-2026 ；
  自报 1973 起 CAGR 10.8%、Sharpe 0.59（相对现金）、MaxDD -36.0%。
- 规则（月频）：等权 6 只基金，年度再平衡（12 月末收盘）：VBR（美小盘价值）/
  VSS（国际小盘）/ VNQ（美 REITs）/ VNQI（国际 REITs）/ TLT（长期国债）/
  GLD（黄金）。不含大盘股。成本按年再平衡换手单边 5bps。
- 窗口：monthly，2010-11→2026-11（193 个月，16.1 年，满足 monthly 15–20 年；
  VNQI 始于 2010-11-01，窗口从此起，不用代理）。legs = 月持有 entries ×6（1158）。

### §3l. r23-cot-commercials — BLOCKED（数据门 + 交易数门），记 backlog
- 规则：CFTC COT S&P 500 期货 legacy 报告商业持仓 52 周 COT Index，
  ≥80 做多 / ≤20 离场至现金，20–80 维持，滞后带防翻转；周五发布后下周一开盘执行。
- Blocked 理由：CFTC 历史文件 `fut_fin_txt_2024.zip` / `fut_fin_txt_2025.zip`
  均返回 403 Cloudflare "Just a moment..."（带 UA 亦然），curl 拉不到；
  CBOE/Quandl 等免费长历史未找到。另：周频切换预估仅 20–60 笔 <100，
  也是第二道门。notes 里两条都写清。

### §3m. r23-scenario-opt — BLOCKED（实现门），记 backlog
- 规则：30 只 ETF，ARMA-GARCH + Student-t copula 条件情景 vs 历史窗口，
  均值-CVaR 月频优化（Mensah et al., arXiv 2611.16540，2026-11-12）。
- Blocked 理由：ARMA-GARCH + copula 情景生成管线未建（`arch`/`copulas`
  实现 + 30 只 ETF 优化，工作量中高）；论文样本 2018-12→2026-10 仅约 8 年，
  低于 monthly 15 年下限——把宇宙收窄到 2006 年即存在的 ETF 属改规则，
  须另立 PRE_REGISTER。本轮不测，记 backlog。
  另注：论文自报条件情景“没有持续降低已实现下行风险”，结论偏负面。

### §3n. r23-predict-anomalies — BLOCKED（实现门），记 backlog
- 规则：预测下期财报发布后才会形成的异象信号，提前一个季度建仓
  （Bowles, Reed & Ringgenberg《Predicting Anomalies》，SSRN 2026）。
- Blocked 理由：预测模型本身须按 SSRN 全文实现（BYU 版与 Kenan 版摘要数字
  不一致：年化 2.80% vs 3.65%），本轮未取到全文、模型未复现；
  hunter 自己的条件：模型做不出来就撤回、不硬测。记 backlog。
  降级为“滞后值代替预测值”属改规则，不做。

### §3o. r23-putcall-fear — BLOCKED（数据门 + 交易数门），记 backlog
- 规则：CBOE Total Put/Call Ratio > 1.0 的 Fear 事件次日收盘买入 SPY、
  持有 30 天（Scheler 2022；2000–2022 年间 n=61）。
- Blocked 理由：Yahoo `^CPC` 0 行；CBOE API 307 Cloudflare 跳转；
  无免费 2006–2026 日频 Total PCR 长历史。另：窗口内预估仅 55–65 个事件
  <100 笔下限。阈值放宽到 97.5 百分位属改规则，不做。记 backlog。
