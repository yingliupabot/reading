"""Independent recheck for r18-triplet (seed 20261114 draw).
Written from scratch: does NOT import lib. Reimplements the strategy
(composite 3/6/12m momentum, BIL cash filter, top-5 lowest-correlation
triplet over trailing 252 trading days, monthly rebalance, next-trading-day
execution, 5bps one-way cost) and the gate math (80/20 split, bear segment
on daily returns with sqrt(252), full-window Sharpe/cum/maxDD) with
hand-written formulas. Compare against results_triplet.json to 3 decimals.
"""
import pandas as pd, numpy as np, json, itertools, math

POOL = ["SPY", "VGK", "EWJ", "EEM", "SCZ", "VNQ", "RWX", "IEF", "TLT", "TIP", "BWX", "QQQ", "GLD", "DBC"]

def load(t):
    df = pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)
    return df["Adj Close"]

px = {t: load(t) for t in POOL + ["BIL"]}
spy = px["SPY"]
cal = spy.index  # trading days

# month-end closes (last trading day of each calendar month)
me = {}
for t, s in px.items():
    me[t] = s.groupby([s.index.year, s.index.month]).last()
    me[t].index = pd.to_datetime([f"{y}-{m:02d}-01" for y, m in me[t].index]) + pd.offsets.MonthEnd(0)

def mom(t, m):
    vals = []
    for n in (3, 6, 12):
        # price n months before m: shift the month-end series by n
        try:
            p0 = me[t].loc[m]
            pn = me[t].shift(n).loc[m]
        except KeyError:
            return None
        if pd.isna(p0) or pd.isna(pn):
            return None
        vals.append(p0 / pn - 1)
    return sum(vals) / 3.0

# decisions: month-ends 2009-01 .. 2026-10
all_me = me["SPY"].index
decs = [m for m in all_me if pd.Timestamp("2009-01-31") <= m <= pd.Timestamp("2026-10-31")]
print("decisions:", len(decs), decs[0].date(), "->", decs[-1].date())

# daily returns aligned to SPY calendar
dret = {}
for t, s in px.items():
    dret[t] = s.pct_change().reindex(cal).fillna(0.0)

# --- strategy holdings per decision month ---
hold = {}
prev = {}
legs = 0
for m in decs:
    bil = mom("BIL", m)
    scored = sorted(((mom(f, m), f) for f in POOL if mom(f, m) is not None),
                    key=lambda x: -x[0])
    qual = [f for s_, f in scored if s_ > bil][:5]
    if len(qual) >= 3:
        j = cal.searchsorted(m, side="right") - 1
        win = cal[max(0, j - 251):j + 1]
        best, bestc = None, 1e18
        for combo in itertools.combinations(qual, 3):
            mat = np.column_stack([dret[f].loc[win].values for f in combo])
            cc = np.corrcoef(mat, rowvar=False)
            avg = (cc.sum() - 3) / 6.0
            if avg < bestc:
                bestc, best = avg, combo
        w = {f: 1.0 / 3 for f in best}
    elif qual:
        w = {f: 1.0 / 3 for f in qual}
        w["BIL"] = 1.0 - len(qual) / 3.0
    else:
        w = {"BIL": 1.0}
    for k in set(prev) | set(w):
        if abs(w.get(k, 0.0) - prev.get(k, 0.0)) > 1e-9:
            legs += 1
    hold[m] = w
    prev = w
print("legs:", legs)

# --- daily engine: next trading day execution, earn from day after ---
def nxt(d):
    i = cal.searchsorted(d, side="right")
    return cal[min(i, len(cal) - 1)]

daily = pd.Series(np.nan, index=cal, dtype=float)
costs = {}
prev = {}
keys_sorted = sorted(hold)
for i, m in enumerate(keys_sorted):
    w = hold[m]
    buys = sum(max(w.get(k, 0.0) - prev.get(k, 0.0), 0.0) for k in set(prev) | set(w))
    sells = sum(max(prev.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in set(prev) | set(w))
    ex = nxt(m)
    costs[ex] = costs.get(ex, 0.0) + (buys + sells) * 0.0005
    nxt_m = keys_sorted[i + 1] if i + 1 < len(keys_sorted) else pd.Timestamp("2026-11-30")
    nx = nxt(nxt_m)
    days = cal[(cal > ex) & (cal <= nx)]
    for d in days:
        daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in w.items())
    prev = w
daily = daily.dropna()
for d, c in costs.items():
    if d in daily.index:
        daily.loc[d] -= c

# --- gate math, hand-written ---
def shp(r, freq):
    r = np.asarray(r, dtype=float)
    r = r[~np.isnan(r)]
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

def cum(r):
    r = np.asarray(r, dtype=float)
    r = r[~np.isnan(r)]
    return float(np.prod(1 + r) - 1)

