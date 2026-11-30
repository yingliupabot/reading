# PRE_REGISTER — 点子挖掘日报 2026-11-13 轮次（r17）

## 0. 轮次基线（动手前定死）
- Pull-check（2026-11-13 03:44 PST）：`yingliupabot/reading` main 分支 `trading-ideas/ideas/catalog.json`，
  总计 189 条（killed 165 / published 12 / backlog 12），与 11-12 发布后（commit 28d156e）一致，
  无第三方新提交。lyra-killed.json 21 条，与 11-09/11-10/11-11/11-12 一致。
- Backlog 12 条全部仍 blocked，不重复测（理由见 11-12 RUN_LOG §1；Dogs 三选一、Supertrend 3D vs PutWrite、
  lyra 21 条是否纳入重筛、cash-and-carry 测量局限 (a)/(b) 均等用户定，不动）。
- 抢救队列：11-02 用户定的值得抢救六项已全部在 r8 测过并 killed；r15 的 4 条抢救变体与 r16 的 10 条
  killed 均已放弃抢救（理由各见 catalog notes）。本轮无遗留待抢救项；新 killed 按失败原因逐条判定抢救/放弃。
- 重筛已关闭（步骤 2 不重复）。
- 延期项（本轮仍不动）：Multi-Asset Momentum（SSRN 4199648，仍缺 3 种动量定义、3 个 lookback、
  相关性扣分公式、现金比例公式、3 只基金；SSRN 全文无公开获取路径）、Momentum-Correlation Triplet
  （仍缺 3 只基金；新证据几乎坐实其中一只是大宗商品基金、最可能 DBC，其余 2 只无公开证据）、
  DAA（Keller & Keuning 2018，进攻宇宙第 12 只未证实、防守腿分配未展开；读 SSRN 3212862 全文后可入选）。

## 1. 通用口径（与 r15/r16 一致，r16 起统一 textbook 执行）
- 成本：每次换仓按换手名义 × 单边 5bps。
- Sharpe：rf=0（平均收益/标准差 × √年化）。基准一律同期 SPY buy-and-hold。
- 过关门：筛选段（前 80%）与留出段（后 20%）都要过两门（策略 Sharpe ≥ 同期 SPY Sharpe + 0.5 且
  绝对值 > 0.6，有效门 = max(0.6, 同期 SPY Sharpe + 0.5)）；熊市段 Sharpe 不低于同期 SPY 熊市段。
  全窗口数字只报告、不作过关依据。交易数 <100 直接判 blocked。
- 执行（textbook，r16 起统一）：信号日收盘定、次交易日收盘执行建仓、从执行日下一交易日起赚收益；
  成本扣在执行日（旧持仓那天的收益上）。执行日取法：`searchsorted(d, side="right")` 取严格下一交易日，
  超范围时 clamp 到最后一天（禁用 bfill+1，见 r16 §5）。
- 月末取交易日：禁用 MonthEnd 偏移；持有月按月末清单位置取 (m, 下一月末] 的交易日（见 r15 §5）。
- 熊市段：窗口内 SPY 回撤 ≥20% 的时段合并计算；熊市段 Sharpe 一律按日收益 √252（r15/r16 修正口径）。
- 分割点：native 频率收益序列前 80% / 后 20%，按观测数切，动手前定死。
- 窗口封顶：最早 2006 年起；monthly 15–20 年、daily 10–20 年、日内 ≥3 年；crypto 全历史含 2022 熊市。
- 全现金前缀截断：回测序列从首个有持仓日开始（r16 惯例）。
- EDGAR 时点：只用 submissions 原始披露日（10-Q/10-K 的 reportDate=季末/年末日对应的最早 filingDate），
  覆盖不足时用季末 +45 天（10-Q）/ 年末 +60 天（10-K）；禁用 companyfacts 的 filed 日期（系统性晚近一年）。
- EDGAR 年度策略统一口径：只用年度 frame（CY<year>）的 10-K 值；重排日（5 月首个交易日 / 6 月末）
  只用该日前已披露的最近财年数据。公司 facts 只保留最近一次申报版本（重述覆盖）为已知局限，notes 写明。
