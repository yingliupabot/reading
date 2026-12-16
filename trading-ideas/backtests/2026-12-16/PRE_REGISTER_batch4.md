---
id: batch4-factor-etf-hedged
batch: 4
date_frozen: 2026-12-16
gate_version: v2026-12-09
family: factor-etf-hedged
relatives: []
frequency: monthly
window_start: 2007-01-01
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
# Batch4 因子指数ETF对冲版（HUNT_catCD C1/C2/C5/C6/C7）
来源/规则/亲戚见 HUNT_catCD.md C1-C9 表。股息家族只测 C2 SDY 一条，C3/C4/C8/C9 排后记 backlog 候选。
信号写死：多100%因子ETF、空100% SPY，月末再平衡回100/100（月末定仓、次月收益，日度聚合到月）。窗口：PKW/PDP 2007-04起（上市+1月）、SDY/PRF 2006-02起、SPLV 2011-07起，至2026-11；月频70/30 int()。腿次=2*月数。
成本：单边5bps按权重变化计、10bps硬门、20bps报告；空SPY借券费0.5%/年逐日；现金=max(0,1-多头敞口)=0，做空回款不计息 rebate=0，cash_convention记results。self_financing=False（自建权重多空）。
阈值 t≥3.69/3.0/2.0，留出alpha>0,t≥1,Sharpe>0，FF5+Mom，n_eff=450。trials：本批5条分属回购/股息/低波/基本面/RS五家族，各家族累计见notes。DSR/SPA/PBO未算。
数据 Yahoo Adj Close 2026-12-16拉。幸存者偏差：ETF载体无；指数成分由指数商维护。
