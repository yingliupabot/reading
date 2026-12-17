```yaml
---
ids: [r641-sp500-factor-max, r641b-sp500-factor-max-long-only]
batch: 2
date_frozen: 2026-12-17
gate_version: v2026-12-09
family: factor-timing-factor-momentum
relatives: [r19-factor-momentum, r607-kf-factor-timing-tstat, r12-max-lottery, r541-sector-max-ls]
frequency: monthly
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

冻结时间：2026-12-17 太平洋时间 04:52，写在第一批结果之后；规则照搬来源，不参考第一批结果调参（claude，每日挖掘，无人值守轮）。

## 1. 来源
- Liyao Wang & Ming Zeng, "Factor MAX and Predictable Factor Returns"（2025-12）；Larry Swedroe 在 Alpha Architect 的综述 https://alphaarchitect.com/factor-max/ 。原文：172 个美股因子，每月按上月因子最大日收益分五组，买最高组、卖最低组，0.32%/月（t 5.9），五个因子模型 alpha 0.24–0.37%/月，控制因子动量后仍在。
- 原文是一个规则，主版照做；救援 r641b 只持高 MAX 因子（不做空低 MAX 因子）。

## 2. 亲戚 / 家族
- 家族 factor-timing-factor-momentum：r19 因子动量（killed）、r607 KF 五因子 t 统计量择时（t 1.39 killed）。r12 / r541 是资产层面的 MAX 彩票效应（方向相反：做空高 MAX），和本条不同：本条在因子层面、做多高 MAX 因子。

## 3. Universe 与数据源版本
- 因子用 Ken French / OSAP 官方序列不可得（云端连不上），改为在时点 S&P 500 成分上自建 13 个价格/成交量因子的日收益（Johnbrick123/sp500-data，2026-12-17 下载）。这是与原文最大的差别：因子数 13（原文 172），只限大盘股。
- 13 个因子（每月末按信号五分位，多最好 1/5、空最差 1/5，等权，持有 1 个月，xs_engine 口径）：
  1. MOM 12-1（多高）；2. STR 1 月反转（多低）；3. VOL60 60 日波动（多低）；4. BETA252 对 SPY 的 252 日 beta（多低）；5. MAX 当月最大日收益（多低）；6. H52 收盘/252 日最高（多高）；7. DVOL 60 日平均成交额（多低）；8. IMOM 12-7（多高）；9. LTR 60-13 月（多低）；10. SEAS 过去 1–5 年同一日历月收益均值（多高）；11. IVOL 对 SPY 60 日残差波动（多低）；12. SKEW 60 日偏度（多低）；13. AMIHUD 60 日 |r|/成交额（多高）。

## 4. 信号定义（每月末 m，m 从 2006-11 起）
- 每个因子在 m 月内的最大日毛收益 FMAX。
- r641：FMAX 最高 3 个因子各 +1/3、最低 3 个各 −1/3（13 个因子约五分位），持有 m+1 月。
- r641b（救援）：只持 FMAX 最高 3 个因子各 +1/3。

## 5. 执行 / 成本
- 每个因子本身零成本多空（每腿 1 单位）；组合日收益 = Σ w_f × 因子日毛收益。
- 换手 = Σ|w_f(新)| × 因子自身调仓换手 + Σ|w_f(新) − w_f(旧)| × 2（因子切换时两条腿整体进出，偏保守）；成本单边 5bps × 换手；借券费 GC 0.5%/年 × Σ|w_f|（每个因子有一条 1 单位空腿）。
- 交易数 = 因子层面开仓次数 × 因子平均腿内股票数 × 2（近似股票层面开仓数）。

## 6–9. 频率、窗口、阈值、回归
- 月度，70/30；2006-12-01→2026-11-30，split = 168，留出段从 2020-12 起；现行门 gate.py evaluate(n_eff=450)；策略侧不扣 RF、SPY 侧扣；t = min(OLS, NW)。

## 10. 试验账本
- 2 个版本（主版 + 1 个预注册救援）。另报 13 因子等权组合作诊断，不算试验、不进 catalog。