- 宇宙：S&P 500 成分股 = 本地 panel（516 只，2026-11 现行成分，含 survivorship bias，notes 写明）；
   sector 映射取 Wikipedia S&P 500 现行成分表（GICS sector）。

## 2. 测试顺序与预注册规则
测试顺序：haa → btc-gld-dualmom → jegadeesh-monthly-reversal → asset-growth → magic-formula →
piotroski-fscore → shareholder-yield → faber-tactical-yield → credit-rates（先数交易数）→
triple-screen-elder（分家最弱，最后、预算允许才测）。

### r17-haa — Hybrid Asset Allocation（Keller & Keuning 2023，SSRN）
- 来源：SSRN 2023-02-03；BestFolio 策略页 https://bestfolio.app/strategies/haa 。
- 金丝雀：TIP 的 13612 动量 = 1、3、6、12 个月总收益的等权平均。>0 则 risk-on，否则 defensive。
- Risk-on：进攻宇宙 9 只（SPY、QQQ、IWM、VEA、VWO、VNQ、DBC、IEF、TLT）按同一 13612 分打分，
  取前 4 只，各 25% 等权。注：PDBC（2014-11 上市）用 DBC 替代（同一 DBIQ 指数，DBC 是前身基金）。
- Defensive：IEF 与 BIL 二选一，取 13612 分较高者，100% 持有。
- 月末信号、次交易日收盘执行（通用口径）。窗口：2008-07（VEA 2007-07 上市 + 12 个月 warmup，
  首次信号约 2008-07）→ 2026-11，约 18 年月频，含 2008、2020、2022 熊市。
- 交易数 = 持仓进入腿数（沿用 r15 five-asset 口径：新进入的持仓计 1 腿，续持不计）。
- 自报：BestFolio 卡片 Sharpe 1.09（above cash 口径）、CAGR 16.30%、最差回撤 -19.53%；
  另有博客称 1974 年起窗口 Sharpe 1.50——口径/窗口不同，以卡片为准、重算以本库 rf=0 为准。
- 与已杀亲戚区别：库里无 TIP 单金丝雀条目；r14-kda（VWO/BND 双金丝雀 + top-5 最小方差）、
  r7-gtaa-absolute-momentum（10 月均线二值门）、r15-five-asset-mom（无金丝雀）、r16-gpm、
  r16-paa 机制均不同。HAA-Simple（仅 SPY 双条件版）不另立条目，作为抢救变体备选。

### r17-btc-gld-dualmom — BTC/GLD 双动量复合波动率封顶版（Quantpedia，Vojtko & Dujava 2026）
- 来源：https://quantpedia.com/dual-momentum-allocation-between-physical-gold-and-bitcoin-digital-gold/ 。
- 标的：BTC（Yahoo BTC-USD 日收盘价）与 GLD。每周三收盘算信号，次交易日收盘执行（通用口径）。
- 子策略（lookback X 周，X=4、8、12）：若 BTC 的 X 周收益 > GLD 的 X 周收益且 BTC 的 X 周收益 > 0%，
  持有 BTC；若 GLD > BTC 且 GLD > 0%，持有 GLD；否则空仓（现金记 BIL；原文记 0%，notes 写明偏差）。
- 波动率封顶：每个子策略持仓权重 = min(1, 20% / (12 周滚动周收益标准差 × √52))，余下进现金。
  周收益标准差取该子策略持有资产的周收益（BTC 或 GLD 的周收益，空仓时不计）。
- 主测版本 = 三个子策略（X=4、8、12）的等权平均（composite）：BTC 权重 = 三子策略 BTC 权重均值，
  GLD 权重同理，现金 = 1 − 两者之和。纯双动量复合版（无封顶）作为备选/抢救变体，不主测。
- 窗口：crypto 全历史，2015-01 → 2026-11（周频，含 2018、2022 熊市；原文样本 2018-12-31 起，
  本轮按全历史口径拉到 2015-01，12 周 warmup 后首次信号约 2015-04）。周收益按周三锚定
  （W-WED 重采样）。Sharpe 年化 √52。
