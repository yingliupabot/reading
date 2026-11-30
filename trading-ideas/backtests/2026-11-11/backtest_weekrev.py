"""r15-week-reversal: Lehmann (1990) / Jegadeesh (1990) one-week short-term reversal,
cross-sectional, skip-1-day variant. Pre-registered in PRE_REGISTER.md.
Universe: panel_close.pkl (S&P 500 current constituents; survivorship bias disclosed).
Formation Friday close -> skip Monday -> enter Tuesday close -> exit next Tuesday close.
Long bottom decile, short top decile of prior-week returns, equal weight.
Capital $1: $0.5 long / $0.5 short; weekly return = (R_long - R_short)/2 - 0.001 cost
(full weekly turnover: close $1 + open $1 notional x 5bps one-way).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, weekly_returns

panel = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-10-30"]
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-10-30"]
# authoritative US trading calendar = SPY index (panel union index carries
# weekends + foreign holidays, e.g. 2017-07-04)
panel = panel.reindex(spy_px.index)
dret = panel.pct_change()

# Friday closes (last trading day of week)
tdays = panel.index  # trading-day calendar
fri = panel.resample("W-FRI").last()
fri_ret = fri.pct_change()  # prior-week return at each Friday
fridays = fri.index.intersection(tdays)  # only Fridays that are trading days

# formation Fridays: need prior Friday return; entry Tue = idx+2, exit Tue = idx+7
# last formation: exit must be <= 2026-10-30
forms = []
for F in fridays:
    if F < pd.Timestamp("2006-01-13"):
        continue
    pos = tdays.get_loc(F)
    if pos + 7 >= len(tdays):
        continue
    entry = tdays[pos + 2]
    exitd = tdays[pos + 7]
    if exitd > pd.Timestamp("2026-10-30"):
        continue
    forms.append((F, entry, exitd))
print("formations:", len(forms), forms[0][0].date(), "->", forms[-1][0].date())

# build daily strategy returns
strat_daily = pd.Series(0.0, index=panel.index)
active = {}  # day -> (long set, short set)
holdings = []  # (entry, exit, long, short)
for F, entry, exitd in forms:
    r = fri_ret.loc[F].dropna()
    if len(r) < 100:
        continue
    lo, hi = r.quantile(0.1), r.quantile(0.9)
    longs = set(r[r <= lo].index)
    shorts = set(r[r >= hi].index)
    holdings.append((entry, exitd, longs, shorts))

print("holding weeks:", len(holdings),
      "avg longs:", np.mean([len(h[2]) for h in holdings]),
      "avg shorts:", np.mean([len(h[3]) for h in holdings]))

# daily returns: for each day, use the holding set active that day
# build a dict day -> (longs, shorts) from holdings (entry, exit] interval
day_hold = {}
for entry, exitd, longs, shorts in holdings:
    for d in tdays[(tdays > entry) & (tdays <= exitd)]:
        day_hold[d] = (longs, shorts)
# entry day itself: position opens at close, return from entry close counts next day;
# cost charged on entry day
cost_days = {entry for entry, _, _, _ in holdings}

vals = {}
for d, (longs, shorts) in day_hold.items():
    lr = dret.loc[d, list(longs)].mean(skipna=True)
    sr = dret.loc[d, list(shorts)].mean(skipna=True)
    if pd.isna(lr) or pd.isna(sr):
        continue
    vals[d] = (lr - sr) / 2
strat_daily = pd.Series(vals).sort_index()
for d in cost_days:
    strat_daily.loc[d] = strat_daily.get(d, 0.0) - 0.001
strat_daily = strat_daily.dropna().sort_index()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

# weekly native series: Tuesday-anchored weeks (entry->exit weeks)
# use weekly_returns on strat_daily (W-FRI) -- but native weeks are Tue-Tue; instead
# compound daily returns within each holding week
wk = []
for entry, exitd, longs, shorts in holdings:
    seg = strat_daily.loc[(strat_daily.index > entry) & (strat_daily.index <= exitd)]
    if len(seg) == 0:
        continue
    # cost 0.001 charged at entry: (1-cost) * compounded holding returns - 1
    wk.append((((1 - 0.001) * (1 + seg).prod() - 1), exitd))
strat_w = pd.Series({d: v for v, d in wk}).sort_index()
spy_w = spy_px.pct_change()
# SPY Tue->Tue weekly returns aligned to same exit Tuesdays
spy_vals = {}
for entry, exitd, longs, shorts in holdings:
    spy_vals[exitd] = spy_px.loc[exitd] / spy_px.loc[entry] - 1
spy_w = pd.Series(spy_vals).sort_index()
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
print("weeks:", len(strat_w))

legs = len(holdings) * 2  # long+short leg rebalanced each week
out = report("r15-week-reversal", strat_daily, strat_w, 52, spy_px, spy_w, legs,
             "2006-01-17->2026-10-27")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_weekrev.json", "w"), indent=2, ensure_ascii=False)
