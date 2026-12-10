```yaml
---
id: r185-spy-smoothed-overnight-timing
batch: 6
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: spy-overnight-intraday
relatives: [r2-overnight-longshort, r83-sp500-tug-of-war, r118-night-shift-overnight-momentum]
frequency: quarterly
window_start: 2006-12-01
window_end: 2026-09-30
split_ratio: 0.7
split_index: int(0.7 * 季度数)（代码算出后写进 results）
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

冻结时间：2026-12-10 太平洋时间 05:25 前，跑任何回测之前（claude）。

## 0. 先说结论口径
- 季度调仓，2006-12→2026-09 只有约 79 个季度、最多 79 次调仓，少于 100 笔 → 按规则直接判 blocked，不算合规。本条按「难回测的」规则跑**探索性回测**（标 exploratory），catalog 记 status backlog、verdict blocked，notes 写探索性数字与样本缺口。门的数字照算，只作参考。

## 1. 来源
- Lou, Polk & Skouras (2026) "The Day Destroys the Night, Night Extends the Day: A Clientele Perspective on Equity Premium Variation"，LSE FMG Discussion Paper 961（2026-07），https://www.fmg.ac.uk/sites/default/files/2026-07/DP961.pdf 。原文：过去月度隔夜收益的指数加权平滑值（λ=1/121，质心约 10 年）负向预测下季度市场超额收益；样本外 1997Q1–2023Q4，z 分数择时策略年化均值 7.12%（NW t 2.52）、Sharpe 0.51，买入持有 6.56%、0.39。
- 来源里挑选：原文给了三种择时规则，本条只测最简单、没有自由参数的 z 分数版。

## 2. 亲戚 / 家族
- 家族 spy-overnight-intraday：r2（隔夜多空）、r83（tug of war 截面）、r118（隔夜动量选股）。本条是时间序列择时，用的是 10 年尺度的平滑隔夜收益，库里没有。

## 3. 数据
- SPY 日度 open、close、adj_close（Johnbrick123/sp500-data prices.parquet，1993→2026-12-09）。复权开盘价 = open × adj_close / close（让除息落在隔夜段也被复权抵消）。

## 4. 信号定义
- 日隔夜对数收益 o_t = ln(复权 open_t / adj_close_{t−1})；月隔夜收益 = 月内 o_t 之和。
- 平滑值 S_m = λ × o_m + (1 − λ) × S_{m−1}，λ = 1/121，从 1993-02 起算；前 48 个月为预热。
- 每个季末（3/6/9/12 月最后一个交易日）q：z = (S_q − 扩展窗口历史 S 的中位数) / 扩展窗口 S 的标准差（窗口从预热结束起到 q）。
- 符号：扩展窗口回归「下季度 SPY 超额收益 ~ S（季末值）」的斜率符号 b（只用到 q 时已知的样本）。仓位 w = sign(b) × z（可为负 = 做空 SPY；不设上下限，和原文一致）；剩余资金 1 − w 持国库券（w>1 时为借款，按 RF 付息）。
- 季末收盘调仓，持有一个季度。

## 5. 执行 / 成本
- 成本单边 5bps × |Δw|；做空 SPY 的借券费按 GC 0.5%/年计。占用本金，策略侧扣 RF。

## 6. 频率
- 季度调仓；收益按日计算后聚合成月度进 gate（ppy=12，月度 70/30）。

## 7. 窗口与分割点
- 2006-12-01→2026-09-30（月度收益 238 个月），70/30，split = int(0.7 × 月数)。

## 8–13
- 门同 r180（N_eff=450，3.69；留出段 alpha>0、t≥1.0、Sharpe>0；5/10/20bps）。探索性，不改 verdict（blocked）。

## 14. 救援规则
- blocked 不救。

## 15. 先验风险
- 信号是 10 年尺度的平滑值，20 年窗口里实际只有一两次大的仓位翻转，有效独立观测远少于季度数。原文样本外从 1997 年起，本库窗口从 2006 年起。
