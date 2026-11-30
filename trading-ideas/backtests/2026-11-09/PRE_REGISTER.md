# PRE_REGISTER — 2026-11-09 轮次（r13）

定死时间：2026-11-09 03:5x PST（任何回测运行之前，B2 先行；C4 在 Binance 数据到齐后、运行之前补定执行细节不变）。
通用口径：成本单边 5bps；Sharpe rf=0（均值/标准差 × √年化）；比较基准一律同期 SPY buy-and-hold；
过关 = 筛选段与留出段同时过 max(0.6, 同期 SPY Sharpe+0.5)，且熊市段 Sharpe ≥ 同期 SPY 熊市段 Sharpe；
熊市段 = 窗口内 SPY 回撤 ≥20% 的时段，日收益合并、√252 年化。腿数 <100 判 blocked。
分割点：80/20 按观测数切（lib.split80），动手前定死。

## 主测顺序
1. r13-52wh-gh（B2，George & Hwang 2004，52 周高点邻近度截面动量）
2. r13-weekend-eth-v6（C4，CacheCarti 2026-11-03，ETH 周末季节性）
3. hunting 三路回执的候选（按顺序，测到合规即停）

## 1. r13-52wh-gh
- 来源：George & Hwang (2004, Journal of Finance) "The 52-Week High and Momentum Investing"。
  规则核对：月末按 P(t)/52 周最高收盘价排序，long 最高十分位 / short 最低十分位；原文 6 个月持有、1 个月 skip、重叠组合（JT 式）。
  与 lyra `conditional-reversal-turnover-52w-high`（Chen-Stivers-Sun 2024，以换手率与 52 周高点为条件做反转/动量）不同：本条是无条件邻近度排序；与 catalog r9-spy-52wh（单资产 SPY 择时）不同：本条是截面多空。
- Universe：与 r12 相同，2026-11-08 时点 S&P 500 成分 panel（panel_close.pkl，现时成分，survivorship bias 明示）。
- 信号：每月末 T，nearness = Close(T) / max(Close, 过去 252 个交易日，含 T)。需满 252 日历史才有信号。
- 构建：每月末按 nearness 分十分位；long 最高十分位、short 最低十分位，等权。
  持有 6 个月、skip 1 个月、重叠组合：m 月持有组合 = 形成于 m-7..m-2 月末的 6 个 cohort 等权平均（每个 cohort 持有 m-1 月 skip 后自 m 月起 6 个月）。
  首个持有月 2007-03（首个形成月末 2007-01，panel 自 2006-01 起满 252 日）；前 5 个月 cohort 未满 6 个，按实际在仓 cohort 平均（ramp-up，明示）。
- 组合收益：月频；long 腿等权均值 − short 腿等权均值（美元中性，NAV=多头名义）。
  成本：月收益 − 0.0005 × 单向换手率；单向换手率 = 0.5 × Σ|Δw|（w 为带符号权重，NAV 单位），按 cohort 轮换精确计算（每月约 1/6 轮换）。
- 窗口：月频 2007-03→2026-10（约 19.7 年，含 2008/2020/2022 熊市）。
- 腿数：每月进出 cohort 的个股笔数合计（每 cohort 约 2×50 只）。
- 基准：同期 SPY buy-and-hold（月频）。

## 2. r13-weekend-eth-v6
- 来源：CacheCarti/Crypto-Strategies `strategies/weekend_season_eth_v6.py`（dev.to 2026-11-03 文《I tested 748 crypto trading strategies》；
  作者自报：in-sample Sharpe -0.98（15 笔）；strict02 重筛 7 阶段全过、OOS +324.55bps、Sharpe 1.1206、仅 6 笔——样本极小，本轮以全历史独立重算为准）。
- 数据：Binance ETHUSDT 5 分钟 K 线，2017-08-17（Binance 上线）→2026-10-31
  （data.binance.vision 月度 zip；2026-11 文件尚未发布、REST API 返回 451 geo-block，故窗口截至 10-31；
  另有 33 处小缺口、合计缺 4055 根 bar、约 0.4%，为交易所停机/档案缺失，按实际 bar 推进、不填补）。
  2025-01 起 Binance 档案时间戳由毫秒改为微秒，已除以 1000 对齐。
  偏离明示：作者 domain 为 eth_usdc，本轮用流动性更好的 ETHUSDT 代理（同一 ETH 价格序列）；作者 pipeline 用 5 分钟 bar（FINDINGS.md："survived 6 months of 5-minute bars"）。
  Crypto 口径：全历史且含 2022 熊市。
