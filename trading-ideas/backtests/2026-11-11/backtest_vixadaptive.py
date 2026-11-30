"""r15-vix-adaptive-mom: VIX Adaptive Momentum Top 1 (Miller 2017 / Mesicek 2026).
Pre-registered in PRE_REGISTER.md. Monthly: VIX regime picks momentum lookback
(20d VIX mean >32 -> 1m; elif 40d VIX mean <=18 -> 10m; else 3m); hold top-1 of
SPY/VXF/EFA/AGG at 100%, or BIL if its lookback return < 0.
Month-end signal, next trading day close execution. Cost: turnover x 5bps one-way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["SPY", "VXF", "EFA", "AGG"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS + ["BIL"]}
vix = pd.read_csv("VIX_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_px = px["SPY"]

me = {t: s.resample("M").last() for t, s in px.items()}
# lookback total returns at month-end
def lb_ret(m, n):
    return {t: me[t].loc[m] / me[t].shift(n).loc[m] - 1 for t in FUNDS}

vix40 = vix.rolling(40).mean()
vix20 = vix.rolling(20).mean()

months = me["SPY"].index
decisions = [m for m in months if m >= pd.Timestamp("2007-01-31") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change() for t, s in px.items()}
holdings = {}
prev_w = {}
trades = 0
lb_counts = {1: 0, 3: 0, 10: 0}
cash_months = 0
for m in decisions:
    v20 = vix20.loc[:m].iloc[-1]
    v40 = vix40.loc[:m].iloc[-1]
    if v20 > 32:
        L = 1
    elif v40 <= 18:
        L = 10
    else:
        L = 3
    lb_counts[L] += 1
    r = lb_ret(m, L)
    top = max(FUNDS, key=lambda f: r[f])
    if r[top] < 0:
        w = {"BIL": 1.0}
        cash_months += 1
    else:
        w = {top: 1.0}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = w
    prev_w = w
print("lookback counts:", lb_counts, "| cash months:", cash_months, "| trades:", trades)

# daily strategy returns (with turnover cost on first day of holding month)
strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
# turnover costs in decision order
prev_w = {}
for m in decisions:
    w = holdings[m]
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    days = spy_px.loc[nxt:nxt_end].index
    if len(days):
        cost_day[days[0]] = cost
    prev_w = w
for m, w in holdings.items():
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    days = spy_px.loc[nxt:nxt_end].index
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
strat_daily = strat_daily.loc["2007-02-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r15-vix-adaptive-mom", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-02->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_vixadaptive.json", "w"), indent=2, ensure_ascii=False)