- 动手前先数交易数：约 400 个周三决策，三态切换频繁，预估过 100 笔下限；不够直接 blocked。
- 自报：纯复合版 Sharpe 1.47、年化 64.73%、最大回撤 -49.40%；封顶复合版 Sharpe 1.37、
  年化 12.01%、波动 8.77%、最大回撤 -12.27%（rf=0 口径）。
- 与已杀亲戚区别：p2-dual-momentum-gem（SPY/EFA/AGG 月频）、r10-btc-eth-relmom 及 126d 抢救版
  （BTC/ETH 日频 winner-take-all）、r16-split-lookback 同属双动量家族，但本条四点不同：
  (1) BTC vs 黄金配对（非 BTC vs ETH）；(2) 周频（周三）非日频/月频；(3) 绝对动量现金门
  （r10 无）；(4) 20% 波动率封顶 + 4/8/12 周复合平均两层风控。

### r17-jegadeesh-monthly-reversal — Jegadeesh (1990) 一月短期反转
- 来源：Jegadeesh, "Evidence of Predictable Behavior of Security Returns", JF 45, 1990。
- 标的：S&P 500 成分股（panel 516 只），日频复权价（Yahoo）。
- 每月末：按上月收益率排序（形成期 = 过去 1 个日历月，跳过最后一个交易日以剔除 bid-ask bounce，
  JT 1993 标准稳健做法：形成收益 = 当月倒数第 2 个交易日收盘 / 上月末收盘 − 1）；
  做多收益率最低的十分位、做空最高的十分位，等权；持有 1 个月；每月滚动重建。
- 执行：月末信号、次交易日收盘执行（通用口径）。窗口：2006–2026（20 年整，monthly 档）。
- 与已杀亲戚区别：时间尺度与现有两条反转正交——r15-week-reversal（1 周形成/持有）、
  r16-debondt-thaler-3y（36 个月形成/持有）；与 r3-taxloss-january（仅 12 月/1 月）不同，
  全年 12 个月滚动；与已发表 momentum-jegadeesh-titman-1993（3–12 个月动量）符号相反。
- 诚实标注：JT 1993 与 Lo-MacKinlay (1990) 均指出一月反转大部分是 bid-ask bounce / 微观结构
  而非过度反应——skip-1-day 版正是针对此的稳健检验，若效应真是 bounce，skip 版应测出约等于零。

### r17-asset-growth — Cooper–Gulen–Schill (2008) 资产增长异象
- 来源：Cooper, Gulen & Schill, JF 63(4), 2008；Quantpedia 策略页。
- 标的：S&P 500 成分股，剔除金融公司（原版宇宙为非金融美股；sector 取 Wikipedia GICS）。
- 每年 6 月末重排（原版口径）：资产增长率 = 总资产_t / 总资产_{t−1} − 1（EDGAR Assets 年度值，
  只用 6 月末前已披露的财年数据）。
- 做多资产增长率最低的十分位、做空最高的十分位，等权，持有 12 个月；同时报多空组合与多头腿。
- 窗口：2009–2026（EDGAR XBRL 强制披露起；首次重排 2009-06，需 2007 与 2008 财年资产值算增长率）。
- 与已杀亲戚区别：catalog 里无任何资产增长/投资因子条目；与 r2-qmj-multifactor 不同
  （本条单一投资因子，不含 QMJ 盈利腿）；它是 Fama-French 五因子 CMA 的实证来源，
  但本条用 EDGAR 原始总资产自算，不用 Fama-French 因子库。
- 诚实标注：原版等权利差 19.5%/年、市值加权利差仅 8.4%/年，S&P 500 大盘股权重下效应会缩水。

