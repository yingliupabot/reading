# PRE_REGISTER — 2026-11-23 daily digging (r27 option-hedge follow-ups)

Frozen before any backtest runs. User-approved test order (2026-11-22 17:40 PT,
order file `hidden_files/2026-11-23-option-hedge-order.md`): 4 items, stop at
first compliant. Backlog otherwise untouched (45 other backlog entries remain
structurally blocked; Dogs still awaits user's Tiingo/EODHD/leave-it decision).

## §0. Test list (in order)

1. r27-cald — CALD (Cboe Validus S&P 500 Dynamic Call BuyWrite)
2. r27-putd — PUTD (Cboe Validus S&P 500 Dynamic PutWrite)
3. r27-pput3m — PPUT3M (Cboe S&P 500 Tail Risk Index)
4. r27-vpd — VPD (Cboe VIX Premium Strategy Index)
5. r27-bxm — BXM (Cboe S&P 500 BuyWrite, ATM call) — added after §0 items:
   last three untested standalone CBOE indices from the 11-21 hunt table
   (CANDIDATES.md §0); dedup checked against catalog + lyra-killed
   (no standalone BXM/BXY/PUT entry; `putwrite-replacement` tested a 75%
   SPY + 25% PUT blend, `putwrite-event-windows` tested event-window
   drawdown claims — neither is a standalone full-window gate test of PUT).
6. r27-bxy — BXY (Cboe S&P 500 2% OTM BuyWrite)
7. r27-put — PUT (Cboe S&P 500 PutWrite, ATM monthly)

## §1. Data (all pulled 2026-11-23 ~03:45 PST, before any test)

- CBOE CDN `https://cdn.cboe.com/api/global/us_indices/daily_prices/<T>_History.csv`
  (curl -L, daily total-return levels). Verified first/last rows + row counts,
  identical to the 2026-11-22 verification:
  CALD 5,255 rows 2006-01-03→2026-11-20 (tail 793.32);
  PUTD 5,255 rows 2006-01-03→2026-11-20 (tail 620.03);
  PPUT3M 5,705 rows 2004-03-19→2026-11-20 (tail 595.05, matches Investvio
  ^PPUT3M close 595.05);
  VPD 4,778 rows 2007-11-16→2026-11-20 (tail 947.88).
- SPY baseline: local `SPY_daily.csv` (Yahoo adjusted close),
  2006-01-03→2026-11-20, 5,255 rows (copied from the 11-22 round; last
  trading day is Fri 2026-11-20, market not yet open Mon 2026-11-23).
- No CBOE file may be used before this verification; all 4 verified.
- Continuation items (§0 items 5–7), pulled 2026-11-23 ~04:05 PST, before
  their tests: BXM 6,205 rows 2002-03-22→2026-11-20 (tail 2,340.21);
  BXY 9,687 rows 1988-06-01→2026-11-20 (tail 4,003.52);
  PUT 5,011 rows 1991-03-04→2026-11-20 (tail 3,443.13). All match the
  11-21 hunt table (PUT 5,011 data rows = 5,012 lines incl. header).

## §2. Rules (sources in `2026-11-22-option-hedge-followups.md` §2)

- CALD: long SPX total return + short 1-month SPX calls; strikes a function
  of front-month 25-delta call IV (low vol → closer to ATM, high vol → up to
  116.5% of spot); total short-call notional capped at 20% of equity
  exposure; 5 roll dates/month (standard expiry + preceding 4 business days),
  1/5 of notional per roll date. Source: CBOE methodology PDF + explainer +
  factsheet (Oct 31, 2026; Sharpe 0.85 vs T-bill — NOT the catalog gate).
- PUTD: short 1-month SPX puts over a T-bill account; strikes a function of
  front-month 25-delta call IV (low vol → closer to ATM, high vol → deeper
  ITM); 5 trades/month (same 5-day rolling structure). Source: SEC prospectus
  summary + CBOE explainer.
- PPUT3M: long S&P 500 stocks + quarterly ~10% OTM SPX puts, ~3-month
  expiry, rolled each quarter. Rule CONFIRMED from primary sources this
  round (not only the Copio summary): SEC Global X XTR prospectus
  (Mar 1, 2025) — quarterly puts "generally at 10% below the prevailing
  market price", strike closest to but greater than 10% below; Global X
  index methodology summary — puts "deemed purchased on the third Friday of
  a quarter", held to the open of the third Friday in the next quarter,
  strike = closest listed strike ≥ 90% of SPX value before 11:00am ET.
  Roll day = 3rd Friday of Mar/Jun/Sep/Dec.
- VPD: short 1-month VIX futures over a T-bill account, held to expiry then
  re-sold; sizing preserves 75% of portfolio value if VIX futures rise 25
  points. No SPX position. Source: CBOE methodology PDF + 2007 whitepaper.
  Do NOT test VPN (capped version) as a substitute.
- BXM: long SPX total return + sell ATM SPX call each month (roll 3rd
  Friday), hold to expiry. Source: CBOE BuyWrite methodology; Callan 2006
  (1988–2006: 11.77% vs 11.67% CAGR at vol 9.29 vs 13.89); MDPI 2024 argues
  the edge faded post-2008. Monthly roll, 12 events/yr.
- BXY: long SPX + sell 2% OTM SPX call each month. Source: CBOE strategy
  benchmark list; Jul 2015 ten-index launch. Monthly roll, 12 events/yr.
- PUT: T-bill collateral + sell cash-secured ATM SPX put each month (roll
  3rd Friday), hold to expiry. Source: CBOE PutWrite methodology. Monthly
  roll, 12 events/yr. Distinct from killed `putwrite-replacement` (blend)
  and `putwrite-event-windows` (event-window claims) — standalone index
  under the current gates, never tested as such.
- Caveats (in notes): CALD/PUTD indices launched ~2022; 2006–2022 history is
  backfilled under the launch methodology — backtest, not live, for
  pre-launch years. Same backfill caveat applies to PPUT3M/VPD early history
  where applicable (PPUT3M series starts 2004-03, VPD 2007-11).

## §3. Common method — pure CBOE indices

- Monthly gross returns from month-end index levels (last trading day).
- Cost: 5bps per roll EVENT, deducted on the roll day in the daily series
  (daily net = daily gross − 0.0005 on roll days; monthly net = compounding
  of daily net within the month). Roll-day counts, stated explicitly:
  - CALD / PUTD: 5 roll days/month = standard expiry (3rd Friday of the
    month, or last trading day on/before it if a holiday) + the 4 preceding
    trading days. 60 roll events/yr.
  - PPUT3M: 1 roll day/quarter = 3rd Friday of Mar/Jun/Sep/Dec (last trading
    day on/before if a holiday). 4 roll events/yr.
  - VPD: monthly roll, last trading day of the month (same convention as
    the r26 monthly indices). 12 roll events/yr.
  - BXM / BXY / PUT: monthly roll, last trading day of the month. 12 roll
    events/yr. Uses the FIXED last-trading-day helper (§3a): 229 roll
    events expected for VPD, 251 for each of BXM/BXY/PUT (2006-01→2026-11).
- Window: 2006-01→2026-11 (251 months) for CALD/PUTD/PPUT3M (PPUT3M capped
  at 2006-01 despite series starting 2004-03); VPD 2007-11→2026-11
  (229 months). 2006 cap respected.
- Split: first 80% / last 20% by month count, rule-fixed before running
  (251 mo → screen 2006-01..2022-08, holdout 2022-09..2026-11, 51 mo;
  VPD 229 mo → k=183, screen 2007-11..2023-01, holdout 2023-02..2026-11, 46 mo).
- Baseline: contemporaneous SPY buy-and-hold monthly returns, same window.
- Gates via `lib.report`: screen Sharpe ≥ max(0.6, SPY screen Sharpe + 0.5);
  holdout Sharpe ≥ max(0.6, SPY holdout Sharpe + 0.5); bear-segment daily
  Sharpe (√252) ≥ SPY bear Sharpe; legs = months ≥ 100.
- Compliant = screen pass + holdout pass + bear pass + legs ≥ 100.
  Full-window numbers reported only, never a pass criterion.

## §3a. Amendment (recorded before the PPUT3M/VPD runs; CALD/PUTD unaffected)

- `expiry_day` returned an error when the 3rd Friday of a month precedes the
  first return date (PPUT3M, Mar 2004: series starts 2004-03-19, first return
  2004-03-22, 3rd Friday is 2004-03-19). Fixed to skip such months (no roll
  day inside the data range). CALD/PUTD series start 2006-01-03 with first
  expiry 2006-01-20 in range, so their roll sets are unchanged (1,255 events
  each); the rerun must reproduce their numbers exactly — verified below.
- `roll_days_monthly` (VPD): `resample('M').last().index` returns calendar
  month-ends, which fall on weekends/holidays ~30% of the time and silently
  drop those rolls on intersection with trading days (first VPD run showed
  only 160 roll events for 229 months). Fixed to take the last observed
  trading day per month. Same bug existed in the r26 `month_ends` helper
  (there ~69 of 251 monthly 5bps deductions were missed, ~0.01 Sharpe,
  verdicts unaffected — noted here, not re-run; the 11-22 verdicts stand).

## §3b. Amendment — PUT data caveat (recorded before the PUT re-run)

- The CBOE PUT file is NOT complete daily history before 2007: scattered
  points only (1991-03-04, 1991-08-07, 1994-09-27, …), zero rows in
  2005 and 2006, max gap 1,159 days; complete daily only from 2007-01-03.
  The first PUT run (window 2006-01→2026-11) silently fabricated 0%
  monthly returns for the 12 empty 2006 months (resample prod of an empty
  bin = 1.0) and treated multi-year jumps as single-day returns — those
  PUT numbers are VOID, not reported.
- Fix: PUT window moves to 2007-01→2026-11 (239 months, still ≥15y monthly,
  ≥100 legs); daily series restricted to 2007-01-03+; guard added asserting
  every window month has data and no NaN monthly return. BXM/BXY first-run
  numbers stand (complete daily from 2002/1988; all 251 window months real)
  — the re-run must reproduce them exactly; only their printed roll counts
  change (window counts 251, not full-series 297/462).
- Downstream disclosure: the published 11-22 A12 blend (r26-vrp-trend-put)
  used the same PUT file with the same resample pattern — its PUT sleeve
  carries 2 fabricated 0% months (2006-11, 2006-12) out of 241. Estimated
  Sharpe effect ~0.005; gaps were 0.340 (screen) / 0.500 (holdout), so the
  killed verdict is unaffected. Its bear segment is unaffected (daily
  series drops the missing days; all bear days are 2008+ where PUT is
  complete). Disclosed in this round's brief for the user to decide whether
  to re-run A12 from 2007-01; NOT silently re-run here (window change
  post-hoc needs user call).

- Each killed entry's notes: which gate failed, gate gap, mechanism diagnosis.
- Rescue (one attempt per killed, only where a diagnosis points at a fix):
  pure published indices have no tunable mechanism — a failed pure index is
  abandoned with the reason "index rules are fixed; any fix is a different
  synthetic strategy, not a rescue of this index".
- Independent recheck: random pick (seed 20261123) of one tested item;
  fresh script, no lib import; tolerance 0.002 on all reported numbers.
- Catalog diff: 4 new r27-* entries; produced as `catalog_post.json`,
  published via the yingliupabot web route by parent (this round does not
  push directly).
