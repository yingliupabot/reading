```yaml
---
id: r619-sp500-stock-time-series-momentum
batch: 1
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: stock-tsmom
relatives: [r18-commodity-tsmom, r527-country-tsmom, r528-sector-tsmom, r329-aqr-tsmom, r98-sp500-intermediate-momentum, r584-sp500-consistent-momentum]
frequency: monthly（月末调仓，日收益聚合成月收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 月数)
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

冻结时间：2026-12-16 太平洋时间 04:53 前后，动手回测之前（claude，每日挖掘，无人值守轮）。第一批，与 r618 同批冻结。

## 1. 来源
- Bryan Y. Lim, Jiaguo (George) Wang & Yaqiong Yao (2018), "Time-series momentum in nearly 100 years of stock returns", Journal of Financial Economics 129(2):283–299。原文：每只股票按自己过去 12 个月收益的符号做多或做空，仓位按 40%/事前波动率缩放，全部股票等权平均；1927–2017 美股，报告 TSMOM 的 alpha 显著、能解释截面动量的一部分。
- 来源里从多少候选挑：原文主结果一个规则（另有稳健性变体若干，本条只用主规则）。

## 2. 亲戚 / 家族
- 新家族 stock-tsmom（个股层面时序动量）。相关条目：资产层面 TSMOM（r18、r527、r528、r329 全 killed）；截面动量 S&P 500 版（r98、r584 等 killed）。差别：本条是个股层面、按符号而非排名定方向，净敞口随市场变。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（membership_intervals.parquet）、复权日价（Johnbrick123/sp500-data，2026-12-16 下载）。调仓日在成分内、过去 252 个交易日价格齐全（缺失 ≤10 天）且当日有价的股票。

## 4. 信号定义（每月末收盘 D）
- r12 = 过去 252 个交易日复权收益（含最近一个月，原文不跳月）。
- σ = 日收益平方的指数加权平均（质心 60 日，即 δ/(1−δ)=60），年化 √(261×…)，按 MOP 2012 口径；用到 D 当日为止。
- 权重 w_i = sign(r12) × 0.40/σ_i / N，N = 当月合格股票数；不设单只上限。
- 持有一个月，期间仓位随价格漂移，下月末重设。

## 5. 执行 / 成本
- 策略收益按超额口径：Σ w_i × (r_i − RF)（多头占用资金、空头回款不计息，等价于全部按超额收益计），self_financing=True。成本单边 5bps × Σ|新权重 − 漂移后旧权重|；空头名义按 GC 0.5%/年计借券费。

## 6. 频率
- 月度，月收益评估，切分 70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split = 168，留出段从 2020-12 起。

## 8. 阈值
- 同现行门（3.69 / 暂定 / 候选 / 留出段三项 / 10bps 硬门）。交易数 = 新开仓或翻向的股票次数。

## 9. 回归设定
- 策略已是超额收益（self_financing）；SPY 减 RF；月频；t = min(OLS, NW)；gate.py evaluate(n_eff=450)。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r619b）。

## 11–13. 其余
- 同 r618。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：一次救援 r619b = 不做波动率缩放，w_i = sign(r12)/N（假设低波动股票被放大杠杆、加噪声）。毛版方向反（t ≤ 0）不救。

## 15. 先验风险
- 原文样本以小盘为主、1927 年起；大盘股动量在本库屡次不显著；净敞口随大盘方向变，2009、2020 这类 V 形反弹会吃大亏（动量崩溃），对 SPY 回归后 alpha 可能被时变 beta 吞掉。