### r17-magic-formula — Greenblatt 魔法公式（价值 + 质量双排名）
- 来源：Greenblatt《The Little Book That Beats the Market》(2005/2010)。
- 标的：S&P 500 成分股，剔除金融与公用事业（原版规则，EBIT/资本结构不可比）。
- 每年 5 月第一个交易日重排（只用该日前已披露的最近财年数据）。
- EY = EBIT / EV，EV = 市值（Yahoo 收盘价 × 流通股数，取重排日前最近交易日）+ 总债务 − 现金；
  总债务 = 长期负债 + 流动负债，现金 = 现金及等价物。
  ROC = EBIT / (净营运资本 + 固定资产净值），净营运资本 = 流动资产 − 流动负债，
  固定资产净值 = PP&E 净值。EBIT = OperatingIncomeLoss（EDGAR 年度值）。
- 两项各排 1…N（1 = 最好），排名相加，取综合排名最低的前 30 只，等权，持有 12 个月；次年 5 月重排。
- 窗口：2009–2026（首次重排 2009-05，需 2008 财年数据）。17 次 × 30 只 ≈ 510 腿。
- 与已杀亲戚区别：r16-canslim（成长筛选 + RS + 大盘门）无增长阈值、无 RS、无大盘门之别；
  信号是 EBIT/EV 估值 + EBIT/资本回报率质量，双排名相加；与 r2-value-momentum（价格乘数 + 动量腿）
  不同：无动量腿，估值用 EBIT/EV 而非价格乘数，且多了 ROC 质量维。
- 诚实标注：原版 1988–2004 年化 30.8% vs 12.4% 是小盘全市场结果；S&P 500 大盘股版效应会缩水；
  2022–2026 成长领涨，价值策略留出段大概率不过门。

### r17-piotroski-fscore — Piotroski F-Score（价值桶内的财务健康分）
- 来源：Piotroski, JAR 2000。
- 标的：S&P 500 成分股；先取账面市值比（B/M）最高的五分位（约 100 只，原版价值桶；
  B/M = 股东权益 / 市值，市值取重排日前最近交易日收盘价 × 流通股数）。
- 九条二值分（各 1 分，总分 0–9；ROA 与 CFO 按期初总资产缩放，原版口径）：
  (1) ROA > 0；(2) 经营现金流 > 0；(3) ROA 同比改善；(4) 经营现金流 > 净利润；
  (5) 长期负债/总资产同比下降；(6) 流动比率同比上升；(7) 当年未增发新股（流通股数不增）；
  (8) 毛利率同比上升；(9) 资产周转率（营收/总资产）同比上升。
  ROA = 净利润 / 期初总资产；CFO = 经营现金流 / 期初总资产；毛利率 = 毛利 / 营收；
  流动比率 = 流动资产 / 流动负债。全部用年度值（最近财年 vs 上一财年）。
- 每年 5 月第一个交易日重排（时点规则同魔法公式）；做多 F ≥ 8、做空 F ≤ 2，等权；
  中段 3–7 不持；同时报多空组合与多头腿。
- 窗口：2009–2026（首次重排 2009-05，需 2007 与 2008 财年数据算同比）。
- 与已杀亲戚区别：与 r16-canslim 同属 EDGAR 基本面截面但信号正交（增长筛选 vs 价值桶内质量改善分，
  无增长阈值、无价格动量、无大盘门）；与 r5/r8-filing-tone（文本语气）无关；与 r3/r8-insider 无关。
- 诚实标注：F4（CFO > 净利润）就是 Sloan 应计异象的二值版，本轮不再单独推 Sloan 单变量策略；
  原版结果只在高 B/M 价值桶内成立；F-Score 信号在发表后有衰减的文献记录。

### r17-shareholder-yield — Faber 股东收益率（三组分版）
- 来源：Mebane Faber《Shareholder Yield》(2013，第二版 2024)。
- 标的：S&P 500 成分股，剔除金融公司。
- 股东收益率 SY = 股息率（过去 12 个月分红 / 市值）+ 净回购收益率（1 − 当期流通股数/12 个月前流通股数）
  + 净偿债收益率（（12 个月前总债务 − 当期总债务）/ 市值）；三项均可为负。
  分红 = PaymentsOfDividendsCommonStock 年度值；总债务 = 长期负债 + 流动负债；市值取重排日前
  最近交易日收盘价 × 流通股数。回购收益率经股数变化计量，并购/增发会扭曲，不做清洗、原样计量。
- 每年 5 月第一个交易日重排；取 SY 最高的前 10%（约 50 只），等权，持有 12 个月。
- 窗口：2009–2026（首次重排 2009-05，需 2007 与 2008 财年数据算股数/债务变化）。
- 与已杀亲戚区别：最接近 backlog 的 r11-dogs-dow（道指最高股息率 10 只、年调）——区别在回购 +
  偿债两条腿；Dogs 是纯股息率、道指 30 只宇宙，本条是三组分总收益率、S&P 500 前 10%。
- 诚实标注：AAII 的 8.2% vs 6.1% 只是价格回报、超额仅约 2pp/年，Sharpe 门要 SPY+0.5，
  同等波动下 2pp 超额大概率不够；行业集中是已知偏倚。

### r17-faber-tactical-yield — Faber Tactical Yield（债券溢价择时）
- 来源：Meb Faber "Tactical Yield"；规则见 Allocate Smartly。
- 每月末收盘算两个溢价：期限溢价 = DGS10 − DGS3MO（FRED）；信用溢价 = BAA − DGS3MO（FRED）。
- 若期限溢价处于其截至当月为止的全部历史的中位数之上（expanding median，无前视），50% 投 IEF；
  否则该 50% 持 BIL。若信用溢价处于其中位数之上，50% 投 LQD；否则该 50% 持 BIL。
  次交易日收盘执行（通用口径）。
- 预注册偏差：Faber 原版中位数历史从 1930 年代起算；本库 FRED 序列从窗口起点（2007-01）起算
  expanding median，notes 写明。
- 窗口：2007-06 → 2026-11（BIL 2007-05 上市；约 19 年月频，含 2008、2020、2022 熊市）。
  每月最多 2 腿切换，约 200+ 笔。
- 自报：CAGR 7.1%、Sharpe 0.48（above cash）、最差回撤 -17.1%；2022 年 -10.4%。
  先验最弱的一条（自报 Sharpe 换算 rf=0 约 0.6–0.8，大概率够不着相对门），入选理由是机制全新、
  测试成本极低、熊市段防守属性明确。
- 与已杀亲戚区别：库里无"溢价中位数"机制的债券择时；r10-yield-curve-duration（调久期敞口，
  非债券/现金二值切换）、r14-verdad（配股票/债券/现金三态）机制不同。

### r17-credit-rates — Tactfolio Credit & Rates（信用+利率门控杠杆轮动）
- 来源：Tactfolio @tactfolio，版本 3（2026-11-11），https://tactfolio.com/s/tactfolio/credit-rates 。
- 日频。每日收盘算两个门：(1) 2 年期国债收益率在过去 63 个交易日内上升 ≤ 0.4 个百分点
  （FRED DGS2 当日值 − 63 个交易日前值 ≤ 0.4pp）；(2) Baa 公司债利差低于其过去 126 日均值。
- 两门全过 → 100% TQQQ（3x Nasdaq-100）。任一门不过 → 若过去 21 个交易日内无"崩盘日"
  （QQQ 单日收益 < 前 63 个交易日日收益均值 − 2σ），持有 QLD（2x Nasdaq-100）；否则持有 BIL。
- 预注册假设（动手前定死，notes 写明）：(a) "Baa 利差" = BAA − DGS10（即 FRED BAA10Y 的定义；
  页面未写明第二条腿）；(b) 崩盘日判定用 QQQ 日收益、σ 为前 63 个交易日日收益标准差；
  (c) 执行用本库惯例次交易日收盘（Tactfolio 原文为当日收盘成交，notes 写明偏差）。
- 窗口：2010-02 → 2026-11（TQQQ 2010-02 上市；约 16 年日频，含 2020、2022 熊市）。
- 动手前先数交易数：日频状态机切换次数未知，预估数十次切换——<100 笔直接 blocked。
- 自报：CAGR 53.13%、波动 38.74%、Sharpe 1.30（1.26 over T-bills）、最差回撤 -37.04%；
  页面自承规则样本内选出、基本无样本外，先验打折。
- 与已杀亲戚区别：r12-tqqq-qqq-band（backlog：200 日均线不对称带宽切换）与 r10-hfea
  （55/45 UPRO/TMF 季度再平衡）都用杠杆 ETF，但本条门控机制完全不同——信用利差 + 利率冲击
  双门 + 崩盘日降档（3x→2x→现金三档），不是均线带宽也不是固定配比。

### r17-triple-screen-elder — Elder 三重滤网（SPY 日频改编版）
- 来源：Alexander Elder《Trading for a Living》(1993)。
- 标的：SPY 单一资产，日频 OHLC（Yahoo）。
- Screen 1（周线潮汐，每周五收盘定）：周线 MACD 直方图 (12,26,9) 上升 = 只做多偏置；
  下降 = 只做空偏置（本条只做多头方向：下降时空仓不做空）。
- Screen 2（日线波浪）：在多头偏置下，等日线 Stochastic(5,3,3) %K 跌破 30 后再升回 30 上方 = 买入信号日。
- Screen 3（入场确认，日线改编）：信号日次日收盘价高于信号日最高价时，按该收盘价买入；
  若次日未突破，信号作废。改编点：原版第三屏是更小时间框架（日内）挂 buy-stop，
  Yahoo 无免费 1 小时线 10–20 年历史，故用日线改编，notes 写明。
- 止损：信号日最低价 × 0.99；入场后改用 2 日低点跟踪止损（只上移不下移）；
  另设硬退出：周线 MACD 直方图转跌即平仓。
- 仓位：每次信号全仓一只（SPY 单资产 long/flat timing）；信号间隔不重叠。
- 窗口：2006–2026（daily 档 10–20 年）。交易数实测确认；<100 则判 blocked。
- 与已杀亲戚区别（诚实标注，分家最弱的一条）：组件与 sweep-macd-strategy、sweep-stochrsi
  重叠；但本条是三时间框架系统（周线趋势门 + 日线超卖回升 + 突破确认 + 跟踪止损），
  不是任一单指标的择时；与 sweep-golden-cross（50/200 金叉）不同：入场是超卖回升后的突破，
  不是均线交叉；与 r15-oops-spy（跳空失败形态）无关。
- 诚实标注：单资产 long/flat 的 Sharpe 天花板约 0.6–0.9，留出段门 1.75–2.10 够不着的概率极高。

## 3. 抢救标准（沿用 r15/r16）
- 抢救仅当：留出段差 <0.3，或单一可修缺陷（如参数/执行/过滤可改且改法不收敛到已杀条目）。
- 其余一律放弃抢救，放弃理由写进 notes。抢救变体按新点子走完整流程（预注册、两段门、熊市段、查重）。

## 4. 独立复核
- 本轮结束时随机抽签（seed 20261113）在有数字的条目中抽 1 条，用全新独立脚本
  （不 import lib）重算，与主脚本逐项对上（小数点后三位）才算通过。

## 5. 抢救变体（本轮新增，规则钉死后才测）
### r17-haa-simple — HAA-Simple（Keller & Keuning 2023 同论文简化版；r17-haa 的抢救变体）
- 抢救理由：r17-haa 失败诊断是留出段牛市 beta 缺口（留出段 SPY Sharpe 1.543、门 2.043，差 0.818；
  筛选段只差 0.096）——top-4 轮动在 2022–2026 牛市里稀释了 SPY beta。单一可修缺陷：
  risk-on 时改持 100% SPY（不再轮动），直接补 beta。规则来源：BestFolio 博客
  "2 rules, 52 years"（2026-09-22），原文确认两条件。
- 规则：每月末同时满足两条件才持 SPY：(1) TIP 的 13612 动量 > 0（金丝雀）；(2) SPY 自身的
  13612 动量 > 0（1、3、6、12 个月总收益等权平均）。任一不满足 → 防守腿：IEF 与 BIL 按同一
  13612 分取较高者，100% 持有。月末信号、次交易日收盘执行（通用口径）。
- 窗口：2007-01 → 2026-11（TIP/SPY 均有 12 个月历史后的首次决策 2007-01-31；约 19.9 年月频，
  含 2008、2020、2022 熊市）。与 r17-haa 窗口不同（后者受 VEA 上市限制），各自按数据可得性定。
- 自报：BestFolio 1974–2026 年化 13.87%、Sharpe 0.87、最差回撤 -20.1%；2023-02 论文发表后
  三年半 forward test 年化 15.89%。
- 与已杀亲戚区别：与 r7-gtaa-absolute-momentum（10 月均线二值门）不同——门是 TIP 金丝雀 +
  SPY 自身动量双条件，防守腿是 IEF/BIL 按分取高者而非固定；与 r17-haa 不同——无轮动、无 9 只宇宙。
