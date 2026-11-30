"""r18-daa: Defensive Asset Allocation (Keller & Keuning 2018, SSRN 3212862).
Pre-registered in PRE_REGISTER.md. Rules from secondary sources (CXO Advisory,
Finimize, BestFolio, TuringTrader; SSRN full text not directly readable):
- Momentum 13612W = 12*(p0/p1-1) + 4*(p0/p3-1) + 2*(p0/p6-1) + (p0/p12-1),
  total-return basis, month-end prices.
- Canaries VWO, BND; b = # with 13612W <= 0.
  b=0: 100% offensive, top 6 equal weight. b=1: 50% offensive (top 3) + 50%
  defensive. b=2: 100% defensive.
- Offensive universe 12: SPY, IWM, QQQ, VGK, EWJ, VWO, VNQ, GSG, GLD, TLT,
  HYG, LQD. No absolute momentum filter on offensive leg.
- Defensive: 100% in the highest-13612W of SHY/IEF/LQD. Always fully invested.
Month-end signal, next trading day close execution (textbook, r16 convention).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

OFF = ["SPY", "IWM", "QQQ", "VGK", "EWJ", "VWO", "VNQ", "GSG", "GLD", "TLT", "HYG", "LQD"]
DEF = ["SHY", "IEF", "LQD"]
CAN = ["VWO", "BND"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in OFF + ["SHY", "IEF", "BND"]}
spy_px = px["SPY"]
me = {t: s.resample("M").last() for t, s in px.items()}

def score(t, m):
    return float(sum(w * (me[t].loc[m] / me[t].shift(n).loc[m] - 1)
                     for w, n in [(12, 1), (4, 3), (2, 6), (1, 12)]))

months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2008-07-31") and m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())
for t in OFF + ["SHY", "IEF", "BND"]:
    print(" ", t, "me start:", me[t].index.min().date(), "score@2008-07:", round(score(t, decisions[0]), 4))

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
b_counts = {0: 0, 1: 0, 2: 0}
for m in decisions:
    b = sum(1 for c in CAN if score(c, m) <= 0)
    b_counts[b] += 1
    ranked = sorted(OFF, key=lambda f: score(f, m), reverse=True)
    d = max(DEF, key=lambda f: score(f, m))
    if b == 0:
        w = {f: 1.0 / 6 for f in ranked[:6]}
    elif b == 1:
        w = {f: 1.0 / 6 for f in ranked[:3]}
        w[d] = w.get(d, 0.0) + 0.5
    else:
        w = {d: 1.0}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("trades (weight-change legs):", trades, "| b counts:", b_counts)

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

out = report("r18-daa", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2008-07->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_daa.json", "w"), indent=2, ensure_ascii=False)
