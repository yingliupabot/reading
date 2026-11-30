# PRE_REGISTER — 2026-11-24 daily digging

Frozen before any backtest runs. Live catalog pulled 2026-11-24 03:43 PST from
`raw.githubusercontent.com/yingliupabot/reading/main/trading-ideas/ideas/catalog.json`:
**338 entries — 280 killed / 46 backlog / 12 published**, `updated 2026-11-23`.
No new commits since the 11-23 round (PR #29, a27d569) — pull-check clean.

## §0. Round plan (in order)

1. **Backlog triage**: all 46 backlog entries carry documented structural blocks
   (see catalog notes). No entry is testable as-is. Cheap re-probes this round:
   - r25-ism-pmi-rotation: FRED NAPM retry (fredgraph.csv + browser UA).
   - r23-cot-commercials: CFTC Socrata API retry (data.cftc.gov).
   - r28-customer-momentum: EDGAR customer-graph feasibility probe (NOT a test,
     NOT the build): 15-ticker XBRL sample — can a named, matchable principal
     customer be extracted from a 10-K via CustomerConcentrationRiskMember?
2. **Hunt**: subagent hunts GitHub / TradingView / papers / blogs / Reddit / X / HN
   for new candidates; dedup vs catalog + lyra-killed; rejected table recorded.
   New candidates go to backlog (un-tested) unless the graph probe or a re-probe
   unblocks a testable item first.
3. **Independent recheck**: one 11-23 item re-derived with fresh stdlib-only code,
   no lib import. Pick: **r27-put** (the item whose first run was voided for the
   sparse-data bug — highest-value recheck). Tolerance 0.002.
4. **Test order if anything unblocks**: first unblocked item in backlog order,
   stop at first compliant. Otherwise: no backtest this round; catalog diff only
   records probe outcomes + hunt additions (notes updates), no verdict changes.

## §1. r28 probe spec (frozen)

- Sample: 15 tickers — known-concentrated suppliers (SWKS, CRUS, QRVO, JBL, FLEX,
  LITE, COHR, GLW, UNFI, AVGO) + random S&P names (MSFT, JNJ, PG, XOM, WMT).
- Method: SEC company_tickers.json → CIK; data.sec.gov submissions → latest
  2024 10-K accession + primary doc; fetch .htm; regex CustomerConcentrationRiskMember
  ±400 chars, extract `prefix:SomethingMember` dimension names; narrative check
  for "X accounted for approximately N%".
- Success criterion for "graph feasible": a named member that maps to a listed
  company (or its parent) in a majority of filings that carry the tag. Anonymised
  members (CustomerA/B, MajorCustomerOne) count as NOT matchable.
- Probe outcome decides only the notes update: feasible → backlog stays, build
  scoped as a separate multi-hour job; infeasible → backlog stays with blocked
  reason recorded. The probe is not a backtest and changes no verdict.

## §2. Gates (unchanged)

- Relative: strategy Sharpe ≥同期 SPY Sharpe + 0.5; absolute: > 0.6;
  effective gate = max(0.6, SPY + 0.5). Screen (first 80%) AND holdout (last 20%)
  AND bear segment (daily, √252, ≥ SPY bear Sharpe). Costs 5bps one-way.
  Monthly ≥15y, daily ≥10y, trades ≥100. Crypto full history incl. 2022 bear.
- Window cap: earliest 2006 (user 2026-11-06).

## §3. Rescue status

- No killed item is re-tested this round (rescue attempts already recorded in
  prior rounds; CBOE family closed 11-23 with all rescues abandoned for fixed
  index rules). If the hunt proposes a rescue variant of a killed item, it is
  treated as a NEW id with full pre-registration.
