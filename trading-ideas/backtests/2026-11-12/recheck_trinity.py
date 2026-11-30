"""INDEPENDENT RECHECK of r16-trinity. Deliberately does NOT import lib.py.
Recomputes everything from the raw CSVs with hand-written math:
- month-end prices, 1/3/6/12m mean score, top-5, 10-month moving-average filter
- fixed GAA half (50% x Faber weights), tactical half 10% each, BIL fallback
- month-end signal, next trading day close execution, 5bps one-way on turnover
- Sharpe rf=0, split first 80% / last 20% by month count, bear = SPY drawdown
  >=20% days (daily Sharpe, sqrt(252)), gates max(0.6, SPY+0.5).
Compares against results_trinity.json to 3 decimals.
"""
import pandas as pd, numpy as np, json, math

FUNDS = ["SPY", "EFA", "EEM", "LQD", "TLT", "BWX", "TIP", "DBC", "GLD", "VNQ"]
GAA = {"SPY": 0.18, "EFA": 0.135, "EEM": 0.045, "LQD": 0.198, "TLT": 0.135,
       "BWX": 0.144, "TIP": 0.018, "DBC": 0.05, "GLD": 0.05, "VNQ": 0.045}

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS + ["BIL"]}
spy = px["SPY"]
me = {t: s.resample("M").last() for t, s in px.items()}

def score(t, m):
    vals = []
    for n in (1, 3, 6, 12):
        vals.append(me[t][m] / me[t].shift(n)[m] - 1)
    return sum(vals) / 4

def above_ma10(t, m):
    return me[t][m] > me[t][:m].tail(10).mean()

months = me["SPY"].index
decs = [m for m in months if m >= pd.Timestamp("2008-10-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decs))

dret = {t: s.pct_change(fill_method=None).reindex(spy.index).fillna(0.0) for t, s in px.items()}

def next_td(d):
    i = spy.index.searchsorted(d, side="right")
    return spy.index[min(i, len(spy.index) - 1)]

hold = {}
prev = {}
trades = 0
for m in decs:
    w = {f: 0.5 * g for f, g in GAA.items()}
    top5 = sorted(FUNDS, key=lambda f: score(f, m), reverse=True)[:5]
    for f in top5:
        if above_ma10(f, m):
            w[f] = w.get(f, 0.0) + 0.10
        else:
            w["BIL"] = w.get("BIL", 0.0) + 0.10
    keys = set(prev) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev.get(k, 0.0)) > 1e-9)
    hold[m] = w
    prev = w

strat = pd.Series(index=spy.index, dtype=float)
prev = {}
for i, m in enumerate(sorted(hold)):
    w = hold[m]
    keys = set(prev) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    ex = next_td(m)
    # cost applied on the execution day — but only if that day already carries a
    # return from the previous holdings (the very first execution day has no
    # prior holdings and stays out of the series, matching the main script)
    cost = (buys + sells) * 0.0005
    nxt = sorted(hold)[i + 1] if i + 1 < len(hold) else pd.Timestamp("2026-11-30")
    nxt_ex = next_td(nxt)
    days = spy.index[(spy.index > ex) & (spy.index <= nxt_ex)]
    for d in days:
        strat.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    if not np.isnan(strat.loc[ex]):
        strat.loc[ex] -= cost
    prev = w
strat = strat.dropna()
print("daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date())

def sharpe(r, freq):
    r = pd.Series(r).dropna()
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

mret_s = (1 + strat).resample("M").prod() - 1
mret_b = (1 + spy.pct_change(fill_method=None).reindex(strat.index).fillna(0.0)).resample("M").prod() - 1
common = mret_s.index.intersection(mret_b.index)
ms, mb = mret_s.loc[common], mret_b.loc[common]
k = int(len(ms) * 0.8)
ss, sh = ms.iloc[:k], ms.iloc[k:]
bs, bh = mb.iloc[:k], mb.iloc[k:]
res = {
    "trades": trades,
    "screen_sharpe": round(sharpe(ss, 12), 3), "screen_spy": round(sharpe(bs, 12), 3),
    "screen_gate": round(max(0.6, sharpe(bs, 12) + 0.5), 3),
    "hold_sharpe": round(sharpe(sh, 12), 3), "hold_spy": round(sharpe(bh, 12), 3),
    "hold_gate": round(max(0.6, sharpe(bh, 12) + 0.5), 3),
    "full_sharpe": round(sharpe(ms, 12), 3), "full_spy": round(sharpe(mb, 12), 3),
    "strat_cum": round(float((1 + ms).prod() - 1), 3),
    "spy_cum": round(float((1 + mb).prod() - 1), 3),
}
# bear segment (daily)
dd = spy / spy.cummax() - 1
bear_days = dd[dd <= -0.20].index
sb = strat.loc[strat.index.intersection(bear_days)]
bb = spy.pct_change(fill_method=None).loc[strat.index.intersection(bear_days)]
res["bear_sharpe"] = round(sharpe(sb, 252), 3)
res["bear_spy"] = round(sharpe(bb, 252), 3)
print(json.dumps(res, indent=2))

main = json.load(open("results_trinity.json"))
main_res = {
    "trades": main["legs"],
    "screen_sharpe": round(main["screen"]["strat_sharpe"], 3),
    "screen_spy": round(main["screen"]["spy_sharpe"], 3),
    "screen_gate": round(main["screen"]["gate"], 3),
    "hold_sharpe": round(main["holdout"]["strat_sharpe"], 3),
    "hold_spy": round(main["holdout"]["spy_sharpe"], 3),
    "hold_gate": round(main["holdout"]["gate"], 3),
    "full_sharpe": round(main["full"]["strat_sharpe"], 3),
    "full_spy": round(main["full"]["spy_sharpe"], 3),
    "strat_cum": round(main["full"]["strat_cum"], 3),
    "spy_cum": round(main["full"]["spy_cum"], 3),
    "bear_sharpe": round(main["bear"]["strat_sharpe"], 3),
    "bear_spy": round(main["bear"]["spy_sharpe"], 3),
}
print("MAIN:", json.dumps(main_res, indent=2))
ok = all(res[k] == main_res[k] for k in res)
print("MATCH ALL (3 decimals):", ok)
for k in res:
    if res[k] != main_res[k]:
        print("DIFF", k, "recheck", res[k], "main", main_res[k])
json.dump({"recheck": res, "main": main_res, "match": ok}, open("recheck_trinity.json", "w"), indent=2)
