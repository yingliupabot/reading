```yaml
---
id: r439-sp500-52-week-low-nearness
batch: 1
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: 52-week-low-anchor
relatives: [r13-52wh-gh, r9-spy-52wh, r223-country-52wh-momentum, r224-industry-etf-52wh, r16-debondt-thaler-3y]
frequency: monthly（月末前一交易日定信号、月末收盘建仓、持有一个月；月收益评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 240) = 168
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

冻结时间：2026-12-14 太平洋时间 04:55 前后，第一批 r438–r440 三份预注册同时写完，跑任何一条回测之前（claude）。

## 1. 来源
- Chen & Yu, "Nearness to the 52-week high and low prices, past returns, and average stock returns"（AUT 金融会议论文，数据到 2014-12，https://acfr.aut.ac.nz/__data/assets/pdf_file/0011/56468/657406-H-Yu-Nearness-to-the-52-week-high-and-low-prices,-past-returns,-and-average-stock-returns.pdf ）：LOW = 上月末价格 / 过去 12 个月最低价；买入 LOW 最低 10%、卖出其余 90%（10/90），价值加权，1962–2014 NYSE/Amex/Nasdaq 非金融普通股（剔 $5 以下）：月 42.80bps（t 3.60），五因子 alpha 43.43bps（t 3.43）；与动量收益相关 −0.44。
- 候选数：原文三个策略（52 周高、52 周低、动量），52 周高在库里已多次测过（r13-52wh-gh 等），本条测 52 周低；与动量的等权组合另立 r440。

## 2. 亲戚 / 家族
- 新家族 52-week-low-anchor（锚定 12 个月低点）。亲戚：52 周高点一族 r13-52wh-gh（截面，killed）、r9-spy-52wh（择时）、r223/r224（国家/行业 ETF）；长期反转 r16-debondt-thaler-3y。差别：本条按离 12 个月低点的远近排序，做多离低点最近的。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- LOW = adj_close[F] / min(adj_close[F−251…F])（12 个月日收盘最低价；原文写“过去 12 个月最低价”，本库用复权收盘代替日内最低价，事先写明）。
- 做多 LOW 最低 10%（离低点最近），做空其余 90%，各腿等权（原文价值加权，本库没有流通股本）。

## 5. 执行 / 成本
- 月末 D 收盘按 F=D−1 的信号等权建仓，持有到下一个月末（期内买入持有漂移）。成本单边 5bps × 换手；零成本多空（self_financing，策略侧不扣 RF），空头借券费 GC 0.5%/年逐日计提（大盘股，按 GC 下限）。

## 6. 频率
- 月度，ppy=12，70/30 切分。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168（留出段 2020-12 起）。窗口含 2008–09 与 2020、2022 熊市。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数（个股新进入腿次数）<100 判 blocked。

## 9. 回归设定
- 策略收益 − RF（self_financing 不扣）= alpha + beta × (SPY − RF)，月频；t = min(OLS, NW，滞后 floor(4×(T/100)^(2/9)))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r439b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 若 killed：一次救援 r439b = 两端十分位（LOW 最低 10% 多、最高 10% 空），把空头腿从“近似大盘”换成离低点最远的赢家，信号更集中；其余不变。若全窗口方向反了不救。

## 15. 先验风险
- 做多离 12 个月低点最近的股票，近似做多过去一年的输家，2009 年那类反弹会帮它，但 2008、2022 下跌途中会持续亏；多头腿 beta 高、空头腿近似大盘，组合 beta 可能为正，alpha 回归会把这部分拿走；原文是全市场价值加权，S&P 500 等权可能更弱。

