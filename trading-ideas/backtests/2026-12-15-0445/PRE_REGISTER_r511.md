```yaml
---
id: r511-sp500-alpha191-184-price-gap-correlation
batch: 5
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: alpha191-us-transfer
relatives: [r509-sp500-alpha191-046-mean-reversion-ratio, r510-sp500-alpha191-049-downward-pressure-ratio, r84-sp500-moving-average-distance, r180-sp500-asymmetric-residual-reversal, r182-sp500-daily-return-information]
frequency: monthly（月末收盘调仓；日收益聚合成月收益评估）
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

冻结时间：2026-12-15 太平洋时间 04:57 前后（文件时间 04:57:10），第四批（r509、r510 都 killed）结果出来之后、跑本条之前（claude，每日挖掘，无人值守轮）。同一来源第三个核心因子，公式在第四批冻结时被截断，读到原文附录后补测；规则照搬来源，不因第四批结果改方向或参数。

## 1. 来源
- arXiv 2601.06499 v3，"Cross-Market Alpha: Testing Short-Term Trading Factors in the U.S. Market via Double-Selection LASSO"：把国泰君安 Alpha191 的 191 个短线量价因子搬到 S&P 500（2002–2022，OptionMetrics 日数据），控制 JKP 153 个特征后，三个因子所有稳健性检验都过（046、049、184）。本条测 Alpha191 #184：RANK(CORR(DELAY(OPEN−CLOSE,1), CLOSE, 200)) + RANK(OPEN−CLOSE)。原文月末十分位排序，多最高十分位、空最低十分位，市值加权，持有 1 个月；SDF 载荷 t：184 为 2.86（5×5 设计 6.78）；原文自报单独多空收益的 t 为 1.55，且没算成本。
- 候选数：原文 191 个里挑出的 3 个稳健者之一（046、049 已在第四批测过）。选择偏差大。

## 2. 亲戚 / 家族
- 家族 alpha191-us-transfer（新）。亲戚：本批另一条、r84（21/200 日均价比 MRAT，fail）、r180（非对称特质反转，fail）、r182-sp500-daily-return-information（DRI 日收益信息，fail）。差别：本条是原文 Alpha191 原式，3–24 日短窗口。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分；价格面板 close/high/low（按拆股复权，未按分红复权，比值类信号影响很小）；收益用 adj_close。调仓日前一交易日在成分内且过去 201 个交易日 open/close 完整的股票入选。

## 4. 信号定义
- 在调仓月末 D 的前一交易日 F 收盘算：RANK(CORR(DELAY(OPEN−CLOSE,1), CLOSE, 200)) + RANK(OPEN−CLOSE)。RANK 为当日成分股截面百分位；CORR 为过去 200 个交易日 (前一日 OPEN−CLOSE, 当日 CLOSE) 的相关系数，要求 200 日完整。OPEN/CLOSE 为按拆股复权、未按分红复权的原始价（面板 open/close）。
- 等权十分位（本库没有流通股本，原文市值加权改等权）：信号最高 1/10 做多、最低 1/10 做空（原文方向）。

## 5. 执行 / 成本
- 月末收盘等权建仓、持有期内漂移不再平衡；成本单边 5bps × 换手；空头借券费 GC 0.5%/年；零成本多空（self_financing）。

## 6–8. 频率、窗口、阈值
- 月度，70/30 切分（int）。2006-12-01→2026-11-30（240 个月，split=168，留出段 2020-12 起）。N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易次数 = 每期新进入腿的股票数之和，<100 判 blocked。

## 9. 回归设定
- 零成本多空：策略 = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 common_run.finish 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r511b）。

## 11–13
- 逐年净收益与毛版；FF5+Mom 只对 win/暂定；5bps 基准、10bps 硬门、20bps 降级标注。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：一次救援 r511b = 五分位，其余不变。毛版方向反（t ≤ 0）不救。

## 15. 先验风险
- 原文自己说单独多空收益不显著，SDF 载荷显著不等于能单独赚钱；OPEN−CLOSE 是价格水平量，跨股票不可比，原式就是这样，可能主要在按股价高低排序。
