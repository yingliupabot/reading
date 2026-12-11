```yaml
---
id: r186-sp500-salience-theory
batch: 1
date_frozen: 2026-12-11
gate_version: v2026-12-09
family: xs-salience-sp500
relatives: [r12-max-lottery, r165-maxret, r178-max-ivol-composite, r172-idiovol3f, r180-sp500-asymmetric-residual-reversal, r17-jegadeesh-monthly-reversal]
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

冻结时间：2026-12-11 太平洋时间 05:00 前，跑任何回测之前（claude）。本批独立成文件。

## 1. 来源
- Cosemans & Frehen (2021) "Salience theory and stock prices: Empirical evidence", Journal of Financial Economics 140(2): 460–483（https://econpapers.repec.org/RePEc:eee:jfinec:v:140:y:2021:i:2:p:460-483 ；工作稿 https://www.cfr-cologne.de/download/kolloquium/2017/CosemansFrehen.pdf ）。原文：用上月日收益算 ST（显著加权平均收益减等权平均收益），ST 高的股票被散户追捧、下月跑输；1931–2015 十分位高减低 等权 −1.91%/月（NW t −13.1）、市值加权 −0.80%/月（t −5.2）；大盘股效应较弱。
- 来源里挑选：原文基线 θ=0.1、δ=0.7、上月日收益、参照收益为全市场等权；本库只用基线一组参数，不扫参。

## 2. 亲戚 / 家族
- 新家族 xs-salience-sp500（库里首次）。近亲：彩票股 MAX（r12、r165、r178）、特质波动（r172），都用上月日收益的极端部分；ST 与上月收益相关，所以也和一月反转家族（r17、r180）有关——r180/r184 显示 2006 年后 S&P 500 大盘股一月收益是延续不是反转，这是本条的先验风险。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（时点成分），形成月日收益至少 15 个有效值。价格 Johnbrick123/sp500-data prices.parquet（至 2026-12-10）。退市/价格中断后收益记 0。

## 4. 信号定义
- D = 每月最后一个交易日；形成窗口 = D 所在月的全部交易日（含 D 当日收盘，信号在 D 收盘后算、D 收盘成交——为避免同日，统一用 F = D−1 截止：窗口是 D 之前 21 个交易日 F−20…F）。
- 参照收益 r̄_s = 当日合格成分股日收益等权平均（原文用 CRSP 全市场等权，本库用 S&P 500 成分代替）。
- 显著度 σ_is = |r_is − r̄_s| / (|r_is| + |r̄_s| + 0.1)。每只股票在窗口内按 σ 从大到小排名 k_is（1 最显著，并列取平均名次）。
- 权重 ω_is = 0.7^k_is / ((1/S) Σ_s' 0.7^k_is')，S = 有效天数。
- ST_i = Σ_s (ω_is/S) r_is − (1/S) Σ_s r_is（= cov(ω, r)）。
- ST 最低 10%（int 向下取整）等权做多、最高 10% 等权做空；D 收盘建仓持有一个月，月内不再平衡。

## 5. 执行 / 成本 / 价差 / 借券
- 收盘定仓收盘成交，成本单边 5bps × 名义换手；空头借券费 GC 0.5%/年逐日计提（假设值，大盘股可借）；零成本多空 self_financing=True。

## 6. 频率
- 月度，ppy=12。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），70/30，split=168（int 向下取整，留出段 2020-12 起）。

## 8. 阈值
- N_eff=450，win 3.69；provisional 3.0–3.69；候选 2–3；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易数 <100 判 blocked。

## 9. 回归设定
- 策略月收益 = alpha + beta × (SPY 月收益 − RF)，self_financing（策略侧不扣 RF）。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252。t = min(OLS, NW floor(4(T/100)^(2/9)))。gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本，救援最多 1 个。来源参数只用基线一组。

## 11. Walk-forward / CSCV
- 只报告逐年收益。PBO 未算。

## 12. 因子回归
- 只对 win/provisional 做（FF5+Mom 月度）。

## 13. 成本压力测试
- 5/10/20bps，10bps 不过判 killed，20bps 不过只降级标注。

## 14. 救援规则
- 若 killed：一次救援 r186b = 只做多 ST 最低 10%（全额投入，策略侧扣 RF），其余全同。若 blocked：不救。

## 15. 先验风险
- 原文效应集中在散户多、套利难的小盘股，市值加权已减半；S&P 500 大盘股里可能接近零。ST 与上月收益正相关，而 2006 年后 S&P 500 一月收益偏延续（r180、r184），可能让方向相反。换手约 2 条腿 × 12 × 0.9。
