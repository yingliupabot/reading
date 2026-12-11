```yaml
---
id: r227-country-sector-seasonality
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-seasonality-etf
relatives: [r63-sp500-return-seasonality, r176-global-seasonality-ensemble, r15-piard-seasonality]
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
- Keloharju, Linnainmaa & Nyberg (2016) "Return seasonalities", Journal of Finance 71(4): 1557–1590（https://doi.org/10.1111/jofi.12398 ）。原文：收益季节性不只在个股，在行业、国家、商品、因子之间也存在：过去同一个日历月表现好的，下一个同月继续好。

## 2. 亲戚 / 家族
- 家族 xs-seasonality-etf；亲戚 [r63-sp500-return-seasonality, r176-global-seasonality-ensemble, r15-piard-seasonality]。

## 3. Universe 与数据源版本
- 国家 ETF（SPY、EWA、EWC、EWG、EWH、EWJ、EWS、EWU、EWY、EWT、EWZ（11 只，最晚 EWT 2000-06 上市））+ 9 只 SPDR 行业 ETF，共 20 只；需至少 5 个同月历史才进池。 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每个月末 t，对下个月的日历月 m，算各 ETF 过去所有年份（最多 20 年）同月 m 的平均复权月收益；做多最高 4 只、做空最低 4 只，等权，美元中性，只持有一个月。

## 5. 执行 / 成本
- 月末收盘定仓、收盘成交（与本库 run_daily 口径相同），持有到下次调仓。成本单边 5bps × |Δw|。零成本多空：策略侧不扣 RF（self_financing），空头借券费按 GC 0.5%/年逐日计提。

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
- 若 killed：一次救援 r227b：只做多最高 4 只，等权满仓。 若 blocked：不救。

## 15. 先验风险
- ETF 历史短（2006 年时同月样本只有 5–10 个），信号很噪；r63 个股季节性已 killed。
