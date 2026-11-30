# PRE_REGISTER — 2026-11-25 daily digging, exploratory test E1

Frozen before running. Exploratory only — NOT a compliance test, NOT a win.

## Idea

- **r29-polymarket-recession-regime** (exploratory): Polymarket "US recession
  in 2025?" YES price P as a regime switch between SPY and TLT.
- Source: HUNT_dir2_polymarket.md §候选规则 E1 (hunter: direction-2 subagent).
  Dedup: grep polymarket / prediction market / kalshi / recession probabil /
  whale / IEM in catalog_live.json (338) + lyra_live.json (21) = 0 hits.

## Rule (frozen)

- Signal: P = last Polymarket YES price of "US recession in 2025?"
  (market 516710, CLOB token id, `hist_rec25_yes.json`, 716 points,
  2025-01-08→2026-01-01, ~12h resolution) at or before 23:59:59 UTC on the
  decision date. P_daily(date) = last point with t <= date 23:59:59 UTC.
- Decision: last trading day of each month (Jan–Nov 2025). If P_daily >=
  **30%** -> hold 100% TLT for the following month; else 100% SPY.
- Execution: trade at the decision-date close; new position earns returns
  from the next trading day. Cost 5bps deducted on the first trading day of
  the new position, only when the position actually switches.
- Initial position: SPY from 2025-01-02 (first P print 2025-01-08 is 0.195
  < 30%, consistent with SPY; no decision before Jan month-end).
- Sensitivity: same mechanics at thresholds 25% and 50% (reported alongside,
  not cherry-picked after the fact).
- Baseline: SPY buy-and-hold, same window. Also report TLT buy-and-hold.

## Window / sample

- 2025-01-02 -> 2025-12-31 (250 trading days; 2025 had 11 market holidays
  incl. 2025-01-09 Carter mourning day). 12 monthly decisions,
  switches counted exactly. Data: SPY + TLT Yahoo adjusted closes pulled
  2026-11-25 (spy_2025.json / tlt_2025.json, 271 rows 2024-12-02->2025-12-31,
  no nulls; returns derived from the FULL series first, then window-sliced —
  the 11-24 lesson).
- Known limits (stated before running): ~1y sample; no SPY close drawdown
  >= 20% in window (max -18.8% on 2025-04-08), so NO bear segment can be
  tested; trade count will be single digits; effective gate over this window
  would be max(0.6, SPY Sharpe + 0.5) ≈ 1.33 and is NOT applied — this test
  cannot pass or fail the gate by construction.

## Metrics reported

- Daily Sharpe rf=0 (sqrt 252) for strategy / SPY / TLT; monthly Sharpe
  (sqrt 12) for reference; cumulative returns; max drawdown (daily equity
  curve); number of switches; months in TLT; P at each month-end; April 2025
  drawdown of strategy vs SPY (did the switch dodge the second half of
  April?); threshold sensitivity (25% / 50%).
- Interpretation guardrails (frozen): the test can only answer "what did the
  switch do in 2025's single stress event and what did it cost in missed
  upside". It CANNOT answer whether Sharpe beats SPY, whether it is robust
  across regimes, or whether the threshold is overfit (P > 30% months are
  essentially Mar–May 2025 — the threshold choice ~ picks that one event).
  P is "recession by end of 2025", a rolling within-year probability, not a
  stationary regime indicator; cross-year splicing is NOT done.

## Catalog treatment

- New entry r29-polymarket-recession-regime: status backlog, verdict blocked,
  notes carry the exploratory numbers + sample gap. No win, no compliance.
- Congress direction closes this round with a killed entry (see RUN_LOG §4):
  r30-congress-disclosure-copy, verdict fail, notes cite the five 2026-11
  independent studies + NANC live Sharpe — externally falsified, no
  in-house backtest run (stated in notes).
- r23-putcall-fear: notes-only correction (CBOE PCR CSVs free 2006-2019;
  Scheler series matches Equity PCR, not Total; Sharpe ~0.68, n=61 <100).
  Status backlog / verdict blocked unchanged.
