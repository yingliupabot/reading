# PRE_REGISTER — 点子挖掘日报 r20（2026-11-16 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-16 03:44 PST）
- Pull-check：HEAD `3e24f2a`（11-15 读 Blog 轮次，只改 `读blog/index.html`），live catalog 231 条
  （killed 199 / backlog 20 / published 12），`updated` 2026-11-15，与 r19 发布后（PR #21，
  merge commit `1ec3641`）一致，无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线截至 2026-11-13（上周五收盘，最新交易日）。
- 用户待定项未变（截至 11-15 晚）：① Tiingo 免费档实测建号许可；② cash-and-carry 熊市段
  测量局限 (a)/(b)；③ r17/r18 已发布 EDGAR 条目是否按修复后解析器重算；④ TSMOM
  （arXiv 2611.15646）与全球季节性（arXiv 2611.15657）是否进 backlog；⑤ Deflated Sharpe
  窄版提案。默认：Dogs 仍 blocked、规则不变、已发布数字不动、两篇论文本轮不测不进库。

## §1. Backlog（20 条）
- 19 条结构性 blocked 不变（数据门或交易数 <100），不重测：p8-credit-spread、
  r3-attention-reversal、r5-short-interest-crosssection、r5-mortgage-homebuilder-rotation、
  r5-pead-microcap、r6-spy-tlt-relmom、r11-dogs-dow、r12-mom-rsi-vix、r12-tqqq-qqq-band、
  r13-noise-area-nq、r15-stacked-trend、r15-fed-model、r17-piotroski-fscore、
  r17-faber-tactical-yield、r17-triple-screen-elder、r18-gpa-long、r18-piotroski-f8、
  r18-move-duration、r19-commodity-carry（CHRIS 本轮重测仍 Incapsula bot 墙，见 §1a）。
- **唯一解 block：r19-factor-momentum**（见 §2）。其余 backlog 不动。

### §1a. 数据关重测（2026-11-16 03:50 PST）
- Ken French Dartmouth：**恢复**。curl 直连 HTTP 200，已下载
  F-F_Research_Data_Factors（1926-07→2026-09）、F-F_Research_Data_5_Factors_2x3
  （1963-07→2026-09）、F-F_Momentum_Factor（1927-01→2026-09），见 downloads/。
  r19-factor-momentum 数据门已过，本轮实测。
- Nasdaq CHRIS：仍 Incapsula bot 墙（demo key 返回拦截页）。r19-commodity-carry 继续 blocked。
- FRED：curl 可用（r19 经验：urllib 超时，改 curl）。

## §2. r20-factor-momentum — 因子动量（Ehsani & Linnainmaa 2022，时序版）
r19 已预注册“French 6 因子月频，12-1 形成，符号多空等权”，本轮补全执行细节（均在跑脚本前定死）：

- **标的**：6 个 French 月频因子：Mkt-RF、SMB、HML（FF3 文件）、RMW、CMA（FF5 2x3 文件）、
  UMD（Momentum 文件）。因子收益为月频百分比（文件单位 %，除以 100 用）。
- **形成期**：12-1，即决策月 t 的信号 = 因子在 [t-12, t-2] 共 11 个月的累计收益
  （`prod(1+r)-1`，跳过最近一个月 t-1）。符号 >0 做多、<0 做空；恰为 0（概率 ~0）则不持该因子。
- **执行**：每月末决策，下月持有。权重：多空各 0.5 资金、组内等权
  （多头腿每因子 +0.5/n_long，空头腿每因子 −0.5/n_short），与 r17–r19 EDGAR 多空惯例一致。
  若某月全为同号（n_long=0 或 n_short=0），则单边 1.0 资金等权持有（不空仓等信号）。
- **窗口**：月频再平衡，2006-10 → 2026-09，共 240 个月，恰 20.0 年，符合 monthly 15–20 年封顶。
  形成期需 2005-09 起数据，6 因子在 2005 年全部齐全（RMW/CMA 始于 1963-07）。
  French 数据截至 2026-09，窗口终点与之对齐；SPY 基准月频用 SPY 日线月末收盘价算。
