```yaml
---
id: r350-composite-dual-momentum
batch: 1
date_frozen: 2026-12-13
gate_version: v2026-12-09
family: antonacci-dual-momentum
relatives: [p2-dual-momentum-gem, r14-holy-grail, r111-accelerating-dual-momentum, r2-credit-etf-momentum]
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
window_start: 2008-06-01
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
- Gary Antonacci (2012), "Risk Premia Harvesting Through Dual Momentum", SSRN 2042750；Alpha Architect 2012 摘要（alphaarchitect.com/risk-premia-harvesting-through-momentum/）。四个模块各 25%：股票（美/外）、信用（高收益/中期信用）、REIT（权益/抵押）、经济压力（黄金/长期国债）；每个模块挑 12 个月收益较高的一只，只有它的 12 个月收益也高过国库券时才持有，否则该模块持国库券。原文 1974→2011 指数数据，组合年化 14.93%、最大回撤 −10.92%（毛）。
- 候选数：原文单独报四个模块和组合，本条测组合。

## 2. 亲戚 / 家族
- 家族 antonacci-dual-momentum。亲戚 p2-dual-momentum-gem（GEM 只有股票模块，fail）、r14-holy-grail、r111 加速双动量（fail）、r2-credit-etf-momentum（信用动量，fail）。差别：四个低相关模块等权，债券/地产/黄金占 3/4。

## 3. Universe 与数据源版本
- 股票 SPY/EFA；信用 HYG/LQD（原文中期信用指数，CSJ 不在价格面板，用 LQD 代替，久期更长）；REIT VNQ/REM（REM 2007-05 上市）；压力 GLD/TLT。现金 = 国库券（按 RF 计息，不买 ETF）。REM 要 12 个月历史，第一个完整信号 2008-05 末 → 窗口 2008-06 起（约 18.5 年，含 2008 熊市）。

## 4. 信号定义
- 月末 D：每只的 12 个月总收益（复权价 p0/p12 − 1）；国库券 12 个月收益 = RF 日度复利到 D。每个模块取 12 个月收益较高的一只，若它高于国库券则该模块 25% 持它，否则该模块 25% 持现金（RF）。

## 7. 窗口与分割点
- 2008-06-01→2026-11-30（222 个月），split=int(0.7×222)=155，留出段从 2021-05 起。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r350b）。

## 14. 救援规则
- 若 killed：一次救援 r350b = 动量改成 3/6/12 个月收益的平均（国库券同样取 3/6/12 个月平均），减少单一回看期的运气，其余不变。

## 15. 先验风险
- 原文强结果来自 1974–2011 债券大牛市；2022 年债券和 REIT 同跌、信用利差窄的年代，模块大多退到现金；对 SPY beta 低，alpha t 要靠债券和黄金。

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
