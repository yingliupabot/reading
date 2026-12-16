---
id: batch6-eia-gasoline
batch: 6
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: eia-inventory
relatives: [r4-crude-inventory-surprise, r293-eia-natgas-storage-ung]
frequency: daily
window_start: 2008-03-01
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
# Batch6 EIA汽油库存→UGA（H-1改编版，r4规格搬运）
规则：每周库存周五值，次周三发布，信号在发布后第一个交易日收盘定仓（保守滞后：库存日期+6日后的首个交易日）；z=(库存-过去5年同ISO周均值)/过去5年同周标准差（用此前5年同周5个观测）；z<-0.5多UGA100%，z>0.5空UGA100%，否则现金。持有到下个信号。UGA Yahoo Adj Close 2008-02-28起，日频80/20。空头借券0.5%/年，现金=max(0,1-多头敞口)，rebate=0。5/10/20bps，t门3.69，FF5+Mom，n_eff450。UGA换月衰减缺陷注明。trials家族EIA第3条（原油/天然气/汽油）。
