"""r17-btc-gld-dualmom: BTC/GLD dual-momentum composite with 20% vol cap
(Quantpedia, Vojtko & Dujava 2026).
Pre-registered in PRE_REGISTER.md. Weekly (Wednesday) signals, next trading
day close execution. Sub-strategy per lookback X in {4, 8, 12} weeks:
hold BTC if BTC X-wk ret > GLD X-wk ret and BTC X-wk ret > 0; hold GLD if
the reverse and GLD X-wk ret > 0; else cash (BIL). Vol cap per sub-strategy:
weight = min(1, 20% / (12-wk rolling std of weekly returns * sqrt(52))),
remainder in cash. Main test = equal-weight composite of the three
sub-strategies. Textbook execution; cost (buys+sells) x 5bps on exec day.
Window: crypto full history 2015-01 -> 2026-11 (weekly, includes 2018 + 2022
bears). Legs = position entries: a leg is counted when the composite weight
in an asset goes from 0 to >0 at a Wednesday decision.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

def next_td(idx, d):
    i = idx.searchsorted(d, side="right")
    return idx[min(i, len(idx) - 1)]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

btc = load("BTC_USD")
gld = load("GLD")
bil = load("BIL")
spy_px = load("SPY")

# Wednesday-anchored weekly closes (labels are Wednesdays; .last() takes the
# last available close in the week ending Wednesday)
btc_w = btc.resample("W-WED").last()
gld_w = gld.resample("W-WED").last()
btc_wr = btc_w.pct_change()
gld_wr = gld_w.pct_change()

weds = btc_w.index[(btc_w.index >= pd.Timestamp("2015-01-07")) &
                   (btc_w.index <= pd.Timestamp("2026-11-11"))]
print("wednesdays:", len(weds), weds[0].date(), "->", weds[-1].date())
# positions of each decision Wednesday inside the full weekly series
# positions inside each series' own weekly index (series start at different dates)
pos_b = {w: btc_w.index.get_loc(w) for w in weds}
pos_g = {w: gld_w.index.get_loc(w) for w in weds}

targets = {}   # wed -> {"BTC": w, "GLD": w, "BIL": w}
legs = 0
prev = {"BTC": 0.0, "GLD": 0.0, "BIL": 1.0}
for w in weds:
    jb, jg = pos_b[w], pos_g[w]
    sub_w = {"BTC": 0.0, "GLD": 0.0, "BIL": 0.0}
    for x in (4, 8, 12):
        if jb < x or jg < x:
            continue
        br = float(btc_w.iloc[jb] / btc_w.iloc[jb - x] - 1)
        gr = float(gld_w.iloc[jg] / gld_w.iloc[jg - x] - 1)
        asset = None
        if br > gr and br > 0:
            asset = "BTC"
        elif gr > br and gr > 0:
            asset = "GLD"
        if asset is None:
            sub_w["BIL"] += 1 / 3
            continue
        wr = btc_wr.iloc[jb - 11:jb + 1] if asset == "BTC" else gld_wr.iloc[jg - 11:jg + 1]
        sd = float(wr.std(ddof=1))
        cap = 1.0 if sd == 0 or np.isnan(sd) else min(1.0, 0.20 / (sd * np.sqrt(52)))
        sub_w[asset] += cap / 3
        sub_w["BIL"] += (1 - cap) / 3
    sub_w["BIL"] = 1.0 - sub_w["BTC"] - sub_w["GLD"]
    targets[w] = sub_w
    for a in ("BTC", "GLD"):
        if prev[a] == 0.0 and sub_w[a] > 0:
            legs += 1
    prev = sub_w
print("legs (position entries):", legs)
print("avg weights BTC/GLD/BIL:",
      round(float(np.mean([t['BTC'] for t in targets.values()])), 3),
      round(float(np.mean([t['GLD'] for t in targets.values()])), 3),
      round(float(np.mean([t['BIL'] for t in targets.values()])), 3))

# Daily returns on SPY calendar
dret = {t: s.pct_change().reindex(spy_px.index).fillna(0.0)
        for t, s in [("BTC", btc), ("GLD", gld), ("BIL", bil)]}

strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev_w = {"BTC": 0.0, "GLD": 0.0, "BIL": 1.0}
wed_list = sorted(targets)
for i, w in enumerate(wed_list):
    tw = targets[w]
    keys = set(prev_w) | set(tw)
    buys = sum(max(tw.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - tw.get(k, 0.0), 0.0) for k in keys)
    exec_day = next_td(spy_px.index, w)
    cost_day[exec_day] = (buys + sells) * 0.0005
    nxt_w = wed_list[i + 1] if i + 1 < len(wed_list) else pd.Timestamp("2026-11-30")
    nxt_exec = next_td(spy_px.index, nxt_w)
    days = spy_px.index[(spy_px.index > exec_day) & (spy_px.index <= nxt_exec)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in tw.items())
    prev_w = tw
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_w = (1 + strat_daily).resample("W-WED").prod() - 1
spy_w = (1 + spy_px.pct_change().loc[strat_daily.index]).resample("W-WED").prod() - 1
common = strat_w.index.intersection(spy_w.index)
strat_w, spy_w = strat_w.loc[common], spy_w.loc[common]
print("weeks:", len(strat_w))

out = report("r17-btc-gld-dualmom", strat_daily, strat_w, 52, spy_px, spy_w, legs,
             "2015-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_btc_gld.json", "w"), indent=2, ensure_ascii=False)
