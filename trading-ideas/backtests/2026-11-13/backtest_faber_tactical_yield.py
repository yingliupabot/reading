"""r17-faber-tactical-yield: Meb Faber Tactical Yield.
Pre-registered in PRE_REGISTER.md. Monthly: at each month-end compute
term premium = DGS10 - DGS3MO and credit premium = BAA - DGS3MO (FRED).
If term premium is above its expanding median (from 2007-01, inclusive,
no look-ahead), 50% IEF else 50% BIL. If credit premium is above its
expanding median, 50% LQD else 50% BIL. Next trading day close execution.
Textbook execution; cost (buys+sells) x 5bps on exec day.
Note: BAA is a monthly average; its month-m value is computed from daily
Baa yields that all occur within month m, so using it at month-end m is
point-in-time (the FRED publication lag is a vendor artifact, noted).
Window: 2007-06 -> 2026-11 (BIL listed 2007-05).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

def fred_monthly(fn, col):
    d = pd.read_csv(fn, index_col=0, parse_dates=True)[col]
    return d.resample("M").last()

px = {t: load(t) for t in ["IEF", "LQD", "BIL"]}
spy_px = load("SPY")
dgs10 = fred_monthly("fred_DGS10.csv", "DGS10")
dgs3mo = fred_monthly("fred_DGS3MO.csv", "DGS3MO")
baa = pd.read_csv("fred_BAA.csv", index_col=0, parse_dates=True)["BAA"]
# BAA is monthly, dated the 1st of the month; align its index to month-end
baa.index = baa.index + pd.offsets.MonthEnd(0)

months = pd.period_range("2007-01", "2026-10", freq="M")
term = (dgs10 - dgs3mo).reindex(months.to_timestamp("M"))
cred = (baa - dgs3mo).reindex(months.to_timestamp("M"))
print("premium series:", len(term.dropna()), "term obs;", len(cred.dropna()), "credit obs")
print("term premium 2007-06:", round(float(term.loc["2007-06-30"]), 3),
      "median thru then:", round(float(term.loc[:"2007-06-30"].median()), 3))

decisions = [m for m in months.to_timestamp("M")
             if m >= pd.Timestamp("2007-06-30") and m <= pd.Timestamp("2026-10-31")
             and not pd.isna(term.loc[m]) and not pd.isna(cred.loc[m])]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

holdings = {}
prev_w = {}
trades = 0
for m in decisions:
    w = {}
    w["IEF" if term.loc[m] > term.loc[:m].median() else "BIL"] = \
        w.get("IEF" if term.loc[m] > term.loc[:m].median() else "BIL", 0.0) + 0.5
    w["LQD" if cred.loc[m] > cred.loc[:m].median() else "BIL"] = \
        w.get("LQD" if cred.loc[m] > cred.loc[:m].median() else "BIL", 0.0) + 0.5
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

out = report("r17-faber-tactical-yield", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-06->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_faber_tactical_yield.json", "w"), indent=2, ensure_ascii=False)
