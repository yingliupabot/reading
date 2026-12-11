```yaml
---
id: r230-country-turn-of-month
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: calendar-tom
relatives: [r6-tom-spy, r8-tom-fill-tlt, r13-tom-day1]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（240 -> 168，留出段 2020-12 起）
split_rule: int
alpha_t_win: 3.69
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
min_trades: 100
---
```

冻结时间：2026-12-11 太平洋时间 10:20–10:40，跑任何回测之前（claude，当日第二轮加测）。

## 1. 来源
- McConnell & Xu (2008) "Equity returns at the turn of the month", Financial Analysts Journal 64(2): 49–64（https://doi.org/10.2469/faj.v64.n2.11 ）。原文：35 个国家中 30 个存在月末转折效应，股票收益集中在每月最后一个交易日到下月第 3 个交易日。

## 2. 亲戚 / 家族
- 家族 calendar-tom；亲戚 [r6-tom-spy, r8-tom-fill-tlt, r13-tom-day1]。

## 3. Universe 与数据源版本
- 10 只国家 ETF（EWA、EWC、EWG、EWH、EWJ、EWS、EWU、EWY、EWT、EWZ），等权；其余时间持 RF。 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每月倒数第 2 个交易日收盘买入等权国家篮子，持有到下月第 3 个交易日收盘（覆盖月末最后一日到下月第 3 日共 4 个交易日收益），其余交易日持现金按 RF 计息。日频引擎，月度聚合评估。

## 5. 执行 / 成本
- 月末收盘定仓、收盘成交（与本库 run_daily 口径相同），持有到下次调仓。成本单边 5bps × |Δw|。只做多，未投资部分按 RF 计息，策略与 SPY 都扣 RF。

## 6. 频率
- 月度评估，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易次数（ETF 层面的开仓次数）<100 判 blocked。

## 9. 回归设定
- 策略月收益（多空版不扣 RF）− RF = alpha + beta × (SPY − RF)。t=min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本条 1 个版本，救援最多 1 个。本轮共 12 个新家族（r223–r234），按 RULES 仍传 n_eff=450。

## 11. Walk-forward / CSCV
- 只报告逐年收益、毛版（0bps）。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做 FF5+Mom。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r230b：窗口加宽为月末最后 2 日到下月第 4 日（倒数第 3 日收盘买入、第 4 日收盘卖出），其余全同。 若 blocked：不救。

## 15. 先验风险
- 美股版 r6-tom-spy 已 killed；国家 ETF 有美国收盘与当地收盘不同步的问题，月末效应可能已被提前定价；每月进出两次，成本高。
