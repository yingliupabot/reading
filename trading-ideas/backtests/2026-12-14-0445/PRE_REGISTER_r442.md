```yaml
---
id: r442-sp500-return-acceleration
batch: 3
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: return-acceleration
relatives: [r111-accelerating-dual-momentum, r89-keel-carver-acceleration-crypto, r98-sp500-intermediate-momentum, r155-mom12m, r440-sp500-momentum-plus-52-week-low]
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

冻结时间：2026-12-14 太平洋时间 05:25 前后，跑这条回测之前（claude，本轮第三批；第一、二批 r438–r441 结果已出、全 killed。本条是不同家族，规则照搬来源：r98 S&P 500 中期动量已知偏弱，这一点写进先验风险，不据此调参）。

## 1. 来源
- Ardila, Forro & Sornette, "The Acceleration Effect and Gamma Factor in Asset Pricing"（SFI Research Paper 15-30，https://ideas.repec.org/p/chf/rpseri/rp1530.html ；期刊版 Physica A 569, 2021）；CXO Advisory 摘要 https://cxoadvisory.com/momentum-investing/return-acceleration-more-effective-than-momentum ：加速度 = 最近 6 个月收益 − 之前 6 个月收益；每月按加速度十分位，价值加权多最高、空最低（Γ 因子）；1963-05→2013-12 美股普通股，年化毛超额 12%，同口径动量 7%；作者在 36 组（排序 3/6/12 月 × 持有 1/3/6/12 月 × 延迟 1/3/6 月）参数里报加速度胜动量约三分之二。
- 候选数：来源 36 组参数，本条只测摘要点名的 6+6 月、持有 1 个月、Γ 十分位主构造。

## 2. 亲戚 / 家族
- 新家族 return-acceleration（截面）。亲戚：r111 加速双动量（ETF 择时，killed）、r89 Carver 趋势加速（crypto，killed）、r98 S&P 500 中期动量（killed）、r155 Mom12m（OSAP 候选）、r440（本轮，动量+52 周低点）。差别：本条按“动量的变化”排序，做多最近半年明显快于前半年的股票。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- 加速度 A = (adj_close[F] / adj_close[F−126] − 1) − (adj_close[F−126] / adj_close[F−252] − 1)（日数据 126 个交易日≈6 个月）。
- 做多 A 最高十分位、做空最低十分位，等权（来源价值加权，本库没有流通股本），持有一个月。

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
- 1 个版本，救援最多 1 个（r442b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 若 killed 且方向对（毛版为正）：一次救援 r442b = 来源测过的 1 个月实施延迟（信号用 F−21 往前算：A = C[F−21]/C[F−147] − C[F−147]/C[F−273]），避开上月短期反转；其余不变。方向反了不救。

## 15. 先验风险
- 加速度高的股票多是最近半年大涨的，带着短期动量和高波动，月度十分位换手大；S&P 500 大盘股里动量类整体偏弱（r98、r351 等都 killed）；2009-03 这类反转时多空两腿会一起亏。