- 指标（逐字复现作者代码）：EMA(21)、EMA(55)、RSI(14)，均在 5 分钟收盘价上；
  RSI 为作者写法：最近 14 根 bar 涨跌幅的简单均值之比（非 Wilder 平滑）。
- 入场（每 ISO 周至多 1 笔）：周五 17:00–23:00 UTC 的 bar 上；价格 ≥ EMA55 × 0.985；38 ≤ RSI ≤ 72；
  距上次出场 ≥12 根 bar（cooldown）；同一 ISO 周不重复入场。
  偏离明示：作者的 regime/crisis_score 过滤（CRISIS/MELTDOWN 或 crisis_score>0.65 时不入场）为其 pipeline 内部定义、策略文件未给出算法，无法复现——本轮去掉该过滤（方向偏保守：危机时段多入场），notes 写明。
- 出场：止损 450bps / 止盈 750bps（每根 bar 收盘价检查）；周六/周日 RSI>76 提前止盈；
  计划出场：周日 20:00 UTC 起的首根 bar、或周一 ≤03:00 UTC 的首根 bar；最长持有 48 小时（自入场 bar 起）。
- 执行：信号 bar 收盘判定，下一根 bar 收盘价执行（house T+1 惯例，5 分钟 bar 下影响可忽略）。
- 成本：单边 5bps（每笔往返 10bps）。
- 组合收益：日频（UTC 日）；无在仓日收益 0。策略日收益按 365 天年化、SPY 按 252 天（lib.report 的 strat_freq/spy_freq 覆盖）。
  熊市段：SPY 交易日上的策略日收益 vs SPY 日收益（lib.report 交集处理）。
- 腿数：每笔往返 2 笔（入场+出场）。
- 基准：同期 SPY buy-and-hold（日频）。

## 延期（本轮不测，记日志）
- A2 资产增长率：EDGAR PIT 构造工程量大，需单独一轮（与 11-08 相同结论）。
- B3 场外交易占比：FINRA OTC Transparency 数据——ATS 周频自 2014-05-12 那周起、非 ATS 自 2016-04 起、发布延迟 2–4 周；网站仅开放最近 27 周查看，完整历史需付费订阅。月频窗口要 ≥15 年不可达，且信号规则本身未定义（占比高→？）。仍 blocked，不入 catalog。
- P1/R2 场外交易占比截面（arXiv:2611.06607，2026-11-04）：论文只报信息系数（1/5/20 天，t −3.1~−5.8，逐年 2021–2026 为负、集中于最高十分位），未给组合构建规则；样本 2021–2026 不足 daily 10 年下限；FINRA 逐股日度场外占比无免费批量源（网站仅最近 27 周、订阅才有历史）。三重 blocked，不入 catalog。
- P2 崩盘日输家反转（同上）：论文与 Substack 均明说“另有专文”，正文未给崩盘日阈值、输家定义、持有期；作者仓库亦无该 campaign 文件。规则未发表，不硬编；且机制收敛到已杀短期反转族（r2-overnight-longshort、r5-pca-residual-reversal 等）。延期，等专文发表再议。
- G2 财报惊喜宽度 + QQQ 门杠杆轮动（FinLab）：对方窗口仅 10.5 年，低于月度 15 年下限，按现行门 blocked；财报惊喜数据无免费源（FinLab 数据集/FMP/EDGAR 替代均未验证）。不入 catalog。
- G1 NQ 噪声区突破：规则完整、复测证据强，但需 2020→2026 NQ 连续合约 1 分钟数据，免费源未确认；先查数据，查不到则 deferred。
- R3 Bollinger 均值回归（Davey SPY 日线版）：与已杀 sweep-bb-meanrev 同规则同标的（触下轨做多、上轨离场），重复，不测。BTC 4H 变体未作候选。
- R4 期权 Whale 大单：需 OPRA/SpiderRock 分笔期权数据，拿不到，blocked。

---

# PRE_REGISTER 补充 — 2026-11-09 轮次 hunting 候选（主测 3–6，定死时间 2026-11-09 12:0x PST，B2/C4 已测完之后）

通用口径同上。主测顺序（按顺序测，测到合规即停）：
3. r13-tom-day1（G4，每月首日 SPY）
4. r13-sector-intramonth（P3，板块月内动量三段拼接 Strat2）
5. r13-30d-high（R1，30 日高点接近度截面，5 日持有）
6. r13-p3a-sol-1h（G3，P3A Completed Trend Long v3，SOL 1 小时）

