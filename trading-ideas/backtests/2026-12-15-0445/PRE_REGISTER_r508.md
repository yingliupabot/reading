```yaml
---
id: r508-cross-asset-momentum-corr-short-hedge
batch: 3
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: cross-asset-etf-momentum
relatives: [r15-five-asset-mom, r24-teo-etf-momentum, r453-quant100-030-xs-mom-all24-ls, r454-quant100-028-sharpe-mom-top5-all24, r12-corr-accel-overlay, r506-sector-momentum-selective-short]
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
window_start: 2007-08-01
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

冻结时间：2026-12-15 太平洋时间 04:55 前后（文件时间 04:55:02），第二批（r507）结果出来之后、跑本条之前（claude，每日挖掘，无人值守轮）。规则照搬来源，不参考前两批结果调参。

## 1. 来源
- QuantConnect 研究帖 21050 "Cross-Asset ETF Momentum with a Correlation-Based Short Hedge"（quantconnect.com/research/21050/...）。13 只 ETF（SPY IWM EFA EEM IYR QQQ LQD IEF TIP GLD USO DBC FXE），月初按 3/6/9/12 个月总收益平均分排序，多前 4 名各 25%；当 13 只 ETF 日收益 20 日平均两两相关系数高于其 250 日均值时，空最后 1 名 -30%，否则只做多。作者报 2007-07→2026-06 Sharpe 0.498（无对冲 0.451、SPY 0.407），25 组相关窗口里 24 组跑赢基准，最好的是 10/150。
- 候选数：作者扫了 25 组相关窗口；本条用作者默认 20/250。

## 2. 亲戚 / 家族
- 家族 cross-asset-etf-momentum。亲戚：r15-five-asset-mom、r24-teo-etf-momentum、r453、r454（跨资产 ETF 截面动量，fail）；r12-corr-accel-overlay（行业相关性加速对冲 SPY，fail）；r506（本轮第一批，行业动量 + 熊市择时空头，killed，但择时条件不同：r506 用均线、本条用相关性，规则来自不同来源，本条不按 r506 结果调整）。

## 3. Universe 与数据源版本
- 价格面板没有 USO、DBC、FXE，去掉这 3 只，用其余 10 只：SPY IWM EFA EEM IYR QQQ LQD IEF TIP GLD（GLD 2004-11 起，留够 12 个月动量 + 250 日相关，窗口从 2007-08 起）。

## 4. 信号定义（月末 D）
- score_i = (r3 + r6 + r9 + r12)/4，rk = P(D)/P(D 前 k 个月末) − 1，复权价。
- 多：score 前 4 名各 25%。
- 相关区制：每个交易日算 10 只 ETF 过去 20 日日收益的两两相关系数均值 c20；c20 在 D 的值 > c20 过去 250 日均值 → 空 score 最后 1 名，权重 −30%。

## 5. 执行 / 成本
- 月末收盘定信号、下一交易日收盘成交；成本单边 5bps × |Δw|；空头借券费 GC 0.5%/年；空头所得不计息；多头满仓占用本金，策略侧扣 RF。

## 6–8. 频率、窗口、阈值
- 月度，70/30 切分（int）。2007-08-01→2026-11-30。N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易次数 = ETF 开仓/翻向次数，<100 判 blocked。

## 9. 回归设定
- 策略收益 − RF = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r508b）。

## 11–13
- 逐年净收益与毛版；FF5+Mom 只对 win/暂定；5bps 基准、10bps 硬门、20bps 降级标注。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：一次救援 r508b = 相关窗口改成作者扫描里最好的 10/150，其余不变（明知是作者事后挑的最好组，结论里按选择偏差打折）。

## 15. 先验风险
- 作者报的 Sharpe 只比 SPY 高 0.09，净多头 70–100%，beta 高；库里跨资产 ETF 动量各版本全 fail，2022 年后留出段普遍为负。
