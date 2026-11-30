"""r18-crash-loser: Crash-day loser reversion (Zhang, "Hard to Fool",
arXiv:2611.06607, 2026-11-05, section 3.4).
Pre-registered in PRE_REGISTER.md. Thresholds set by this library (paper gives
conclusions only, no thresholds):
- Crash day: SPY daily return <= -3%.
- Signal: worst return decile of S&P 500 panel stocks on the crash day.
- Entry: next trading day close; hold 5 trading days (earn returns on the 5
  trading days after entry close; exit at close of the 5th day).
- Overlapping cohorts: capital split equally across active cohorts each day
  (daily rebalanced to equal cohort weights); each cohort equal-weight.
- Cash days: BIL daily return (0 before BIL inception 2007-05-30).
- Cost: 5bps one-way on traded notional; charged on the execution day (the
  day before new weights start earning), same convention as r16/r17 monthly
  engine (cost_day[exec] deducted from that day's return).
Universe: S&P 500 panel (current constituents, survivorship bias noted).
Panel is the r17 build (through 2026-11-12); cohorts that cannot complete
5 holding days before panel end are dropped.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

panel = pd.read_pickle("panel_close.pkl")
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
bil = pd.read_csv("BIL_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
idx = spy.index.intersection(panel.index)
panel = panel.loc[idx]
spy = spy.loc[idx]
spy_ret = spy.pct_change()
bil_ret = bil.pct_change().reindex(idx).fillna(0.0)
stock_ret = panel.pct_change()

crash_days = idx[spy_ret <= -0.03]
print("crash days:", len(crash_days), [str(d.date()) for d in crash_days])

# Build cohorts: for each crash day, worst-decile stocks; entry/exit trading days.
cohorts = []  # (entry_idx_pos, exit_idx_pos, members list)
pos = {d: i for i, d in enumerate(idx)}
for cd in crash_days:
    r = stock_ret.loc[cd].dropna()
    if len(r) < 100:
        continue
    k = max(1, int(len(r) * 0.10))
    members = list(r.nsmallest(k).index)
    ci = pos[cd]
    entry_pos = ci + 1  # entry close = next trading day
    exit_pos = entry_pos + 5  # exit close = entry + 5 trading days
    if exit_pos >= len(idx):
        print("dropping cohort (truncated):", cd.date())
        continue
    cohorts.append((entry_pos, exit_pos, members))
print("cohorts:", len(cohorts), "legs:", sum(len(c[2]) for c in cohorts))

n = len(idx)
# Weight matrix: holdings earning return on day d. Build per-day dicts sparsely.
# For each day, active cohorts = entry_pos < d_pos <= exit_pos.
import collections
events = collections.defaultdict(list)  # day_pos -> list of (members, +1/-1) weight deltas handled via rebuild
# Simpler: for each day, compute active cohort list; weights via dict.
strat_gross = np.zeros(n)
n_active = np.zeros(n, dtype=int)
w = {}  # ticker -> weight earning today
prev_w = {}
cost = np.zeros(n)
for d in range(n):
    active = [c for c in cohorts if c[0] < d <= c[1]]
    n_active[d] = len(active)
    if active:
        new_w = {}
        for (_, _, members) in active:
            share = (1.0 / len(active)) / len(members)
            for m in members:
                new_w[m] = new_w.get(m, 0.0) + share
        # today's gross return = sum w * stock return (NaN -> skip, renormalize by available)
        tot = 0.0
        wsum = 0.0
        for m, wi in new_w.items():
            ri = stock_ret.iloc[d].get(m, np.nan)
            if pd.notna(ri):
                tot += wi * ri
                wsum += wi
        strat_gross[d] = tot / wsum if wsum > 0 else bil_ret.iloc[d]
        # cost: weight change takes effect today; charge on previous day (execution day)
        keys = set(prev_w) | set(new_w)
        traded = sum(abs(new_w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in keys)
        if d > 0 and traded > 0:
            cost[d - 1] += traded * 0.0005
        prev_w = new_w
    else:
        strat_gross[d] = bil_ret.iloc[d]
        if prev_w:
            traded = sum(prev_w.values())  # full exit at yesterday's close
            if d > 0:
                cost[d - 1] += traded * 0.0005
            prev_w = {}

strat_daily = pd.Series(strat_gross - cost, index=idx)
# truncate leading all-cash prefix (r16 convention: series starts at first holding day)
first_hold = next(i for i in range(n) if n_active[i] > 0)
strat_daily = strat_daily.iloc[first_hold:]
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("crash days in window:", len([c for c in cohorts]))

spy_daily = spy.pct_change().loc[strat_daily.index]
strat_native = strat_daily  # daily frequency
spy_native = spy_daily
out = report("r18-crash-loser", strat_daily, strat_native, 252, spy,
             spy_native, sum(len(c[2]) for c in cohorts), "2007-03->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_crash_loser.json", "w"), indent=2, ensure_ascii=False)
