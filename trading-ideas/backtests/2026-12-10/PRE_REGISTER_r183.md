```yaml
---
id: r183-sp500-betting-against-beta
batch: 4
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: low-risk-anomaly
relatives: [r10-bab-splv-sphb, r19-bac, r96-sp500-low-volatility-decile, r101-sp500-downside-beta, r12-ivol, r19-minvar]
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

冻结时间：2026-12-10 太平洋时间 05:10 前，跑任何回测之前（claude）。本批独立成文件。

## 1. 来源
- Frazzini & Pedersen (2014) "Betting Against Beta"，Journal of Financial Economics 111(1)。原文美股 1926–2012 BAB 月均 0.70%、t=7.12，Sharpe 0.78；构造见 §4。
- 来源里挑选：照原文主构造，不挑参数。

## 2. 亲戚 / 家族
- 家族 low-risk-anomaly。r10-bab-splv-sphb：ETF 代理（SPLV/SPHB），killed；r19-bac：同作者组 2020 年的「赌相关性」一半，killed；r96 低波十分位只做多、r101 下行 beta、r12 IVOL，全 killed。本条是原文个股层面的 BAB 构造（秩加权、beta 缩放、收缩 beta），库里没测过。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（时点成分），形成日前 1,260 个交易日中至少 750 天有价格（原文要求 5 年相关中至少 3 年）、且前 252 天里至少 120 天有价格。价格 Johnbrick123/sp500-data prices.parquet（至 2026-12-09）。退市/价格中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日，F = D−1。
- σ_i、σ_m：股票与 SPY 过去 252 个交易日对数日收益的标准差（截至 F）。ρ_i：过去 1,260 个交易日的 3 日重叠对数收益（r_t + r_{t−1} + r_{t−2}）与 SPY 同口径的相关系数。β_TS = ρ × σ_i / σ_m；β = 0.6 × β_TS + 0.4 × 1。
- 秩加权：z = β 的截面秩，z̄ 为均值；高 beta 腿权重 ∝ (z − z̄)⁺、低 beta 腿 ∝ (z̄ − z)⁺，各自归一到 1。
- 组合（每期）：r_BAB = (r_L − rf) / β_L − (r_H − rf) / β_H，β_L、β_H 为两腿按权重加权的 β。实现上：低 beta 腿持有 1/β_L 倍名义、高 beta 腿空 1/β_H 倍名义，现金差额按 RF 计息/付息；月内不再平衡（腿内漂移）。

## 5. 执行 / 成本 / 价差 / 借券
- 收盘定仓、收盘成交；成本单边 5bps × 名义换手（按名义金额计，含杠杆倍数）。空头借券费 GC 0.5%/年 × 空头名义（1/β_H）逐日计提。零成本、收益本身已是超额：self_financing=True。

## 6. 频率
- 月度调仓，日收益聚合成月度（ppy=12）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split = 168。相关系数回看用到 2001–2006 的价格（回看，不进回测窗口）。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略月收益 = alpha + beta × (SPY 月收益 − RF)，self_financing。RF 同上。t = min(OLS, NW)。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本（r183），救援最多 1 个。

## 11. Walk-forward / CSCV
- 只报告逐年收益。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做；否则「未算」。

## 13. 成本压力测试
- 5/10/20bps 三档，10bps 不过判 killed。

## 14. 救援规则
- 若 killed：一次救援 r183b = 两端十分位版（β 最低 10% 等权做多、最高 10% 等权做空，仍按 1/β_L、1/β_H 缩放成 beta 中性），其余全同。
- 若 blocked：不救。

## 15. 先验风险
- Novy-Marx & Velikov (2022) 指出 BAB 的收益大多来自小盘股和秩加权里的非标准做法；S&P 500 大盘股里 BAB 弱。库内 ETF 版、BAC 版都死了。2020–2021 高 beta 暴涨期可能让留出段塌。
- 局限：等权市场代理用 SPY；退市收益记 0；借券费只用 GC 下限；腿的杠杆/融资用 RF，未加融资利差。
