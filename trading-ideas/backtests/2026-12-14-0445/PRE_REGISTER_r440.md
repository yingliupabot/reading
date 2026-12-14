```yaml
---
id: r440-sp500-momentum-plus-52-week-low
batch: 1
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: 52-week-low-anchor
relatives: [r439-sp500-52-week-low-nearness, r98-sp500-intermediate-momentum, r155-mom12m, r25-dynamic-momentum]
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
- 同 r439 的 Chen & Yu：52 周低点策略与动量收益相关 −0.44，二者等权组合年化 Sharpe 0.98（动量单独 0.66），作者称前者是动量的对冲。
- 候选数：原文只报这一种组合（各 50%）。

## 2. 亲戚 / 家族
- 与 r439 同家族 52-week-low-anchor；亲戚另有 S&P 500 动量 r98（killed）、OSAP Mom12m r155（候选）、r25 动态动量。差别：本条是两条多空腿各 50% 的组合，靠负相关压回撤。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- 腿 A（52 周低点）：同 r439 主版本（LOW 最低 10% 多、其余 90% 空，等权）。
- 腿 B（动量）：12-1 动量 = adj_close[F−21]/adj_close[F−252] − 1，最高十分位多、最低十分位空，等权（原文 10/10、跳过一个月）。
- 组合：每月初两腿各占 50% 本金（月度再平衡回 50/50），组合日收益 = 0.5×A + 0.5×B；换手、空头名义按 0.5 加权合计。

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
- 1 个版本，不设救援（组合本身就是原文的“改进版”，再改权重属事后调参）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 不救。

## 15. 先验风险
- 动量在 S&P 500 大盘股里本身偏弱（r98 killed），52 周低点腿若也弱，组合只是两条弱腿的平均；组合会抵消 beta，但也抵消 alpha。