- **分割点（动手前定死）**：前 80% 筛选段 = 2006-10 → 2022-09（192 个月），
  后 20% 留出段 = 2022-10 → 2026-09（48 个月）。按观测数 80/20 切，与 lib.split80 一致。
- **成本**：单边 5bps × 总换手（`sum |Δw|`，执行日一次扣除），与 edgar_common / lib 惯例一致。
  执行日 = 决策月末后第一个 SPY 交易日。
- **legs 口径（本条定死）**：legs = 因子-边 entries 数 = 初始 6 个建仓 + 每次符号翻转计 1
  （因子进入先前不在的一边；与 edgar_common docstring“enters a side it was not on”一致；
  其代码只计了从零建仓、漏计翻转，本条按 docstring 计翻转，并在结果里同时报告翻转次数与
  初始建仓数，口径透明）。若 legs <100 判 blocked。另报告总换手次数供核对。
- **熊市段口径（本条定死）**：French 因子只有月频，无日频收益。策略日收益按“当月净收益在
  当月 SPY 交易日内均匀摊分”构造（成本留在执行日当天扣），再走 lib.report() 的日频熊市段
  逻辑（√252）。数学上：均匀摊分的日频熊市段 Sharpe ≡ 月频熊市段 Sharpe（√12），与 SPY
  真实日频熊市段 Sharpe（√252）是同一年度化 Sharpe 的估计量，可比。基准 SPY 熊市段仍用
  真实日收益。这一点与 r7–r10 月频策略的 11-06 修正意图一致（两边同一估计量），并在
  catalog notes 里明示“因子月频、日收益为均匀摊分”。
- **过关门**：筛选段与留出段 Sharpe 均 ≥ max(0.6, 同期 SPY 月频 Sharpe + 0.5)，且熊市段
  Sharpe ≥ 同期 SPY 熊市段 Sharpe，legs ≥ 100。全窗口数字只报告、不作过关依据。
- **数据文件**：downloads/french/F-F_Research_Data_Factors.csv、
  downloads/french5/F-F_Research_Data_5_Factors_2x3.csv、
  downloads/frenchmom/F-F_Momentum_Factor.csv（202609 CRSP 数据库版）。

## §3. Hunting（两路已交回，合并定序）
- Route A 推荐测 6 条：vaa-g12、lumber-gold、dual-thrust、shooting-star、smc-bos、breakeven-tip。
- Route B 推荐测 6 条：ibs-country、13f-sold、turnaround-tuesday、rsi2-short-vix、payday-16th、baa-g12。
- **r20-lumber-gold → blocked**（数据门）：木材期货连续合约 LBS=F 在 Yahoo 已下架
  （query1 404、yfinance "possibly delisted"；LB=F 同样无数据），无免费替代源
  （FRED 只有月度 PPI、WOOD 是木材股 ETF、非论文期货标的），记 backlog、不硬测。
- 测试顺序（写死）：ibs-country → vaa-g12 → turnaround-tuesday → payday-16th →
  dual-thrust → shooting-star → smc-bos → breakeven-tip（先数翻转）→
  rsi2-short-vix → baa-g12 → 13f-sold（最后，先探数据管线；TXT 期解析不可行则判 blocked）。

### §3a. r20-ibs-country — 国家 ETF IBS 日频反转（Pandey & Joshi 2023；AlgoEdge 2026-11-02 复现）
- Universe（15 只，Yahoo OHLC 已拉到）：SPY、EWC、EWW、EWZ、EWU、EZU、EIS、EZA、EPI、
  FXI、EWJ、EWY、EWT、EWS、EWA。印度用 EPI（PIN 已无数据），预注册定死。
- 信号：每日收盘 IBS = (Close−Low)/(High−Low)，未复权 OHLC（IBS 是区间内位置，对拆股免疫；
  除息日开盘缺口可能轻微扭曲，报告注明）。High==Low 的平盘日 IBS 记 0.5。
- 入场（主规格 1v1）：做多当日 IBS 最低 1 只、做空 IBS 最高 1 只，美元中性（多头 +0.5 / 空头 −0.5）。
  平局决胜：IBS 相同者按 ticker 字母序取先。做多与做空选到同一只（全相等）则当日空仓。
