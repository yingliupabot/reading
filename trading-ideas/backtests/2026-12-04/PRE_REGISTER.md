# 2026-12-04 每日挖掘（claude）预注册 — 猎场放回全网

以下规则在看任何结果之前写死。共同约定（同 2026-12-03-1729）：成本单边 5bps（按换手名义额）；Sharpe rf=0、
日收益 ×√252（月频策略用月收益 ×√12）；基准一律同期 SPY buy-and-hold；门、80/20 分割（按观测数，分割点由窗口机械决定）、
熊市段（SPY 收盘低于 2006 年起前高 −20% 的日子，合并）全部用本目录 `lib.py` 的 `report()`（照抄 2026-12-03-1729/lib.py）。
价格：Johnbrick123/sp500-data `prices.parquet`（时点 S&P 500 成员含退市 + 约 150 只 ETF），收益用 adj_close，
IBS 等日内位置用当天原始 high/low/close。现金腿 0 收益。交易数 <100 判 blocked。

## r62-spy-preholiday（论文）
- 来源：Ariel (1990) "High Stock Returns before Holidays: Existence and Evidence on Possible Causes",
  Journal of Finance 45(5):1611–1626（https://doi.org/10.1111/j.1540-6261.1990.tb03731.x）；Kim & Park (1994) JFQA 跨市场复现。
- 节前日：SPY 交易日 t，若 t 与下一个交易日之间有工作日（周一至周五）休市 → t 是节前日。剔除临时休市（事前不可知）：
  2007-01-02、2012-10-29、2012-10-30、2018-12-05、2025-01-09。Good Friday 算节假日。
- 交易：t−1 收盘买 SPY，t 收盘卖（只吃节前一天收益），其余日子现金。
- 窗口 2006-01-03→2026-12-03（daily，20 年，含 2008、2020、2022）。交易数 = 节前日个数（约 9/年）。
- 抢救（预先定死）：r62 被杀时，若节前日无成本平均日收益 > 全窗口 SPY 平均日收益（效应还在、只是持仓太少），跑 r62b
  日历合集：节前日 ∪ 月末转折窗口（当月最后 1 个交易日 + 次月前 3 个交易日，Lakonishok & Smidt 1988）上持 SPY，其余现金。
  否则放弃。r6-tom-spy（TOM 单独）已杀，r62b 的问题是合并后持仓天数变多能否把 Sharpe 抬过门。

## r63-sp500-return-seasonality（论文）
- 来源：Heston & Sadka (2008) "Seasonality in the Cross-Section of Stock Returns", JFE 87(2):418–445
  （https://doi.org/10.1016/j.jfineco.2007.02.003）；Keloharju, Linnainmaa & Nyberg (2016) "Return Seasonalities", JF 71(4)。
- 宇宙：每月末时点 S&P 500 成员（membership_intervals），有价格。
- 信号：要持有的月份 m，股票在过去 1–20 年同一日历月的月收益平均（至少 5 年有数据才入选）。月收益 = adj_close 月末对月末。
- 组合：m−1 月末按信号排序，做多最高十分位、做空最低十分位，等权、美元中性（多空各 1 倍名义），持有整月，
  月内两腿各自按买入持有漂移计日收益；持仓中途无价格（退市/出指数后断档）的股票按最后价格冻结（收益 0）。
  成本：调仓时两腿换手（新目标权重 − 漂移后旧权重的绝对值之和）× 5bps。
- 窗口 2006-01→2026-11（月频，约 20.9 年，含熊市）。门按月收益 √12；熊市段用日收益。交易数 = 新开仓腿数。
- 抢救（预先定死）：r63 被杀且全窗口无成本月均收益 > 0 → 跑 r63b 五分位版（多最高 20% / 空最低 20%，分散更高、波动更低）；否则放弃。

## r64-sector-ibs-range-expansion（社区 / 博客）
- 来源：Concretum Group (2026-07-11) "A Mean Reversion Model for US Sectors"（https://concretumgroup.com/a-mean-reversion-model-for-us-sectors/）。
  正文规则在付费墙后；公开部分只说：11 只 SPDR 行业 ETF、Internal Bar Strength（IBS）结合基于波动率的区间扩张、
  只在出现显著反转机会时才投入资金（平均投入 58%）、2018-06→2026-07 成本后年化 18.5%、Sharpe 1.33 vs 等权基准 0.75。
  本条是按公开描述 + 经典 IBS 规则自拟的透明版本，不是原文复刻，结论只说明这个自拟版本。
- 宇宙：XLB XLE XLF XLI XLK XLP XLU XLV XLY（全窗口）+ XLRE、XLC（有 21 个交易日历史后加入）。
- 信号（t 日收盘）：IBS_t = (C−L)/(H−L) < 0.2，且区间扩张 (H−L)_t / C_{t−1} > 1.5 × 前 20 日（t−20…t−1）该比值的均值。
- 交易：信号日收盘买入（MOC）；出场 = 第一个收盘价高于前一日最高价的交易日收盘，或持有满 5 个交易日收盘，二者取先。
  最多同时 3 个仓位，每个占资金 1/3；当天信号多于空槽时取 IBS 最低者。其余资金现金。同一 ETF 已在仓时不重复开。
