# backtests/2026-12-06 — daily idea digging (2026-12-06 03:43 PST)

No compliant idea this round. Two backtests (both killed) + one independent recheck + one HMM proxy probe.

## r82 "In and Out" — killed (holdout gate fail)
- `PRE_REGISTER_r82.md` — rules frozen before running (Quantopian archive / QuantConnect discussion 10246; QC main.py verified line by line).
- `backtest_r82.py` — daily backtest, window 2008-01-01→2026-11-30, split 2023-02-15. Selection Sharpe 1.196 vs gate 0.732 (pass); holdout 0.939 vs gate 1.350 (fail, −0.412); bear segment 0.623 vs SPY −0.449 (pass). 58 switches, 234 legs.
- `results_r82.json` — headline numbers.
- `download_r82.py` — Yahoo adjusted closes (SPY/QQQ/TLT/TLH/GLD/SLV/XLU/XLI/DBB/UUP), 2007-06-01→2026-11-30. Data files are NOT published; re-run the downloader to reproduce.
- `recheck_r82.py` / `recheck_r82.json` — independent re-implementation (vectorised); all 8 headline numbers match the main backtest exactly. RECHECK PASS. (First recheck draft had a 1-day lookahead in the signal and was fixed; see RUN_LOG.)

## r82b rescue — killed (holdout gate fail)
- `PRE_REGISTER_r82b.md` — one rescue attempt only: bear leg TLT/TLH → TLT/IEF (shorter duration). Same signal, window and split.
- `backtest_r82b.py` — runs `backtest_r82.py` with the bear leg swapped (same folder). Selection 1.243 vs 0.732 (pass); holdout 0.975 vs 1.350 (fail, −0.376); bear 0.720 vs SPY −0.449 (pass). Max drawdown improves −37.55% → −33.88%, but the core problem is false bear signals in the bull market, not duration. No further variants tried.
- `results_r82b.json` — headline numbers. (IEF download is inside `backtest_r82b.py`'s run via `download_r82.py` + IEF fetch in the round log.)

## r77 HMM proxy probe — exploratory, not a compliant attempt
- `PROBE_r77.md` — full probe report. Pipeline works (hand-written forward–backward EM, 0.10 s/refit, 43 expanding refits converged), but the proxy loses structurally: 2012-06→2015-12 Sharpe −0.88 vs SPY +1.49. Inflation regime unidentifiable in the 2009–2015 training window → DBC overweight into the 2014–15 oil crash. Full implementation as a compliant candidate NOT recommended; r77 stays backlog/blocked.
- `hmm_probe.py` / `fetch_panel.py` — probe implementation (Gaussian approximation of the paper's Student-t HMM; all 12 indicators via Yahoo proxies — FRED was unreachable again; see PROBE_r77.md for the proxy mapping).
- `probe_results_min36.json` / `probe_results_min24.json` — probe summaries (main + sensitivity).

## How to re-run
1. `download_r82.py` (venv: pandas/numpy/yfinance) to fetch Yahoo data into `_work/`.
2. `python3 backtest_r82.py` / `python3 backtest_r82b.py` / `python3 recheck_r82.py`.
3. Probe: `python3 fetch_panel.py && python3 hmm_probe.py` (needs hmmlearn/scikit-learn).

Paths in the code use a `_work/` prefix for the local data directory, per repo convention.
