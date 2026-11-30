# PRE_REGISTER — 点子挖掘日报 r21（2026-11-17 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-17 03:44 PST）
- Pull-check：HEAD `2b43cd5`（2026-11-16 读 Blog 轮次，只改 `读blog/index.html`；
  父提交 `0d8f244` = r20 点子库发布 PR #22），live catalog 245 条
  （killed 209 / backlog 24 / published 12），`updated` 2026-11-16，与 r20 发布后一致，
  无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线已刷新至 2026-11-16（周一收盘）；BTC 4 行追加至 2026-11-17。
- 用户待定项未变（截至 11-16 晚）：① Tiingo 免费档实测建号许可（Dogs 三选一）；
  ② cash-and-carry 熊市段测量局限 (a)/(b)；③ r17/r18 已发布 EDGAR 条目是否按修复后
  解析器重算；④ TSMOM（arXiv 2611.15646）与全球季节性（arXiv 2611.15657）是否进 backlog；
  ⑤ Deflated Sharpe 窄版提案。默认：Dogs 仍 blocked、规则不变、已发布数字不动、
  两篇论文本轮不测不进库。

## §1. Backlog（24 条）— 全部结构性 blocked，不重测
- p8-credit-spread、r3-attention-reversal（pytrends：11-01 与 11-08 两次探针均 Google 411；
  本轮未再探，pytrends 所在 venv 本机已不可定位）、r5-short-interest-crosssection、
  r5-mortgage-homebuilder-rotation（69 次切换 <100）、r5-pead-microcap（需 WRDS/IBES）、
  r6-spy-tlt-relmom（61 腿 <100）、r11-dogs-dow（用户三选一未定）、r12-mom-rsi-vix（12 笔）、
  r12-tqqq-qqq-band（30 笔）、r13-noise-area-nq（分钟线数据门）、r15-stacked-trend（47 次进出）、
  r15-fed-model（2 次切换）、r17-piotroski-fscore（7 腿）、r17-faber-tactical-yield（42 腿）、
  r17-triple-screen-elder（54 次入场）、r18-gpa-long（59 腿）、r18-piotroski-f8（22 腿）、
  r18-move-duration（95 腿）、r20-shooting-star（16 笔）、r20-smc-bos（69 次切换）、
  r20-breakeven-tip（88 腿）。
- **数据关重测（本轮）**：
  - Nasdaq CHRIS：仍 403 bot 墙（2026-11-17 03:47 实测）。r19-commodity-carry 继续 blocked。
  - Stooq lb.f：HTTP 200 但返回 JS PoW 验证页（curl 已拉不到）。r20-lumber-gold 继续 blocked。
  - 本轮无 backlog 解 block。主测全部来自 hunting 新点子。

## §2. 通用口径（沿用 r20）
- 成本单边 5bps；Sharpe rf=0；基准一律同期 SPY buy-and-hold；
  有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；筛选段前 80% / 留出段后 20%（观测数切，
  lib.split80）；熊市段 = 窗口内 SPY 回撤 ≥20% 的时段合并，日收益 √252；
  legs <100 直接 blocked；月频策略日收益均匀摊分口径同 r20 §2。
- EDGAR 年频策略沿用 r17–r19 管线与惯例（edgar_common.py）：May 首个交易日定组合、
  仅用定组合日前已披露的财年、次交易日收盘执行、持仓从执行日次日起计收益、
  执行日成本 = 换手 × 5bps、legs = 持仓 entries（某票进入先前不在的一边计 1）。
  价格面板为现行 S&P 500 成分（panel_close.pkl），含幸存者偏差，与 r17–r19 相同口径、
  报告里同样明示。年度策略的窗口下限按 r17–r19 先例取 15 年（magic-formula 2011→2026、
  value-hml 2009→2026 均 ≥15 年）。
- 独立复核：本轮从有数字条目中随机抽 1 条，用不 import lib 的独立脚本重算，
  16 项全对才算通过。

## §3. Hunting（两路已交回，合并定序）
- Route A 推荐 7 条：quant-value、acquirer-multiple、oshaughnessy-trending-value、
  neff-lowpe-yield、lsv-contrarian-value、supertrend-gld-daily、qqq-qyld-switch。
- Route B 推荐 3 条：cfo-insider-buys、trend-vol-target、ggc-enhanced。
- **先定口径/先数交易数（本轮已定，见 §3a–§3c），其余按 §3d–§3j 测。**
- 测试顺序（写死）：supertrend-gld-daily → trend-vol-target → ggc-enhanced（先数，
  ≥100 才测）→ cfo-insider-buys → acquirer-multiple → neff-lowpe-yield →
  oshaughnessy-trending-value（D&A 覆盖先验见 §3j；覆盖不足则 blocked）。

