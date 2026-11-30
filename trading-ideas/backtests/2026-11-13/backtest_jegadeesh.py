"""r17-jegadeesh-monthly-reversal: Jegadeesh (1990) one-month short-term
reversal, cross-sectional, skip-1-day variant.
Pre-registered in PRE_REGISTER.md. Universe: panel_close.pkl (S&P 500 current
constituents; survivorship bias disclosed). Formation: prior calendar month
return SKIPPING the last trading day (bid-ask bounce control, JT 1993):
ret = close(2nd-to-last trading day of month) / close(last trading day of
prior month) - 1. Long bottom decile, short top decile, equal weight, hold
1 month, monthly rebuild. Capital $1: $0.5 long / $0.5 short;
return = (R_long - R_short)/2. Cost 0.001 per month on the execution day
(full monthly turnover: close $1 + open $1 notional x 5bps one-way).
Month-end signal, next trading day close execution (textbook: holdings earn
from the trading day after the execution day). Legs = months x 2.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

panel = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-11-11"]
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-11-11"]
# authoritative US trading calendar = SPY index (panel union index carries
# weekends + foreign holidays)
panel = panel.reindex(spy_px.index)
dret = panel.pct_change()
tdays = panel.index

# month-end closes and 2nd-to-last trading day closes
me_close = panel.resample("M").last()
months = me_close.index
# second-to-last trading day of each month
l2 = {}
for m in months:
    seg = panel.loc[panel.index.to_period("M") == m.to_period("M")]
    if len(seg) >= 2:
        l2[m] = seg.index[-2]
print("months:", len(months), months[0].date(), "->", months[-1].date())

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

holdings = []  # (exec_day, next_exec_day, longs, shorts)
decisions = []
for i, m in enumerate(months):
    if i == 0:
        continue  # no prior month close
    if m > pd.Timestamp("2026-10-31"):
        continue
    if m not in l2:
        continue
    prev_m = months[i - 1]
    form = panel.loc[l2[m]] / me_close.loc[prev_m] - 1
    form = form.dropna()
    if len(form) < 100:
        continue
    lo, hi = form.quantile(0.1), form.quantile(0.9)
    longs = set(form[form <= lo].index)
    shorts = set(form[form >= hi].index)
    exec_day = next_td(tdays, m)
    decisions.append((m, exec_day, longs, shorts))
print("decisions:", len(decisions), decisions[0][0].date(), "->", decisions[-1][0].date())
print("avg longs:", round(float(np.mean([len(h[2]) for h in decisions])), 1),
      "avg shorts:", round(float(np.mean([len(h[3]) for h in decisions])), 1))

# daily strategy returns
day_hold = {}
for k, (m, exec_day, longs, shorts) in enumerate(decisions):
    nxt_exec = decisions[k + 1][1] if k + 1 < len(decisions) else next_td(tdays, pd.Timestamp("2026-11-30"))
    for d in tdays[(tdays > exec_day) & (tdays <= nxt_exec)]:
        day_hold[d] = (longs, shorts)

vals = {}
for d, (longs, shorts) in day_hold.items():
    lr = dret.loc[d, list(longs)].mean(skipna=True)
    sr = dret.loc[d, list(shorts)].mean(skipna=True)
    if pd.isna(lr) or pd.isna(sr):
        continue
    vals[d] = (lr - sr) / 2
strat_daily = pd.Series(vals).sort_index()
for m, exec_day, longs, shorts in decisions:
    strat_daily.loc[exec_day] = strat_daily.get(exec_day, 0.0) - 0.001
strat_daily = strat_daily.dropna().sort_index()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

legs = len(decisions) * 2
out = report("r17-jegadeesh-monthly-reversal", strat_daily, strat_m, 12, spy_px, spy_m, legs,
             "2006-02->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_jegadeesh.json", "w"), indent=2, ensure_ascii=False)
