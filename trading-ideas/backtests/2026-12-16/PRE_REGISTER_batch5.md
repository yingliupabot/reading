---
id: batch5-efgh
batch: 5
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: null
relatives: []
frequency: daily/monthly
window_start: 2006-01-01
window_end: 2026-12-14
split_ratio: 0.8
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
# Batch5 E/G/D 候选（HUNT_catEFGH + HUNT_catCD D1）
- r605 Pring KST SPY多/现金：ROC10/15/20/30各SMA10/10/10/15平滑，KST=1/2/3/4加权，信号SMA9，KST>信号持SPY否则现金。亲戚 sweep-macd/sweep-trix。trials1（零线版不测）。
- r606 Ehlers Laguerre RSI gamma0.5 收盘输入，LaRSI上穿0.2买、下穿0.8卖，SPY多/现金。亲戚 sweep-fisher/RSI家族。
- r607 因子择时：KF月度SMB/HML/RMW/CMA/Mom，月末算过去12月t=mean/(sd/sqrt12)，t>0下月持有该因子1/5权重否则现金。官方多空序列，self_financing按现行AGENT.md（策略侧不扣RF），notes标现金口径待统一重算。成本拖累：月调换手假设每因子切换计，5bps档按实际权重变化*5bps扣。亲戚 r352-r356。月频70/30。
- r608 SPY Bear Regime Short探索性：信号74次<100预注册定blocked；规则见HUNT_catCD D1，做空SPY，借券0.5%/年，现金=max(0,1-多头)=RF全额？多头敞口0故现金1.0计RF，空头回款不计息已含在现金口径（现金=1-0=1，注：保证金占用未建模，探索性注明）。
日频80/20（r607月70/30），5/10/20bps，t门3.69，FF5+Mom，n_eff450。DSR/SPA/PBO未算。