### §3a. r21-quant-value — Quantitative Value（Gray & Carlisle）— BLOCKED（窗口门），记 backlog
- 规则已按 Alpha Architect 四篇系列钉死（universe：NYSE 市值 40% 分位以上、剔金融/公用事业/
  ADR/REIT/ETF；清洗：STA/SNOA 应计 >95% 分位剔除、PROBM 操纵概率前 5% 剔除、困境概率前 5%
  剔除；价值：EBIT/EV 最便宜十分位；质量：特许经营分 = CFOA/8 年几何 ROA/8 年几何 ROC/
  毛利率强度（增长与稳定取百分位 max）四项百分位均值，FS_Score = 10 项 Piotroski 改进分，
  综合质量 = 两者均值，取质量最高的前 50% 约 35 只，等权，年再平衡；数据滞后 6 个月）。
  来源：alphaarchitect.com Applied Quantitative Value Part 1–4（2012-08/09）。
- **Blocked 理由（本轮实测）**：特许经营四项指标全部要求 8 年连续财报史。
  EDGAR XBRL 实测：10 只大盘股探针中 NetIncomeLoss 最早财年多为 2009（MSFT 2010、ABBOTT 2013），
  GrossProfit 对 XOM/JPM/WMT/PG/CVX 缺失（银行/零售不单列毛利）；最早可形成组合约 2017 年，
  窗口约 2017→2026 ≈ 9 年，远低于 15 年下限。样本不够，不硬测。
  附注：Alpha Architect Part 3a 的 FCF 定义文字为“net income – depreciation &
  amortization – changes in working capital – capital expenditures”，与会计恒等式
  （NI + D&A − ΔWC − CapEx）符号相悖，疑为原文笔误；若未来重测，须按书的标准式并在
  PRE_REGISTER 里写明此偏差。QV 记 backlog，notes 写清窗口门 + 覆盖缺口。

### §3b. r21-lsv-contrarian-value — LSV 逆向价值 — BLOCKED（窗口门），记 backlog
- 规则（Lakonishok, Shleifer & Vishny 1994）：每年 4 月，C/P 排序 × 过去 5 年销售增长率
  排序，价值组 = 高 C/P + 低增长，等权买入，持有 5 年、每年形成新组合重叠持有。
- **Blocked 理由**：5 年销售增长需 EDGAR 2009 年起的销售数据，最早可形成组合约 2014-04，
  窗口约 2014→2026 ≈ 12 年，低于 15 年下限。3 年增长版等于改论文，不做。记 backlog。

### §3c. r21-qqq-qyld-switch — QQQ/QYLD 200 日均线开关 — BLOCKED（交易数门），记 backlog
- 规则（FinLab 2026-11）：QQQ 高于 200 日均线持 QQQ、否则持 QYLD，次日收盘执行。
- **Blocked 理由（本轮实数）**：QQQ 日线 2014→2026，200 日均线穿越 62 次 → 约 62 腿
  <100 下限（与 r6-spy-tlt-relmom、r12-tqqq-qqq-band 同一 legs 口径：切换次数计腿）。
  FinLab 自测亦 Fails（Sharpe 0.89 vs QQQ 0.93）。记 backlog，不硬测。

### §3d. r21-supertrend-gld-daily — SuperTrend（Kivanc，ATR 10 ×3）做 GLD 日线
- Universe：GLD 单标的，多空翻转（始终在场）。
- 信号：日线 SuperTrend，ATR(10) Wilder 平滑（True Range：max(High−Low, |High−PrevClose|,
  |Low−PrevClose|)；未复权 OHLC）。hl2 = (High+Low)/2；上轨 = hl2 + 3×ATR，
  下轨 = hl2 − 3×ATR；标准 SuperTrend 终值带逻辑（带只向有利方向移动）：
  收盘价上穿终值上轨 → 做多，下穿终值下轨 → 做空；其余时间维持趋势方向。
- 执行：趋势翻转次日开盘价执行（调整后开盘价 = Open × AdjClose/Close，GLD_ohlc.csv）。
  成本：每笔翻转往返 10bps（入场 + 出场各 5bps），翻转日扣除。
- 窗口：日频，2006-01 → 2026-11（GLD 2004-11 上市；ATR 预热 10 日可忽略）。
  分割点按观测数 80/20（lib.split80）。legs = 翻转次数（每次新建仓计 1，含初始建仓）；
  按 r6 口径，单标的翻转的 legs = 1 + 2×（翻转后切换次数）亦同时报告，取两者中较大者
  作 blocked 判定——两者在本条均远超 100，无歧义。
