# PRE_REGISTER — 点子挖掘日报 r22（2026-11-18 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-18 03:44 PST）
- Pull-check：HEAD `32596e2`（2026-11-17 读 Blog 轮次，只改 `读blog/index.html`；
  父提交 `a6ec823` = r21 点子库发布 PR #23），live catalog 255 条
  （killed 215 / backlog 28 / published 12），`updated` 2026-11-17，与 r21 发布后一致，
  无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线已刷新至 2026-11-17 收盘；BTC 至 2026-11-17；`^GSPC` 需 caret
  修正（已处理，手工补 2026-11-17 行）。
- 用户待定项未变（截至 11-17 晚）：① Tiingo 免费档实测建号许可（Dogs 三选一）；
  ② cash-and-carry 熊市段测量局限 (a)/(b)；③ r17/r18/r19 已发布 EDGAR 条目是否按
  修复后解析器重算（含 r21 frame 缺陷）；④ TSMOM（arXiv 2611.15646）与全球季节性
  （arXiv 2611.15657）是否进 backlog；⑤ Deflated Sharpe 窄版提案；⑥ Supertrend 3D
  vs PutWrite 二选一。默认：Dogs 仍 blocked、规则不变、已发布数字不动、两篇论文
  本轮不测不进库、Supertrend 3D / PutWrite 本轮不测。

## §1. Backlog（28 条）— 全部结构性 blocked，不重测
- p8-credit-spread、r3-attention-reversal（pytrends：11-01 与 11-08 两次探针均 Google 411；
  本轮未再探，venv 本机不可定位）、r5-short-interest-crosssection、r5-mortgage-homebuilder-rotation（69 次切换 <100）、r5-pead-microcap（需 WRDS/IBES）、
  r6-spy-tlt-relmom（61 腿 <100）、r11-dogs-dow（用户三选一未定）、r12-mom-rsi-vix（12 笔）、
  r12-tqqq-qqq-band（30 笔）、r13-noise-area-nq（分钟线数据门）、r15-stacked-trend（47 次进出）、
  r15-fed-model（2 次切换）、r17-piotroski-fscore（7 腿）、r17-faber-tactical-yield（42 腿）、
  r17-triple-screen-elder（54 次入场）、r18-gpa-long（59 腿）、r18-piotroski-f8（22 腿）、
  r18-move-duration（95 腿）、r19-commodity-carry、r20-shooting-star（16 笔）、r20-smc-bos（69 次切换）、
  r20-breakeven-tip（88 腿）、r20-13f-sold、r20-lumber-gold、r21-quant-value（窗口门）、
  r21-lsv-contrarian-value（窗口门）、r21-qqq-qyld-switch（62 腿）、r21-ggc-enhanced（数据门）。
- **数据关重测（本轮，2026-11-18 03:47 实测）**：
  - Nasdaq CHRIS：仍 403 bot 墙 → r19-commodity-carry 继续 blocked。
  - Stooq `lb.f`：HTTP 200 但返回 JS PoW 验证页（curl 已拉不到）→ r20-lumber-gold 继续 blocked。
  - 本轮无 backlog 解 block。主测全部来自 hunting 新点子。

## §2. 通用口径（沿用 r21）
- 成本单边 5bps；Sharpe rf=0；基准一律同期 SPY buy-and-hold；
  有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；筛选段前 80% / 留出段后 20%（观测数切，
  lib.split80）；熊市段 = 窗口内 SPY 回撤 ≥20% 的时段合并，日收益 √252；
  legs <100 直接 blocked；月频策略日收益均匀摊分口径同 r20 §2。
- EDGAR 年频策略沿用 r17–r21 管线与惯例（edgar_common.py + parse_edgar_r21.py 修复版）：
  May 首个交易日定组合、仅用定组合日前已披露的财年、次交易日收盘执行、持仓从执行日
  次日起计收益、执行日成本 = 换手 × 5bps、legs = 持仓 entries（某票进入先前不在的
  一边计 1）。价格面板为现行 S&P 500 成分（panel_close.pkl），含幸存者偏差，与 r17–r21
  相同口径、报告里同样明示。年度策略的窗口下限按 r17–r21 先例取 15 年。
