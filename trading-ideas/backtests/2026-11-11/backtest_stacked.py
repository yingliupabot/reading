"""r15-stacked-trend: Stacked Trend Allocator, synthetic-exposure version
(r/LETFs 2026-08; BestFolio 2026-11). Pre-registered in PRE_REGISTER.md.
Monthly check: each of SPY/GLD/IEF vs its 200-day MA with +/-3% band (stateful).
Exposure E = # sleeves trending up; daily return = sum(up-sleeve returns)
- (E-1) * BIL return (funding at T-bill; E=0 gives BIL return).
Synthetic (not the original capital-efficient funds) -- stated in notes.
Month-end check, positions held the following month. Cost: sleeve change x 5bps.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["SPY", "GLD", "IEF"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS + ["BIL"]}
spy_px = px["SPY"]

ma200 = {t: px[t].rolling(200).mean() for t in FUNDS}
# month-ends (last trading day)
me = pd.DatetimeIndex([g.iloc[-1] for _, g in pd.Series(spy_px.index).groupby(spy_px.index.to_period("M"))])
decisions = [m for m in me if m >= pd.Timestamp("2007-06-30") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change() for t, s in px.items()}
# stateful trend state per sleeve
state = {}
for t in FUNDS:
    state[t] = None
holdings = {}  # month-end -> set of up sleeves
prev_up = set()
trades = 0
for m in decisions:
    up = set()
    for t in FUNDS:
        p = px[t].loc[m]
        ma = ma200[t].loc[m]
        if p > ma * 1.03:
            state[t] = True
        elif p < ma * 0.97:
            state[t] = False
        # else keep prior state (initial: price > MA -> up)
        if state[t] is None:
            state[t] = p > ma
        if state[t]:
            up.add(t)
    trades += len(up.symmetric_difference(prev_up))
    holdings[m] = up
    prev_up = up
print("trades (sleeve changes):", trades)

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_up = set()
# holding month for decision m = trading days (m, next month-end]
# (do NOT use m + MonthEnd(1): from a non-calendar month-end it returns the
# end of the SAME month, silently emptying ~30% of holding months)
me_list = list(me)
tdays = spy_px.index
def holding_days(m):
    try:
        p = me_list.index(m)
    except ValueError:
        return []
    end = me_list[p + 1] if p + 1 < len(me_list) else tdays[-1]
    return [d for d in tdays if m < d <= end]

for m in decisions:
    up = holdings[m]
    nchg = len(up.symmetric_difference(prev_up))
    cost = nchg * 1.0 * 0.0005  # each sleeve change = 100% notional x 5bps
    days = holding_days(m)
    if len(days):
        cost_day[days[0]] = cost
    prev_up = up
for m, up in holdings.items():
    days = holding_days(m)
    E = len(up)
    for d in days:
        strat_daily.loc[d] = sum(dret[f].loc[d] for f in up) - (E - 1) * dret["BIL"].loc[d]
strat_daily = strat_daily.loc["2007-07-01":"2026-10-31"].dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r15-stacked-trend", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-07->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_stacked.json", "w"), indent=2, ensure_ascii=False)
