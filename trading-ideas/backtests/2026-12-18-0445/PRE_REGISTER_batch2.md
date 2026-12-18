```yaml
---
ids: [r679-sp500-nominal-price, r679b-sp500-nominal-price-long, r680-sp500-corwin-schultz-spread, r680b-sp500-corwin-schultz-spread-63d]
batch: 2
date_frozen: 2026-12-18
gate_version: v2026-12-09
family: [sp500-nominal-price, sp500-liquidity]
relatives: [r12-amihud-illiq, r159-zerotrade6m, r22-stock-split, r16-split-lookback]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {monthly: 0.7}
split_rule: int
alpha_t_win: 3.69
n_eff: 450
holdout_t_min: 1.0
holdout_sharpe_min: 0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

冻结时间：2026-12-18 太平洋时间 04:54，写在第一批和 r676c 结果之后；两条都是新家族，规则照搬来源，不参考前批结果调参（claude，无人值守轮）。

## 1. 来源
- r679：Birru & Wang (2016, JFE) "Nominal Price Illusion"：投资者高估低价股的偏度，低价股被高估、之后跑输；高价股跑赢。原文用全美股、控制规模。
- r680：Corwin & Schultz (2012, JF) 用日高低价估计买卖价差；价差（流动性差）高的股票要求更高收益（流动性溢价，文中表 9 的定价检验）。

## 2. 亲戚 / 家族与差别
- r679 家族 sp500-nominal-price（库里没有）：亲戚 r22-stock-split、r16-split-lookback（拆股事件）。差别：直接按未复权股价水平排序，不看拆股事件。
- r680 家族 sp500-liquidity：亲戚 r12-amihud-illiq、r159/r160/r162 零交易日。差别：用高低价估计的价差，不是 Amihud 或零交易日。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（Johnbrick123/sp500-data，2026-12-18 下载）。等权，只限大盘股。

## 4. 信号定义（月末收盘计算，等权建仓，持有到下月末）
- r679：月末未复权收盘价（close 列）；最高 1/5 多、最低 1/5 空。
- r679b（预注册变体）：只做多最高 1/5，满仓。
- r680：过去 21 个交易日，按 Corwin-Schultz 公式逐对相邻两日算价差 S（β = Σ两日各自 ln(H/L)²，γ = ln(两日最高/两日最低)²，α = (√(2β)−√β)/(3−2√2) − √(γ/(3−2√2))，S = 2(e^α−1)/(1+e^α)，负值置 0），取平均（有效对 ≥15）。用未复权高低价（同日或相邻两日比值，拆股日那一对剔除：两日收盘比 >1.5 或 <0.67 时丢弃）。价差最高 1/5 多、最低 1/5 空。
- r680b（预注册变体）：窗口 63 个交易日（有效对 ≥45）。

## 5. 执行 / 成本
- 多空版零成本（self_financing），GC 0.5%/年借券费；只做多满仓。单边 5bps，10bps 压力硬门。

## 6–9. 频率、窗口、阈值、回归
- 月度评估，70/30（int）。gate.py evaluate(n_eff=450)；t = min(OLS, NW)。

## 10. 试验账本
- 4 个版本（2 主版 + 2 预注册变体）。
