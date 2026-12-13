---
batch: 3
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
family: published-factor-series-2
---

# PRE_REGISTER batch3: JKP themes + LIQ/FIN/PEAD/Century/TSMOM/KF49 (2026-12-13)

Whole-batch, no selection by results. All monthly long-short published
series at 100% notional, self-financing, costs 10bp/month + borrow
0.5%/yr (5bps both legs), 10bps stress 20bp/month (hard gate), 20bps
40bp/month note only. Turnover assumed 24/yr. Split 70/30 int().
Official series not rebuilds — disclosed flaw per entry. Rescue: none
per entry (another factor/theme = another cell, already tested).

JKP USA 13 themes (r290 backlog expansion; data.jkpfactors.com
[usa]_[all_themes]_[monthly]_[vw_cap].zip, to 2025-12; window
2006-01..2025-12, 240m, split 168). Trials background 153 factors.
r290-jkp-theme-factors := accruals (alphabetical first);
r311..r322 := debt_issuance, investment, low_leverage, low_risk,
momentum, profit_growth, profitability, quality, seasonality,
short_term_reversal, size, value (alphabetical).

New candidates (HUNT_catAB.md):
- r323-pastor-stambaugh-liq-v: LIQ_V traded liquidity, Wharton txt to
  2025-12, window 2006-01..2025-12 (240m).
- r324-dhs-fin / r325-dhs-pead: Daniel-Hirshleifer-Sun factors, author
  sheet to 2024-12 (percent), window 2006-01..2024-12 (228m, split 159).
- r326-century-carry / r327-century-defensive / r328-century-multi-style:
  AQR Century "All asset classes" columns, to 2026-02, window
  2006-01..2026-02 (242m, split 169). File has 40 series; only these 3
  pre-registered (value/momentum duplicate r291 VME mechanism).
- r329-aqr-tsmom: AQR TSMOM all-assets, to 2026-05, window
  2006-01..2026-05 (245m, split 171). Relatives p5/r18 ETF versions killed.
- r330-kf49-industry-momentum: self-built Moskowitz-Grinblatt adaptation:
  KF 49 industry VW monthly returns; month-end rank by past 6m cumulative
  (t-6..t-1), long top10 / short bottom10 equal weight (+-0.1 each),
  hold 1m. Costs 5bps on actual |dw| + borrow 0.5%/yr on short gross 1.0.
  Window holding 2006-01..2026-10 (250m, split 175). Missing -99.99
  industries excluded from ranking that month.
MGMT/PERF (Stambaugh-Yuan, stale 2016) deferred to backlog registration,
not tested this batch (queue order: fresher data first).
