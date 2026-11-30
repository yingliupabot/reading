"""Independent recheck of r22-spinoff-csd (random draw, seed 20261118).
Does NOT import lib or edgar_common. Recomputes from raw CSD_daily.csv and
SPY_daily.csv: monthly returns, 80/20 split by observation count, gates
(max(0.6, SPY Sharpe + 0.5)), bear segment (SPY drawdown >= 20% days,
daily returns, sqrt(252)), full-window Sharpe / cumulative / max drawdown.
16 items compared to results_spinoff_csd.json, tolerance 5e-4 (legs exact).
"""
import pandas as pd, numpy as np, json

csd = pd.read_csv("CSD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

strat_daily = csd.pct_change(fill_method=None).loc["2007-01-03":].dropna()
strat_daily.iloc[0] -= 0.0005  # one-time entry cost
spy_daily = spy.pct_change(fill_method=None).loc[strat_daily.index]

def sharpe(r, freq):
    r = pd.Series(r).dropna()
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def maxdd(r):
    r = pd.Series(r).dropna()
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())

def monthly(s):
    return s.resample("M").apply(lambda x: (1 + x).prod() - 1)

sm = monthly(strat_daily)
bm = monthly(spy_daily)
common = sm.index.intersection(bm.index)
sm, bm = sm.loc[common], bm.loc[common]

def split80(s):
    s = pd.Series(s).dropna()
    k = int(len(s) * 0.8)
    return s.iloc[:k], s.iloc[k:]

s_scr, s_hold = split80(sm)
b_scr, b_hold = split80(bm)

# bear segment: SPY drawdown >= 20% days (close-based)
dd = spy / spy.cummax() - 1
bear_days = dd[dd <= -0.20].index.intersection(strat_daily.index)
s_bear = strat_daily.loc[bear_days]
b_bear = spy_daily.loc[bear_days]

mine = {
    "legs": len(sm),
    "screen_strat_sharpe": sharpe(s_scr, 12),
    "screen_spy_sharpe": sharpe(b_scr, 12),
    "screen_gate": max(0.6, sharpe(b_scr, 12) + 0.5),
    "holdout_strat_sharpe": sharpe(s_hold, 12),
    "holdout_spy_sharpe": sharpe(b_hold, 12),
    "holdout_gate": max(0.6, sharpe(b_hold, 12) + 0.5),
    "bear_n_days": int(len(bear_days)),
    "bear_strat_sharpe": sharpe(s_bear, 252),
    "bear_spy_sharpe": sharpe(b_bear, 252),
    "full_strat_sharpe": sharpe(sm, 12),
    "full_spy_sharpe": sharpe(bm, 12),
    "strat_cum": cumret(sm),
    "spy_cum": cumret(bm),
    "strat_maxdd": maxdd(sm),
    "spy_maxdd": maxdd(bm),
}

orig = json.load(open("results_spinoff_csd.json"))
theirs = {
    "legs": orig["legs"],
    "screen_strat_sharpe": orig["screen"]["strat_sharpe"],
    "screen_spy_sharpe": orig["screen"]["spy_sharpe"],
    "screen_gate": orig["screen"]["gate"],
    "holdout_strat_sharpe": orig["holdout"]["strat_sharpe"],
    "holdout_spy_sharpe": orig["holdout"]["spy_sharpe"],
    "holdout_gate": orig["holdout"]["gate"],
    "bear_n_days": orig["bear"]["n_days"],
    "bear_strat_sharpe": orig["bear"]["strat_sharpe"],
    "bear_spy_sharpe": orig["bear"]["spy_sharpe"],
    "full_strat_sharpe": orig["full"]["strat_sharpe"],
    "full_spy_sharpe": orig["full"]["spy_sharpe"],
    "strat_cum": orig["full"]["strat_cum"],
    "spy_cum": orig["full"]["spy_cum"],
    "strat_maxdd": orig["full"]["strat_maxdd"],
    "spy_maxdd": orig["full"]["spy_maxdd"],
}

n_ok = 0
for k in mine:
    a, b = mine[k], theirs[k]
    ok = (a == b) if k in ("legs", "bear_n_days") else (a is not None and b is not None and abs(a - b) <= 5e-4)
    n_ok += int(ok)
    print(f"{k:24s} mine={a!r:>22} theirs={b!r:>22} {'OK' if ok else 'MISMATCH'}")
print(f"RESULT: {n_ok}/16 match")
json.dump({"mine": mine, "theirs": theirs, "n_match": n_ok},
          open("recheck_spinoff_csd.json", "w"), indent=2)