- 抢救预案（仅当主规格 killed 且死因指向参数）：ATR 10 ×2 或 ×4 作 r21-supertrend-gld-x2/x4
  走完整流程；否则不试。

### §3e. r21-trend-vol-target — fa-quant trend_vol_target（11 只 ETF 趋势 + 波动率目标）
- 来源与代码：Kenneth B.C. Wang，Medium 2026-11-07；实现逐行核对 fa-quant 1.3.0
  sdist（financial_agent/quant/strategies/trend.py），本轮按代码复现，不按博文转述。
- Universe（11 只 ETF）：SPY、QQQ、IWM、EFA、EEM、TLT、IEF、LQD、GLD、DBC、VNQ。
- 信号（每周再平衡日，按再平衡日前最后一个交易日收盘价）：
  signal = mean over lags (21, 63, 126, 252) of sign(close/close_lag − 1)，
  mean 用 skipna=False（任一 lag 缺数则 signal 为 NaN → 不合格），clip 下限 0（只做多）。
- 波动率：日收益 EWMA（halflife 42 天，pandas ewm 默认 adjust=True）标准差 × √252。
- 权重：raw = signal/vol；协方差 = 过去 126 天样本协方差（pandas cov，ddof=1）× 252；
  variance = raw′ Σ raw；weights = min(raw × target_vol/√variance, max_weight)；
  若 weights.sum() > 1 则等比归一化到 1；剩余为现金（另扣 2% 现金缓冲：全部风险权重 ×0.98）。
  合格条件：signal > 0 且 vol > 0 有限，且过去 126 天日收益无缺数、过去 253 天收盘价无缺数。
  参数冻结版：**target_vol=0.12、max_weight=0.25**（2026-10-28 认证版；wheel 默认 0.10/0.30 不用）。
- 执行：周频再平衡。再平衡日 = 每周首个交易日（通常周一，节假日顺延至下一交易日）；
  信号取再平衡日前最后一个交易日收盘；执行价 = 再平衡日调整后开盘价
  （Open × AdjClose/Close，11 只 ETF 的 OHLC 本轮现拉）。整股假设忽略（分数仓位，注明）。
  成本：我方惯例单边 5bps × 换手（不用作者的 2bps 半价差 + 3bps 滑点），执行日扣除。
- 窗口：周频，首个再平衡日（warmup 253 交易日后，约 2007-02）→ 2026-11-16。
  分割点按周观测数 80/20。legs = 持仓 entries（edgar_common 口径：某资产进入先前不在的
  持有状态计 1；权重变化不计腿）。
- 日收益构造：持仓周内按权重持有，日收益 = Σ w × ETF 日收益（Adj Close），现金 0。
  报告：周频原生收益走 lib.report（native_freq=52），熊市段用日收益 √252。
- 抢救预案：无——作者自报样本外 Sharpe 0.70 已低于我方门，本条是终审不是期待过关；
  若 killed，死因写清，不二次抢救。

### §3f. r21-ggc-enhanced — GGCE（OECD CLI 扩散指数 + 12 个月动量选股债）— 先数交易数
- 规则（Grzegorz Link 2026-11-16，AllocateSmartly 复核）：
  - 信号（月频，每月最后一个交易日收盘）：Diffusion Index = OECD CLI 月环比上升的
    国家占比，用**上月末** CLI 数据（发布滞后 1 个月，防前视）；DI > 50% → risk-on，
    否则 risk-off（增强版用 >0.5，原版 ≥0.5；本轮用 >0.5）。
  - Risk-on：比较 SPY 与 VEA（VXUS 代理，2007-07 上市）过去 12 个月收益，持有胜者 100%。
  - Risk-off：比较 IEF 与 BIL 过去 12 个月收益，持有胜者 100%。
  - 月频再平衡，次月首个交易日收盘执行。
  - 窗口：2008-07 → 2026-11（12 个月形成期后首个信号 2008-07，约 18 年）。
- **先数交易数**：OECD CLI 国家面板 = FRED 各国 CLI 序列（LOLITONOSTSAM，Normalized，
  月度），面板国家定死为以下 20 国（OECD CLI 有连续数据的核心成员，FRED 可拉）：
  USA、GBR、DEU、FRA、ITA、JPN、CAN、AUS、KOR、MEX、ESP、NLD、CHE、SWE、NOR、BEL、AUT、DNK、FIN、NZL。
  DI = 当月 CLI 上升国家数 / 有数据国家数。legs = 1 + 2×（持仓切换次数）（r6 口径）；
  **legs <100 直接 blocked，不跑回测**；≥100 才按主规格测。
  前视声明：用最新 vintage CLI（AllocateSmartly 指出最早 vintage 更干净，但本轮无 vintage
  面板；报告里明说用了最新 vintage、DI 含修订）。
