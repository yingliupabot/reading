```yaml
---
id: r347-lethargic-asset-allocation
batch: 1
date_frozen: 2026-12-13
gate_version: v2026-12-09
family: keller-growth-trend-laa
relatives: [r17-haa, r18-daa, r20-vaa-g12, r7-permanent-portfolio]
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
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

冻结时间：2026-12-13 太平洋时间 05:20 前后，跑任何本轮回测之前（claude，每日挖掘，无人值守轮）。本轮四条（r347–r350）同批冻结，规则照搬来源，批内互不参考结果。

## 1. 来源
- Wouter J. Keller (2019), "Growth-Trend Timing and 60-40 Variations: Lethargic Asset Allocation (LAA)", SSRN 3498092；规则以 TuringTrader 开源实现 BooksAndPubs/Keller_LAA.cs（github.com/fbertram/TuringTrader）为准逐行核对。原文 1926/1970 起的长样本，主张低换手、近似永久组合加增长-趋势择时。
- 候选数：原文 Fig.2–Fig.16 约 8 个组合（60/40 基准、SPY→IEF、50/50→IEF、LAA、LAA-G4 等），本条测原文主推的 LAA，救援用原文自带的 LAA-G4。

## 2. 亲戚 / 家族
- 新家族 keller-growth-trend-laa（库里没有用失业率做增长信号的条目）。同作者其它条目：r17-haa、r18-daa、r20-vaa-g12（动量金丝雀，信号不同）；静态底仓像 r7-permanent-portfolio（永久组合，fail）。差别：本条 3/4 仓位固定，只有 1/4 在 QQQ 与 SHY 之间按“失业率趋势 + SPX 200 日均线”切换。

## 3. Universe 与数据源版本
- IWD、GLD、IEF、QQQ、SHY；信号用 SPY 收盘价（非复权，代替 $SPX）与 FRED UNRATE（GitHub 副本 eitank123/InverterModel data/fred/UNRATE.csv，1948-01→2026-11，当前 vintage，有事后修订）。价格：Johnbrick123/sp500-data release prices.parquet（adj_close，读到 2026-12-10）。

## 4. 信号定义
- 月末 D：UE = 上一个月（D 所在月的前一个月）的 UNRATE（发布滞后一个月，照 TuringTrader 的 25 交易日延迟）；UE_SMA = 最近 12 个可得月值（M−12…M−1）的均值；经济向好 = UE < UE_SMA。市场向好 = SPY 收盘 > 200 日简单均线。
- 任一向好 → 风险组合：IWD/GLD/IEF/QQQ 各 25%；两者都不好 → 现金组合：IWD/GLD/IEF/SHY 各 25%。每月再平衡回 25%。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=int(0.7×240)=168，留出段从 2020-12 起。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r347b）。

## 14. 救援规则
- 若 killed（交易数不足的 blocked 不救）：一次救援 r347b = 原文 LAA-G4：风险组合的 QQQ 换成 WRLD（SPY 3/6、EFA 2/6、EEM 1/6，原文 VEA/VWO 用更早上市的 EFA/EEM 代替），其余不变。

## 15. 先验风险
- 3/4 仓位常年持债券和黄金，对 SPY 回归 beta 约 0.3–0.4，alpha 主要来自黄金和 2006–2020 的债券牛市；2022 年股债双杀在留出段里，第二关风险大。切换次数可能很少（原文强调 lethargic），交易数可能 <100 → blocked。UNRATE 用的是修订后数值，非实时 vintage。

## 6. 频率
- 月度调仓，评估用月收益（日收益按月复利聚合），切分 70/30（int 向下取整）。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数按 ETF 层面开仓/翻向次数（etf_engine.simulate 的 entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 只做多、未投资部分按 RF 计息；策略收益 − RF = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（试验矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。全部是大流动性 ETF，spreads.csv 按 5bps 假设。

## 5. 执行 / 成本
- 月末最后一个交易日收盘算信号，下一交易日收盘按目标权重调仓（比同日收盘成交保守一天）；成本单边 5bps × |Δw|；无空头、无杠杆、无借券。
