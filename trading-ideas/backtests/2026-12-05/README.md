# backtests/2026-12-05 — daily-idea-digging round, 2026-12-05

First compliant idea since the new gates (2026-10-31): **r76 SmileSlope** (Yan 2011).
Catalog: 398 → 400 entries (324 killed / 63 backlog / 13 published).

## Files

- `PRE_REGISTER_r76.md` — rules, window, split point, costs, gates, frozen before running.
- `backtest_r76.py` — independent main-flow backtest (fresh code; reads the OSAP parquet
  + fetches SPY monthly returns from Yahoo itself). Expects the OSAP parquet at
  `_work/PredictorLSretWide.parquet` (data, not in repo; fetch with `download_osap.py`).
- `results_r76.json` — screening / holdout / bear / full-window figures.
- `recheck_r76.py` / `recheck_r76.json` — independent recheck (pyarrow direct read +
  independently re-fetched SPY); all 34 figures match the main backtest exactly.
- `screen_osap.py` / `rescreen_top.py` / `rescreen_all.py` — the 212-combination OSAP
  screen that produced the r76 candidate (hunter stage; corrected for the 2023-01
  truncation, see `osap_screen_corrected.csv`).
- `osap_screen_corrected.csv` — screening table for all 212 OSAP long-short combos
  (effective-window 80/20 split; only SmileSlope passes all three gates).
- `download_osap.py` — fetches the OSAP parquet + SignalDoc.csv from HuggingFace.

## r76 result (costed, 10bp/month)

Window 2006-01→2023-01 (205 months; OSAP series ends 2023-01).
Screening Sharpe 1.893 vs gate 1.153 ✓; holdout 1.181 vs gate 1.165 ✓ (margin +0.016 —
thin, see PRE_REGISTER and catalog notes); bear segment 1.986 vs SPY −0.463 ✓.
Full window Sharpe 1.594 vs SPY 0.651; cumulative +424.32% vs +354.60%; max DD −11.80%.
Ready-to-trade: 低 (diversifier/satellite only).

## Not included

Data files (OSAP parquet, SPY monthly CSV), hunter notes (HUNT_*.md), the HMM paper
text (arXiv:2611.41189, r77 backlog candidate — rules in the round's HUNT_catA.md).
