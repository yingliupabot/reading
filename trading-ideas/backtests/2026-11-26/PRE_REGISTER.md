# PRE_REGISTER — 2026-11-26 daily digging, exploratory tests E2 + E2b

Frozen before running. Exploratory only — NOT compliance tests, NOT wins.
No 80/20 split, no bear-segment gate applied (windows lack a ≥20% bear
segment or are too short by construction).

## E2 — r31-kalshi-fedpath-regime (Kalshi implied rate-path regime, SPY/TLT)

Source: HUNT_dir2_polymarket.md §3 (hunter: direction-2 subagent).
Dedup: grep kalshi / prediction market / fed path / rate path / implied rate
in catalog_live.json (340) + lyra_live.json (21) = 0 hits. Nearest are
r18-fomc-drift (killed, calendar drift, no prediction-market prices) and
r15-fed-model (backlog, Fed Model earnings-yield gap) — no conflict.

### Signal (frozen)

- Universe: Kalshi `KXFEDDECISION` five legs for the nearest upcoming FOMC
  meeting (smallest meeting close date strictly after the decision date).
  Leg → bp weight: cut >25bp = −50, cut 25bp = −25, hold = 0,
  hike 25bp = +25, hike >25bp = +50.
- Leg-suffix mapping (frozen, verified 2026-11-26 from market titles):
  `C26`/`C>25`/`C24` = cut >25bp; `C25` = cut 25bp; `H0` = hold;
  `H25` = hike 25bp; `H26`/`H>25` = hike >25bp.
  (`FEDDECISION-23DEC-C24` title reads "Cut rates by >25bps" — a ticker
  typo, not a distinct strike.)
- Missing-leg rule: a leg that does not exist for a meeting gets P = 0
  (only case in-window: FEDDECISION-24JUN has no H26 leg).
- Duplicate rule: `FEDDECISION-24JAN` (close 2024-01-26) is a duplicate
  mis-listing of the Jan 2024 meeting; excluded. Use `FEDDECISION-24JAN31`
  (close 2024-01-31).
- May-2023 exclusion: `FEDDECISION-23MAY` has 6 non-standard legs
  (C25/H0/H25/H50/TC25/TH50, TC25/TH50 semantics unverifiable), so the
  first decision is 2023-05-31 (nearest meeting Jun 2023, clean 5 legs).
  No decision uses the May 2023 meeting.
- Price at decision date D: for each leg, last daily candle with
  end_period_ts ≤ (D + 1 day) 04:00 UTC (Kalshi daily candles end 04:00 UTC,
  i.e. the candle covering trading day D). Price = traded close if present
  (`price.close` / `price.close_dollars`), else YES bid/ask mid
  ((yes_bid.close + yes_ask.close) / 2). Data source per leg recorded
  (live vs historical endpoint).
- E(D) = (−50·P(C26) −25·P(C25) +0·P(H0) +25·P(H25) +50·P(H26)) / ΣP,
  in bp. Leg prices used as-is, then normalized by their sum (sums observed
  ≈ 0.9995, renormalization is cosmetic).

### Rule (frozen)

- Decision: last trading day of each month, May 2023 → Oct 2026
  (42 decisions; Nov 2026 month-end has not occurred).
- E ≥ +12.5bp → next month 100% TLT; E ≤ −12.5bp → next month 100% SPY;
  between → hold previous month's position (no trade).
- Execution: trade at decision-date close; new position earns returns from
  the next trading day. Cost 5bps on the first trading day of a new
  position, only when the position actually switches.
- Initial position: SPY from 2023-05-01 (first trading day of window).
- Sensitivity (reported alongside, fixed before running): thresholds
  0bp / ±25bp; allocation variant 50% SPY + 50% TLT instead of 100% TLT
  at the ±12.5bp thresholds.
- Window: 2023-05-01 → last Yahoo trading day ≤ 2026-11-26 (~913 trading
  days). Data: SPY + TLT Yahoo adjusted closes (pulled 2026-11-26).

### Known limits (stated before running)

- ~3.6y window, far below the 10y daily minimum; no SPY close drawdown
  ≥20% in window (max −18.8%, 2025-04), so NO bear segment can be tested.
