```yaml
---
id: r184-sp500-peer-relative-reversal
batch: 5
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: xs-reversal-sp500
relatives: [r180-sp500-asymmetric-residual-reversal, r17-jegadeesh-monthly-reversal, r15-week-reversal, r5-pca-residual-reversal, r92-peer-relative-cashflow-pr-cp-q]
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
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

冻结时间：2026-12-10 太平洋时间 05:25 前，跑任何回测之前（claude）。本批独立成文件；本库今天 r180（残差反转）已 killed，这是同家族的第二个机制（行业相对），试验账本里同家族今天记 2 条。

## 1. 来源
- Dai, Medhat, Novy-Marx & Rizova (2023) "Reversals and the Returns to Liquidity Provision"（工作稿 2023-01-26，https://mysimon.rochester.edu/novy-marx/research/RRLP.pdf ）。原文：普通一月反转（REV）被行业动量和财报后漂移污染；减去 FF49 行业市值加权收益的行业相对反转 IRR 月均 0.74%（t=5.40，1973–2021），再剔除财报窗口的 IRRX 1.08%（t=9.35），2001 年后 IRRX 0.58%/月（t=3.29）。NYSE 断点五分位、市值加权、月度。
- 来源里挑选：原文主信号是 IRRX；本库没有财报日期，只能做 IRR（不剔除财报）；也没有行业代码，用「收益相关最高的 20 只同成分股」当同业（本库自拟的替代，见 §4），这是对原文的偏离。

## 2. 亲戚 / 家族
- 家族 xs-reversal-sp500：r17（总收益一月反转，毛≈0）、r15（周反转）、r5-pca（PCA 残差日频反转）、r180（今天，残差 vs SPY，只做多负残差，killed，方向反了）。本条减的是同业收益而不是市场收益，原文说的去污染机制正是行业动量。
- r92 同业相对现金流（基本面信号，不同家族），只是同业思路相近。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（时点成分），形成日前 273 个交易日收盘价齐全。价格 Johnbrick123/sp500-data prices.parquet（至 2026-12-09）。退市/价格中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日，F = D−1（跳一天）。
- 同业：在当月合格股票内，用 F−272…F−21 的 252 个日收益算两两相关，每只股票取相关最高的 20 只（不含自己）为同业。
- 形成期收益 R_i = adj_close[F] / adj_close[F−21] − 1；同业收益 = 20 只同业 R 的等权平均。
- 信号 IRR_i = R_i − 同业收益。最低 10%（int 向下取整）等权做多、最高 10% 等权做空；D 收盘建仓持有一个月，月内不再平衡。

## 5. 执行 / 成本 / 价差 / 借券
- 收盘定仓收盘成交，成本单边 5bps × 名义换手；空头借券费 GC 0.5%/年逐日计提（假设值）；零成本多空 self_financing=True。

## 6. 频率
- 月度，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略月收益 = alpha + beta × (SPY 月收益 − RF)，self_financing。RF：Ken French 到 2021-11-30 + FRED DTB3/252。t=min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本，救援最多 1 个。

## 11. Walk-forward / CSCV
- 只报告逐年收益。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r184b = 只做多 IRR 最低 10%（全额投入，策略侧扣 RF），其余全同。
- 若 blocked：不救。

## 15. 先验风险
- 原文 2001 年后已减半，且主要在中小盘、市值加权全市场；S&P 500 等权、无财报剔除、相关同业代替行业，信号可能更弱。年换手约 2×12×0.9 两腿，拖累约 2%/年。