- 窗口 2006-01-03→2026-12-03（daily，20 年，含熊市）。交易数 = 开仓笔数。
- 抢救（预先定死，按死因二选一）：熊市段不过 → r64b 加 SPY 200 日均线门（SPY 收盘在 200 日均线上方才开新仓）；
  熊市段过但筛选段或留出段不过 → r64b 去掉区间扩张条件（纯 IBS<0.2）。若无成本筛选段 Sharpe ≤ 0（信号无边），放弃。

## r65-sp500-airlines-preholiday（Quantpedia）
- 来源：Quantpedia (2026-09-18) "Do Airline Stocks Take Off Around U.S. Holidays?"（https://quantpedia.com/do-airline-stocks-take-off-around-u-s-holidays/）：
  JETS 在节前 D−4…D−1 持有，2015-05→2026-05 成本前 Sharpe 0.76（作者口径）。
- 改编：JETS 2015 年才上市，改用时点 S&P 500 航空股等权篮子（LUV 全窗口；DAL 2013-09 起、AAL 2015-03→2024-09、
  UAL 2015-09 起、ALK 2016-05→2023-12；2006–2013 只有 LUV 一只，篮子很薄，写进结论）。
- 节假日：同 r62 的工作日休市（剔除同一批临时休市），D = 休市日，D−1 = 休市前最后一个交易日。
- 交易：D−5 收盘买入，D−1 收盘卖出；圣诞/元旦窗口重叠时合并为连续持仓。其余现金。
- 窗口 2006-01-03→2026-12-03（daily）。交易数 = 开仓笔数（约 9/年）。
- 抢救（预先定死）：r65 被杀且无成本全窗口持仓日均收益 > 0 → 跑 r65b（原文第二条规则：D−5 收盘买、D+8 收盘卖）；否则放弃。

---
## 追加（r62–r65 跑完后、r66 动手前写死）

## r66-tlt-sma20-trend（TradingView 公开脚本）
- 来源：Botnet101 "SPY/TLT Strategy"（TradingView 开源脚本，2025-01-24，https://www.tradingview.com/script/shLUk4wi-SPY-TLT-Strategy/）：
  TLT 收盘上穿 20 日简单均线做多、下穿平仓，默认 100% 仓位；原文说下一根 K 线开盘成交，作者未给业绩。
- 改编：收盘对收盘口径（t 日收盘 > SMA20 → t+1 日持 TLT，否则现金），无开盘价执行（同库内其他日频条目）。
- 窗口 2006-01-03→2026-12-03（daily）。基准 SPY（过门）；TLT buy-and-hold 只报告。交易数 = 现金→TLT 进场次数。
- 抢救：被杀且无成本筛选段 Sharpe > TLT 同段 buy-and-hold Sharpe（择时有用）→ 跑 r66b：同信号，离场时持 SPY 而非现金
  （股债切换，始终满仓）；否则放弃。

---
## 追加（r66 跑完后、r67 动手前写死；FOMC 日期表到手之前写）

## r67-spy-fomc-cycle-even-weeks（论文）
- 来源：Cieslak, Morse & Vissing-Jorgensen (2019) "Stock Returns over the FOMC Cycle", Journal of Finance 74(5):2201–2248
  （https://doi.org/10.1111/jofi.12818）：美股超额收益集中在 FOMC 周期的“偶数周”。
- FOMC 周期时间（交易日）：t=0 = 例会决议日（预定会议的最后一天；临时会议/电话会不算）。
  第 0 周 = t∈[−1, 3]，第 1 周 = [4, 8]，第 2 周 = [9, 13]，第 3 周 = [14, 18]，第 4 周 = [19, 23]，第 5 周 = [24, 28]，第 6 周 = [29, 33]；
  t ≥ 34 且未进入下一次会议的 t=−1 的日子不算偶数周。每个交易日按最近一次 t ≤ 3 的会议计时（下一次会议的 t=−1 起重新计第 0 周）。
- 交易：偶数周（0、2、4、6）的交易日持 SPY（t−1 收盘买入，吃 t 日收益），其余日子现金。
- 日期：2005–2026 例会决议日表（来源与核对方式写进 notes；2021–2024 与 borisjoffe/FOMC-dates.js 的 dates.csv 逐日核对）。
- 窗口 2006-01-03→2026-12-03（daily）。交易数 = 现金→SPY 进场次数。
- 抢救（预先定死）：r67 被杀且偶数周无成本日均收益 > 奇数周 → 跑 r67b：偶数周持 SPY、其余日子持 TLT（始终满仓）；否则放弃。

---
## 追加（r67 跑完后、r68 动手前写死）

## r68-spy-short-wti-expiry（Quantpedia）
- 来源：Quantpedia (2026-12-02) "Crude Oil Futures Expiration"（https://quantpedia.com/crude-oil-futures-expiration/）：
  WTI 期货到期日 D 与 D+1 做空 SPY，其余时间空仓；1998→2026-05 累计约 +1.72%（作者自己说风险调整后偏弱）。
- 到期日：CME 规则——交割月前一个月的 25 日（非营业日则取之前最近的营业日）往前数 3 个营业日；营业日用 SPY 交易日近似。
- 交易：D−1 收盘做空 SPY，D+1 收盘平仓（吃 D、D+1 两天收益的相反数），其余现金。
- 窗口 2006-01-03→2026-12-03（daily）。交易数 = 开空次数（约 12/年）。
- 抢救：不立（来源自己报的边际已很弱，预期过不了门；若无成本筛选段 Sharpe 超过筛选段门再议，不会发生则放弃）。
