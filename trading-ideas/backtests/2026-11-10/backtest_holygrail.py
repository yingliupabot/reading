"""r14-holy-grail: Holy Grail Dual Momentum (Hentea 2020, Schwoerer cash version).
Pre-registered in PRE_REGISTER.md. Monthly: rank 10 funds on 3m total return at
month-end, hold top 4 at 25% each; if VBMFX 3m return < BIL 3m return, hold 100% BIL.
Position set at month-end t, held during month t+1. Cost: (buys+sells) x 5bps one-way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["SPY", "QQQ", "MDY", "EFA", "VWO", "FXI", "VNQ", "GLD", "TLT", "LQD"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS + ["VBMFX", "BIL"]}
spy_px = px["SPY"]

# month-end closes (last trading day of each month)
me = {t: s.resample("M").last() for t, s in px.items()}
# 3-month total return at each month-end
r3 = {t: m / m.shift(3) - 1 for t, m in me.items()}

months = me["SPY"].index
# first decision month-end: need 3m returns for all (BIL from 2007-05) -> 2007-08-31
decisions = [m for m in months if m >= pd.Timestamp("2007-08-31") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

# daily returns for building strat_daily
dret = {t: s.pct_change() for t, s in px.items()}

holdings = {}   # month-end decision -> (weights dict, cost, trades)
prev_w = {}
trades = 0
legs = 0
cash_months = 0
for m in decisions:
    if r3["VBMFX"].loc[m] < r3["BIL"].loc[m]:
        w = {"BIL": 1.0}
        cash_months += 1
    else:
        top4 = sorted(FUNDS, key=lambda f: r3[f].loc[m], reverse=True)[:4]
        w = {f: 0.25 for f in top4}
    # turnover cost: buys+sells as fraction of portfolio
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    cost = (buys + sells) * 0.0005
    n_trades = sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    trades += n_trades
    legs += len(w)
    holdings[m] = (w, cost)
    prev_w = w

print("trades (slot changes):", trades, "| legs (fund-months):", legs,
      "| cash months:", cash_months, "/", len(decisions))

# build daily strategy returns: holding month = month after decision month-end
# position for daily date d uses weights decided at the last month-end before d
dec_sorted = sorted(holdings)
strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
for m, (w, cost) in holdings.items():
    nxt = m + pd.offsets.MonthBegin(1)
    nxt_end = m + pd.offsets.MonthEnd(1)
    # first trading day of holding month
    days = spy_px.loc[nxt:nxt_end].index
    if len(days) == 0:
        continue
    cost_day[days[0]] = cost
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
# restrict to holding months 2007-09 -> 2026-10
strat_daily = strat_daily.loc["2007-09-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
# align monthly series
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r14-holy-grail", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-09->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_holygrail.json", "w"), indent=2, ensure_ascii=False)
