"""Independent recheck of r15-minervini-template (seed 20261111 pick).
Written from scratch: no import of lib.py, no reuse of backtest_minervini.py.
SMA via cumulative sums; RS percentile via manual argsort; Sharpe/split/bear/maxDD
recomputed with explicit formulas. Compares every reported number to
results_minervini.json and prints MATCH/MISMATCH per field.
"""
import pandas as pd, numpy as np, json

panel = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-10-30"]
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-10-30"]
panel = panel.reindex(spy.index)
P = panel.values  # (n_days, n_stocks)
cols = list(panel.columns)
tdays = panel.index
n, m = P.shape

def sma(arr, w):
    out = np.full_like(arr, np.nan, dtype=float)
    c = np.nancumsum(np.where(np.isnan(arr), 0.0, arr))
    cnt = np.nancumsum((~np.isnan(arr)).astype(float))
    # cumsum over rows
    cs = np.vstack([np.zeros((1, m)), np.cumsum(np.where(np.isnan(arr), 0.0, arr), axis=0)])
    cc = np.vstack([np.zeros((1, m)), np.cumsum((~np.isnan(arr)).astype(float), axis=0)])
    num = cs[w:] - cs[:-w]
    den = cc[w:] - cc[:-w]
    out[w - 1:] = np.where(den >= w * 0.9, num / np.maximum(den, 1), np.nan)
    return out

def rollmax(arr, w):
    out = np.full_like(arr, np.nan, dtype=float)
    for i in range(w - 1, n):
        out[i] = np.nanmax(arr[i - w + 1:i + 1], axis=0)
    return out

def rollmin(arr, w):
    out = np.full_like(arr, np.nan, dtype=float)
    for i in range(w - 1, n):
        out[i] = np.nanmin(arr[i - w + 1:i + 1], axis=0)
    return out

s50, s150, s200 = sma(P, 50), sma(P, 150), sma(P, 200)
h52, l52 = rollmax(P, 252), rollmin(P, 252)
ret121 = P[:-21] / P[252 - 21:-21] if False else None
# 12-1m return: price 21d ago / price 252d ago - 1, aligned to current row
r121 = np.full_like(P, np.nan, dtype=float)
r121[252:] = P[252 - 21:-21] / P[:-252] - 1
dret = np.vstack([np.full((1, m), np.nan), P[1:] / P[:-1] - 1])

# month-ends (last trading day)
me_idx = []
for per in pd.period_range(tdays[0].to_period("M"), tdays[-1].to_period("M"), freq="M"):
    sel = np.where(tdays.to_period("M") == per)[0]
    me_idx.append(sel[-1])
decisions = [i for i in me_idx if tdays[i] >= pd.Timestamp("2007-01-31") and tdays[i] <= pd.Timestamp("2026-09-30")]

strat = np.zeros(n)
cost = np.zeros(n)
trades = 0
prev_w = {}
sel_counts = []
entry_px = {}
active = {}
for di, mi in enumerate(decisions):
    pos = mi
    if pos < 252:
        continue
    px = P[pos]
    cond = (
        (px > s150[pos]) & (px > s200[pos]) &
        (s150[pos] > s200[pos]) &
        (s200[pos] > s200[pos - 21]) &
        (s50[pos] > s150[pos]) & (s50[pos] > s200[pos]) &
        (px > s50[pos]) &
        (px > l52[pos] * 1.30) &
        (px > h52[pos] * 0.75)
    )
    cand = np.where(cond)[0]
    r = r121[pos, cand]
    valid = ~np.isnan(r)
    cand, r = cand[valid], r[valid]
    order = np.argsort(r)
    ranks = np.empty(len(r))
    ranks[order] = (np.arange(len(r)) + 1) / len(r)  # percentile
    elig = cand[ranks >= 0.70]
    top = elig[np.argsort(r[ranks >= 0.70])[::-1][:20]]
    sel_counts.append(len(top))
    w = {cols[t]: 1.0 / len(top) for t in top} if len(top) else {}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    prev_w = w
    # turnover cost on first day of holding month
    # store holdings for daily sim (holding days resolved in second pass)
    if di == 0:
        holdings_list = []
    holdings_list.append((mi, [cols[t] for t in top]))


# holding days for decision at me_idx position k: trading days (me_idx[k], me_idx[k+1]]
def hold_idx(k):
    end = me_idx[k + 1] if k + 1 < len(me_idx) else n - 1
    return list(range(me_idx[k] + 1, end + 1))

# second pass: turnover costs + daily sim with stops
prev_w = {}
cost = np.zeros(n)
for mi, top in holdings_list:
    w = {t: 1.0 / len(top) for t in top} if top else {}
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    hd = hold_idx([k for k, x in enumerate(me_idx) if x == mi][0])
    if hd:
        cost[hd[0]] += (buys + sells) * 0.0005
    prev_w = w

