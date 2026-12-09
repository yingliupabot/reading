# Backtests — 2026-12-09 (03:43 PT round)

Daily idea digging, goal `idea-catalog`. Three ideas tested, **0 wins, 0 candidates**
under the repo's current gate v2026-12-09. All three were judged under the
2026-12-08 gate in `results_*.json` (the gate the scheduled task prescribed)
**and** cross-checked against v2026-12-09; r91 is the case where the two gates
disagree, and it is recorded as **killed** under v2026-12-09 (see its notes).

| id | idea | 2026-12-08 gate | v2026-12-09 gate | cause of death |
|----|------|-----------------|------------------|----------------|
| r91 | TQQQ 5-min ORB + QQQ hold (Aziz & Zarattini SSRN 7778440) | win, t 3.15, holdout alpha +12.36%/yr | **killed** — t 3.15 < 3.69; holdout t 0.92 < 1.0; 10bps t 2.09 fails hard gate | holdout insignificance (505 days) + cost drag 6.65%/yr; gross t 4.19 would pass |
| r118 | Night Shift overnight momentum (cpavlov) | killed, t −2.27 | killed | cost death: gross t 7.86 / alpha +22.76%/yr → net t −2.27; cost drag 28.62%/yr (4,119 nights) |
| r94 | Concretum fast-alpha overlay on Kaufman ATR breakout (SPY 5-min) | killed, t −5.17 | killed | cost death: gross t 2.17 → net t −5.17; cost drag 37.96%/yr; overlay worse than baseline even gross |

Independent rechecks (fresh scripts, statsmodels OLS+HAC, no `gate.py` import):
`recheck_r91.py` PASS, `recheck_r118.py` PASS (5bps + gross).

## Files

- `PRE_REGISTER_r91.md`, `PRE_REGISTER_r118.md`, `PRE_REGISTER_r94.md` — rules fixed
  before running (split points, windows, implementation choices).
- `backtest_r91.py`, `backtest_r118.py`, `backtest_r94.py` — backtests.
  `gross_r91.py` — 0bps driver for r91 (cost-drag arithmetic only).
- `common_backtest.py` — shared gate wrapper (`run_gate`); `gate-2026-12-08.py` —
  the 2026-12-08 gate as run; `test_gate.py` — synthetic self-check.
- `download_universe.py` — r118 proxy universe (current S&P 500 + Nasdaq-100).
- `results_r91.json`, `results_r91_gross.json`, `results_r118.json`,
  `results_r118_gross.json`, `results_r118_10bps.json`,
  `results_r94_enhanced.json`, `results_r94_baseline.json`,
  `results_r94_enhanced_gross.json`, `results_r94_baseline_gross.json`,
  `results_r94_enhanced_10bps.json`, `results_r94_baseline_10bps.json`.
- `recheck_r91.py` + `recheck_r91.log`, `recheck_r118.py` + `recheck_r118.log`.

## Data (NOT published — `_work/` only)

- 5-min TQQQ/SPY from GitHub `bumbeishvili/tqqq.networthcast.com`
  (`data/intraday/tqqq-5m.tsv`, `spy-5m.tsv`, 2016-11-28→2026-12-08, 195,871 rows).
- r118 universe: Yahoo daily OHLCV for current S&P 500 (503) + Nasdaq-100 (101),
  deduped 520 → 511 names kept. QQQ/SPY daily from Yahoo.
- Ken French daily RF (`_work/ff_rf_daily.csv`, cached 1926-07-01→2026-10-30;
  Nov–Dec 2026 filled with last value, 26 periods for r91/r94).

## Notes

- r91's window is truncated to 2016-11-28→2026-12-08 by the free 5-min source
  (paper: 2016-01→2026-11). VWAP filter read literally as bar-1 typical price.
- r118's universe is a proxy: the author's exact ~460-name list is not public.
  Signal IC +0.106 (author +0.20) — the mechanism is real; only the cost kills it.
- r94's window is truncated to 2016-11-28→2026-12-08 (paper: 2007–2026-01).
  Paper "net" cost was $0.0035/share ≈ 0.07bp; the library's 5bps is ~70× that.
