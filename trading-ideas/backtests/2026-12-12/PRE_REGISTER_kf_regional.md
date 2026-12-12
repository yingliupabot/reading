---
batch: 2
date_frozen: 2026-12-12
gate_version: v2026-12-09
n_eff: 450
bonferroni_threshold: 3.69
alpha_t_win: 3.69
holdout_t_min: 1.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
min_trades: 100
split_rule: int
family: kf-regional-factors
---

# PRE_REGISTER batch2: Ken French regional factor batch (2026-12-12)

Source: Ken French Data Library (free, no key), regional 5-factor + Mom
monthly files downloaded 2026-12-12 from mba.tuck.dartmouth.edu.
Relatives: r199-emerging-wml (provisional), r200-emerging-hml (killed) -
same pipeline, different region/factor. This batch tests ALL remaining
region x factor cells, no selection by results: regions Developed,
Developed ex US, Europe, Japan, Asia Pacific ex Japan, North America
(each SMB/HML/RMW/CMA/WML = 30) + Emerging SMB/RMW/CMA (3) = 33 entries.
Trials ledger: 33 this batch + 2 prior = family 35; each notes says so.
Mkt-RF excluded (that is beta, not a strategy); RF excluded.
Rule per entry: hold the published long-short factor series at 100%
notional, monthly rebalance, self-financing (strategy side no RF deduction,
SPY side deducted). Input is the official published series, not a rebuild.
Window 2006-01..2026-10 (250 months, 70/30 split=175), contains 2008/2020/
2022 bears. Trades = 250 monthly rebalances.
Costs (r199/r200 convention): one-way 5bps both legs = 10bp/month +
short-leg borrow 0.5%/yr. 10bps stress = 20bp/month + borrow; 20bps =
40bp/month + borrow (downgrade note only).
Rescue: none per entry - changing factor definition/region is another cell
of this same batch, already tested; abandon reason written per killed.
IDs r239.. assigned in region order above, factor order SMB,HML,RMW,CMA,WML
(Emerging: SMB,RMW,CMA).
