```yaml
---
id: r506-sector-momentum-selective-short
batch: 1
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: sector-etf-momentum
relatives: [r6-sector-xsmom-top3, r19-industry-momentum, r330-kf49-industry-momentum, r492-quant100-094-vol-managed-sector-mom, r451-quant100-093-lowvol-momentum-sectors]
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

冻结时间：2026-12-15 太平洋时间 04:51 前后，跑任何本轮回测之前（claude，每日挖掘，无人值守轮）。与 r505 同批冻结，批内互不参考结果。

## 1. 来源
- Quantpedia 自研文章 "How to Improve ETF Sector Momentum"（Sona Beluska，quantpedia.com/how-to-improve-etf-sector-momentum/），1999–2024。最佳配置：9 只 SPDR 行业 ETF 按 12 个月动量排序，多前 5 名，空最后 1 名、空头权重 25%，空头只在 9 只 ETF 等权月度再平衡指数低于其 12 个月均线时开；月度调仓；空头成本假设约等于 3 个月利率。原文报 Sharpe 约 0.60–0.72，未报 alpha、t。
- 候选数：原文测了前 3/4/5 名、空头 25%/50%/100%、有无择时等十几个配置，挑出本条；救援用原文另一个配置（前 4 名）。

## 2. 亲戚 / 家族
- 家族 sector-etf-momentum。亲戚：r6-sector-xsmom-top3（行业 ETF 前 3 名只做多，fail）、r19-industry-momentum（GICS 11 行业动量，fail）、r330（KF49 行业 6 月动量多空，fail）、r492、r451（quant-100 行业动量组合，fail）。差别：本条多头 5 只常年满仓，只在等权指数跌破 12 月均线时加 25% 空头最弱行业，等于「行业动量 + 熊市择时空头」。

## 3. Universe 与数据源版本
- XLB XLE XLF XLI XLK XLP XLU XLV XLY（1998-12 上市，与原文同，不含后来的 XLRE、XLC）。价格面板同 r505，adj_close。

## 4. 信号定义（月末 D）
- mom_i = P_i(D) / P_i(D 前 12 个月末) − 1。
- 多：mom 前 5 名各 20%。空：mom 最后 1 名，权重 −25%，仅当 EW9(D) < SMA12(EW9)。EW9 = 9 只 ETF 月收益等权的累计指数（月度再平衡），SMA12 = 含 D 在内最近 12 个月末值的均值。

## 5. 执行 / 成本
- 月末最后一个交易日收盘算信号，下一交易日收盘按目标权重调仓；成本单边 5bps × |Δw|；空头借券费 GC 0.5%/年逐日计提（行业 SPDR 都易借）；空头卖出所得不计利息（保守，对应原文「空头成本约等于短期利率」）。

## 6. 频率
- 月度，月收益评估，切分 70/30（int 向下取整）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168，留出段从 2020-12 起。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数 = ETF 层面开仓/翻向次数（etf_engine.simulate 的 entries），<100 判 blocked、不救。

## 9. 回归设定
- 多头满仓占用本金，策略侧扣 RF（非 self-financing）；策略收益 − RF = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r506b）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom。

## 13. 成本压力测试
- 5bps 基准；10bps 硬门；20bps 只降级标注。

## 14. 救援规则
- 若第一关或留出段 killed：一次救援 r506b = 多头改前 4 名各 25%，空头规则不变（原文另一个配置）。全窗口 t < 0 不救。

## 15. 先验风险
- 多头 100% 行业股票，beta 接近 1，alpha 只来自行业选择和熊市 25% 空头；库里行业动量各版本全 fail；原文从十几个配置里挑最好的，选择偏差大。
