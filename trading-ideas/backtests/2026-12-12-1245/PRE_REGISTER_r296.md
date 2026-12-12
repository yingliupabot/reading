```yaml
---
id: r296-dynamic-speed-momentum-etf
batch: 3
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: tsmom-turning-points
relatives: [r234-momentum-turning-points-spy, r234b-momentum-turning-points-6asset, p5-tsmom-etf]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 月数)（240 → 168）
split_rule: int
alpha_t_win: 3.69
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

冻结时间：2026-12-12 太平洋时间 05:10 前后，跑任何回测之前（claude，当日轮次；muse 当天早些已跑 r213–r293）。

## 1. 来源
- Goulding, Harvey & Mazzoleni (2023/2024) "Breaking Bad Trends", Financial Analysts Journal 80(1): 84–98（https://people.duke.edu/~charvey/Research/Published_Papers/P167_Breaking_bad_trends.pdf ）。原文：43 个期货，慢信号 12 个月、快信号 2 个月；牛（都≥0）做多、熊（都<0）做空；修正（慢≥0 快<0）与反弹（慢<0 快≥0）时仓位 = (1−a)×慢 + a×快，a_Co、a_Re 用此前历史上该阶段之后的收益估计，每 30 个月重估、截到 [0,1]、样本不够时缩向 0.5；资产类内等权、类间等权。1990–2022 Sharpe 0.80 对静态 12 月 0.64（毛）。
- 候选数：作者主报 12/2 与 12/1 两组，本条按主报 12/2。

## 2. 亲戚 / 家族
- 家族 tsmom-turning-points。亲戚：r234（SPY 单资产 1/12 月静态中间速度，blocked 交易 15）、r234b（6 只 ETF 只多静态版）、p5-tsmom-etf（ETF 时序动量）。差别：本条用原文的“动态速度”（a 按历史估计）、多空、三类资产等权，与 r234 的静态 0.5 只多不同；为什么重跑同家族：r234 交易数不够、且没测动态估计这一核心部分。

## 3. Universe 与数据源版本
- 股票类 12 只：SPY、IWM、EFA、EEM、EWJ、EWU、EWG、EWC、EWA、EWH、EWY、EWZ；债券类 5 只：TLT、IEF、SHY、TIP、LQD；商品类 2 只：GLD、SLV（SLV 2006-04 起，数据不足 12+12 个月时该资产当月不持）。缺数据的资产当月剔除、类内重新等权；替换规则不另设。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，含分红复权，读到 2026-12-10；download_data.sh）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。幸存者偏差：ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 每个月末，对每只 ETF：慢 = 过去 12 个月月度超额收益（ETF 月收益 − RF 月收益）的均值，快 = 过去 2 个月的均值。状态按符号定（≥0 视为非负）。牛 +1，熊 −1。修正：仓位 = (1−a_Co)·sign(慢) + a_Co·sign(快) = 1 − 2a_Co；反弹：仓位 = −(1−a_Re) + a_Re = 2a_Re − 1。
- a 的估计（按原文 Appendix 的思路做的简化，事先写死）：每只资产各自，用截至当月（不含下月）该资产历史上所有“修正”月份之后一个月的超额收益 r，a_Co = clip(0.5 − mean(r)/(2·sqrt(mean(r²))), 0, 1)；反弹同理 a_Re = clip(0.5 + mean(r)/(2·sqrt(mean(r²))), 0, 1)。即修正后若平均收益为正，a_Co<0.5（偏慢、继续做多）；反弹后若为正，a_Re>0.5（偏快、做多）。该阶段历史 <12 个月时 a=0.5。每 30 个月（从 2006-12 起算）重估一次，中间沿用。估计用 1996 年起的全部可得历史（2006-12 之前只做估计不计收益）。
- 组合：类内等权、三类等权（缺类时其余类等权），每只资产名义仓位 = 类权重/类内数 × 仓位。不做波动率缩放（原文 Table E.1 口径）。

## 5. 执行 / 成本
- 月末收盘定仓、收盘成交；成本单边 5bps × |Δw|。零成本多空（self_financing，策略侧不扣 RF），空头腿按 GC 0.5%/年逐日计提借券费（大市值 ETF 可借）。r296b 只做多：空头仓位设为 0，未用部分按 RF 计息。

## 6. 频率
- 月度，ppy=12，70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168（留出段 2020-12 起）。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（ETF 层面开仓/翻向次数，见 etf_engine.entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益（多空版 self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，用策略自己的评估频率；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；本条若到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。spreads.csv 里 SPY/大 ETF 按 5bps 假设。

## 10. 试验账本
- 1 个版本（12/2），救援最多 1 个（r296b 只做多）。

## 14. 救援规则
- 若 killed：一次救援 r296b：同一信号，只保留多头仓位（负仓位置 0），未用资金按 RF 计息。

## 15. 先验风险
- 原文 2009 年后静态趋势 Sharpe ≈0、动态 0.22–0.34，样本外增益有限；对 SPY 的 alpha 回归会把股票多头部分算成 beta。