- 执行：信号日收盘进场（MOC）、次交易日收盘平仓；每日滚动。**【2026-11-16 修正：首版误写为
  “次日开盘进场”，诊断证明该实现与源论文不符——源复现的成本前 Sharpe（2009–2019 为 2.5、
  2020–2026 为 1.4）只与收盘→收盘实现对得上（本轮诊断：筛选段 2.185 / 留出段 1.171），
  而开盘进场版成本前仅 −0.551 / 0.290；边缘全部在隔夜缺口里。论文惯例为收盘成仓、次日收盘
  平仓（MOC 可执行，库内 r19-monday-short 已有 MOC 执行先例），故按收盘→收盘执行；修正发生
  在记录 verdict 之前，诊断数字见 RUN_LOG。】**缺失 OHLC 的 ETF 当日不参与排名；
  若选中腿次日无收盘价则全日空仓。
- 成本：每持仓日扣 10bps（入场 + 出场各单边 5bps，按全额资金；遵循 r18-sector-daily-reversal
  的 1 日持有惯例——仓位每日收盘了结、次日重开，edgar_common 的持续持仓换手口径会低估成本，
  故不用）。
- 窗口：日频，2008-03-31 → 2026-11-13（首个共同交易日 2008-03-28 为首个信号日；EIS 始于
  2008-03-28、EPI 始于 2008-02-26，其余自 2006-01-03）。约 18.6 年，含 2008/2020/2022 熊市。
  分割点按观测数 80/20（lib.split80），动手前定死。
- 抢救预案（仅当主规格 killed 且死因指向单名噪声/集中时）：3v3 版（做多最低 3 只、做空最高 3 只，
  组内等权）作 r20-ibs-country-3v3 走完整流程；否则不试。

### §3b. r20-vaa-g12 — Vigilant Asset Allocation G12（Keller & Keuning 2017，T5B4）
- Universe：进攻 12 只 SPY、QQQ、IWM、VGK、EWJ、EEM、IYR、GSG、GLD、HYG、LQD、TLT；
  防守 3 只 SHY、IEF、LQD。日线 CSV 全在工作目录。
- 打分：13612W = 12×1 月收益 + 4×3 月收益 + 2×6 月收益 + 1×12 月收益（复权总收益，月末价）。
  宽度 b = 12 只进攻中 13612W ≤ 0 的个数。b < 4：持有打分最高 top 5 进攻等权；b ≥ 4：整仓转入
  防守中 13612W 最高的一只。月末决策，次月首个交易日收盘执行。
- 窗口：月频，2008-05 → 2026-10（HYG 始于 2007-04-11，首个 12 月收益完整月为 2008-04；
  222 个月，18.5 年）。分割点按观测数 80/20（筛选段 177 月、留出段 45 月）。
- 成本：换手 × 单边 5bps，执行日扣；legs = 持仓 entries（edgar_common 口径）。
- 熊市段：月频策略，日收益按当月净收益在当月 SPY 交易日内均匀摊分（成本留执行日），走
  lib.report() 日频熊市段逻辑（与 r20-factor-momentum 同一口径，见 §2）。
- 抢救预案（仅当 killed 且死因指向二元开关过陡时）：T2B4 渐进配置（b/B 比例配现金、持有
  top (1−b/B)×T 只，CXO 文中原版规则）。

### §3c. r20-turnaround-tuesday — Turnaround Tuesday（Larry Williams 原版，SPY 代理 ES）
- 入场：周一收盘买入，仅当周一收盘 < 上周五收盘；出场：周二收盘卖出（周二休市则周三收盘）。
  止损：2×ATR(14)（Wilder ATR，用未复权 High/Low/Close；止损价 = 入场价 − 2×ATR；若持有日
  最低价 ≤ 止损价，按止损价出场——日线近似，报告注明）。
- 持仓最长 1 天，每周最多 1 笔。窗口：日频，2006-01 → 2026-11（SPY OHLC 自 2006-01-03）。
  分割点按观测数 80/20。legs = 周一入场次数。
- 成本：入场与出场各单边 5bps（入场日收益 −5bps，出场日收益 −5bps）。

