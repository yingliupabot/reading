"""Independent recheck of r24-bool-mom-lowvol. Does NOT import lib or
r23_common: reimplements Sharpe/cumret/maxdd/split80/bear-mask inline and
rebuilds the strategy from the raw panel_close.pkl + SPY_daily.csv.
Compares 19 items against results_r24-bool-mom-lowvol.json:
legs, screen (strat/spy Sharpe, gate, pass), holdout (same 4),
bear (n_days, strat/spy Sharpe, pass), full (strat/spy Sharpe, strat/spy cum,
strat/spy maxdd) — 1+4+4+4+6 = 19. (r23's recheck counted 16 fields for its
item; this item reports 19 because full maxdd is also checked.)
Random draw: seed 20261120 over the 7 numbered r24 items."""
import pandas as pd, numpy as np, json, math

# --- independent helpers (no lib) ---
def shp(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

def cum(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def mdd(r):
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return None
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())

def split80(s):
    s = pd.Series(s).dropna()
    k = int(len(s) * 0.8)
    return s.iloc[:k], s.iloc[k:]

# --- raw data ---
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
CAL = spy.index
panel = pd.read_pickle("panel_close.pkl").reindex(CAL)
ret = panel.pct_change(fill_method=None)
me = pd.Series(CAL).groupby(CAL.to_period("M")).max()
me = pd.DatetimeIndex(me.values)
me = me[me <= pd.Timestamp("2026-10-30")]
mec = panel.loc[me].copy()
mec.index = mec.index.to_period("M")
hist = panel.notna().cumsum()
vol252 = ret.rolling(252).std()
valid252 = ret.notna().rolling(252).sum()

signals = []
for e in me:
    if e < pd.Timestamp("2007-02-28") or e > pd.Timestamp("2026-09-30"):
        continue
    p = e.to_period("M")
    elig = (hist.loc[e] >= 252) & (valid252.loc[e] >= 150)
    mom = mec.loc[p - 1] / mec.loc[p - 13] - 1
    vol = vol252.loc[e]
    m = mom[elig & mom.notna()]
    v = vol[elig & vol.notna() & mom.notna()]
    hi = np.nanpercentile(m.values, 90)
    lo = np.nanpercentile(m.values, 10)
    vm = np.nanmedian(v.values)
    longs = m[(m >= hi) & (v < vm)].index.tolist()
    shorts = m[(m <= lo) & (v > vm)].index.tolist()
    w = pd.Series(0.0, index=panel.columns)
    if longs:
        w.loc[longs] = 0.5 / len(longs)
    if shorts:
        w.loc[shorts] = -0.5 / len(shorts)
    signals.append((e, w))
print("signals:", len(signals))
assert len(signals) == 236

strat = pd.Series(index=CAL, dtype=float)
costs = {}
legs = 0
prev = None
for k, (e, w) in enumerate(signals):
    ex = CAL[CAL >= (e + pd.offsets.MonthBegin(1))][0]
    if k + 1 < len(signals):
        nx = CAL[CAL >= (signals[k + 1][0] + pd.offsets.MonthBegin(1))][0]
    else:
        nx = pd.Timestamp("2026-10-31")
    days = CAL[(CAL > ex) & (CAL <= nx)]
    legs += int((w != 0).sum())
    to = float((w - prev).abs().sum()) if prev is not None else float(w.abs().sum())
    if to > 0:
        costs[ex] = to * 0.0005
    strat.loc[days] = (ret.loc[days].fillna(0.0) * w).sum(axis=1)
    prev = w
strat = strat.dropna()
for d, c in costs.items():
    if d in strat.index:
        strat.loc[d] -= c

def mret(s):
    return s.resample("M").apply(lambda x: (1 + x).prod() - 1)

sm = mret(strat)
bm = mret(spy.pct_change().loc[strat.index])
common = sm.index.intersection(bm.index)
sm, bm = sm.loc[common], bm.loc[common]
ss, sh = split80(sm)
bs, bh = split80(bm)
# bear segment: SPY drawdown >= 20% days, daily returns, freq 252
px = pd.Series(spy).sort_index()
dd = px / px.cummax() - 1
bear_days = dd[dd <= -0.20].index
idx = strat.index.intersection(bear_days)
sb = strat.loc[idx]
bb = spy.pct_change().loc[idx]

mine = {
    "legs": int(legs),
    "screen_strat": shp(ss, 12), "screen_spy": shp(bs, 12),
    "screen_gate": max(0.6, (shp(bs, 12) or 0) + 0.5),
    "screen_pass": bool(shp(ss, 12) is not None and shp(ss, 12) >= max(0.6, (shp(bs, 12) or 0) + 0.5)),
    "holdout_strat": shp(sh, 12), "holdout_spy": shp(bh, 12),
    "holdout_gate": max(0.6, (shp(bh, 12) or 0) + 0.5),
    "holdout_pass": bool(shp(sh, 12) is not None and shp(sh, 12) >= max(0.6, (shp(bh, 12) or 0) + 0.5)),
    "bear_n": int(len(sb)),
    "bear_strat": shp(sb, 252), "bear_spy": shp(bb, 252),
    "bear_pass": bool(shp(sb, 252) is not None and shp(bb, 252) is not None and shp(sb, 252) >= shp(bb, 252)),
    "full_strat": shp(sm, 12), "full_spy": shp(bm, 12),
    "full_strat_cum": cum(sm), "full_spy_cum": cum(bm),
    "full_strat_mdd": mdd(sm), "full_spy_mdd": mdd(bm),
}
orig = json.load(open("results_r24-bool-mom-lowvol.json"))
theirs = {
    "legs": orig["legs"],
    "screen_strat": orig["screen"]["strat_sharpe"],
    "screen_spy": orig["screen"]["spy_sharpe"],
    "screen_gate": orig["screen"]["gate"],
    "screen_pass": orig["screen"]["pass"],
    "holdout_strat": orig["holdout"]["strat_sharpe"],
    "holdout_spy": orig["holdout"]["spy_sharpe"],
    "holdout_gate": orig["holdout"]["gate"],
    "holdout_pass": orig["holdout"]["pass"],
    "bear_n": orig["bear"]["n_days"],
    "bear_strat": orig["bear"]["strat_sharpe"],
    "bear_spy": orig["bear"]["spy_sharpe"],
    "bear_pass": orig["bear"]["pass"],
    "full_strat": orig["full"]["strat_sharpe"],
    "full_spy": orig["full"]["spy_sharpe"],
    "full_strat_cum": orig["full"]["strat_cum"],
    "full_spy_cum": orig["full"]["spy_cum"],
    "full_strat_mdd": orig["full"]["strat_maxdd"],
    "full_spy_mdd": orig["full"]["spy_maxdd"],
}
n_ok = 0
detail = {}
for k in theirs:
    a, b = mine[k], theirs[k]
    if isinstance(a, bool) or isinstance(b, bool):
        ok = (a == b)
    elif isinstance(a, int):
        ok = (a == b)
    else:
        ok = (a is None and b is None) or (
            a is not None and b is not None and abs(a - b) < 1e-9)
    detail[k] = {"mine": a, "theirs": b, "match": bool(ok)}
    n_ok += int(ok)
print(json.dumps(detail, indent=2))
print(f"RECHECK: {n_ok}/{len(theirs)} match")
json.dump({"n_match": n_ok, "n_total": len(theirs), "detail": detail},
          open("recheck_bool-mom-lowvol.json", "w"), indent=2)
