"""INDEPENDENT RECHECK of r21-neff-lowpe-yield (random pick, 2026-11-17).
Written from scratch: does NOT import lib or edgar_common. Re-implements
the Neff rule (PRE_REGISTER.md §3i), the May-rebalance engine, and the
report metrics from their definitions, using only the data files
(panel_close.pkl, SPY_daily.csv, annual_r21.pkl).
Compares 16 items vs results_neff.json (tolerance 5e-4 abs, legs/n exact).
"""
import json, pickle
import numpy as np
import pandas as pd

ROUND = "_work/2026-11-17-daily-digging/"
ANNUAL = pickle.load(open(ROUND + "annual_r21.pkl", "rb"))
PANEL = pd.read_pickle(ROUND + "panel_close.pkl").loc["2006-01-03":"2026-11-12"]
SPY_PX = pd.read_csv(ROUND + "SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-11-12"]
PANEL = PANEL.reindex(SPY_PX.index)
TDAYS = PANEL.index
DRET = PANEL.pct_change()


def sharpe(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))


def cumret(r):
    return float((1 + pd.Series(r).dropna()).prod() - 1)


def maxdd(r):
    eq = (1 + pd.Series(r).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())


def monthly(daily):
    return pd.Series(daily).dropna().resample("M").apply(lambda x: (1 + x).prod() - 1)


def may_first_td(year):
    m = TDAYS[(TDAYS.year == year) & (TDAYS.month == 5)]
    return m[0]


def next_td(d):
    i = TDAYS.searchsorted(d, side="right")
    return TDAYS[min(i, len(TDAYS) - 1)]


def latest_fy(t, rdate):
    df = ANNUAL.get(t)
    if df is None:
        return None
    filed = pd.to_datetime(df["filed"], errors="coerce")
    ok = df.index[filed < pd.Timestamp(rdate)]
    return int(ok.max()) if len(ok) else None


def price_before(t, rdate):
    s = PANEL[t].dropna()
    s = s[s.index < pd.Timestamp(rdate)]
    return float(s.iloc[-1]) if len(s) else None


# --- Neff selection (independent re-implementation of §3i) ---
holdings_list, cohort = [], []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None or (fy - 1) not in df.index:
            continue
        ni, ni_prev = df.at[fy, "ni"], df.at[fy - 1, "ni"]
        sh, sh_prev = df.at[fy, "shares_wa"], df.at[fy - 1, "shares_wa"]
        div = df.at[fy, "div"]
        if any(pd.isna(v) for v in (ni, ni_prev, sh, sh_prev)):
            continue
        if sh <= 0 or sh_prev <= 0 or ni_prev <= 0:
            continue
        eps = float(ni) / float(sh)
        eps_prev = float(ni_prev) / float(sh_prev)
        if eps <= 0 or eps_prev <= 0:
            continue
        g = eps / eps_prev - 1
        p = price_before(t, R)
        if p is None:
            continue
        sh_bs = df.at[fy, "shares"]
        sh_use = sh_bs if (pd.notna(sh_bs) and sh_bs > 0) else sh
        mc = p * float(sh_use)
        pe = p / eps
        divy = (0.0 if pd.isna(div) else float(div)) / mc
        rows.append((t, pe, g, divy, (g + divy) / pe))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "pe", "g", "divy", "ratio"]).set_index("t")
    med_pe, med_ratio = d["pe"].median(), d["ratio"].median()
    sel = d[(d["pe"] < 0.70 * med_pe) & (d["ratio"] > 1.5 * med_ratio)
            & (d["g"] > 0.07) & (d["g"] < 0.20)]
    if len(sel) == 0:
        print(y, "no passers")
        continue
    top = sorted(sel.nlargest(min(30, len(sel)), "ratio").index)
    holdings_list.append((R, top))
    cohort.append((y, len(rows), len(sel), len(top)))
print("rebalances:", len(holdings_list), "cohort:", cohort)