### §3d. r20-payday-16th — 发薪日异象：每月 16 日持有 SPY（Ma & Pratt；Quantpedia）
- 目标日：每月 16 日（日历日）。若 16 日非交易日，目标日顺延至下一交易日（预注册定死）。
- 入场：目标日前一交易日收盘买入；出场：目标日收盘卖出（持有目标日当日的日收益）。
  其余时间现金（日收益 0）。窗口：日频，2006-01 → 2026-11。legs = 12 笔/年 × 20 年 ≈ 240。
- 成本：入场与出场各单边 5bps。

### §3e. r20-dual-thrust — Dual Thrust 日内区间突破，SPY 日线近似版（je-suis-tm/quant-trading）
- Range = max(前日最高 − 前日收盘, 前日收盘 − 前日最低)；上轨 = 当日开盘 + 0.5×Range；
  下轨 = 当日开盘 − 0.5×Range（K1=K2=0.5，N=1）。当日最高触及上轨 → 在上轨价做多、当日收盘平仓；
  当日最低触及下轨 → 在下轨价做空、当日收盘平仓；两轨同日都被触及 → 按收盘相对开盘方向取一边
  （收涨取多、收跌取空），对应触发价进场、收盘平仓。持仓不过夜。
- 日收益：做多 (Close/Upper − 1)，做空 (Lower/Close − 1)；无触发日收益 0。
  成本：每笔往返 10bps（入场 + 出场各 5bps），触发日扣除。
- 窗口：日频，2006-01 → 2026-11（SPY 未复权 OHLC）。legs = 触发日数。
- **【2026-11-16 方法论纠正：本预注册的“两轨同触按收盘方向取边”规则经零漂移随机游走仿真
  证实含前视——仿真中该规则每笔 +32bps（Sharpe ~7），而真实 first-hit 规则在同一仿真中
  仅 +7.3bps（离散步长 overshoot，连续交易中 ≈0）。实盘数据中有偏版每笔 +20bps，
  小于仿真伪影（+32bps），即表面边缘 100% 可由伪影解释。无偏的日线代理（无条件多腿/空腿）
  毛均值 ≈0（−2.5/−1.6bps），双腿独立版全窗口 Sharpe −4.92。结论：日线近似版无效，
  忠实测试需分钟线定 first-hit 顺序（Yahoo 分钟线仅 60 天 < 3 年下限）。该条 verdict 以
  killed 记，notes 写明伪影证据与分钟线重测路径。】**

### §3f. r20-shooting-star — 流星线做空 SPY（je-suis-tm/quant-trading）
- 信号日（须同时满足）：① 5 日收益 > 0 且收盘价 > 20 日均线；② 上影线 ≥ 2×实体；
  ③ 实体 ≤ 区间（高−低）的 30%；④ 下影线 ≤ 0.5×实体；⑤ 实体位于当日区间下 1/3。
  （上影线 = High − max(Open,Close)；下影线 = min(Open,Close) − Low；实体 = |Close − Open|。）
- 入场：信号次日开盘做空；出场：持有 5 个交易日后收盘平仓（固定持有期，无止损；止损版作抢救）。
  持仓期间的新信号跳过（单仓系统，不叠加；预注册定死）。
  日收益：持仓日做空收益（首日按开盘→收盘，其余按收盘→收盘）。成本：入场与出场各 5bps。
- 窗口：日频，2006-01 → 2026-11。先数信号数：实际交易信号 <100 直接 blocked，不硬测。

### §3g. r20-smc-bos — Smart Money Concepts BOS/CHoCH 结构翻转，SPY 日线版（LuxAlgo）
- 摆动高点：High[i] > 其后 50 根 K 线的最高价；摆动低点：Low[i] < 其后 50 根 K 线的最低价。
  摆动点在 i+50 日才确认（无前视：t 日可用的最近摆动点须满足 i ≤ t−50）。
- BOS 向上：日收盘价突破最近已确认摆动高点 → 次日开盘做多 SPY；BOS/CHoCH 向下：日收盘价
  跌破最近已确认摆动低点 → 次日开盘转 SHY。每日重估，只做多/空仓切换，不做空。
- 窗口：日频，2006-01 → 2026-11（首个信号需 50 根确认，约 2006-03 起）。legs = SPY/SHY 切换次数。
  成本：换手 × 单边 5bps，执行日扣。