- 独立复核：本轮从有数字条目中随机抽 1 条，用不 import lib 的独立脚本重算，
  16 项全对才算通过。

## §3. Hunting（两路已交回，合并定序）
- Route A（GitHub/TradingView/代码库）→ `hunting_routeA.md`：推荐 7 条。
- Route B（论文/博客/Reddit/HN）→ `hunting_routeB.md`：推荐 5 条。
- **测试顺序（写死）**：r22-inflation-compass → r22-noa → r22-orgcap → r22-spinoff-csd。
  其余 8 条候选处置见 §3e–§3l（blocked 记 backlog，不硬测）。

### §3a. r22-inflation-compass — Varadi Inflation Compass（增长×通胀四象限单行业轮动）
- 来源：David Varadi, "The Inflation Compass Model", CSS Analytics 2026-07-27
  （https://cssanalytics.wordpress.com/2026/07/27/the-inflation-compass-model/ ；
  原 hunter 给的 /inflation-compass/ slug 404，浏览器实读纠正为 /the-inflation-compass-model/）；
  独立测试：AllocateSmartly
  （https://allocatesmartly.com/taming-the-wildcard-david-varadis-inflation-compass/）；
  卡片：BestFolio（https://bestfolio.app/strategies/inflation-compass）。
- 规则（月频，月末收盘定信号、持有下月，始终 100% 单一持仓）：
  - 增长：SPY 收盘价 > 200 日简单均线 → 增长上，否则下。200 日均线用 SPY 日线 Adj Close。
  - 通胀：gauge = FRED T5YIE（5 年盈亏平衡通胀率，日频，2003-01-02 起；本轮现拉
    fredgraph.csv，取每月末最后一个交易日值；月末若 T5YIE 当日无值，取最近可用值）。
    通胀上当且仅当：T5YIE > 2.0% **且**（T5YIE 高于 60 个交易日前 **或**
    sector-implied 通胀指标的 60 日回归斜率 > 0）。
    sector-implied 指标 = 正通胀 beta 篮子（XLE/XLF/XLI/XLB 等权 Adj Close 均值）
    除以负 beta 篮子（XLP/XLV/XLU 等权均值），日频；60 日回归 = 该比率对时间
    （最近 60 个交易日）的 OLS 斜率。
  - 持仓映射（Varadi 原文表逐字，浏览器实读核实）：
    增长上+通胀上 → XLE；增长上+通胀下 → XLK；增长下+通胀上 → XLU；
    增长下+通胀下 → 50% XLP + 50% IEF。
  - 执行：月末最后一个交易日收盘价定信号，次月首个交易日收盘价执行（与 r21
    trend-vol-target 的执行口径一致：用调整后收盘价；成本按换手单边 5bps，
    执行日扣除）。Enhanced 版（多参数 ensemble）不测，只测 Original 版。
- 窗口：月频，首个持有月 2006-12 → 2026-11，共 240 个月，恰 20.0 年（封顶合规）。
  首个信号 2006-11 月末（SPY 200 日均线需 200 个交易日预热，SPY 日线自 2006-01-03，
  2006-11 月末可用）。窗口含 2008、2020、2022 三次熊市。
  分割点按月观测数 80/20（lib.split80 作用于月收益序列）。legs = 月持有 entries
  （每月持有即计 1 腿，与 r7 891 腿 / 239 月先例同口径；另报切换次数作参考）。
- 交叉核对：BestFolio 全样本 CAGR 17.2% / Sharpe 0.74（above-cash 口径）、近 36 个月
  +87.3%、近 12 个月 +24.4%。本轮用 rf=0 口径重算，不直接对数。

### §3b. r22-noa — 净经营资产 NOA（Hirshleifer et al. 2004）
- 来源：Hirshleifer, Hou, Teoh & Zhang, "Do investors overvalue firms with bloated
  balance sheets?", JAE 38 (2004) 297–331。