- VXUS 原版（2011→2026）只作稳健性对照，不作主规格。

### §3g. r21-cfo-insider-buys — CFO 公开市场买入，持有 90 天
- 来源：InsiderTape《Which Insiders Actually Beat the Market?》2026-11-15 更新。
- Universe：S&P 500 成分（sp500_constituents.csv），且信号备案日 ≥ 该票 Date added
  （文件无剔除日期，剔除后信号无法排除——与 EDGAR 价格面板同类幸存者偏差，报告里明示；
  Date added 缺失者不设此过滤，数量报告里写清）。
- 信号：SEC Form 4（bulk Form 345 数据，本地 82 个季度 ZIP，2006Q1–2026Q2；先探 2026Q3
  ZIP 是否已发布，可拉则窗口延至 2026-09-30）：
  DOCUMENT_TYPE='4'、NONDERIV_TRANS.TRANS_CODE='P'、TRANS_ACQUIRED_DISP_CD='A'、
  单笔金额（TRANS_SHARES × TRANS_PRICEPERSHARE）≥ $10,000、
  REPORTINGOWNER.RPTOWNER_TITLE 含 'CFO' 或 'CHIEF FINANCIAL OFFICER'（大小写不敏感）。
  10b5-1 排除：bulk TSV 无此字段（仅 FOOTNOTES 非结构化文本），本轮无法过滤——与 r3 管线
  同一局限，报告里明说（偏离 hunter 规格处，见 §3g 注）。
  去重：(ACCESSION_NUMBER, NONDERIV_TRANS_SK) 唯一。
- 入场：**备案日（FILING_DATE）后首个交易日收盘买入**（不用交易日收盘——原文交易日入场
  有前视，法定 2 日备案期内不可交易）。出场：持有 90 个日历日，首个 date ≥ 入场日 + 90 天
  的交易日收盘卖出。多信号重叠等权持有（r3 backtest.py 同款组合引擎：每次入场日重算
  目标权重 = 1/活跃信号数；退场在各自退场日执行；成本 5bps 单边按交易名义）。
  价格：r3 的 prices_adjclose.csv.gz（Adj Close）；信号票无入场日价格则丢弃该信号；
  持有期中退市 → 按最后可得收盘价清算（r3 同款）。
- 窗口：日频，2006-01 → 2026-06-30（bulk 数据止于 2026Q2；若 2026Q3 ZIP 可拉则延至
  2026-09-30，窗口标签相应改）。分割点按信号日观测数 80/20（以信号日切，非日收益切——
  与 r3 的 cohort 逻辑一致；报告里写清切法）。legs = 可交易信号数。
  熊市段：日收益走 lib.report（策略日收益由活跃信号等权组合的日收益构成）。
- 抢救预案（仅当主规格 killed 且死因指向信号稀释）：“CFO 在簇内”版（同一备案窗口内
  CFO 买入 + 另有 ≥1 名内幕人同票买入）作 r21-cfo-insider-buys-cluster 走完整流程；
  否则不试。CEO 对照不测（原文已有 CEO +3.1% 的弱数）。

### §3h. r21-acquirer-multiple — Acquirer's Multiple（Carlisle《Deep Value》，EV/经营利润，30 只）
- Universe：S&P 500 成分（annual_r19.pkl 的 461 只），剔金融与公用事业（银行 EV 含存款
  负债、多倍数无意义，与 magic-formula 同款剔除）。
- 信号：Acquirer's Multiple = EV / EBIT；EV = 市值 + 总债务 − 现金（edgar_common 的
  mktcap/total_debt 定义）；取最低 30 只，等权持有，每年再平衡。
  要求：EBIT > 0 且 EV > 0（负 EBIT 排除，不参与排名）。
- 执行：每年 May 首个交易日定组合（仅用定组合日前已披露的财年）、次交易日收盘执行、
  持有 12 个月（edgar_common.build_daily）。窗口：2011-05 → 2026-11（与 magic-formula
  同起点；2009–2010 可比宇宙 <100 只，沿用先例跳过）。
  成本与 legs 口径同 §2。分割点按月观测数 80/20。
- 抢救预案：无——本条是 QV 的廉价对照；若 killed，死因写清，不二次抢救（与 QV 高度重复，
  改法收敛到已杀亲戚）。

