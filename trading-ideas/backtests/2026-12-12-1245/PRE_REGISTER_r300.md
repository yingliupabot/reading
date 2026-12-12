```yaml
---
id: r300-sp500-price-delay
batch: 7
date_frozen: 2026-12-12
gate_version: v2026-12-09
family: price-delay
relatives: [r12-amihud-illiq, r22-illiquid-exspecial]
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

冻结时间：2026-12-12 太平洋时间 05:40 前后，跑这两条的回测之前（claude，当日轮次第二批；第一批 r294–r298 的结果已出，但这两条与第一批不同家族、规则不参考第一批结果）。

## 1. 来源
- Hou & Moskowitz (2005) "Market Frictions, Price Delay, and the Cross-Section of Expected Returns", Review of Financial Studies 18(3): 981–1020（https://doi.org/10.1093/rfs/hhi023 ）。原文：用周收益对当周和前 4 周市场收益回归，D1 = 1 − R²（只含当周）/ R²（含滞后），价格对市场信息反应越慢的股票预期收益越高；每年 6 月末用过去一年周数据排序，十分位多空。
- 候选数：原文报 D1、D2、D3 三种延迟度量，本条用主报的 D1。

## 2. 亲戚 / 家族
- 家族 price-delay（新家族）。亲戚：r12-amihud-illiq、r22-illiquid-exspecial（非流动性溢价，摩擦类）。差别：本条量的是价格对市场的滞后反应，不是成交量/价格冲击。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求过去 52 周周收益齐全。价格与成交量：Johnbrick123/sp500-data release 的 prices.parquet（adj_close、volume，读到 2026-12-10）；成分：同一 release 的 membership_intervals.parquet（时点 S&P 500 成分，含已退出的成分股，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每年 6 月最后一个交易日 D（信号日 F=D−1 所在周之前的 52 个完整周，周 = 每周最后一个交易日收盘到收盘）。对每只股票做两次 OLS：r_i,t = a + b0·m_t（受限）与 r_i,t = a + b0·m_t + Σ_{k=1..4} b_k·m_{t−k}（不受限），m = SPY 周收益。D1 = 1 − R²受限/R²不受限。
- 做多 D1 最高十分位、做空最低十分位，等权，持有一年（期内买入持有漂移，不再平衡）。

## 5. 执行 / 成本
- 同 r299：D 收盘建仓；成本单边 5bps × 换手；零成本多空，空头 GC 0.5%/年。r300b 只做多最高十分位。

## 6. 频率
- 年度调仓、月度评估（ppy=12），70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168。第一次建仓是 2006-06 末，所以 2006-12 起已有持仓。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿的次数，xs_engine.entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 策略收益（多空版 self_financing 不扣 RF）− RF = alpha + beta × (SPY − RF)，用策略自己的评估频率；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；本条若到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。spreads.csv 里 SPY/大 ETF 按 5bps 假设。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r300b）。

## 14. 救援规则
- 若 killed：一次救援 r300b：只做多 D1 最高十分位。若 blocked（新进入 <100）：不救。

## 15. 先验风险
- 原文溢价主要来自小盘、低关注股票；S&P 500 成分股价格延迟很小、截面差异主要是噪声；年度调仓，每腿约 50 只，20 年约 1000 次进入。
