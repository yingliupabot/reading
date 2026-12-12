```yaml
---
id: r297-regime-optimal-exposure-spy
batch: 4
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: regime-optimal-exposure
relatives: [r234-momentum-turning-points-spy, r21-trend-vol-target, r99-spy-breadth-200d-regime]
frequency: daily
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.8
split_index: int(0.8 × 交易日数)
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
- Zakamulin (2026) "Rethinking Trend Following: Optimal Regime-Dependent Allocation"（SSRN 6376479；Alpha Architect 2026-05-01 摘要 https://alphaarchitect.com/rethinking-trend-following-optimal-regime-dependent-allocation/ ）。原文：先识别区制（二态牛/熊或四态牛/熊/修正/反弹），再在每个区制里按该区制的期望收益与风险给 Sharpe 最优仓位，而不是固定的满仓/空仓；熊市最优仓位常接近 0。18 个 Ken French 数据集上样本外 Sharpe 0.63 对 DSM 0.50。
- 候选数：作者报二态与四态两种设定。

## 2. 亲戚 / 家族
- 家族 regime-optimal-exposure（新家族）。亲戚：r234（同样四态，但仓位固定 0/0.5/1）、r21、r99（SPY 均线择时类，killed）。差别：仓位来自各区制历史收益的均值/方差估计，扩张窗口、只用当时之前的数据。

## 3. Universe 与数据源版本
- SPY（持仓）；现金按 RF。区制估计用 SPY 1996-01 起的历史。价格：Johnbrick123/sp500-data release 的 prices.parquet（adj_close，含分红复权，读到 2026-12-10；download_data.sh）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。幸存者偏差：ETF 全部仍在交易，无退市问题。

## 4. 信号定义
- 区制（每日收盘判定）：慢 = SPY 收盘相对 200 日简单均线（上方为正），快 = SPY 过去 21 个交易日收益符号。四态：牛（慢+ 快+）、修正（慢+ 快−）、熊（慢− 快−）、反弹（慢− 快+）。
- 仓位：每个区制 k 用截至当日的扩张窗口（1996 起）里、处于该区制的日子之后一日的 SPY 超额收益，算 m_k = 均值、v_k = 方差；原始权重 q_k = m_k / v_k；仓位 w_k = clip(q_k / max_j(q_j), 0, 1)（最好的区制满仓，其余按比例，负的为 0；不加杠杆、不做空）。每月最后一个交易日重估一次 m、v，月内沿用；仓位每日按当天区制取 w_k。
- 设计选择：200 日/21 日窗口按原文常用设定事先写死，不扫参数。

## 5. 执行 / 成本
- 收盘定仓、收盘成交；成本单边 5bps × |Δw|。只做多，未投资部分按 RF 计息。

## 6. 频率
- 日度，ppy=252，80/20。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30；split=int(0.8×日数)。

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
- 1 个版本（四态），救援最多 1 个（r297b 二态）。

## 14. 救援规则
- 若 killed：一次救援 r297b：二态版（只按 200 日均线分牛/熊），仓位同样按 q_k 归一化。若 blocked：不救。

## 15. 先验风险
- 本质仍是 SPY 均线择时，本库同类多次 killed；仓位估计会贴近“牛满仓、其余减仓”，alpha 依赖躲开 2008/2020/2022。
