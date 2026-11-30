# PRE_REGISTER — 2026-11-22 daily digging (r26 option-hedge round)

Frozen before any backtest runs. User-approved test order (2026-11-21 evening,
order file `hidden_files/2026-11-22-option-hedge-order.md`): 13 items, stop at
first compliant. Backlog otherwise untouched (45 other backlog entries remain
structurally blocked; Dogs still awaits user's Tiingo/EODHD/leave-it decision).

## §0. Test list (in order)

1. r25-collar-cll — CLL (backlog, unblocked by CBOE CDN)
2. r26-bxmd — BXMD (30-delta BuyWrite)
3. r26-bxmc — BXMC (VIX-gated Conditional BuyWrite)
4. r26-putvm — PUTVM (vol-managed PutWrite)
5. r26-vrp-trend-put — VRP-timed PUT + 200DMA trend blend (A12, §4)
6. r26-wput — WPUT (weekly PutWrite)
7. r26-puty — PUTY (2% OTM PutWrite)
8. r26-cmbo — CMBO (Covered Combo)
9. r26-cllz — CLLZ (zero-cost put spread collar)
10. r26-vixgated-pput — VIX-gated PPUT (A11, §3)
11. r26-cndr — CNDR (Iron Condor)
12. r26-bfly — BFLY (Iron Butterfly)
13. r26-pput — PPUT (5% protective put)

## §1. Data (all pulled 2026-11-22 ~03:45 PST, before any test)

- CBOE CDN `https://cdn.cboe.com/api/global/us_indices/daily_prices/<T>_History.csv`
  (curl -L, daily total-return levels). Verified first/last rows + line counts:
  CLL 4,549 lines 2008-08-26→2026-11-20 (tail 1,886.11, matches Investvio
  ^CLL close 1,886.11); BXMD 10,180 lines 1986-06-20→2026-11-20; BXMC 9,266
  1990-01-31→2026-11-20; PUTVM 9,275 1990-01-19→2026-11-20; PUT 5,012
  1991-03-04→2026-11-20; WPUT 5,234 2006-01-31→2026-11-20; PUTY 10,176
  1986-06-30→2026-11-20; CMBO 10,174 1986-06-30→2026-11-20; CLLZ 10,180
  1986-06-20→2026-11-20; PPUT 10,174 1986-06-30→2026-11-20; CNDR 10,180
  1986-06-20→2026-11-20; BFLY 10,180 1986-06-20→2026-11-20.
- SPY baseline: local `SPY_daily.csv` (Yahoo adjusted close),
  2006-01-03→2026-11-20, 5,255 rows.
- VIX: CBOE `VIX_History.csv`, 9,322 lines, 1990-01-02→2026-11-20
  (close 2026-11-20 = 35.89, matches Friday's reported close). Yahoo v8
  ^VIX returned 429 Too Many Requests — not used.
- T-bill leg (A12 only): local `BIL_daily.csv`.
- No CBOE file may be used before this verification; all 12 verified.

## §2. Common method — pure CBOE indices (items 1–4, 6–9, 11–13)

- Monthly gross returns from month-end index levels (last trading day).
- Cost: 5bps per roll. Monthly indices: 0.0005 deducted on the last trading
  day of each month (daily net series = daily gross − 0.0005 on roll days;
  monthly net = compounding of daily net within the month). WPUT rolls
  weekly: 0.0005 deducted each Friday (last trading day of the week).
  Stated drag: monthly indices 12 × 5bps = 0.6%/yr; WPUT ~52 × 5bps = 2.6%/yr.
- Window: 2006-01→2026-11 (251 months). CLL starts 2008-08 (first full
  month; 220 months). WPUT starts 2006-01 (251 months). 2006 cap respected
  (no pre-2006 data used even where the index starts 1986).
- Split: first 80% / last 20% by month count, rule-fixed before running
  (251 mo → screen 2006-01..2022-08, holdout 2022-09..2026-11, 51 mo;
  CLL 220 mo → screen 2008-08..2023-03, holdout 2023-04..2026-11, 44 mo).
- Baseline: contemporaneous SPY buy-and-hold monthly returns, same window.
- Gates via `lib.report`: screen Sharpe ≥ max(0.6, SPY screen Sharpe + 0.5);
  holdout Sharpe ≥ max(0.6, SPY holdout Sharpe + 0.5); bear-segment daily
  Sharpe (√252) ≥ SPY bear Sharpe; legs = months ≥ 100.
- Compliant = screen pass + holdout pass + bear pass + legs ≥ 100.
  Full-window numbers reported only, never a pass criterion.

## §3. A11 — VIX-gated PPUT (r26-vixgated-pput, synthesized, pre-registered as such)

- Roll = 3rd Friday of each month. Gate: VIX close on the roll date ≤ 20 →
  hold the PPUT leg that month; VIX > 20 → hold unhedged SPY that month.
  (If the 3rd Friday is a holiday, use the last trading day on/before it.)
- Monthly return = PPUT monthly net return in gated months, SPY monthly
  return otherwise. Daily series spliced the same way for the bear segment.
- Cost: 5bps in each PPUT month (its roll) + 5bps in any month where the
  position switches vs the prior month. SPY months: no cost.
- Window/split/gates identical to §2 (2006-01→2026-11, 251 mo).

### §3a. Timing amendment (added before running A11, no look-ahead)

- The put covering calendar month M is bought at the 3rd-Friday roll of
  month M−1 (it expires mid-M). Gating month M on VIX at month M's own
  3rd Friday would use mid-month information to classify the whole of
  month M's return (look-ahead on the first half of M). Therefore month M's
  gate uses VIX at the 3rd-Friday roll of month M−1, decided before month M
  starts. The first gated month is 2006-02 (roll 2006-01-19); 2006-01 is
  held as SPY (no prior roll), so the A11 window is 2006-01→2026-11 with
  2006-01 forced SPY. Disclosed in the entry notes.

## §4. A12 — VRP-timed PUT + 200DMA trend blend (r26-vrp-trend-put)

- Signal (computed at month-end, data through T−1 = 1-day lag):
  spread = VIX close − 21-day realized vol of SPY
  (realized vol = std of daily SPY returns over 21 trading days × √252 × 100,
  in VIX percentage points).
- PUT weight = expanding percentile rank of the spread (rank of the current
  spread among all spreads observed from 2006-01 to the signal date).
- Remainder: long SPY if SPY close above its 200-day MA at the signal date,
  else BIL (T-bill proxy).
- Monthly rebalance; weights apply to the following month's returns.
- Cost: 0.0005 × Σ|w − w_prev| across the three sleeves (PUT/SPY/BIL)
  at each monthly rebalance (catalog standard turnover cost).
- PUT sleeve returns = CBOE PUT index monthly returns; SPY sleeve = SPY
  monthly returns; BIL sleeve = BIL monthly returns.
- Window/split/gates identical to §2, except the window start (§4a).

### §4a. Window amendment (added before running A12; burn-in)

- The 200DMA needs 200 trading days of SPY before the first signal.
  SPY data starts 2006-01-03, so the first 200DMA is valid ~2006-10-16 —
  after the 2006-09 month-end signal date (T−1 lag). The first computable
  signal is therefore at the 2006-10 month-end and the first held month is
  2006-11. A12 window is 2006-11→2026-11 (241 months, still ≥ 15y monthly,
  legs 241). Split 80/20 by count: k = 192, screen 2006-11..2022-10, holdout
  2022-11..2026-11 (49 months). The spread percentile history starts at the
  first computable spread (2006-02) and expands from there.
- Source caveat (pre-registered): author's claimed combined Sharpe 0.90
  (2008–2026) is a single Substack backtest, ambiguous on net-of-costs;
  this test is an independent replication, net of the cost rule above.

## §5. Verdicts, rescue, recheck

- Each killed entry's notes: which gate failed, gate gap, mechanism diagnosis.
- Rescue (one attempt per killed, only where a diagnosis points at a fix):
  pure published indices have no tunable mechanism — a failed pure index is
  abandoned with the reason "index rules are fixed; any fix (e.g. blending
  with SPY, changing the gate) is a different synthetic strategy, not a rescue
  of this index". Synthesized items (A11, A12) may be rescued once if the
  diagnosis points at a specific parameter (e.g. VIX threshold, percentile
  definition) — new entry, full process.
- Independent recheck: random pick (seed 20261122) of one tested item;
  fresh script, no lib import; tolerance 0.002 on all reported numbers.
- Catalog diff: 12 new r26-* entries + r25-collar-cll status update;
  produced as `catalog_post.json`, published via the yingliupabot web route
  by parent (this round does not push directly).
