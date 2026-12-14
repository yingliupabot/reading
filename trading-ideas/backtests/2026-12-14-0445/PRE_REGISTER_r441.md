```yaml
---
id: r441-sp500-earnings-announcement-premium-volume
batch: 2
date_frozen: 2026-12-14
gate_version: v2026-12-09
family: earnings-announcement-premium
relatives: [r79-spy-earnings-calendar-composite4, r130-announcementreturn, r78-sp500-high-volume-premium, r3-announcement-day-premium]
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

冻结时间：2026-12-14 太平洋时间 05:10 前后，跑这条回测之前（claude，本轮第二批；第一批 r438–r440 结果已出、全 killed，本条是不同家族，规则照搬来源，不参考第一批）。

## 1. 来源
- Frazzini & Lamont (2007), "The Earnings Announcement Premium and Trading Volume"（NBER w13090，https://www.nber.org/papers/w13090 ）：每月做多“预计本月公布财报”的股票、做空预计不公布的，价值加权月调；预计月份 = 去年同月公布过（12 个月滞后）；限定过去 12 个月恰好公布 4 次。1973–2004：多空 0.613%/月（t 5.30）；最大市值十分位 0.621%/月（t 3.48），作者称大盘股同样有显著溢价。
- 候选数：原文两种预测法（去年同月、财年末分布），本条用论文主方法（去年同月）。

## 2. 亲戚 / 家族
- 新家族 earnings-announcement-premium。亲戚：r79 SPY 财报日历季节性（指数择时，killed）、r130 公告期收益截面（OSAP，按公告收益方向排序，killed）、r78 高成交量溢价（killed）、r3 宏观公告日溢价。差别：本条按“预计本月是否公告”排序，不看公告内容或方向。

## 3. Universe 与数据源版本
- 每个调仓日的时点 S&P 500 成分股（剔除 SPY），要求所需回看期价格无缺失。价格与成分：Johnbrick123/sp500-data release（prices.parquet 的 adj_close、volume、membership_intervals.parquet，含退出成分，无幸存者偏差；退市/价格中断后收益记 0，与本库 xs_engine 同口径）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（rf_source 见 results）。

## 4. 信号定义
- 云端没有财报日期，事先改用成交量推断公告日：异常量 AV_d = volume_d / median(volume_{d−63…d−1})；每只股票每个日历季度（只用 ≤F 的数据），AV 最高的那天视为该季的公告日，AV_峰 ≥ 2 才算有效，所在月份记为该季的公告月。
- 合格股票：月份 t−12、t−9、t−6、t−3 所在的 4 个日历季度都有有效公告日（对应原文“过去 12 个月恰好 4 次”）。
- 预计公告者：月份 t−12 所在季度的公告月正好是 t−12（去年同月公告过）；其余合格股票为预计不公告者。
- 做多预计公告者、做空预计不公告者，各腿等权（原文价值加权，本库没有流通股本）；某月预计公告者少于 10 只则该月空仓（收益 0）。

- **修订（2026-12-14 太平洋时间 05:20，跑任何收益之前、只抽查了信号）**：抽查 AAPL/MSFT/JPM 2023–24 的推断公告月，纯成交量峰值大多落在 3/6/9/12 月的四巫日与指数调仓日（例如 AAPL 每季都判在季末月），不是财报日。改为：分数 AG_d = |复权开盘_d / 复权收盘_{d−1} − 1| / median(前 63 日同一量)，只在当日 AV_d ≥ 1.5 的日子取值；每季 AG 最高的那天为公告日，AG_峰 ≥ 3 才算有效。理由：美股财报多在盘前或盘后发布，公告日的标志是隔夜跳空，四巫日只放量不跳空。改后抽查 6 只大盘股 2022–24 共 72 个季度，多数落在实际财报月附近，仍有错判（如 XOM 常判不出、AAPL 有的季度判晚一个月），作为已知局限写入结果。其余规则不变。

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
- 1 个版本，救援最多 1 个（r441b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与 0bps 毛版；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（云端连不上 Ken French 官网，到时另报缺口）。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注（lib.run_cost_stress）。

## 14. 救援规则
- 若 killed 且方向对（毛版多空为正）：一次救援 r441b = 预测改用 3 个月滞后（t−3 所在季度的公告月正好是 t−3），季度节奏更近、对改了公布时间的公司更准；其余不变。方向反了不救。

## 15. 先验风险
- 用成交量峰值推断公告日会有错判（并购、指数调整、大新闻日）；预计公告者每月几乎整体换一遍，换手接近每腿每月 2，成本拖累大；1, 4, 7, 10 月公告者占多数，两腿行业构成每月不同，可能混进行业效应；原文样本到 2004 年，之后此溢价可能被套利。
