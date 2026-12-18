```yaml
---
ids: [r676-sp500-anomaly-driven-demand, r676b-sp500-anomaly-driven-demand-entries, r677-sp500-range-vol-of-vol, r677b-sp500-range-vol-of-vol-63d, r678-sp500-idiosyncratic-skewness, r678b-sp500-idiosyncratic-skewness-long]
batch: 1
date_frozen: 2026-12-18
gate_version: v2026-12-09
family: [anomaly-crowding-demand, sp500-vol-of-vol, sp500-xs-lottery]
relatives: [r641-sp500-factor-max, r12-max-lottery, r96-sp500-low-volatility-decile, r172-idiovol3f, r582-sp500-realized-skewness-weekly, r643-sp500-coskewness]
frequency: monthly（月末调仓，月度评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {monthly: 0.7}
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

冻结时间：2026-12-18 太平洋时间 04:49（写在任何回测之前；claude，每日挖掘，无人值守轮）。muse 当天已用到 r675，本批从 r676 起编号。

## 1. 来源
- r676：Posselt & Kjær (2026) "Anomaly-Driven Demand"（SSRN 6342599，经 Alpha Architect / Swedroe 2026-05-22 摘要）。原文在 Chen-Zimmermann 209 个异象上，每月按每个异象五分位，数一只股票新进多头腿、新进空头腿的次数，净数的月度变化 = ADD；ADD 最高 1/5 多、最低 1/5 空，自报多空 Sharpe 0.61。全文没读到（摘要没给公式细节），按摘要实现。
- r677：Baltussen, van Bekkum & van der Grient (2018, JFQA) "Unknown Unknowns: Uncertainty About Risk and Stock Returns"：波动率的波动（vol-of-vol）高的股票未来收益低。原文用个股期权隐含波动率；这里没有期权数据，改用日内高低价区间（Parkinson）当每日波动率代理。
- r678：已实现特质偏度（Boyer, Mitton & Vorkink 2010 RFS 的已实现版；Bali 等文献常用口径）：特质偏度高的「彩票股」未来收益低。

## 2. 亲戚 / 家族与差别
- r676 家族 anomaly-crowding-demand（库里没有）：亲戚 r641 因子 MAX（同一套自建 13 因子）。差别：不是择因子，而是看个股被多少异象腿同时纳入/踢出造成的需求压力。
- r677 家族 sp500-vol-of-vol（库里没有）：亲戚 r96 低波动十分位、r172 IdioVol3F。差别：排序看的是波动率本身的不稳定程度（变异系数），不是波动率水平。
- r678 家族 sp500-xs-lottery：亲戚 r12 MAX、r582 已实现总偏度周度（21 日，t −4.67 killed，方向是高偏度反而好，属短期反转）、r643 协偏度。差别：252 日、市场模型残差的偏度，月调，不是 21 日总偏度。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（Johnbrick123/sp500-data，2026-12-18 下载，含 OHLCV 与复权收盘）。等权、只限大盘股（原文是全美股），这是与原文最大的差别。

## 4. 信号定义（每月最后一个交易日收盘计算，等权建仓，持有到下个月末）
- r676：13 个自建特征原样沿用 2026-12-17-0445/backtest_batch2.py（MOM 12-1、STR、VOL60、BETA252、MAX、H52、DVOL、IMOM 12-7、LTR 60-13、SEAS、IVOL、SKEW、AMIHUD，「好方向」也沿用：MOM/H52/IMOM/SEAS/AMIHUD 高为多头，其余低为多头）。每月每个特征在当期成分里分五分位，股票在多头腿记 +1、空头腿记 −1，求和得净头寸 N_t（−13…+13）。ADD_t = N_t − N_{t−1}（上月不在成分或缺特征的股票剔除）。ADD 最高 1/5 多、最低 1/5 空。同分按 ticker 稳定排序。
- r676b（预注册变体）：只数新进入：ADD_t = （本月在多头腿、上月不在多头腿的特征数）−（本月在空头腿、上月不在空头腿的特征数），其余同 r676。
- r677：过去 21 个交易日，每日 Parkinson 波动率代理 v_d = ln(H_d/L_d)（未复权高低价，同日比值不受复权影响）；VoV = std(v)/mean(v)（有效日 ≥15，mean>0）。VoV 最低 1/5 多、最高 1/5 空。
- r677b（预注册变体）：窗口改 63 个交易日（有效日 ≥45）。
- r678：过去 252 个交易日日收益对 SPY 日收益做市场模型回归，残差偏度（有效日 ≥200）；偏度最低 1/5 多、最高 1/5 空。
- r678b（预注册变体）：只做多偏度最低 1/5，满仓。

## 5. 执行 / 成本
- 多空版：零成本多空（self_financing），GC 0.5%/年借券费逐日计提；只做多版满仓、策略侧扣 RF。成本单边 5bps × 换手，10bps 压力硬门，20bps 只标注。持有期内买入持有漂移，退市后收益记 0（xs_engine 原样）。

## 6–9. 频率、窗口、阈值、回归
- 月度评估，70/30 切分（int 向下取整，切点由 gate.py 定）。窗口 2006-12-01→2026-11-30。gate.py evaluate(n_eff=450)；t = min(OLS, NW)。没有 FF5+Mom（Ken French 官网连不上），FF 二次验证只在出现 win 时再想办法。

## 10. 试验账本
- 6 个版本（3 主版 + 3 预注册变体）。看了结果之后的救援另记。
