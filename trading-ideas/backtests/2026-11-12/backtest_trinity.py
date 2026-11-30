"""r16-trinity: Trinity As Published (Faber 2016, BestFolio no-tilt version).
Pre-registered in PRE_REGISTER.md. 50% fixed GAA weights (reset each December),
50% tactical: monthly score = mean of 1/3/6/12m returns, top 5, each 10% of the
total portfolio if price > 10m MA else that 10% in BIL. Commodities = DBC.
Month-end signal, next trading day close execution. Textbook execution: holdings
earn from the trading day after the execution day; cost on the execution day.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    """First trading day strictly after date d (clamped to last available day)."""
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]


FUNDS = ["SPY", "EFA", "EEM", "LQD", "TLT", "BWX", "TIP", "DBC", "GLD", "VNQ"]
GAA = {"SPY": 0.18, "EFA": 0.135, "EEM": 0.045, "LQD": 0.198, "TLT": 0.135,
       "BWX": 0.144, "TIP": 0.018, "DBC": 0.05, "GLD": 0.05, "VNQ": 0.045}

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS + ["BIL"]}
spy_px = px["SPY"]

me = {t: s.resample("M").last() for t, s in px.items()}

def score(t, m):
    return float(np.mean([me[t].loc[m] / me[t].shift(n).loc[m] - 1 for n in [1, 3, 6, 12]]))

def above_ma10(t, m):
    return float(me[t].loc[m]) > float(me[t].loc[:m].iloc[-10:].mean())

months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2008-10-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    w = {f: 0.5 * g for f, g in GAA.items()}
    top5 = sorted(FUNDS, key=lambda f: score(f, m), reverse=True)[:5]
    for f in top5:
        if above_ma10(f, m):
            w[f] = w.get(f, 0.0) + 0.10
        else:
            w["BIL"] = w.get("BIL", 0.0) + 0.10
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades:", trades)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {}
dec_sorted = sorted(holdings)
for i, m in enumerate(dec_sorted):
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(spy_px.index, m)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_m = dec_sorted[i + 1] if i + 1 < len(dec_sorted) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_m)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev_w = w
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r16-trinity", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2008-11->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_trinity.json", "w"), indent=2, ensure_ascii=False)
