```yaml
---
id: r226-cross-asset-etf-skewness
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-multi-asset-etf
relatives: [r186-sp500-salience-theory, r165-maxret, r80-skew-dispersion-timing]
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
- Fernandez-Perez, Frijns, Fuertes & Miffre (2018) "The skewness of commodity futures returns", Journal of Banking & Finance 86: 143–158（https://econpapers.repec.org/RePEc:eee:jbfina:v:86:y:2018:i:c:p:143-158 ）。原文：过去 12 个月日收益偏度最低的商品期货跑赢偏度最高的（偏好正偏度 → 高偏度资产被高估）。本条把同一信号用在跨资产 ETF 池。

## 2. 亲戚 / 家族
- 家族 xs-multi-asset-etf；亲戚 [r186-sp500-salience-theory, r165-maxret, r80-skew-dispersion-timing]。

## 3. Universe 与数据源版本
- 跨资产 ETF 动态池（满 252 个交易日进池）：SPY、QQQ、IWM、MDY、EFA、EEM、EWJ、EWU、EWG、EWC、EWA、EWH、EWS、EWY、EWT、EWZ、TLT、IEF、SHY、LQD、AGG、TIP、GLD、SLV、VNQ、HYG，加 9 只 SPDR 行业 ETF（共 35 只）。 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每个月末，各 ETF 过去 252 个交易日日收益的样本偏度；做多偏度最低 1/5、做空最高 1/5（向下取整），等权，美元中性。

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
- 若 killed：一次救援 r226b：只做多偏度最低 1/5，等权满仓。 若 blocked：不救。

## 15. 先验风险
- 池子跨股票/债券/商品，波动差很大，等权多空的风险主要来自高波动一侧；偏度估计噪声大。
