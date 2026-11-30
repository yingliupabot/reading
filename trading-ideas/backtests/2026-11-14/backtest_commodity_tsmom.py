"""r18-commodity-tsmom: Commodity time-series momentum (Moskowitz, Ooi &
Pedersen 2012, JFE), ETF version.
Pre-registered in PRE_REGISTER.md. Universe: 8 commodity ETFs
(GLD, SLV, USO, UNG, DBC, DBA, DBB, GSG). Each month-end, 12m total return
ending last month-end (t-12 to t-1, skip most recent month): >0 long, <0
short, equal weight among assets with full 12m history. No volatility
scaling (deviation from the paper, noted). Monthly rebalance, next trading
day close execution (textbook, r16 convention).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

U = ["GLD", "SLV", "USO", "UNG", "DBC", "DBA", "DBB", "GSG"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in U}
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
me = {t: s.resample("M").last() for t, s in px.items()}

def sig(t, m):
    # 12m total return ending last month-end: me[m-1] / me[m-13] - 1
    try:
        p1 = me[t].shift(1).loc[m]
        p13 = me[t].shift(13).loc[m]
    except KeyError:
        return None
    if pd.isna(p1) or pd.isna(p13) or p13 <= 0:
        return None
    return float(p1 / p13 - 1)

months = me["GLD"].index
decisions = [m for m in months if m >= pd.Timestamp("2008-05-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())
for t in U:
    print(" ", t, "me start:", me[t].index.min().date(), "sig@2008-05:", sig(t, decisions[0]))

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    s = {t: sig(t, m) for t in U}
    avail = [t for t in U if s[t] is not None]
    w = {}
    for t in avail:
        w[t] = (1.0 if s[t] > 0 else -1.0) / len(avail)
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades (weight-change legs):", trades)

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

out = report("r18-commodity-tsmom", strat_daily, strat_m, 12, spy_px, spy_m,
             trades, "2008-05->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_commodity_tsmom.json", "w"), indent=2, ensure_ascii=False)
