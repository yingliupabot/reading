"""Independent recheck of r14-stride. Written from PRE_REGISTER.md only; does NOT
import lib.py. Compares every headline number to results_stride.json.
Differences vs main script (deliberate): Wilder ATR via explicit recursion with
20-day mean seed (main used pandas ewm alpha=1/20); gate math re-derived here.
"""
import pandas as pd, numpy as np, json

ASSETS = ["SPY", "EFA", "IEF", "TLT", "GLD", "SLV", "DBC", "UUP"]

def load(t):
    d = pd.read_csv(f"{t}_ohlc.csv", index_col=0, parse_dates=True)
    f = d["AdjClose"] / d["Close"]
    return d["AdjClose"], d["High"] * f, d["Low"] * f

spy_c, _, _ = load("SPY")
cal = spy_c.loc["2006-01-03":"2026-10-30"].index
spy_ret = spy_c.pct_change()

D = {}
for a in ASSETS:
    c, h, l = load(a)
    c, h, l = c.reindex(cal), h.reindex(cal), l.reindex(cal)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    # Wilder ATR: seed = mean of first 20 VALID TRs (skip leading NaNs for
    # late-starting assets), then ATR = (19*prev + TR)/20
    atr = pd.Series(np.nan, index=cal)
    vals = tr.values
    valid = np.where(~np.isnan(vals))[0]
    if len(valid) >= 20:
        s0 = valid[19]
        atr.iloc[s0] = np.mean(vals[valid[:20]])
        for i in range(s0 + 1, len(vals)):
            if np.isnan(vals[i]):
                atr.iloc[i] = atr.iloc[i - 1]
            else:
                atr.iloc[i] = (atr.iloc[i - 1] * 19 + vals[i]) / 20
    D[a] = {
        "c": c, "h": h, "l": l, "ret": c.pct_change(),
        "atr": atr,
        "sma": c.rolling(200).mean(),
        "hh": h.rolling(55).max().shift(1),
        "ll": l.rolling(20).min().shift(1),
    }

st = {a: [False, 0.0, None, None] for a in ASSETS}  # active, w, N, hh
pend = {}
strat = pd.Series(0.0, index=cal)
entries = exits = 0
for i, d in enumerate(cal):
    if i == 0:
        continue
    r = 0.0
    cost = 0.0
    for a in ASSETS:
        if st[a][0]:
            r += st[a][1] * D[a]["ret"].loc[d]
    for a, p in list(pend.items()):
        cost += (p[1] if p[0] == "enter" else st[a][1]) * 0.0005
    strat.loc[d] = r - cost
    entered = set()
    for a, p in list(pend.items()):
        if p[0] == "enter":
            st[a] = [True, p[1], p[2], D[a]["h"].loc[d]]
            entered.add(a)
            entries += 1
        else:
            st[a] = [False, 0.0, None, None]
            exits += 1
    pend = {}
    if i + 1 >= len(cal):
        break
    room = 1.0 - sum(st[a][1] for a in ASSETS if st[a][0])
    for a in ASSETS:
        dd = D[a]
        c = dd["c"].loc[d]
        if st[a][0]:
            if a not in entered:
                st[a][3] = max(st[a][3], dd["h"].loc[d])
                if pd.notna(dd["ll"].loc[d]) and c < dd["ll"].loc[d]:
                    pend[a] = ("exit",)
                elif pd.notna(st[a][3]) and pd.notna(dd["atr"].loc[d]) and c < st[a][3] - 2 * st[a][2]:
                    pend[a] = ("exit",)
        else:
            hh, sma, atr = dd["hh"].loc[d], dd["sma"].loc[d], dd["atr"].loc[d]
            if pd.notna(hh) and pd.notna(sma) and pd.notna(atr) and c > hh and c > sma and atr > 0:
                w = min(0.01 / (atr / c), 0.25, room)
                if w >= 0.02:
                    pend[a] = ("enter", w, atr)
                    room -= w

def shp(s, f):
    s = pd.Series(s).dropna()
    return float(s.mean() / s.std(ddof=1) * np.sqrt(f)) if len(s) > 1 and s.std(ddof=1) != 0 else None

def cum(s):
    return float((1 + pd.Series(s).dropna()).prod() - 1)

def mdd(s):
    eq = (1 + pd.Series(s).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

strat = strat.loc["2006-01-03":"2026-10-30"]
base = spy_ret.loc[strat.index]
n = len(strat)
k = int(n * 0.8)
ss, sh = strat.iloc[:k], strat.iloc[k:]
bs, bh = base.iloc[:k], base.iloc[k:]
# bear days
px = spy_c.sort_index()
dd = px / px.cummax() - 1
bear_idx = strat.index.intersection(dd[dd <= -0.20].index)
sb, bb = strat.loc[bear_idx], base.loc[bear_idx]

got = {
    "entries": entries, "exits": exits, "trades": entries + exits,
    "screen_strat": shp(ss, 252), "screen_spy": shp(bs, 252),
    "hold_strat": shp(sh, 252), "hold_spy": shp(bh, 252),
    "bear_strat": shp(sb, 252), "bear_spy": shp(bb, 252), "bear_n": len(bear_idx),
    "full_strat": shp(strat, 252), "full_spy": shp(base, 252),
    "cum_strat": cum(strat), "cum_spy": cum(base),
    "mdd_strat": mdd(strat), "mdd_spy": mdd(base),
}
main = json.load(open("results_stride.json"))
exp = {
    "entries": None, "exits": None, "trades": main["legs"],
    "screen_strat": main["screen"]["strat_sharpe"], "screen_spy": main["screen"]["spy_sharpe"],
    "hold_strat": main["holdout"]["strat_sharpe"], "hold_spy": main["holdout"]["spy_sharpe"],
    "bear_strat": main["bear"]["strat_sharpe"], "bear_spy": main["bear"]["spy_sharpe"],
    "bear_n": main["bear"]["n_days"],
    "full_strat": main["full"]["strat_sharpe"], "full_spy": main["full"]["spy_sharpe"],
    "cum_strat": main["full"]["strat_cum"], "cum_spy": main["full"]["spy_cum"],
    "mdd_strat": main["full"]["strat_maxdd"], "mdd_spy": main["full"]["spy_maxdd"],
}
print("key            recheck        main      diff")
ok = True
for key in exp:
    g, e = got[key], exp[key]
    if e is None:
        print(f"{key:14s} {g}  (no main value to compare)")
        continue
    d = abs(g - e)
    flag = "" if d < 0.005 else "  <-- MISMATCH"
    if d >= 0.005:
        ok = False
    print(f"{key:14s} {g:12.4f} {e:12.4f} {d:9.4f}{flag}")
print("ALL MATCH" if ok else "MISMATCH FOUND")
