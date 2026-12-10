```yaml
---
id: r182-sp500-daily-return-information
batch: 3
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: xs-daily-return-shape-sp500
relatives: [r102-sp500-frog-in-the-pan, r12-max-lottery, r13-30d-high, r17-jegadeesh-monthly-reversal, r180-sp500-asymmetric-residual-reversal]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（240 个月 -> 168，留出段从 2020-12 起）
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

冻结时间：2026-12-10 太平洋时间 05:10 前，跑任何回测之前（claude）。本批独立成文件，不引用 r180/r181 的结果做设计（本文件写于 r180/r181 跑完之后，但规则只来自下面的来源）。

## 1. 来源
- Cakici, Fieberg, Neszveda, Bianchi & Zaremba (2026) "A Unified Framework for Anomalies based on Daily Returns"，SSRN 6005614（https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6005614 ）；Alpha Architect 摘要 https://alphaarchitect.com/daily-stock-returns/ 。摘要：用上个月的日收益，弹性网把「时间顺序信息」（各日收益按日期排）和「大小排序信息」（按大小排）合成 DRI 信号；DRIF 多空美股 1937–2024 月均 1.57%、Sharpe 1.23，2000–2024 约 1%/月，摘要称大盘股也有效，月换手约 93%，盈亏平衡成本 36–42bps。
- 原文的训练窗口、特征变换、分组方式未读到（只读到摘要），本条按下面写死的做法实现，属于「同一思路的本库实现」，不是原文复现。

## 2. 亲戚 / 家族
- 家族 xs-daily-return-shape-sp500（用上个月日收益形状排序的个股截面信号）：r102 frog-in-the-pan（日收益符号连续度）、r12-max（月内最大日收益）、r13-30d-high、r17 一月反转等，全 killed。本条是第一个把整月日收益交给模型学权重的版本。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（membership_intervals.parquet，时点成分），且形成日前 22 个收盘价齐全。价格 Johnbrick123/sp500-data prices.parquet（至 2026-12-09，2026-12-10 下载）。退市/价格中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日，F = D−1（跳一天）。特征用 F 及之前 21 个交易日日收益 r_1…r_21（r_1 = F 当天）：
  - 时间顺序特征 21 个：r_1…r_21 原样按日期排；
  - 大小排序特征 21 个：同 21 个日收益从大到小排。
  - 每个特征在当月截面上做秩变换到 [−0.5, 0.5]。
- 目标：下一个持有月（D 收盘到下月 D 收盘）的收益，截面秩变换到 [−0.5, 0.5]。
- 模型：sklearn ElasticNet(alpha=1e-4, l1_ratio=0.5, fit_intercept=True)，超参事先写死、不调。每年 11 月底的调仓日（D）重新拟合一次，训练样本 = 所有「持有月已在 D 之前结束」的月份，训练起点为 2001-01 形成的月份（扩展窗口）。拟合好的模型用于这一个 D 及之后 11 个月的调仓。
- 预测值最高 10% 等权做多、最低 10% 等权做空；D 收盘建仓，持有一个月，月内不再平衡。

## 5. 执行 / 成本 / 价差 / 借券
- 收盘定仓、收盘成交；成本单边 5bps × 名义换手（两腿各自 Σ|新权重 − 漂移后旧权重|）。空头借券费 GC 0.5%/年逐日计提（假设值）。零成本多空，self_financing=True。

## 6. 频率
- 月度调仓，日收益聚合成月度进 gate（ppy=12）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split = 168，留出段 2020-12→2026-11。训练用到 2001–2006 的数据（只作模型训练的回看，不进回测窗口）。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略月收益 = alpha + beta × (SPY 月收益 − RF)，self_financing。RF：Ken French 到 2021-11-30 + FRED DTB3/252。t = min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本（r182），救援最多 1 个。

## 11. Walk-forward / CSCV
- 模型本身是扩展窗口逐年前推（walk-forward），只报告逐年收益。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做；否则「未算」。

## 13. 成本压力测试
- 5/10/20bps 三档，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r182b = 只做多预测最高 10%（全额投入，策略侧扣 RF），模型和其余设定全同。
- 若 blocked：不救。

## 15. 先验风险
- 库内大盘股一月反转、日收益形状类信号全 killed；模型学到的很可能就是弱的短期反转。月换手约 90%，两腿年拖累约 2×12×0.9×2×5bps ≈ 2%/年。
- 局限：原文细节未读到；等权；退市收益记 0；只训练一组超参。
