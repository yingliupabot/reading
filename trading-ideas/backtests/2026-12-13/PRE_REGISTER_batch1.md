---
batch: 1
date_frozen: 2026-12-13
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
family: published-factor-series
---

# PRE_REGISTER batch1: q5 + AQR VME published factor series (2026-12-13)

Backlog expansion: r289-q5-factors and r291-aqr-vme-factors (both registered
2026-12-12, untested). Whole batch tested, no selection by results.

Entries (11):
- r289-q5-factors := q5 R_ROE (headline profitability factor)
- r302-q5-r-me, r303-q5-r-ia, r304-q5-r-eg := remaining q5 non-market factors
  (R_MKT excluded = beta; R_F excluded)
- r291-aqr-vme-factors := (VAL+MOM)/2 "everywhere" composite, equal weight,
  monthly rebalanced (derived from the two published columns, disclosed)
- r305-vme-val, r306-vme-mom, r307-vme-val-ss, r308-vme-mom-ss,
  r309-vme-val-aa, r310-vme-mom-aa := the 6 published composite columns
  (8 single-asset-class columns NOT tested: r291 registration said
  single-asset versions already covered by relatives r10/r24 etc.)

Sources: global-q.org q5_factors_monthly_2025.csv (downloaded 2026-12-13,
1967-01..2025-12, values in percent); AQR Value-and-Momentum-Everywhere-
Factors-Monthly.xlsx (downloaded 2026-12-13, 1972-01..2026-10, decimal
excess returns). SPY monthly from Yahoo adj close panel.
Relatives: r18-gpa-long (q5 kin), r281/r282/r283 AQR QMJ/HML-Devil,
r239-r271 KF regional batch (same published-series pipeline), r76/r129.
Trials ledger: 11 this batch; q5 family 4, VME family 7.

Rule per entry: hold published long-short factor series at 100% notional,
monthly rebalance, self-financing (strategy side no RF deduction, SPY side
deducted). Official published series, not a rebuild — disclosed as flaw.
Windows: q5 2006-01..2025-12 (240 months, split int(240*0.7)=168, holdout
from 2020-01; data stale ~12 months, disclosed); VME 2006-01..2026-10
(250 months, split 175, holdout from 2020-08). Both contain 2008/2020/2022
bears. Trades = monthly rebalances x2 legs (480 / 500).
Costs (KF-batch convention): one-way 5bps both legs = 10bp/month + short-leg
borrow 0.5%/yr. 10bps stress = 20bp/month + borrow (hard gate);
20bps = 40bp/month + borrow (downgrade note only). Turnover 24/yr assumed
(full both-leg turnover monthly; true factor turnover unknown, disclosed).
Rescue: none per entry — changing factor/composite is another cell of this
batch, already tested; abandon reason written per killed.

Amendment 2026-12-13 (before computing r309/r310): VAL^AA/MOM^AA columns
end 2025-01 in the downloaded file (21 missing months 2025-02..2026-10),
so r309/r310 window is 2006-01..2025-01 (229 months, split int(229*.7)=160).
