```yaml
---
id: r233-country-dividend-carry
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-country-etf
relatives: [r24-country-value-momentum, r10-fx-carry-g10, r19-commodity-carry]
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
- Koijen, Moskowitz, Pedersen & Vrugt (2018) "Carry", Journal of Financial Economics 127(2): 197–225（https://econpapers.repec.org/RePEc:eee:jfinec:v:127:y:2018:i:2:p:197-225 ）。原文：股票指数的 carry 近似为股息率减本国利率，做多高 carry 国家、做空低 carry 国家有显著收益。本条用 ETF 过去 12 个月派息率代替（不减各国利率，因为 ETF 都以美元计价、同一个美国利率）。

## 2. 亲戚 / 家族
- 家族 xs-country-etf；亲戚 [r24-country-value-momentum, r10-fx-carry-g10, r19-commodity-carry]。

## 3. Universe 与数据源版本
- SPY、EWA、EWC、EWG、EWH、EWJ、EWS、EWU、EWY、EWT、EWZ（11 只，最晚 EWT 2000-06 上市） 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每个月末，各 ETF 过去 12 个月现金分红合计 / 当日未复权收盘价；做多最高 3 只、做空最低 3 只，等权，美元中性。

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
- 若 killed：一次救援 r233b：只做多派息率最高 3 只，等权满仓。 若 blocked：不救。

## 15. 先验风险
- ETF 派息受分红时间、汇率影响，和指数股息率不完全一致；原文用期货隐含 carry，含各国利差，这里没有。
