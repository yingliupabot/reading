```yaml
---
id: r510-sp500-alpha191-049-downward-pressure-ratio
batch: 4
date_frozen: 2026-12-15
gate_version: v2026-12-09
family: alpha191-us-transfer
relatives: [r509-sp500-alpha191-046-mean-reversion-ratio, r84-sp500-moving-average-distance, r180-sp500-asymmetric-residual-reversal, r182-sp500-daily-return-information]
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

冻结时间：2026-12-15 太平洋时间 04:56 前后，第三批（r508）结果出来之后、跑本条之前（claude，每日挖掘，无人值守轮）。r509、r510 同批冻结，批内互不参考结果；规则照搬来源，不参考前几批结果调参。 补记：结果出来后（04:56:37）只改过一处，把亲戚里 r182 的简写补成完整 id r182-sp500-daily-return-information（第 8 行和第 36 行），规则、参数、方向都没动。

## 1. 来源
- arXiv 2601.06499 v3，"Cross-Market Alpha: Testing Short-Term Trading Factors in the U.S. Market via Double-Selection LASSO"：把国泰君安 Alpha191 的 191 个短线量价因子搬到 S&P 500（2002–2022，OptionMetrics 日数据），控制 JKP 153 个特征后，三个因子所有稳健性检验都过（046、049、184）。本条测 Alpha191 #049：12 日内「高低中点下降日」的 max(|H−H₋₁|,|L−L₋₁|) 之和 ÷（该和 + 中点上升日的同类和）；中点 (H+L) 与前一日比较，≥ 记上升侧 0、≤ 记下降侧 0（Alpha191 原式）。原文月末十分位排序，多最高十分位、空最低十分位，市值加权，持有 1 个月；SDF 载荷 t：046 为 3.68、049 为 3.12；但原文自报单独多空收益的 t 只有 0.21（046）、0.22（049），且没算成本。
- 候选数：原文 191 个里挑出的 3 个稳健者之一（184 的公式附录被截断，没测）。选择偏差大。

## 2. 亲戚 / 家族
- 家族 alpha191-us-transfer（新）。亲戚：本批另一条、r84（21/200 日均价比 MRAT，fail）、r180（非对称特质反转，fail）、r182-sp500-daily-return-information（DRI 日收益信息，fail）。差别：本条是原文 Alpha191 原式，3–24 日短窗口。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分；价格面板 close/high/low（按拆股复权，未按分红复权，比值类信号影响很小）；收益用 adj_close。调仓日前一交易日在成分内且过去 30 个交易日有完整价格的股票入选。

## 4. 信号定义
- 在调仓月末 D 的前一交易日 F 收盘算：12 日内「高低中点下降日」的 max(|H−H₋₁|,|L−L₋₁|) 之和 ÷（该和 + 中点上升日的同类和）；中点 (H+L) 与前一日比较，≥ 记上升侧 0、≤ 记下降侧 0（Alpha191 原式）。
- 等权十分位（本库没有流通股本，原文市值加权改等权）：信号最高 1/10 做多、最低 1/10 做空（原文方向）。

## 5. 执行 / 成本
- 月末收盘等权建仓、持有期内漂移不再平衡；成本单边 5bps × 换手；空头借券费 GC 0.5%/年；零成本多空（self_financing）。

## 6–8. 频率、窗口、阈值
- 月度，70/30 切分（int）。2006-12-01→2026-11-30（240 个月，split=168，留出段 2020-12 起）。N_eff=450，win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。交易次数 = 每期新进入腿的股票数之和，<100 判 blocked。

## 9. 回归设定
- 零成本多空：策略 = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 common_run.finish 调用。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r510b）。

## 11–13
- 逐年净收益与毛版；FF5+Mom 只对 win/暂定；5bps 基准、10bps 硬门、20bps 降级标注。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：一次救援 r510b = 五分位，其余不变。毛版方向反（t ≤ 0）不救。

## 15. 先验风险
- 原文自己说单独多空收益不显著，SDF 载荷显著不等于能单独赚钱；短窗口信号月换手高，成本会吃掉不少。