### §3i. r21-neff-lowpe-yield — Neff 低 P/E + 股息纪律（总回报/P/E）
- Universe：S&P 500 成分（annual_r19.pkl 的 461 只），**不剔行业**（P/E 对金融亦有效；
  Neff 的 Windsor 基金本就持有银行，与 §3h/§3j 的 EBIT 类策略不同，写明区别）。
- 信号（每年 May 首个交易日，按定组合日前已披露的最新财年）：
  - EPS = ni / shares_wa（基本每股收益，annual_r19.pkl 的 ni 与 shares_wa 列）。
  - P/E = 定组合日前一日收盘价 / EPS（要求 EPS > 0）。
  - 股息率 = div（PaymentsOfDividends，年度分红总额）/ 市值（mktcap 定义同 §2）。
  - EPS 增长率 = EPS_t / EPS_{t−1} − 1（要求 EPS_{t−1} > 0）。
  - 总回报比率 = (EPS 增长率 + 股息率) / P/E。
  - 筛选（阈值动手前定死，不许事后调）：P/E < 当年可比宇宙 P/E 中位数的 70%；
    总回报比率 > 当年可比宇宙总回报比率中位数的 1.5 倍；EPS 增长率 > 7% 且 < 20%。
  - 持有：通过筛选者按总回报比率取前 30 只，等权持有；不足 30 只则持有全部通过者
    （数量报告里写清）；每年再平衡，跌出筛选即卖（年调时执行）。
- 执行与窗口：同 §3h（2011-05 → 2026-11）。成本与 legs 口径同 §2。
  分割点按月观测数 80/20。
- 抢救预案：无——“远低于市场”的量化方式本身就是一次研究者自由度；若 killed，
  死因写清阈值敏感性，不二次抢救。

### §3j. r21-oshaughnessy-trending-value — O'Shaughnessy Trending Value（价值复合 + 6 月动量，25 只）
- Universe：S&P 500 成分（annual_r19.pkl 的 461 只），剔金融与公用事业（P/B、EBITDA/EV、
  P/CF 对金融无意义，与 magic-formula 同款剔除）。
- 信号（每年 May 首个交易日，按定组合日前已披露的最新财年）：
  - 六项比率：P/B = 市值 / equity；P/E = 价格 / EPS（EPS = ni/shares_wa）；
    P/S = 市值 / rev；EBITDA/EV：EBITDA = ebit + D&A；P/CF = 市值 / cfo；
    股东收益率 = (div + 净回购) / 市值，净回购收益率 = (shares_wa_{t−1} − shares_wa_t) /
    shares_wa_{t−1}（加权平均股数减少为正回购）。
  - 复合分：六项各取百分位排名（P/B、P/E、P/S、EBITDA/EV、P/CF 越低越便宜；
    股东收益率越高越便宜，排名取反），六项百分位均值；取复合分最便宜的 10%。
  - 动量：在最便宜 10% 内取过去 6 个月（定组合日前一日收盘价 / 6 个月前收盘价 − 1）
    涨幅最好的 25 只，等权持有；每年再平衡。
  - 要求：六项比率全部可算（任一缺失则该票当年不可比；覆盖率报告里写清）。
- **D&A 先验（动手前定）**：annual_r19.pkl 无 D&A 列。先查原始 edgar_facts 中
  DepreciationDepletionAndAmortization 的覆盖（≥8 年值的票数）：若 <100 只可比，
  本条判 blocked（数据门，记 backlog），不硬改 EBITDA 定义；若 ≥100 只，扩展解析器
  加 dda 列、重建 annual_r21.pkl 后再测（重建脚本与解析规则与 parse_edgar_r19.py 一致，
  只加一列）。
- 执行与窗口：同 §3h（2011-05 → 2026-11）。成本与 legs 口径同 §2。

## §4. 不测 / 不进库（本轮）
- arXiv 2611.15646（逐市场 TSMOM）、arXiv 2611.15657（全球季节性）：用户未定，默认不测不进库。
- r17/r18 已发布 EDGAR 条目：用户未定是否重算，本轮不动。
- Route B 不测 13 组（A–M：insider-news-divergent、eod-reversal、mcclure-extremes、
  congress-copy、btc-abnormal-day、qqq-btc-donchian-5d、monthend-dollar、box-theory、
  news-surprise-24h、predicting-anomalies、asym-sticky-nco、ewma-eigenportfolio、
  commodity-10etf-mom）：理由见 hunting_routeB.md，不重复立条目。
- Route A 不测 5 条（graham-defensive、moat-owner-earnings、tott-gld-daily、ma921-gold、
  supertrend-gold-opt）：理由见 hunting_routeA.md，不重复立条目。
