---
id: batch2-catAB
batch: 2
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: null
relatives: []
frequency: monthly/daily
window_start: 2006-01-01
window_end: 2026-11-30
split_ratio: 0.7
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
# Batch2 A/B 猎手候选（HUNT_catAB.md）
## 来源/亲戚/trials
- AB-3a/b/c AQR Momentum Indices 月度官方序列 https://www.aqr.com/Insights/Datasets/Momentum-Indices-Monthly （2026-11-30更新，2026-12-16下载 xlsx，LC/SC 1980-01起、INTL 1990-01起，至2026-11）。规则 top33% 12-1动量市值加权季度重构纯多头。亲戚 r356/r306/r381（多空动量因子，形态不同）。trials=3条同构。
- AB-2 QS 六ETF通道 https://quantifiedstrategies.substack.com/p/backtested-breakout-trading-strategies 同文7策略选1。亲戚 sweep-donchian/r336/r434。
- AB-1 Quantpedia VIXM RSI https://quantpedia.com/timing-volatility-with-rsi-a-potential-crisis-hedge-for-equities/ 24配置作者点名80/6；探针信号60次<100，预注册即定 blocked 探索性，不算完整回测。亲戚 r2-vxth/r20-rsi2-short-vix。
## Universe/数据/信号（写死）
- AQR: 窗口2006-01→2026-11月收益251期，月频70/30。成本拖累假设单边换手4.0/年（季度100%），5bps档拖累20bps/年均匀扣月，10/20bps档40/80bps/年。腿次口径：月度持有期251（与官方因子批一致），季度重构84次、每次数百只。纯多头占用本金，self_financing=False。现金口径不适用（满仓指数），cash_convention=n/a-full-invested。
- QS: SPY/TLT/GLD/EEM/EFA/DBC Yahoo Adj Close；收盘>此前50日最高收盘入场（次日收益起，权重1/3，最多3槽，同日抢槽按突破强度收盘/50日高-1降序补裁定），收盘<此前40日最低收盘退出（次日收益起空仓），空槽现金计RF。日频80/20，窗口2006-03起（DBC+50日）。现金=max(0,1-多头敞口)。
- VIXM探索性: SPY100%+信号日VIXM100%持有1日（权重歧义按字面裁定），RSI(6)上穿80，信号日收盘定、次日收益。日频。
## 成本/阈值/回归
单边5bps、10bps硬门、20bps报告；无空头（VIXM多头）。t≥3.69 win/3.0-3.69 provisional/2-3 candidate/<2 killed；留出alpha>0,t≥1,Sharpe>0。RF Ken French，NW滞后floor(4*(T/100)^(2/9))取小者，FF5+Mom，n_eff=450。DSR/SPA/PBO未算。Walk-forward仅70/30或80/20一折。