def mdd(r):
    r = np.asarray(r, dtype=float)
    r = r[~np.isnan(r)]
    eq = np.cumprod(1 + r)
    return float((eq / np.maximum.accumulate(eq) - 1).min())

# monthly compounding
sm = (1 + daily).resample("M").prod() - 1
bm = (1 + spy.pct_change().loc[daily.index]).resample("M").prod() - 1
common = sm.index.intersection(bm.index)
sm, bm = sm.loc[common], bm.loc[common]
n = len(sm)
k = int(n * 0.8)
ss, sh = sm.iloc[:k], sm.iloc[k:]
bs, bh = bm.iloc[:k], bm.iloc[k:]
# bear: SPY drawdown >= 20% days, daily Sharpe sqrt(252)
dd = spy / spy.cummax() - 1
bear_days = dd[dd <= -0.20].index
s_bear = daily.loc[daily.index.intersection(bear_days)]
b_bear = spy.pct_change().loc[daily.index.intersection(bear_days)]

out = {
    "legs": legs,
    "n_native": n,
    "screen": {"strat_sharpe": shp(ss, 12), "spy_sharpe": shp(bs, 12)},
    "holdout": {"strat_sharpe": shp(sh, 12), "spy_sharpe": shp(bh, 12)},
    "bear": {"n_days": len(s_bear), "strat_sharpe": shp(s_bear, 252), "spy_sharpe": shp(b_bear, 252)},
    "full": {"strat_sharpe": shp(sm, 12), "spy_sharpe": shp(bm, 12),
             "strat_cum": cum(sm), "spy_cum": cum(bm),
             "strat_maxdd": mdd(sm), "spy_maxdd": mdd(bm)},
}
print(json.dumps(out, indent=2))
json.dump(out, open("recheck_triplet.json", "w"), indent=2)

main = json.load(open("results_triplet.json"))
def cmp3(a, b):
    return None if a is None and b is None else (abs(a - b) < 0.0005 if a is not None and b is not None else False)
checks = [
    ("legs", main["legs"], out["legs"], main["legs"] == out["legs"]),
    ("n_native", main["n_native"], out["n_native"], main["n_native"] == out["n_native"]),
    ("screen strat", main["screen"]["strat_sharpe"], out["screen"]["strat_sharpe"], cmp3(main["screen"]["strat_sharpe"], out["screen"]["strat_sharpe"])),
    ("screen spy", main["screen"]["spy_sharpe"], out["screen"]["spy_sharpe"], cmp3(main["screen"]["spy_sharpe"], out["screen"]["spy_sharpe"])),
    ("holdout strat", main["holdout"]["strat_sharpe"], out["holdout"]["strat_sharpe"], cmp3(main["holdout"]["strat_sharpe"], out["holdout"]["strat_sharpe"])),
    ("holdout spy", main["holdout"]["spy_sharpe"], out["holdout"]["spy_sharpe"], cmp3(main["holdout"]["spy_sharpe"], out["holdout"]["spy_sharpe"])),
    ("bear n", main["bear"]["n_days"], out["bear"]["n_days"], main["bear"]["n_days"] == out["bear"]["n_days"]),
    ("bear strat", main["bear"]["strat_sharpe"], out["bear"]["strat_sharpe"], cmp3(main["bear"]["strat_sharpe"], out["bear"]["strat_sharpe"])),
    ("bear spy", main["bear"]["spy_sharpe"], out["bear"]["spy_sharpe"], cmp3(main["bear"]["spy_sharpe"], out["bear"]["spy_sharpe"])),
    ("full strat", main["full"]["strat_sharpe"], out["full"]["strat_sharpe"], cmp3(main["full"]["strat_sharpe"], out["full"]["strat_sharpe"])),
    ("full spy", main["full"]["spy_sharpe"], out["full"]["spy_sharpe"], cmp3(main["full"]["spy_sharpe"], out["full"]["spy_sharpe"])),
    ("full strat cum", main["full"]["strat_cum"], out["full"]["strat_cum"], cmp3(main["full"]["strat_cum"], out["full"]["strat_cum"])),
    ("full spy cum", main["full"]["spy_cum"], out["full"]["spy_cum"], cmp3(main["full"]["spy_cum"], out["full"]["spy_cum"])),
    ("full strat mdd", main["full"]["strat_maxdd"], out["full"]["strat_maxdd"], cmp3(main["full"]["strat_maxdd"], out["full"]["strat_maxdd"])),
    ("full spy mdd", main["full"]["spy_maxdd"], out["full"]["spy_maxdd"], cmp3(main["full"]["spy_maxdd"], out["full"]["spy_maxdd"])),
]
print("\n=== COMPARISON (main vs recheck, tolerance 0.0005) ===")
allok = True
for name, a, b, ok in checks:
    print(f"{name:20s} main={a} recheck={b} {'OK' if ok else 'MISMATCH'}")
    allok = allok and bool(ok)
print("ALL MATCH:", allok)
