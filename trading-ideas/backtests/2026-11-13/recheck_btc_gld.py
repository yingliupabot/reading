"""INDEPENDENT RECHECK for r17-btc-gld-dualmom (drawn with seed 20261113).
Fresh script, does NOT import lib. Re-implements the strategy from the
PRE_REGISTER rules with different code (manual Wednesday iteration, explicit
loops) and re-derives Sharpe/gates/bear/cum/maxDD from first principles.
Compares every number to results_btc_gld.json at 3 decimals.
"""
import pandas as pd, numpy as np, json, math

def sh(r, freq):
    r = [x for x in r if x == x]
    if len(r) < 2:
        return None
    m = sum(r) / len(r)
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))
    if sd == 0:
        return None
    return m / sd * math.sqrt(freq)

btc = pd.read_csv("BTC_USD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
gld = pd.read_csv("GLD_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
bil = pd.read_csv("BIL_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

# Wednesdays: all dates with weekday()==2 present in the BTC series
all_wed = [d for d in btc.index if d.weekday() == 2]
weds = [d for d in all_wed if pd.Timestamp("2015-01-07") <= d <= pd.Timestamp("2026-11-11")]
print("wednesdays:", len(weds))

def close_on(s, d):
    """Last available close on or before d."""
    sub = s[s.index <= d]
    return float(sub.iloc[-1]) if len(sub) else np.nan

# weekly closes: for Wednesday w, close = last available close in week ending w
def week_close(s, w):
    prev_wed = w - pd.Timedelta(days=7)
    seg = s[(s.index > prev_wed) & (s.index <= w)]
    return float(seg.iloc[-1]) if len(seg) else np.nan

# Full Wednesday history (from 2014-09) for lookbacks/vol windows: the main
# script uses pre-2015 weekly closes too; the recheck must as well.
pos_in_all = {w: k for k, w in enumerate(all_wed)}
targets = {}
legs = 0
prev = {"BTC": 0.0, "GLD": 0.0}
for w in weds:
    k = pos_in_all[w]
    tw = {"BTC": 0.0, "GLD": 0.0}
    for x in (4, 8, 12):
        if k < x:
            continue
        bw, gw = week_close(btc, w), week_close(gld, w)
        bw0, gw0 = week_close(btc, all_wed[k - x]), week_close(gld, all_wed[k - x])
        br, gr = bw / bw0 - 1, gw / gw0 - 1
        asset = None
        if br > gr and br > 0:
            asset = "BTC"
        elif gr > br and gr > 0:
            asset = "GLD"
        if asset is None:
            continue
        # trailing 12 weekly returns of the held asset, ending at w
        wrets = []
        for j in range(k - 11, k + 1):
            wj = all_wed[j]
            wj_prev = all_wed[j - 1] if j > 0 else wj - pd.Timedelta(days=7)
            s = btc if asset == "BTC" else gld
            wrets.append(week_close(s, wj) / week_close(s, wj_prev) - 1)
        sd = float(np.std(wrets, ddof=1))
        cap = 1.0 if sd == 0 else min(1.0, 0.20 / (sd * math.sqrt(52)))
        tw[asset] += cap / 3
    tw["BIL"] = 1.0 - tw["BTC"] - tw["GLD"]
    targets[w] = tw
    for a in ("BTC", "GLD"):
        if prev[a] == 0.0 and tw[a] > 0:
            legs += 1
    prev = tw
print("legs:", legs)

# daily returns on the SPY calendar; execution = first SPY trading day after w
spy_idx = spy.index
dret = {}
for name, s in [("BTC", btc), ("GLD", gld), ("BIL", bil)]:
    dret[name] = s.pct_change().reindex(spy_idx).fillna(0.0)

daily = {}
prev_w = {"BTC": 0.0, "GLD": 0.0, "BIL": 1.0}
wl = sorted(targets)
for i, w in enumerate(wl):
    tw = targets[w]
    exec_i = spy_idx.searchsorted(w, side="right")
    exec_day = spy_idx[min(exec_i, len(spy_idx) - 1)]
    buys = sum(max(tw.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in set(prev_w) | set(tw))
    sells = sum(max(prev_w.get(k, 0.0) - tw.get(k, 0.0), 0.0) for k in set(prev_w) | set(tw))
    cost = (buys + sells) * 0.0005
    nxt_w = wl[i + 1] if i + 1 < len(wl) else pd.Timestamp("2026-11-30")
    nxt_i = spy_idx.searchsorted(nxt_w, side="right")
    nxt_exec = spy_idx[min(nxt_i, len(spy_idx) - 1)]
    days = spy_idx[(spy_idx > exec_day) & (spy_idx <= nxt_exec)]
    for d in days:
        daily[d] = sum(tw[a] * float(dret[a].loc[d]) for a in ("BTC", "GLD", "BIL"))
    # same convention as the main script (r15/r16 framework): cost is charged
    # on the exec day only if that day already carries a holding return (i.e.
    # it was the previous position's last day); the very first exec day has
    # no holding return yet, so its cost is dropped (immaterial, ~3bps once)
    if exec_day in daily:
        daily[exec_day] -= cost
    prev_w = tw
sd = pd.Series(daily).sort_index()
print("daily n:", len(sd), sd.index.min().date(), "->", sd.index.max().date())

# weekly native series (Wed-anchored)
sw = (1 + sd).resample("W-WED").prod() - 1
bw = (1 + spy.pct_change().loc[sd.index]).resample("W-WED").prod() - 1
common = sw.index.intersection(bw.index)
sw, bw = sw.loc[common], bw.loc[common]
n = len(sw)
k = int(n * 0.8)
s_scr, s_hold = list(sw.iloc[:k]), list(sw.iloc[k:])
b_scr, b_hold = list(bw.iloc[:k]), list(bw.iloc[k:])

def cum(r):
    p = 1.0
    for x in r:
        p *= (1 + x)
    return p - 1

def mdd(r):
    eq, peak, m = 1.0, 1.0, 0.0
    for x in r:
        eq *= (1 + x)
        peak = max(peak, eq)
        m = min(m, eq / peak - 1)
    return m

# bear segment: SPY drawdown >= 20% days, daily Sharpe sqrt(252)
px = spy.sort_index()
dd = px / px.cummax() - 1
bear_days = set(dd[dd <= -0.20].index)
s_bear = [v for d, v in sd.items() if d in bear_days]
spy_dr = spy.pct_change()
b_bear = [float(spy_dr.loc[d]) for d in sd.index if d in bear_days]

recheck = {
    "legs": legs,
    "n_native": n,
    "screen": {"strat_sharpe": sh(s_scr, 52), "spy_sharpe": sh(b_scr, 52),
               "gate": max(0.6, (sh(b_scr, 52) or 0) + 0.5)},
    "holdout": {"strat_sharpe": sh(s_hold, 52), "spy_sharpe": sh(b_hold, 52),
                "gate": max(0.6, (sh(b_hold, 52) or 0) + 0.5)},
    "bear": {"strat_sharpe": sh(s_bear, 252), "spy_sharpe": sh(b_bear, 252),
             "n_days": len(s_bear)},
    "full": {"strat_sharpe": sh(list(sw), 52), "spy_sharpe": sh(list(bw), 52),
             "strat_cum": cum(list(sw)), "spy_cum": cum(list(bw)),
             "strat_maxdd": mdd(list(sw)), "spy_maxdd": mdd(list(bw))},
}
print(json.dumps(recheck, indent=2))

main = json.load(open("results_btc_gld.json"))
def cmp(a, b, nd=3):
    if a is None or b is None:
        return a == b
    return round(float(a), nd) == round(float(b), nd)

checks = [
    ("legs", recheck["legs"], main["legs"]),
    ("n_native", recheck["n_native"], main["n_native"]),
    ("screen.strat_sharpe", recheck["screen"]["strat_sharpe"], main["screen"]["strat_sharpe"]),
    ("screen.spy_sharpe", recheck["screen"]["spy_sharpe"], main["screen"]["spy_sharpe"]),
    ("screen.gate", recheck["screen"]["gate"], main["screen"]["gate"]),
    ("holdout.strat_sharpe", recheck["holdout"]["strat_sharpe"], main["holdout"]["strat_sharpe"]),
    ("holdout.spy_sharpe", recheck["holdout"]["spy_sharpe"], main["holdout"]["spy_sharpe"]),
    ("holdout.gate", recheck["holdout"]["gate"], main["holdout"]["gate"]),
    ("bear.strat_sharpe", recheck["bear"]["strat_sharpe"], main["bear"]["strat_sharpe"]),
    ("bear.spy_sharpe", recheck["bear"]["spy_sharpe"], main["bear"]["spy_sharpe"]),
    ("bear.n_days", recheck["bear"]["n_days"], main["bear"]["n_days"]),
    ("full.strat_sharpe", recheck["full"]["strat_sharpe"], main["full"]["strat_sharpe"]),
    ("full.spy_sharpe", recheck["full"]["spy_sharpe"], main["full"]["spy_sharpe"]),
    ("full.strat_cum", recheck["full"]["strat_cum"], main["full"]["strat_cum"]),
    ("full.spy_cum", recheck["full"]["spy_cum"], main["full"]["spy_cum"]),
    ("full.strat_maxdd", recheck["full"]["strat_maxdd"], main["full"]["strat_maxdd"]),
    ("full.spy_maxdd", recheck["full"]["spy_maxdd"], main["full"]["spy_maxdd"]),
]
bad = [(n, a, b) for n, a, b in checks if not cmp(a, b)]
print("MISMATCHES:", bad if bad else "NONE — all match to 3 decimals")
json.dump({"recheck": recheck, "mismatches": [(n, a, b) for n, a, b in bad]},
          open("recheck_btc_gld.json", "w"), indent=2, ensure_ascii=False)