- Expected switches 2–4, far below 100 trades. Effective gate over this
  window would be max(0.6, SPY Sharpe + 0.5) ≈ 1.592 and is NOT applied.
- Threshold ±12.5bp was chosen AFTER observing the 2026-09→11 hike
  repricing; it is frozen here and must not be re-tuned after seeing
  results. The test can only answer whether hawkish repricing leads or
  coincides with equity weakness in this one episode, and whether the rule
  behaved consistently across the 2024–25 easing regime and the 2026
  repricing. It CANNOT answer whether Sharpe beats SPY or whether the
  threshold generalizes.
- Early-2023 candles are mostly bid/ask mids (thin markets); flagged in
  results, not excluded.

### Metrics reported

- Daily Sharpe rf=0 (√252) strategy / SPY / TLT; monthly Sharpe (√12);
  cumulative returns; max drawdown; switches; months (trading days) in TLT;
  E at each month-end; April-2025 drawdown strategy vs SPY; threshold
  sensitivity (0bp / ±25bp); 50/50 variant.

## E2b — r32-polymarket-recession-regime-2026 (E1 rule, 2026 contract)

Source: HUNT_dir2_polymarket.md §3. Dedup: only r29 is a recession-
probability rule (2025 contract); E2b is a different contract/year, no
conflict.

### Rule (frozen; identical to E1/r29 except contract and window)

- Signal: P = last Polymarket YES price of "US recession by end of 2026?"
  (market 609655, CLOB token id, `hist_rec2026_yes.json`, 767 points,
  2025-09-30→2026-11-26, ~12h resolution) at or before 23:59:59 UTC on
  the decision date. P_daily(date) = last point with t <= date 23:59:59 UTC.
- Decision: last trading day of each month, Jan–Oct 2026 (10 decisions;
  Nov 2026 month-end has not occurred). If P_daily >= 30% → hold 100%
  TLT for the following month; else 100% SPY.
- Execution: trade at decision-date close; new position earns returns from
  the next trading day. Cost 5bps on first trading day of new position,
  only when the position switches. Initial position SPY from 2026-01-02.
- Sensitivity: same mechanics at thresholds 25% and 50%.
- Baseline: SPY buy-and-hold, same window. Also report TLT buy-and-hold.
- Window: 2026-01-02 → last Yahoo trading day ≤ 2026-11-26 (~230 trading
  days). Data: SPY + TLT Yahoo adjusted closes (pulled 2026-11-26).

### Known limits (stated before running)

- 11-month window; 10 decisions; no ≥20% bear segment; trades ≪100.
  Exploratory only. The 2026 contract is a DIFFERENT question from the
  2025 contract (2025 contract closed at p≈0.0015 on 2026-01-01 while the
  2026 contract was ~0.27) — the two series must NOT be spliced; E2b is
  computed standalone from 2026-01.
- Interpretation: this tests the same 30% rule in a "false alarm" year
  (P fell 0.44 → 0.027 with no recession) — the cost of whipsaw/false
  positives that E1 (2025) could not show. It cannot validate the rule.

### Metrics reported

Same as E1: daily/monthly Sharpe, cumulative, maxDD, switches, months in
TLT, P at each month-end, threshold sensitivity (25%/50%).

## Catalog treatment

- New entries r31-kalshi-fedpath-regime and r32-polymarket-recession-
  regime-2026: status backlog, verdict blocked, notes carry the exploratory
  numbers + sample gaps. No win, no compliance.
- r30-congress-disclosure-copy: notes-only update — evidence base grows
  from five to seven independent studies (add DataDrivenInvestor 2026-11-16
  and TradeInContext 2026-11-14, both negative), plus data-precision
  correction (CapitolAlpha snapshot trade dates actually span 2015–2026
  incl. garbage dates; transaction_year==2026 is 607 rows not 279; usable
  cleaned window remains 2020–2025). Status killed / verdict fail unchanged.
- r23-putcall-fear: notes-only update — Sugra free tier ($0, 50 req/day,
  all endpoints, no credit card) can extend the PCR series 2019-10→2026
  with a registered key (6 requests for all six families); NOT registered
  this round (registration decision is the user's); r23 stays blocked —
  arithmetic (Sharpe ≈0.68) and trade count (61 <100) are dead regardless.
