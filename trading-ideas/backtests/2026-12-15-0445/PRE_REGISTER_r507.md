```yaml
---
id: r507-sp500-volume-trend
batch: 2
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: volume-trend
relatives: [r139-volumetrend, r161-volmkt, r171-std_turn, r78-sp500-high-volume-premium, r299-sp500-short-term-momentum]
frequency: monthly（月末收盘调仓；日收益聚合成月收益评估）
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

冻结时间：2026-12-15 太平洋时间 04:54 前后，第一批（r505、r506）结果出来之后、跑本条之前（claude，每日挖掘，无人值守轮）。不同家族、规则照搬来源，不参考第一批结果调参。

## 1. 来源
- Haugen & Baker (1996), "Commonality in the determinants of expected stock returns", JFE 41；Open Source Asset Pricing（Chen & Zimmermann）信号 VolumeTrend 的定义：月成交量对线性时间趋势滚动回归 60 个月（至少 30 个月）的斜率，除以同窗口月成交量均值。原文方向：成交量趋势上升的股票随后收益更低。
- 选它的理由：库内 r139-volumetrend（muse 12-10 OSAP 全美股官方多空序列）现行门 provisional：全窗口 alpha +4.73%/年、t 3.03、回撤 -21%；但那是官方序列、不能直接交易。本条用可交易的时点 S&P 500 成分股自己重建信号，看大盘股里还在不在。候选数：OSAP 207 条重筛里本条按 t 排第 13；本轮从里面只挑了只要价格和成交量、不要股本数据的这一条（MomVol、VolMkt 要流通股本，本库没有）。

## 2. 亲戚 / 家族
- 家族 volume-trend。亲戚：r139-volumetrend（同信号，OSAP 全美股官方序列，provisional）、r161-volmkt（成交量/市值，fail）、r171-std_turn（换手波动，fail）、r78（异常放量溢价，fail）、r299（异常放量里的短期动量，fail）。差别：本条是 S&P 500 大盘股自建、等权、可交易版本。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（membership_intervals.parquet），价格与成交量同 r505 面板（Johnbrick123/sp500-data；volume 已按拆股复权，抽查 AAPL 2020、NVDA 2021、TSLA 2022 拆股前后连续）。调仓日前一交易日在成分内、当日有价、过去 60 个月里至少 30 个月有正成交量的股票入选。

## 4. 信号定义（调仓月末 D）
- 月成交量 V_m = 当月日成交量之和（股数）。取 D 所在月之前的 60 个完整月（不含 D 所在月），有效月 ≥30。
- 对有效月做 V_m = a + b·k 的 OLS（k = 月序号），信号 = b / mean(V_m)。
- 等权十分位：信号最低 1/10 做多、最高 1/10 做空（原文方向）。

## 5. 执行 / 成本
- 月末收盘等权建仓、持有期内漂移不再平衡（xs_engine 口径）；成本单边 5bps × 换手；空头借券费 GC 0.5%/年逐日计提；零成本多空（self_financing）。

## 6. 频率
- 月度，月收益评估，切分 70/30（int 向下取整）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168，留出段从 2020-12 起。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数 = 每期新进入腿的股票数之和，<100 判 blocked。

## 9. 回归设定
- 零成本多空：策略侧不扣 RF、SPY 侧扣；策略 = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate / common_run.finish 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r507b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注。

## 14. 救援规则
- 若 killed 且毛版（0bps）全窗口 t > 0：一次救援 r507b = 五分位（最低 1/5 多、最高 1/5 空），其余不变（假设十分位两端太窄、噪声大）。毛版方向反（t ≤ 0）不救。

## 15. 先验风险
- 原文样本 1979–1993、全美股；OSAP 序列里小盘股权重大。大盘股成交量趋势多半反映指数纳入、被关注度上升，可能已被套利；库内 S&P 500 重建的截面异象几乎全死。
