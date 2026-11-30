# PRE_REGISTER — r23 new-window exploratory test (2026-11-27 round)

Frozen BEFORE fetching any new-window PCR data and BEFORE running.
Exploratory only — NOT a compliance test, NOT a win. r23 stays
backlog/blocked whatever the numbers say.

## Why now

- 2026-11-27 direction-1 hunter verified (and parent independently
  spot-checked 2021-01-11 and 2024-01-02): CBOE daily statistics page
  accepts `?dt=YYYY-MM-DD`, returns that day's PCR ratios in a Next.js RSC
  payload, no key, no registration. Coverage 2019-10-07→2026-11-25
  (~1,790 trading days), incl. 2020-03 and 2022 bear. Three hunter dates
  match the 11-26 Wayback extraction exactly.
- This unblocks the recent segment of r23 (blocked 11-19 on "no free
  2006–2026 daily Total PCR history"). The 2006→2019-10-04 gap still needs
  a Sugra key (user decision pending); this test covers only 2019-10-07→.
- Rule is the one frozen 2026-11-19 (§3o), unchanged. The 11-25 note's
  caveat stands: Scheler's own n=61 (2000–2022) does NOT match the claimed
  Total>1.0 rule (Total>1.0 on ~30.9% of days); this test tests the CLAIMED
  rule on the new window, and reports the Equity variant as a sensitivity
  (the 11-25 hypothesis that Scheler's series looks like Equity PCR).

## Rule (frozen)

- Universe: SPY (Yahoo adjusted closes). Cash earns 0.
- Event day: CBOE **Total Put/Call Ratio > 1.0** (strictly greater).
- Entry: buy SPY at the **next trading day's close** after an event day.
- Hold: **30 trading days** from entry (inclusive of the entry day's
  return? No — entry at close, returns accrue from the following trading
  day; holding covers the 30 trading days after the entry close).
- Overlap: events on consecutive days extend the holding window; the
  strategy holds the UNION of all [entry, entry+30 trading days) windows.
  Position is binary: 100% SPY inside any window, 0% (cash) outside.
- Cost: **5bps on each 0→1 transition** (each new holding-window start),
  charged on the first invested day.
- Initial position: cash.

## Sensitivities (frozen, reported alongside)

- (A) Equity PCR > 1.0, identical mechanics (Scheler-series hypothesis).
- (B) Total PCR > 1.0 with **30 calendar days** instead of 30 trading days.

## Window (frozen)

- 2019-10-07 → 2026-11-25. First date is the earliest `?dt=` date with
  data; last date matches the hunter's verified coverage (11-26 is
  Thanksgiving, market closed; 11-27 not yet final).
- PCR series: one `?dt=` fetch per SPY trading day in the window
  (~1,790 requests, 1 per 2 s, checkpointed CSV, resume on failure, stop
  after 5 consecutive failures). Only the parsed ratios are kept
  (TOTAL/EQUITY/INDEX); raw HTML is discarded.
- Missing-day rule: a trading day whose page returns no ratios is recorded
  as missing (no event that day) and counted in the report; no interpolation.

## Metrics reported

- Event days (Total>1.0 and Equity>1.0), distinct holding windows,
  % of trading days invested, switches (0→1 transitions).
- Daily Sharpe rf=0 (√252), cumulative return, max drawdown: strategy vs
  SPY buy-and-hold, same window. Monthly Sharpe (√12) alongside.
- Bear-segment split: SPY drawdown ≥20% periods within the window, merged;
  strategy vs SPY Sharpe on bear days only.
- Effective compliance gate is NOT applied (window 7.1y < 10y daily
  minimum; event-driven rule). Result is exploratory only.

## Known limits (stated before running)

- Window 7.1y < 10y daily minimum; no 80/20 split, no compliance verdict.
- Total>1.0 fires on ~31% of days, so the strategy is invested most of the
  time; distinct independent trades are far fewer than event days.
- Early-schema note: 2020-03-19 page has only 13 ratio items (no
  SPX+SPXW+SPXO merged row); parser matches by ratio NAME and tolerates
  missing items.
- CBOE may rate-limit mid-fetch; the fetcher checkpoints and the report
  will state how many days were actually fetched.

## Catalog treatment

- No new entry. r23-putcall-fear: notes-only update with the new-window
  exploratory numbers + sample gaps; status backlog / verdict blocked
  unchanged. date_updated → 2026-11-27. Top-level updated → 2026-11-27.
