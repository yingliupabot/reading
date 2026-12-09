```yaml
---
id: r124-gld-ief-momentum-regime
batch: 2
date_frozen: 2026-12-09
gate_version: v2026-12-09
family: gold-timing
relatives: [r17-btc-gld-dualmom, r21-supertrend-gld-daily, r4-inflation-hedge-rotation, p6-copper-gold]
frequency: monthly
window_start: 2006-01-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（代码算出后写进 results）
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

冻结时间：2026-12-09 太平洋时间 04:55 前，跑任何回测之前（claude，第二轮）。本批独立成文件，不引用 r123 结果。

## 1. 来源
- Quantpedia（Cyril Dujava，2026-01-04）"Cross-Asset Price-Based Regimes for Gold"，https://quantpedia.com/cross-asset-price-based-regimes-for-gold/ 。最终规则：月末算 GLD 与 IEF 过去 12 个月总收益，两者都 >0 时下月 100% GLD，否则持现金（联邦基金利率）。原文样本 1969-12→2025-09（GLD/IEF 之前用重建序列），未给成本。
- 候选数：原文试了 1/3/6/12 月四个回看、单信号/反向/四种联合状态，共至少 16 种组合，最终挑 12 月 + 状态 1。
- 亲戚：r17（BTC/GLD 双动量）、r21（GLD SuperTrend）、r4（通胀防御腿）、p6（铜金比）——都不是用国债动量判黄金区制。

## 2. 亲戚 / 家族
- 家族 gold-timing：以价格信号择时 GLD。已试：r17 killed、r21 killed。本条是第 3 个版本。

## 3. Universe 与数据源版本
- 交易 GLD；IEF 只作信号；空仓收 RF（run_daily 的现金按日 RF 计息）。价格 = Johnbrick123/sp500-data prices.parquet 的 adj_close（2026-12-09 下载）。GLD 2004-11-18 起，IEF 2002-07-30 起。无替补。

## 4. 信号定义
- 每月最后一个交易日收盘：r_GLD = adj[t]/adj[t−252 交易日]−1，r_IEF 同理（252 交易日≈12 个月，事先写死）。两者都 >0 → 下月 GLD 权重 1，否则 0（现金）。
- 第一次信号 2005-12-30 收盘（需要 252 日历史，GLD 满足），收益从 2006-01 起算。

## 5. 执行 / 成本
- 月末收盘定仓、收盘成交；成本单边 5bps × |Δw|。GLD 价差按 spreads.csv（≤5bps）。无空头腿。

## 6. 频率
- 月度（ppy=12）。

## 7. 窗口与分割点
- 2006-01→2026-11（完整月），70/30，split = int(0.7 × 月数)。含 2008、2020、2022 熊市。

## 8. 阈值
- 同 AGENT.md 现行门：N_eff=450，门槛 3.69；留出段 alpha>0、t≥1.0、Sharpe>0。
- 交易数 = 目标权重真正变化的调仓次数（与 r111 同口径）；<100 → blocked，照跑数字记为探索性。

## 9. 回归设定
- 策略超额 = alpha + beta × SPY 超额，月度。占用本金策略，self_financing=False。RF 同 r123。

## 10. 试验账本
- 本批 1 个版本。原文侧至少 16 种组合中挑出（写进 notes）。

## 11. Walk-forward
- 只报告分年 alpha 符号。PBO 未算。

## 12. 因子回归
- 只有 win/provisional 才做 FF 回归。

## 13. 成本压力测试
- 5/10/20bps 三档。

## 14. 救援规则
- 若 killed：一次救援 r124b = 四回看平均版：GLD 权重 = (1/3/6/12 月四个回看中 GLD 与 IEF 同时为正的个数)/4，月末调仓，其余同。这四个回看都是原文自己列的，不另挑参数。
- 若 blocked（交易数 <100）：不救，记探索性数字。

## 15. 先验风险
- 最可能死在交易数（月度开关，预计切换远少于 100 次）→ blocked；其次第一关：GLD 本身对 SPY 的 alpha t 约 2 左右，择时只砍掉部分月份。
