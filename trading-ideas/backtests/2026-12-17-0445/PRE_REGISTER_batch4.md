```yaml
---
ids: [r643c-sp500-coskewness-quarterly, r644-sp500-lower-tail-dependence, r644b-sp500-lower-tail-dependence-24m]
batch: 4
date_frozen: 2026-12-17
gate_version: v2026-12-09
family: sp500-higher-moment
relatives: [r643-sp500-coskewness, r643b-sp500-coskewness-long, r101-sp500-downside-beta, r582-sp500-realized-skewness-weekly]
frequency: {r643c: 季度调仓、月度评估, r644: monthly, r644b: monthly}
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

冻结时间：2026-12-17 太平洋时间 04:55。**本批写在第三批结果之后，且 r643c 是看了 r643 结果后按死因加的救援**（这一点如实记账）。

## 1. 来源
- r643c：r643 的按死因救援。r643（Harvey & Siddique 2000 协偏度）5bps 下 t 2.04（候选档），但 10bps 压力测试 t 1.90 < 2 判 killed，年换手 6.1 倍、成本拖累 30bps/年。死因是成本，所以救援只降换手：信号、分组完全不变，只改为每季度末（3/6/9/12 月末）调仓，季度内漂移。r643b（只做多）是第三批预注册的救援，已失败；r643c 是本条第二次救援，试验数 +1。
- r644：Chabi-Yo, Ruenzi & Weigert (2018, JFQA 53(3):1059–1100)「Crash Sensitivity and the Cross Section of Expected Stock Returns」（https://econpapers.repec.org/RePEc:cup:jfinqa:v:53:y:2018:i:03:p:1059-1100_00）。与市场下尾相依（LTD）强的股票未来收益更高，与 beta、下行 beta、协偏度、Kelly-Jiang 尾部 beta 不同。原文用 copula 估计 LTD；我们用非参数经验版。
- r644b（预注册救援）：同 r644，窗口加长到 504 日（降换手、降噪）。

## 2. 亲戚 / 家族
- 家族 sp500-higher-moment：r643（同批前一条）、r101 下行 beta（killed）、r582 已实现偏度（killed）。LTD 和协偏度方向一致（都是奖励崩盘敏感），相关性预期较高。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分、复权日价（Johnbrick123/sp500-data，2026-12-17 下载）。

## 4. 信号定义（每月末 m）
- r643c：信号同 r643（60 个月月超额收益对 SPY 超额及其离均值平方回归，平方项系数 c）；只在 3/6/9/12 月末调仓，做多 c 最低 1/5、做空最高 1/5，等权，持有一个季度（漂移）。
- r644：过去 252 个交易日（有效日 ≥200），LTD = #{r_i ≤ 个股 10% 分位 且 r_SPY ≤ SPY 10% 分位} / #{r_SPY ≤ SPY 10% 分位}。五分位，做多 LTD 最高 1/5、做空最低 1/5，等权，持有一个月。
- r644b：同 r644，窗口 504 日（有效日 ≥400）。

## 5. 执行 / 成本
- 零成本多空（self_financing），GC 0.5%/年借券费；成本单边 5bps × 换手；月末收盘建仓，漂移。

## 6–9. 频率、窗口、阈值、回归
- 月度评估，70/30；2006-12-01→2026-11-30，split = 168。现行门 gate.py evaluate(n_eff=450)；t = min(OLS, NW)；10bps 硬门。

## 10. 试验账本
- 3 个版本。家族 sp500-higher-moment 本轮累计 5 个版本（r643/r643b/r643c/r644/r644b）。
