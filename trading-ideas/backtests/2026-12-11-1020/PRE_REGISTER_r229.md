```yaml
---
id: r229-monetary-sector-rotation
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: macro-sector-rotation
relatives: [r22-inflation-compass, r4-floating-rate-hike-hedge, r5-mortgage-homebuilder-rotation]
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
- Conover, Jensen, Johnson & Mercer (2008) "Sector rotation and monetary conditions", Journal of Investing 17(1): 34–46（摘要：https://www.cxoadvisory.com/economic-indicators/sector-rotation-based-on-monetary-policy/ ）。原文：美联储放松期周期性行业跑赢、紧缩期防御性行业跑赢，按货币环境在两组行业间轮动可提高收益。

## 2. 亲戚 / 家族
- 家族 macro-sector-rotation；亲戚 [r22-inflation-compass, r4-floating-rate-hike-hedge, r5-mortgage-homebuilder-rotation]。

## 3. Universe 与数据源版本
- XLB、XLE、XLF、XLI、XLK、XLP、XLU、XLV、XLY（1998-12 起）；短端利率用本库 RF 序列（Ken French 1 个月国库券到 2021-11，之后 FRED DTB3）年化。 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 货币状态：月末短端利率比过去 6 个月最高点低 ≥0.25 个百分点 → 放松；比过去 6 个月最低点高 ≥0.25 个百分点 → 紧缩；否则沿用上月状态（初始按 2006 年前的最后一次判定）。放松期等权持有周期组 XLY、XLK、XLI、XLB、XLF；紧缩期等权持有防御组 XLP、XLU、XLV、XLE。满仓、只做多。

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
- 若 killed：一次救援 r229b：多空版，放松期多周期组、空防御组，紧缩期反过来，美元中性。 若 blocked：不救。

## 15. 先验风险
- 状态切换少（2006 年后加息/降息周期只有几轮），可能交易次数不足；原文用贴现率变化，这里用国库券利率代理。