strat = np.zeros(n)
entry_px = {}
for mi, top in holdings_list:
    hd = hold_idx([k for k, x in enumerate(me_idx) if x == mi][0])
    if not hd:
        continue
    new_entry = {}
    for t in top:
        j = cols.index(t)
        new_entry[t] = entry_px.get(t, P[mi, j])
    entry_px = new_entry
    w = 1.0 / len(top) if top else 0.0
    act = {t: (w, entry_px[t]) for t in top}
    pend = set()
    for i in hd:
        r = 0.0
        for t, (wt, entry) in act.items():
            j = cols.index(t)
            if not np.isnan(dret[i, j]):
                r += wt * dret[i, j]
        strat[i] += r
        if pend:
            c = sum(act[t][0] for t in pend if t in act) * 0.0005
            cost[i] += c
            for t in pend:
                act.pop(t, None)
            pend = set()
        for t, (wt, entry) in list(act.items()):
            j = cols.index(t)
            if P[i, j] < entry * 0.925:
                pend.add(t)

strat = strat - cost
mask = (tdays >= pd.Timestamp("2007-02-01")) & (tdays <= pd.Timestamp("2026-10-31"))
sd = pd.Series(strat[mask], index=tdays[mask]).dropna()
print("strat daily n:", len(sd), sd.index.min().date(), "->", sd.index.max().date())
print("trades:", trades, "| avg selected:", float(np.mean(sel_counts)))

def sharpe(x, freq):
    x = np.asarray(x, dtype=float)
    x = x[~np.isnan(x)]
    return float(x.mean() / x.std(ddof=1) * np.sqrt(freq))

# monthly series
sm = sd.resample("M").apply(lambda x: (1 + x).prod() - 1)
spy_r = spy.pct_change().loc[sd.index]
spm = spy_r.resample("M").apply(lambda x: (1 + x).prod() - 1)
common = sm.index.intersection(spm.index)
sm, spm = sm.loc[common], spm.loc[common]
k = int(len(sm) * 0.8)
scr, hld = sm.iloc[:k], sm.iloc[k:]
bsc, bhd = spm.iloc[:k], spm.iloc[k:]
# bear days
dd = spy / spy.cummax() - 1
bm = (dd <= -0.20).loc[sd.index]
sb = sd[bm.values]
bb = spy_r[bm.values]
res = {
    "screen_sharpe": sharpe(scr, 12), "screen_spy": sharpe(bsc, 12),
    "screen_gate": max(0.6, sharpe(bsc, 12) + 0.5),
    "holdout_sharpe": sharpe(hld, 12), "holdout_spy": sharpe(bhd, 12),
    "holdout_gate": max(0.6, sharpe(bhd, 12) + 0.5),
    "bear_sharpe": sharpe(sb, 252), "bear_spy": sharpe(bb, 252),
    "full_sharpe": sharpe(sm, 12), "full_spy": sharpe(spm, 12),
    "strat_cum": float((1 + sm).prod() - 1), "spy_cum": float((1 + spm).prod() - 1),
    "strat_maxdd": float(((1 + sm).cumprod() / (1 + sm).cumprod().cummax() - 1).min()),
    "spy_maxdd": float(((1 + spm).cumprod() / (1 + spm).cumprod().cummax() - 1).min()),
    "months": len(sm), "trades": trades,
}
print(json.dumps(res, indent=2))
orig = json.load(open("results_minervini.json"))
cmp = {
    "screen_sharpe": orig["screen"]["strat_sharpe"], "screen_spy": orig["screen"]["spy_sharpe"],
    "screen_gate": orig["screen"]["gate"],
    "holdout_sharpe": orig["holdout"]["strat_sharpe"], "holdout_spy": orig["holdout"]["spy_sharpe"],
    "holdout_gate": orig["holdout"]["gate"],
    "bear_sharpe": orig["bear"]["strat_sharpe"], "bear_spy": orig["bear"]["spy_sharpe"],
    "full_sharpe": orig["full"]["strat_sharpe"], "full_spy": orig["full"]["spy_sharpe"],
    "strat_cum": orig["full"]["strat_cum"], "spy_cum": orig["full"]["spy_cum"],
    "strat_maxdd": orig["full"]["strat_maxdd"], "spy_maxdd": orig["full"]["spy_maxdd"],
    "months": orig["n_native"], "trades": orig["legs"],
}
print("\n=== comparison (recheck vs original, tol 1e-3) ===")
allok = True
for key in res:
    d = abs(res[key] - cmp[key])
    ok = d < 1e-3
    allok &= ok
    print(f"{key:16s} recheck={res[key]:.4f} orig={cmp[key]:.4f} diff={d:.5f} {'OK' if ok else 'MISMATCH'}")
print("ALL MATCH" if allok else "MISMATCH FOUND")
json.dump(res, open("recheck_minervini.json", "w"), indent=2)
