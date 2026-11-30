"""r19-fundamental-index: Arnott, Hsu & Moore (2005) RAFI, single-year
simplified version (pre-registered deviation: original uses 5y averages;
XBRL from 2009 makes 5y push first rebalance to 2014, below the 15y floor).
S&P 500; weights = equal-weighted composite of 4 fundamentals (sales rev,
operating cash flow cfo, book value equity, dividends div), each normalized
by its cross-sectional sum, negatives clipped to 0; any of the 4 missing ->
excluded. June last trading day rebalance, hold 12m, long-only.
Custom weighted daily builder (same execution/cost conventions as build_daily).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy, TDAYS,
                          DRET, next_td, SPY_PX)
from lib import report, monthly_returns, sharpe, cumret, maxdd

def build_weighted(holdings):
    """holdings: list of (rebalance_date, {ticker: weight}). Same execution
    and cost conventions as edgar_common.build_daily. Returns (daily, legs)."""
    strat_daily = pd.Series(index=TDAYS, dtype=float)
    cost_day, legs = {}, 0
    prev_w = {}
    execs = [(next_td(TDAYS, rdate), w) for rdate, w in holdings]
    for i, (exec_day, w) in enumerate(execs):
        for k in set(prev_w) | set(w):
            if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
                legs += 1
        turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
        cost_day[exec_day] = turnover * 0.0005
        nxt_exec = execs[i + 1][0] if i + 1 < len(execs) else next_td(TDAYS, pd.Timestamp("2026-11-30"))
        days = TDAYS[(TDAYS > exec_day) & (TDAYS <= nxt_exec)]
        if len(days) == 0 or not w:
            prev_w = w
            continue
        r = DRET.loc[days, list(w.keys())]
        strat_daily.loc[days] = (r * pd.Series(w)).sum(axis=1, skipna=True)
        prev_w = w
    strat_daily = strat_daily.dropna()
    for d, c in cost_day.items():
        if d in strat_daily.index:
            strat_daily.loc[d] -= c
    return strat_daily, legs

holdings, cohort = [], []
for y in range(2009, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None:
            continue
        vals = [df.at[fy, c] for c in ("rev", "cfo", "equity", "div")]
        if any(pd.isna(v) for v in vals):
            continue
        rows.append((t, [max(0.0, float(v)) for v in vals]))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    arr = np.array([r[1] for r in rows], dtype=float)
    sums = arr.sum(axis=0)
    if (sums <= 0).any():
        print(y, "zero-sum component, skip")
        continue
    norm = arr / sums
    comp = norm.mean(axis=1)
    tot = comp.sum()
    w = {t: float(c / tot) for (t, _), c in zip(rows, comp) if c > 0}
    holdings.append((R, w))
    cohort.append((y, len(rows), len(w), round(max(w.values()), 4)))
print("rebalances:", len(holdings))
print("cohort (year, universe, holdings, max weight):", cohort)

strat_daily, legs = build_weighted(holdings)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
spy_daily = SPY_PX.pct_change()
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_daily.loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
out = report("r19-fundamental-index", strat_daily, strat_m.loc[common], 12, SPY_PX, spy_m.loc[common], legs, "2009-06->2026-11")
out["cohort"] = cohort
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_fundamental_index.json", "w"), indent=2, ensure_ascii=False)