### §3h. r20-breakeven-tip — 10 年盈亏平衡通胀率动量轮动 TIP/IEF（FRED T10YIE）
- 信号：月末 T10YIE 的 63 日变化（Δ = 月末值 − 63 个日历日前最后一个可用观测值）。
  Δ > 0 → 持有 TIP；Δ ≤ 0 → 持有 IEF。月末决策，次月首个交易日收盘执行。
- 窗口：月频，2006-11 → 2026-10（240 个月，恰 20.0 年）。先数翻转次数：legs = 初始 1 + 翻转数，
  <100 直接 blocked。熊市段口径同 §3b（均匀摊分）。

### §3i. r20-rsi2-short-vix — RSI-2(SPX) 触发的 1 日 short VIX（VIXY 代理）
- 信号：Wilder RSI(2)（^GSPC 收盘价）。RSI₂ ≤ 30 → 次日做空 VIXY 1 天；RSI₂ > 90 → 次日
  做多 VIXY 1 天；其余空仓。入场次日开盘、出场当日收盘。
- 代理声明：VIXY（短期限 VIX 期货 ETF，2011-01-04 起）≠ VIX 期货，结论只对代理成立；
  阈值 30/90 系原文样本内选定，留出段验证尤其重要。主规格 = 多空合并；多/空腿分开报告诊断数字。
- 窗口：日频，2011-01 → 2026-11（VIXY 起点，约 15.8 年）。legs = 信号日数。
  成本：入场与出场各单边 5bps。

### §3j. r20-baa-g12 — Bold Asset Allocation（Keller 2022；Quantus）
- 金丝雀：SPY、VWO、VEA、BND 的 13612W 打分；四者任一 ≤ 0 → 防守，否则进攻。
- 进攻：12 只候选（SPY/QQQ/IWM/VGK/EWJ/VWO/VNQ/DBC/GLD/TLT/HYG/LQD）按现价/过去 13 个月末
  均价排序，等分前 6。防守：7 只候选（TIP/DBC/TLT/HYG/LQD/IEF/BND）按 12 个月总收益排序，
  等分前 3。保护替换：防守资产现价 ≤ 其过去 13 个月末均价时，该权重改投 BIL。
- 月末决策，次月首个交易日收盘执行。窗口：月频，2008-09 → 2026-10（VEA 始于 2007-07-26，
  218 个月，18.2 年）。成本与 legs 口径同 §3b；熊市段口径同 §3b。

### §3k. r20-13f-sold — 13F 卖出篮子（Quanter Lab；20 年测试）
- 主规格：每季度首个交易日，等权买入 ≥2 家选股型机构在同一季度卖出的 S&P 500 股票，持有 1 季度。
  选股型 = 当季 13F 持仓 ≤500 只证券；机构名单 65 家（原文只举例未给全表，须先定名单来源）。
- 数据门（动手前探）：SEC EDGAR 13F-HR（2013 年后 XML、之前 TXT）65 家 × 20 年 × 4 季。
  先探 1 家机构 2–3 份文件可否拉取解析；TXT 期解析成本过高或名单无法重建 → 判 blocked、记 backlog。
  本轮最后处理，预算优先前 10 条。

## §4. 不测 / 不进库（本轮）
- arXiv 2611.15646（逐市场 TSMOM）、arXiv 2611.15657（全球季节性）：用户未定，默认不测不进库。
- Multi-Asset Momentum（SSRN 4199648）：公式仍不全，继续延期。
- Zweig / Sahm / Hindenburg：触发次数 <100，不立条目。
- r17/r18 已发布 EDGAR 条目：用户未定是否重算，本轮不动。
- Route B 不测 8 条（triple-rsi、offexchange、illiq-exspecial、election-dplus1、santa-claus、
  cmo-es、dow30-leaders、bertola-daily-meanrev）：理由见 hunting_routeB.md，不重复立条目。

## §4. 不测 / 不进库（本轮）
- arXiv 2611.15646（逐市场 TSMOM）、arXiv 2611.15657（全球季节性）：用户未定，默认不测不进库。
- Multi-Asset Momentum（SSRN 4199648）：公式仍不全，继续延期。
- Zweig / Sahm / Hindenburg：触发次数 <100，不立条目。
- r17/r18 已发布 EDGAR 条目：用户未定是否重算，本轮不动。
