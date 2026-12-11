```yaml
---
id: r224-industry-etf-52wh
batch: 5
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-industry-etf
relatives: [r6-sector-xsmom-top3, r19-industry-momentum, r13-52wh-gh]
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
- Hong, Jordan & Liu (2015) "Industry information and the 52-week high effect", Pacific-Basin Finance Journal 32: 111–130（https://ideas.repec.org/a/eee/pacfin/v32y2015icp111-130.html ）。原文：行业层面的 52 周高点邻近度比个股层面更能解释 52 周高点效应，行业邻近度高的行业后续跑赢。

## 2. 亲戚 / 家族
- 家族 xs-industry-etf；亲戚 [r6-sector-xsmom-top3, r19-industry-momentum, r13-52wh-gh]。

## 3. Universe 与数据源版本
- 美国细分行业 ETF 动态池：XLB、XLE、XLF、XLI、XLK、XLP、XLU、XLV、XLY（1998-12 起），加 IYZ、IYR、IYT、IBB、SOXX、IGV、ITB、ITA、IAI、IAK、IAT、IHF、IEO、IEZ、IHI、IHE（2006-05 才上市的在满 252 个交易日后进池）。 价格：Johnbrick123/sp500-data prices.parquet（adj_close，至 2026-12-10）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。

## 4. 信号定义
- 每个月末，各 ETF 邻近度 = 收盘 / 过去 252 日最高收盘；池内按邻近度排序，做多最高 1/5、做空最低 1/5（向下取整，至少 3 只），各腿等权，美元中性。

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
- 若 killed：一次救援 r224b：只做多最高 1/5，等权满仓。 若 blocked：不救。

## 15. 先验风险
- 行业 ETF 之间重叠（如 IAT 属于 XLF），有效独立数少；r6 行业截面动量已 killed。