- 信号：NOA = (总资产 − 现金及短期投资) − (总负债 − 总债务)；标准化 NOA/TA。
  用已建 annual_r21.pkl（修复后解析器）现有列计算：
  总负债 = assets − equity；总债务 = ltdebt + debtcur；
  故 NOA = equity + ltdebt + debtcur − cash；NOA/TA = NOA / assets。
  银行/金融股不剔除（与 r17–r19 口径一致：Acquirer's 剔金融/公用事业是该策略自带
  规则，NOA 论文无此剔除；本轮不另加）。
- 执行：主规格 = long-only 最低十分位等权、持有 12 个月；附带规格 = long-short
  （做多最低十分位、做空最高十分位，等权）。年度再平衡，May 首个交易日定组合
  （edgar_common 惯例），仅用定组合日前已披露财年。
  形成年份：2006–2026（首个组合 May 2006 需 2005 财年数据；annual_r21.pkl
  覆盖以 2008 年起为主——**先数覆盖**：若 2006–2007 年可比宇宙 <50 只，窗口
  后移至首个可比宇宙 ≥50 只的年份，并重核 15 年下限；后移后仍 <15 年则 blocked）。
- 正交性检查（报告附带，不作过关条件）：NOA/TA 排名与应计排名
  （(ni−cfo)/assets）及资产增长率排名（assets 同比）的 Spearman 相关系数，
  按形成年平均报告。
- 窗口：年度再平衡，2006→2026（以覆盖实测为准，见上）。legs = 持仓 entries
  （edgar_common 口径）。

### §3c. r22-orgcap — 组织资本 OMK（Eisfeldt & Papanikolaou 2013）
- 来源：Eisfeldt & Papanikolaou, "Organization Capital and the Cross-Section of
  Expected Returns", Journal of Finance 2013。
- 规则（待 SG&A 覆盖检查结果补全本节；检查进行中，结论未出前不跑）：
  - 信号：组织资本存量 O_t = (1−δ)·O_{t−1} + SG&A_t，δ=15%；
    初始存量 = 首年 SG&A / (10%+15%)。排序指标 O/K = O / 总资产，
    每年 6 月末按相对行业中位数（GICS 行业，sp500_constituents.csv 的 Sector 列）
    分五组。
  - 执行：主规格 = long-only 最高组等权、持有 12 个月；附带规格 = long-short OMK。
    年度再平衡。
  - 若 EDGAR 本地缓存 SG&A 覆盖不足（首年晚于 2009 或形成年可比宇宙过小），
    按 QV 先例记 blocked（窗口门），不改用简化版 5 年累计 SG&A/TA——
    简化版是另一规格，须另立 PRE_REGISTER，本轮不做。

### §3d. r22-spinoff-csd — 分拆参考规格：long CSD（Invesco S&P Spin-Off ETF）
- 来源：Cusatis, Miles & Woolridge (1993)；McConnell & Ovtchinnikov (2004)；
  CSD 跟踪 S&P U.S. Spin-Off Index（分拆 4 年内公司，月调）。
- 规则：月频，long CSD 100% vs SPY buy-and-hold；CSD 2006-12-15 上市，
  窗口 2007-01→2026-11（19.9 年，含 2008/2020/2022 熊市）。
  月末收盘执行、持有下月；成本单边 5bps × 换手（月频再平衡换手≈0，
  始终满仓 CSD，成本仅首月计一次——报告里写清）。
  legs = 月持有 entries（每月计 1 腿，同 §3a 口径）。
- 事件层主规格（分拆子公司首日买入、持有 12 个月）本轮不测：事件清单须从
  SEC Form 10 自建，Ceta 仅有 30 起 2011–2024 种子清单，不足 100 事件；
  记 backlog（见 §3h），CSD 参考规格单独成条。

### §3e. r22-ipo-short — BLOCKED（窗口门），记 backlog
- 规则：long SPY / short Renaissance IPO ETF（`IPO`），等额美元中性，月频再平衡。
- Blocked 理由：ETF 2013-10-14 上市，全历史仅 13.1 年，低于 monthly 再平衡
  15 年下限 1.9 年。按 daily 口径跑等于改策略（月频再平衡是规格本身），不做。
  借券费未计（5bps 单边口径下），notes 里披露。

