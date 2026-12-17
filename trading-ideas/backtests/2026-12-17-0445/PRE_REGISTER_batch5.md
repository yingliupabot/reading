```yaml
---
ids: [r645-sp500-cokurtosis, r646-sp500-kelly-jiang-tail-beta]
batch: 5
date_frozen: 2026-12-17
gate_version: v2026-12-09
family: sp500-higher-moment
relatives: [r643-sp500-coskewness, r643c-sp500-coskewness-quarterly, r644-sp500-lower-tail-dependence, r101-sp500-downside-beta, r582-sp500-realized-skewness-weekly]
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

冻结时间：2026-12-17 太平洋时间 04:57，写在第一到四批结果之后。选这一家族是因为第三批协偏度离门最近（如实记账：这是看了前批结果后选题，家族试验数照加）；规则照搬各自来源，不调参。

## 1. 来源
- r645：Dittmar (2002, JF 57(1))「Nonlinear Pricing Kernels, Kurtosis Preference, and Evidence from the Cross Section of Equity Returns」：协峰度（对市场收益三次方的暴露）高的股票要求更高收益。实现：60 个月月超额收益对 SPY 超额、其离均值平方、离均值立方回归，取立方项系数；做多最高 1/5、做空最低 1/5。
- r646：Kelly & Jiang (2014, RFS 27(10))「Tail Risk and Asset Prices」：每月把全部成分股当月日收益合在一起，取 5% 分位 u_t，尾部指数 λ_t = 均值{ln(R/u_t) : R < u_t}（Hill 估计）；个股尾部 beta = 过去 120 个月（至少 36 个月）月超额收益对上月 λ_{t−1} 回归的斜率；原文尾部 beta 最高组比最低组年化高约 4–5%。做多尾部 beta 最高 1/5、做空最低 1/5。λ 用时点 S&P 500 成分（原文全美股）。
- 两条都不设救援：同家族第三、四批已试过只做多（r643b）和降换手（r643c），都不改善，再加变体只是加试验数。

## 2. 亲戚 / 家族
- 家族 sp500-higher-moment：本轮 r643/r643b/r643c/r644/r644b，加本批共 7 个版本。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分、复权日价（Johnbrick123/sp500-data，2026-12-17 下载），λ 从 1990 年起算。

## 4–5. 执行 / 成本
- 每月末等权建仓，持有一个月漂移；零成本多空（self_financing），GC 0.5%/年借券费；成本单边 5bps × 换手。

## 6–9. 频率、窗口、阈值、回归
- 月度 70/30，2006-12-01→2026-11-30，split = 168；现行门 gate.py evaluate(n_eff=450)；t = min(OLS, NW)；10bps 硬门。

## 10. 试验账本
- 2 个版本，无救援。
