```yaml
---
id: r621-sp500-momentum-gap-timed
batch: 3
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: sp500-momentum-timing
relatives: [r98-sp500-intermediate-momentum, r123-sp500-pretom-momentum-window, r351-sp500-quarter-end-month-momentum, r25-dynamic-momentum, r584-sp500-consistent-momentum, r619-sp500-stock-time-series-momentum]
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

冻结时间：2026-12-16 太平洋时间 04:57 前后。第三批：写在第一、二批结果出来之后；规则照搬来源，阈值用原文的 80 分位，不参考前批结果调参（claude，每日挖掘，无人值守轮）。

## 1. 来源
- Shiyang Huang (2022), "The Momentum Gap and Return Predictability", Review of Financial Studies 35(7):3303–3336；Alpha Architect 2022-10-28 综述（https://alphaarchitect.com/2022/10/momentum-gap/）。原文：动量缺口 MG = 形成期（t−12 到 t−2 月）累计收益的 75 分位减 25 分位；MG 大时随后动量收益接近 0（风险调整后 0.04%/月、t 0.05），MG 小时 2.18%/月（t 7.96）；"只在 MG 低于 80 分位时做动量"的实时规则 Sharpe 0.78。
- 来源里从多少候选挑：原文主指标 MG 和变体 MGidr（90−10 分位）两个；主版用 MG，救援用 MGidr。

## 2. 亲戚 / 家族
- 家族 sp500-momentum-timing（S&P 500 12-1 动量多空 + 何时持有的开关）。亲戚：r123（月中窗口，killed）、r351（季末月，killed）、r25-dynamic-momentum（Daniel-Moskowitz，killed）；底座 r98/r584 等 S&P 500 动量都 killed。差别：本条用截面收益离散度做开关。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（membership_intervals.parquet）、复权日价（Johnbrick123/sp500-data，1968 起，2026-12-16 下载）。每月末在成分内、t−12 与 t−2 月末都有价格的股票。

## 4. 信号定义（每月末 m）
- 形成期收益 r = P(m 前一个月末) / P(m 前 12 个月末) − 1（跳过最近一个月）。
- MG_m = r 的 75 分位 − 25 分位（当月合格成分股截面）。
- 阈值 = MG 从 1970-01 起到 m（含）的扩展窗口 80 分位（至少 120 个月历史；2006 年时已有 400+ 个月）。
- MG_m < 阈值：下月持有等权十分位多空（r 最高 1/10 多、最低 1/10 空）；否则下月空仓（零收益，零成本组合不计 RF）。

## 5. 执行 / 成本
- 月末收盘等权建仓，持有期内漂移（xs_engine 口径）；成本单边 5bps × 换手，进场每腿换手 1、离场（转空仓）每腿换手 1；空头借券费 GC 0.5%/年；零成本多空（self_financing）。

## 6–7. 频率、窗口
- 月度，70/30；2006-12-01→2026-11-30，split = 168，留出段从 2020-12 起。

## 8. 阈值
- 现行门；交易数 = 每期新进入腿的股票数之和，<100 判 blocked。

## 9. 回归设定
- 零成本多空：策略侧不扣 RF、SPY 侧扣；月频；t = min(OLS, NW)；gate.py evaluate(n_eff=450)。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r621b）。另报不择时的底座动量（同口径全月份持有）作诊断，不算试验、不进 catalog。

## 11–13. 其余
- 同 r618。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：r621b = 用 MGidr（90 分位 − 10 分位）代替 MG，其余不变。毛版方向反不救。

## 15. 先验风险
- S&P 500 大盘股动量底座在库里屡次不显著；开关只能躲掉坏月份，底座本身没 alpha 时开关救不回来；原文 2009 年那类动量崩溃正是 MG 大的时候，躲开能显著改善回撤。