## 3. r13-tom-day1
- 来源：RipBacktest 2026-11-04《Turn-of-the-Month Effect SPY》分日表：day +1（每月首个交易日）+0.219%/日、62.5% 上涨、405 笔；母规则 4 日窗口已被作者判 buried。
  诚实标注：day +1 是事后从分日表挑出的最强子集，有 cherry-picking 嫌疑；预注册锁死只测 day +1、不测 4 日窗口、不事后改窗口。
- 规则：每月首个交易日持有 SPY：前一交易日收盘买入、当日收盘卖出；其余时间现金（收益 0）。
- 数据：Yahoo SPY 日复权价 2006-01→2026-10（封顶口径最早 2006）。
- 成本：每笔买入 5bps + 卖出 5bps。腿数 = 每月 2 笔。
- 窗口：daily 2006-01→2026-10（约 250 笔）。基准：同期 SPY buy-and-hold（日频）。

## 4. r13-sector-intramonth
- 来源：Quantpedia 2026-08《Sectoral Intramonth Momentum Cycle》（Nathan, Suominen & Tasa 2026），Strat2 long-short 版。
  原文自报复合 Sharpe 0.55（rf=0）、年化 5.99%，已低于本轮有效门，先天偏弱；入选理由是机制新颖且规则极清晰。
- Universe：9 只 Select Sector SPDR（XLB/XLE/XLF/XLI/XLK/XLP/XLU/XLV/XLY）+ SPY（仅作基准，不持仓）。
- 排名：每月最后一个交易日收盘，过去 252 个交易日总回报排序；top-3 赢家、bottom-3 输家。
- 三段拼接（Strat2，长 top-3 / 空 bottom-3，等权）：
  (a) D-10 至 D-5：按上月末排名，在 D-10 收盘进场、D-5 收盘出场（字面执行：捕获 D-9..D-5 共 5 个交易日收益；与直方图 D-10..D-5 的 1 日歧义已明示）；
  (b) D+1：按当月末新排名，在月末收盘进场、D+1 收盘出场（捕获 D+1 当日收益）；
  (c) D+2、D+3：D+1 收盘翻转（多 bottom-3 / 空 top-3），D+3 收盘出场（捕获 D+2、D+3 两日收益）。
  其余时间现金。D-n = 距月末 n 个交易日（D-1 为月末最后一个交易日）；D+n = 次月第 n 个交易日。
- 数据：Yahoo 日复权价 2006-01-01→2026-10-31（需 252 日回望，首个排名 2007-01 月末；窗口 2007-01→2026-10）。
- 成本：每次进出按实际换手名义扣单边 5bps（进场多空各 1 单位名义、翻转时平旧开新各 1 单位）。腿数：每次进/出各 6 笔（3 多 + 3 空）。
- 基准：同期 SPY buy-and-hold（日频）。

## 5. r13-30d-high
- 来源：AlphaPilot Playbook 2026-11-01《30-Day High Proximity Long/Short》（原文为永续合约 universe、2025 年 +144.2%/Sharpe 1.59、2026 年仅 +2.5%——留出段崩塌前科已在原文）。
  与 B2（52 周高点邻近度、6 个月持有）的区别：30 日窗口、5 日持有、每 5 日再平衡，不同频实现；与 r9-spy-52wh（单资产择时）不同：截面多空。
- Universe：与 r12/B2 相同，2026-11-08 时点 S&P 500 成分 panel（现时成分，survivorship bias 明示）。
- 信号：score = 收盘价 / 过去 30 个交易日最高收盘价（含当日）。偏离明示：原文为 close/max(high,30)（日内最高价），本轮 panel 只有收盘价，以最高收盘价近似。
- 构建：每 5 个交易日再平衡（形成日为每 5 日的最后一个交易日）；做多 score 最高 20%、做空最低 20%，等权，持有 5 个交易日；可评分 <10 只则等待（不交易）。
- 数据：panel_close.pkl（SPY 交易日历）。窗口：daily 2006-03→2026-10（需 30 日回望；含 2008/2020/2022 熊市）。
- 成本：月度组合收益口径类推——日收益序列上按每次再平衡的实际换手扣单边 5bps（单向换手率 = 0.5 × Σ|Δw|）。
  腿数：每次再平衡进出个股笔数合计。
- 基准：同期 SPY buy-and-hold（日频）。

