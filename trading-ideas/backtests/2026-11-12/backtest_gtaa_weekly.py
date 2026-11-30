"""r16-gtaa-weekly: Quantpedia Active Dual Momentum GTAA (weekly, Beluska 2026-05-22).
Pre-registered in PRE_REGISTER.md. Weekly Wed close signal, next trading day
(Thu) close execution. Two 50% sub-strategies: top-3 by 10w RoC and top-3 by
25w RoC; a failed absolute filter (RoC<=0) goes to BIL (deviation from
Quantpedia's 0% cash, per catalog cash-leg convention).
Execution convention (textbook, differs slightly from r15): holdings established
at close of execution day earn returns from the NEXT trading day; cost is
subtracted on the execution day (old holdings' return that day).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

def next_td(idx, d):
    """First trading day strictly after date d (clamped to last available day)."""
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]


FUNDS = ["SHY", "IEF", "UUP", "GLD", "USO", "SPY", "EFA", "QQQ", "EEM"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS}
bil = load("BIL")
spy_px = px["SPY"]

# Wednesday-close weekly prices
wk = {t: s.resample("W-WED").last() for t, s in px.items()}
roc10 = {t: wk[t] / wk[t].shift(10) - 1 for t in FUNDS}
roc25 = {t: wk[t] / wk[t].shift(25) - 1 for t in FUNDS}

weds = wk["SPY"].index
decisions = [w for w in weds
             if w >= pd.Timestamp("2007-08-22") and w <= pd.Timestamp("2026-11-04")
             and all(not np.isnan(roc25[t].loc[w]) for t in FUNDS)]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}
bil_ret = bil.pct_change().reindex(spy_px.index).fillna(0.0)

holdings = {}   # exec day -> weights dict
prev_w = {}
trades = 0
for w in decisions:
    top10 = sorted(FUNDS, key=lambda f: roc10[f].loc[w], reverse=True)[:3]
    top25 = sorted(FUNDS, key=lambda f: roc25[f].loc[w], reverse=True)[:3]
    wts = {"BIL": 0.0}
    for f in top10:
        wts[f] = wts.get(f, 0.0) + (1.0 / 6 if roc10[f].loc[w] > 0 else 0.0)
        if roc10[f].loc[w] <= 0:
            wts["BIL"] += 1.0 / 6
    for f in top25:
        wts[f] = wts.get(f, 0.0) + (1.0 / 6 if roc25[f].loc[w] > 0 else 0.0)
        if roc25[f].loc[w] <= 0:
            wts["BIL"] += 1.0 / 6
    wts = {k: v for k, v in wts.items() if v > 0}
    keys = set(prev_w) | set(wts)
    trades += sum(1 for k in keys if abs(wts.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    # execution day = next trading day after Wednesday
    exec_day = next_td(spy_px.index, w)
    holdings[exec_day] = wts
    prev_w = wts
print("trades:", trades)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
exec_days = sorted(holdings)
for i, e in enumerate(exec_days):
    w = holdings[e]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost_day[e] = (buys + sells) * 0.0005
    nxt = exec_days[i + 1] if i + 1 < len(exec_days) else spy_px.index[-1]
    days = spy_px.index[(spy_px.index > e) & (spy_px.index <= nxt)]
    for d in days:
        strat_daily.loc[d] = sum(
            wi * (bil_ret.loc[d] if f == "BIL" else dret[f].loc[d])
            for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_w = (1 + strat_daily).resample("W-WED").prod() - 1
spy_w = (1 + spy_px.pct_change().reindex(strat_daily.index).fillna(0.0)).resample("W-WED").prod() - 1
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
print("weeks:", len(strat_w))

out = report("r16-gtaa-weekly", strat_daily, strat_w, 52, spy_px, spy_w, trades,
             "2007-08->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_gtaa_weekly.json", "w"), indent=2, ensure_ascii=False)