### §3f. r22-tqqq-quadrant-stack — BLOCKED（数据门），记 backlog
- 规则：30% TQQQ / 20% ZROZ / 20% AVDV / 20% RSST / 10% GDE，SPY 与 TLT 各一条
  200 日趋势门切换防守腿（含 managed futures 腿）。
- Blocked 理由：managed futures 腿 2019 年前无 Yahoo 历史（KMLM 始于 2020-12、
  DBMF 始于 2019-05）；本轮搜索未找到免费可下载的 BTOP50 / SG CTA 日历史
  （BarclayHedge 仅 BTOP FX 日收益可下载，非 BTOP50；其余为付费源）。
  15–20 年月频窗口建不起来。

### §3g. r22-chimeric-alloc — BLOCKED（规则不完整），记 backlog
- 规则：10 只进攻资产（UPRO、TQQQ、EURL、EDC、TNA、PDBC、ERX、UGL、EDV、TMF；
  BestFolio 重建文已确认全名单）按 9 信号 Vitral 分取前 4 各 25%，TIP 金丝雀触发
  部分撤退。
- Blocked 理由：可公开读到的来源未给全规则——TIP 金丝雀的确切定义、
  “13612 动量”的确切定义、部分撤退的具体留仓腿均未完整写明；原文 r/LETFs 帖
  因 Reddit 被墙无法直读；BestFolio Signals 页为 Pro 付费墙。
  规则钉不死，不硬测。

### §3h. r22-spinoff（事件层）— BLOCKED（事件清单门），记 backlog
- 规则：分拆子公司上市首日买入、持有 12 个月（变体 24 个月）。
- Blocked 理由：全量事件清单须从 SEC Form 10 自建；Ceta 仅有 30 起 2011–2024
  种子清单，远不足 100 事件；Wikipedia 最大分拆列表不全。本轮只测 CSD 参考规格
  （§3d），事件层记 backlog。

### §3i. r22-illiquid-exspecial — BLOCKED（数据门），记 backlog
- 规则：剔除借券费率最高五分位后，做多 Amihud 最不流动五分位、做空最流动五分位
  （Leonard 2026）。
- Blocked 理由：借券费率数据（Markit/FIS）不在现有数据栈；宇宙需 CRSP 时点成分，
  Yahoo 给不出；loan fee 数据始于 2013-07，月频窗口仅约 9 年 <15 年下限。
  用 short interest 作代理属于未验证的改规格，不做。

### §3j. r22-market-extremes — BLOCKED（规则不完整），记 backlog
- 规则：McClure《Priced to Perfection》6 成分市场极端指数 ≥90 时退出 SPY 至现金。
- Blocked 理由：可公开读到的摘要/解读未完整列出 6 成分与打分方法（仅确认 P/S、
  CAPE 超额收益率、利润率、保证金债务增速、股债相关性与 sector 序列六项的存在，
  sector 序列定义不明）；完整重建须 SSRN 全文（abstract 7541883），本轮未取到。

### §3k. r22-div-init — 待计数（S&P 500 股息首发事件数），计数后定 blocked 或测试
- 规则：首次派息公司除息月末买入、持有 12 个月（Michaely et al. 1995）。
- 计数方法：对 sp500_constituents.csv 现有成分逐只拉 Yahoo 分红历史，
  首个分红日 ≥2006-01-01 者计 1 事件；<100 则 blocked 记 backlog
  （现存成分口径含幸存者偏差，notes 写清）。

### §3l. r22-activist-13d / r22-stock-split — BLOCKED（数据工程量），记 backlog
- 13D：每年数千份 13D 须过滤初始申报 + 激进意图（Item 4 文本），数据集须另建；
  本轮不做。
- 股票分拆：除权日买入、持有 12 个月；S&P 500 内 2006–2026 分拆估计仅 40–70 起
  <100，须扩全市场；且先验最弱（Fama/Lakonishok-Lev：除权日后无超额）。
  本轮不做，记 backlog。
