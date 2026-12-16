```yaml
---
id: r620-spy-anchor-52wh-allhigh-timing
batch: 2
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: spy-anchor-timing
relatives: [r9-spy-52wh, r9-spy-52wh-90, r189-spy-industry-lead-timing, r406-gw-log-dp]
frequency: monthly（月末收盘定仓；日收益聚合成月收益评估）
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

冻结时间：2026-12-16 太平洋时间 04:55 前后。第二批：写在第一批（r618、r619）结果出来之后，但不同家族、规则照搬来源，不参考第一批结果调参（claude，每日挖掘，无人值守轮）。

## 1. 来源
- Jun Li & Jianfeng Yu (2012), "Psychological anchors, underreaction, overreaction, and asset prices", Journal of Financial Economics 104(2):401–419。原文：道指离 52 周高点的接近度 X52 正向预测下月市场超额收益，离历史最高点的接近度 Xmax 负向预测；两者一起放进预测回归，样本外 R² 为正。
- 来源里从多少候选挑：原文主回归一条（另有季度、年度预测期），本条只用月度。

## 2. 亲戚 / 家族
- 家族 spy-anchor-timing（指数层面锚定指标择时）。亲戚：r9-spy-52wh、r9-spy-52wh-90（只用 52 周高点接近度阈值择时，killed）；r189（预测回归 + 均值方差仓位，killed）。差别：本条同时用 X52（正）和 Xmax（负）两个锚，预测回归扩展窗口估计。

## 3. Universe 与数据源版本
- SPY（Johnbrick123/sp500-data，2026-12-16 下载）：锚定指标用不含分红的 close（对应原文价格指数），收益用 adj_close。SPY 1995-01 才上市，历史最高点从 1995-01-03 起算（1995–2000 指数一路创新高，2000 年后的历史高点都落在 SPY 样本内，截断影响只在最早几年的训练样本）。RF 同前（Ken French 日度到 2021-11 + FRED DTB3）。

## 4. 信号定义（每月末 t）
- X52 = P_t / 过去 252 个交易日（含 t）收盘最高；Xmax = P_t / 1995-01-03 起到 t 的收盘最高。
- 回归：下月 SPY 超额收益（月度复利 adj_close 收益 − 当月 RF 复利）对 [1, X52, Xmax] 做 OLS，用 t 之前所有下月收益已知的月份（扩展窗口，样本从 1996-01 月末起，至少 120 个月才出预测）。
- 仓位（下月持有）：w = clip(f / (3 × v), 0, 1.5)，f 为预测超额收益，v 为过去 60 个月 SPY 月超额收益方差（Campbell & Thompson 式均值方差权重，风险厌恶 3），其余资金按 RF 计息，w>1 的部分按 RF 融资。

## 5. 执行 / 成本
- 月末收盘调仓，月内按目标权重持有（日度维持常数权重，换手只在月末权重变动时计）；成本单边 5bps × |Δw|。

## 6. 频率
- 月度，70/30。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split = 168，留出段从 2020-12 起。

## 8. 阈值
- 现行门。连续仓位：交易数 = 仓位有变动的调仓次数；二元救援版：交易数 = 进出场次数。<100 判 blocked。

## 9. 回归设定
- 只做多（可到 1.5 倍）：策略、SPY 都减 RF；月频；t = min(OLS, NW)；gate.py evaluate(n_eff=450)。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r620b）。

## 11–13. 其余
- 同 r618。

## 14. 救援规则
- 若 killed 且毛版全窗口 t > 0：r620b = 同一预测，二元仓位（f > 0 持 SPY 满仓，否则持现金），假设均值方差权重被方差估计噪声拖累。毛版方向反不救。

## 15. 先验风险
- 原文是 1928–2009 道指，样本外 R² 小；SPY 择时类在库里几乎全死；扩展窗口早期样本只有 10 年，系数不稳。
