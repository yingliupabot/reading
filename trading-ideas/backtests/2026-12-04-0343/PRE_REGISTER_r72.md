# PRE_REGISTER — r72 Wikipedia 注意力择时：金融词条浏览量上升 → 做空 SPY（周频）

日期：2026-12-04。动手前定死，事后不改。

## 来源
- 学术：Moat et al. (2013), "Quantifying Wikipedia Usage Patterns Before Stock Market Moves",
  Scientific Reports 3:1801，https://pmc.ncbi.nlm.nih.gov/articles/PMC3647164/
- 数据：Wikimedia Pageviews API（免费、无需 key；猎手 2026-12-04 已验证：
  6 篇文章各 4171 行，2015-07-01→2026-11-30，无缺失；文件在 probes/wiki_*.json）。

## 规则
- 篮子（动手前定死，不得事后增删）：6 篇英文维基文章——`Dow_Jones_Industrial_Average`、
  `S&P_500`、`Stock_market_crash`、`Recession`、`Bear_market`、`Financial_crisis`。
- 信号：每周（周一至周日）计算篮子当日浏览量之和的日均值 n(t)；
  Δ = n(t) − 前 3 周 n 的均值。Δ>0（注意力上升）→ 下周做空 SPY；Δ≤0 → 下周做多 SPY。
- 执行：信号周日算出，周一收盘建仓，持有至下周一收盘；周频调仓，等额美元多空切换。
  （周一当天的收益归旧仓位；新仓位从周二起计收益。）
- 成本：每次翻仓（多↔空）按交易名义 200% 计单边 5bps，即 10bps/次；不翻仓不收费。
- 窗口：2015-07 → 2026-11（Pageviews API 自 2015-07 起；11.4 年，日频数据、周频信号，
  满足 daily 10–20 年）。第一个信号周需 3 周前置，首个仓位约 2015-07-27。
- 80/20 分割：按周收益观测数切前 80% 筛选段 + 后 20% 留出段（计数定死，不手挑）。
- 交易数口径（定死）：交易 = round trip（一次多→空→多或空→多循环），约 106 次（翻转约 212 次）；
  与 r58 口径一致（r58 计“进场 89 次”）。门：round trip ≥100。结果里并报翻转次数。
- 基准：同期 SPY buy-and-hold（周收益同口径 rf=0 重算）；另报告累计、超额、最大回撤、
  熊市段/非熊市段 Sharpe。
- 熊市段：SPY 收盘低于自 2006 年起前高 −20% 的交易日，合并计算，日收益 √252（lib.bear_mask；
  SPY 日线用 r69 已下载的 Yahoo 数据）。

## 过关判定
- 筛选段与留出段策略 Sharpe 均 ≥ max(0.6, 同期 SPY Sharpe + 0.5)；
- 熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe；
- round trip ≥100。三者全过才算合规，否则 killed。

## 已知风险（写进 notes）
- Moat 样本是危机主导期（2007–2012），样本外衰减是核心待验问题（80/20 分段会检验）。
- 6 篇篮子是猎手定的固定版、不是原文的 30+285 篇，篮子风险须披露。
- 做空 SPY 的融券成本未建模（与库里其他多空条目同口径）。

## 抢救预案（只在主规格死后、按死因选其一）
- 若死因是“Δ>0 阈值太松/太严”：Δ 阈值改 ±10% 分位数版另立新条目（须先验，不得事后挑阈值）。
- 若三段门全败且缺口 >0.3：放弃，不硬救。

## 亲戚
- r3-attention-reversal（backlog/blocked）：Google Trends 搜索量、S&P 100 截面做空 top10；
  本条是 Wikipedia 浏览量、SPY 时序多空——数据源、标的、维度全不同。r3 本身仍 blocked，
  本条不是它的解锁，是新条目。
- r3-index-inclusion-reversal、r4-spx-deletion-drift、r22-spinoff、r25-cppi：用 Wikipedia 作事件清单来源，
  不用浏览量信号。
