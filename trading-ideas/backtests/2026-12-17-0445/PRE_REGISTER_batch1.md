```yaml
---
ids: [r639-sp500-price-path-convexity, r639b-sp500-price-path-convexity-10d, r640-sp500-smad-10d-ma-distance, r640b-sp500-smad-decile]
batch: 1
date_frozen: 2026-12-17
gate_version: v2026-12-09
family: sp500-short-horizon-reversal
relatives: [r180-sp500-asymmetric-residual-reversal, r184-sp500-peer-relative-reversal, r299-sp500-short-term-momentum, r84-sp500-moving-average-distance]
frequency: monthly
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

冻结时间：2026-12-17 太平洋时间 04:47，写在任何本轮结果之前（claude，每日挖掘，无人值守轮）。

## 1. 来源
- r639：Price Path Convexity（JFQA 已接收稿，https://jfqa.org/wp-content/uploads/2025/05/25822_Price-path-convexity.pdf）。CON = (当月首日收盘与末日收盘的中点 − 当月日收盘均值) / 中点；月末按 CON 五分位，买最低（凹）、空最高（凸），持有 1 个月。原文 1963–2022 全美股价值加权 0.84%/月（t 6.29），大盘股子样本 0.76%/月（t 5.29）。原文另有 10 日、5 日窗口版本。
- r640：Short-Term Moving Average Distance（FAJ 81(4), 2025, DOI 10.1080/0015198X.2025.2533099；摘要页 https://rpc.cfainstitute.org/research/financial-analysts-journal/2025/short-term-moving-average-distance）。SMAD = 月末价格与过去 10 日均价的距离，负向预测收益。全文付费墙，只看到摘要：距离按比率 P/MA10 − 1 实现（我们的选择），排序分组方式没看到，按五分位做。
- 来源里挑了几个：convexity 原文有 1 月 / 10 日 / 5 日三个窗口，主版用 1 月，救援用 10 日窗口（月度持有）；SMAD 只有一个定义。

## 2. 亲戚 / 家族
- 家族 sp500-short-horizon-reversal。S&P 500 上的短期反转亲戚都 killed：r180（t −2.31）、r184（t −3.06）、r299（t 0.09）。r84 是 21/200 日均线距离（中期，正向），和 SMAD（10 日，负向）不同。本条差别：信号是月内价格路径的形状 / 月末相对 10 日均线的位置，不是上月收益本身。先验偏低。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（membership_intervals.parquet）、复权日价（Johnbrick123/sp500-data，2026-12-17 下载）。每月末在成分内、当月（r639b/r640 为最近 10 个交易日）价格完整的股票。

## 4. 信号定义（每月末 m）
- r639：当月所有交易日复权收盘 P1..Pn；mid = (P1 + Pn)/2；CON = (mid − mean(P)) / mid。五分位：做多最低 1/5，做空最高 1/5，等权。
- r639b（救援，只在 r639 killed 时报告为救援；照样跑、照样记）：同上，但只用月末最后 10 个交易日。
- r640：SMAD = Pn / mean(最后 10 个交易日收盘) − 1。五分位：做多最低、做空最高，等权。
- r640b（救援）：同 r640，十分位。

## 5. 执行 / 成本
- 月末收盘等权建仓，持有期内漂移（xs_engine 口径），零成本多空（self_financing）；成本单边 5bps × 换手；空头借券费 GC 0.5%/年。与原文差别：等权（无市值数据），只限 S&P 500。

## 6–7. 频率、窗口
- 月度，70/30；2006-12-01→2026-11-30，split = 168，留出段从 2020-12 起。

## 8–9. 阈值、回归
- 现行门 gate.py evaluate(n_eff=450)；交易数 <100 判 blocked；策略侧不扣 RF、SPY 侧扣；月频；t = min(OLS, NW)。

## 10. 试验账本
- 4 个版本（2 个主版 + 2 个预注册救援）。救援不再嵌套。