## 6. r13-p3a-sol-1h
- 来源：TradingView P3A Completed Trend Long v3 + Medium walkthrough 2026-10-20（作者自报 1 小时 SOLUSDT 永续 3 年 104 笔、+76.95 USDT/10000 本金——基本打平，先验弱；另作者 Python 宽口径模拟同族策略 3 年 −30.65%，已明示）。
  与已杀 sweep-ut-bot（SPY 日线 UT Bot）的区别：标的 SOL、1 小时、日线过滤 + EMA 过滤 + 固定 2R 目标，UT 线仅为触发器之一。
- 数据：Binance SOLUSDT 1 小时 K 线，2020-08-11（上线）→2026-10-31（data.binance.vision 月度 zip；2025-01 起时间戳微秒已对齐；2026-11 文件未发布、REST 451，同 C4）。
  日内口径：≥3 年、含 2022 熊市、覆盖多波动率环境。
- 规则（1 小时图）：
  - 日线过滤：前一已完成日收盘价 > 前一日线 EMA(20)（均用已完成日线，不用形成中日线）。
  - 图表过滤：开盘价 > EMA(100)（趋势）；开盘价 > EMA(20) 且 EMA(20) 上升（动量，EMA(20)[t] > EMA(20)[t-1]）。
  - UT 跟踪线：标准 UT Bot 式 ATR(14)×2 跟踪止损（close 高于跟踪线则跟踪线 = max(前值, close − 2×ATR)；低于则 = min(前值, close + 2×ATR)；以 Wilder ATR(14) 计）。
  - 入场：已确认的看涨 K 线（收盘 > 开盘）向上穿越跟踪线（收盘价自线下到线上），且同时满足上述全部过滤 → 信号 K 线收盘后、下一根 K 线开盘价市价进场（连续序列中下一根开盘 = 信号收盘，缺口 bar 除外以实际开盘价计）；不加仓。
  - 出场：止损 = 信号收盘价 − ATR(14)×2.5，目标 = 信号收盘价 + 2×(ATR(14)×2.5) = 信号收盘价 + 5×ATR(14)，进场时冻结（按 tick 取整略去，Binance 连续价）；以 bar 的 high/low 判断触发（high ≥ 目标先到或 low ≤ 止损先到以 bar 内顺序未知——按收盘价回测惯例：若同一 bar 内两者皆触及，按先触及止损计，保守处理）；无其他出场（无时间止损）。
  - 可选 ADX、相对成交量、UTC 时段过滤默认关闭。
- 执行：信号 bar 收盘判定，下一根 bar 开盘价执行（作者口径）。
- 成本：单边 5bps（每笔往返 10bps）。腿数：每笔往返 2 笔。
- 组合收益：日频（UTC 日）；无在仓日收益 0；整笔盈亏计入出场日（与 C4 同口径，明示）。策略日收益按 365 天年化、SPY 按 252 天。
- 基准：同期 SPY buy-and-hold（日频）。

## 7. r13-short-letf-pair（P4，做空 TQQQ+SQQQ 收波动率衰减）
- 来源：Quantpedia 2026-10-23《Shorting Leveraged ETFs》（数据 2015-07-13→2026-08-08，QuantConnect 实测借券费）。
  原文自报：无借券费基准 Sharpe 0.77（总 +53.15%）；含实测借券费 Sharpe 0.41（总 +25.67%）；10 分钟提前执行版 Sharpe −0.57；周频各起始日 Sharpe 0.11–0.49。
  含费版 0.41 已低于本轮绝对门 0.6——先验即判定大概率 killed；本轮仍独立重算（零费版复核机制上限 + 借券费敏感性），不用原文数字代替我方回测。
- 规则（主测一档，动手前定死）：每日收盘再平衡至 −50% TQQQ / −50% SQQQ（等权做空），EOD 执行。
- 数据：Yahoo TQQQ/SQQQ 日复权价，2010-02-11（TQQQ 上市）→2026-10-30。daily 窗口 16.7 年，含 2020/2022 熊市。
- 借券费（敏感性，原文借券费序列为 QuantConnect 专有、未公开数值）：按年化费率对空头名义每日计提，三档——0%（机制上限复核）、2%/年（主判定档，流动性 ETF 借券费中值假设）、5%/年（压力档）。
  判定：以 2% 档为准过两门；0% 档仅作机制复核，不作过关依据。
- 成本：再平衡换手按单边 5bps（日再平衡换手小）；借券费另计（见上）。
- 组合收益：日频；空头组合日收益 = −0.5×r_TQQQ − 0.5×r_SQQQ − 借券费日计提 − 再平衡成本。
  腿数：每日再平衡的换手笔数（名义调整按 2 笔/日计，即每只 ETF 一笔）。
- 基准：同期 SPY buy-and-hold（日频）。