# --- equal-weight monthly engine (independent re-implementation) ---
strat = pd.Series(index=TDAYS, dtype=float)
cost_day, prev_w, legs = {}, {}, 0
execs = [(next_td(r), longs) for r, longs in holdings_list]
for i, (exec_day, longs) in enumerate(execs):
    w = {t: 1.0 / len(longs) for t in longs}
    keys = set(prev_w) | set(w)
    for k in keys:
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in keys)
    cost_day[exec_day] = turnover * 0.0005
    nxt = execs[i + 1][0] if i + 1 < len(execs) else next_td(pd.Timestamp("2026-11-30"))
    days = TDAYS[(TDAYS > exec_day) & (TDAYS <= nxt)]
    if days.empty:
        prev_w = w
        continue
    strat.loc[days] = DRET.loc[days, longs].mean(axis=1, skipna=True)
    prev_w = w
strat = strat.dropna()
for d, c in cost_day.items():
    if d in strat.index:
        strat.loc[d] -= c
print("strat daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date(), "legs:", legs)

# --- report metrics (independent re-implementation of lib.report) ---
strat_m = monthly(strat)
spy_m = monthly(SPY_PX.pct_change().loc[strat.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
k = int(len(strat_m) * 0.8)
s_scr, s_hold = strat_m.iloc[:k], strat_m.iloc[k:]
b_scr, b_hold = spy_m.iloc[:k], spy_m.iloc[k:]
px = SPY_PX.sort_index()
dd = px / px.cummax() - 1
bear_idx = strat.index[dd.loc[strat.index] <= -0.20]
s_bear = strat.loc[bear_idx]
b_bear = SPY_PX.pct_change().loc[bear_idx]

recheck = {
    "legs": legs,
    "screen_strat": sharpe(s_scr, 12), "screen_spy": sharpe(b_scr, 12),
    "screen_gate": max(0.6, (sharpe(b_scr, 12) or 0) + 0.5),
    "holdout_strat": sharpe(s_hold, 12), "holdout_spy": sharpe(b_hold, 12),
    "holdout_gate": max(0.6, (sharpe(b_hold, 12) or 0) + 0.5),
    "bear_n": int(len(s_bear)), "bear_strat": sharpe(s_bear, 252),
    "bear_spy": sharpe(b_bear, 252),
    "full_strat": sharpe(strat_m, 12), "full_spy": sharpe(spy_m, 12),
    "strat_cum": cumret(strat_m), "spy_cum": cumret(spy_m),
    "strat_maxdd": maxdd(strat_m), "spy_maxdd": maxdd(spy_m),
}
orig = json.load(open(ROUND + "results_neff.json"))
expected = {
    "legs": orig["legs"],
    "screen_strat": orig["screen"]["strat_sharpe"], "screen_spy": orig["screen"]["spy_sharpe"],
    "screen_gate": orig["screen"]["gate"],
    "holdout_strat": orig["holdout"]["strat_sharpe"], "holdout_spy": orig["holdout"]["spy_sharpe"],
    "holdout_gate": orig["holdout"]["gate"],
    "bear_n": orig["bear"]["n_days"], "bear_strat": orig["bear"]["strat_sharpe"],
    "bear_spy": orig["bear"]["spy_sharpe"],
    "full_strat": orig["full"]["strat_sharpe"], "full_spy": orig["full"]["spy_sharpe"],
    "strat_cum": orig["full"]["strat_cum"], "spy_cum": orig["full"]["spy_cum"],
    "strat_maxdd": orig["full"]["strat_maxdd"], "spy_maxdd": orig["full"]["spy_maxdd"],
}
print("months (recheck):", len(strat_m), "vs orig n_native:", orig["n_native"])
n_match = 0
for key in expected:
    a, b = recheck[key], expected[key]
    ok = (a == b) if isinstance(b, int) else (a is not None and b is not None and abs(a - b) <= 5e-4)
    n_match += ok
    print(f"  {key:15s} recheck={a!r:>22} orig={b!r:>22} {'OK' if ok else 'MISMATCH'}")
print(f"RECHECK: {n_match}/16 match")
json.dump({"recheck": recheck, "expected": expected, "n_match": n_match},
          open(ROUND + "recheck_neff.json", "w"), indent=2)
