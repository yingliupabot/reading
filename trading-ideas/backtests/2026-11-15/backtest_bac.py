"""r19-bac: Betting Against Correlation (Asness et al. 2017, JFE), simplified
version pre-registered (equal-weight quintile legs + beta scaling, instead of
rank-weighting). Monthly: trailing 252 trading days of daily returns;
5 vol quintiles; within each, long lowest-correlation quintile / short
highest-correlation quintile (correlation to SPY, trailing 252d); each side
scaled to trailing beta=1 (side beta = equal-weighted mean of member betas);
BAC = equal-weighted mean of the 5 hedged group portfolios.
Universe: S&P 500 constituents in the sector map (current constituents;
survivorship bias noted). Execution: month-end signal, next trading day
close; cost 5bps on turnover. Window 2007-01 -> 2026-10.
Zero-net-investment return series, treated as an asset per r2 precedent.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import PANEL, SECTOR, TDAYS, SPY_PX
from lib import report, monthly_returns

UNIVERSE = sorted(set(SECTOR.keys()) & set(PANEL.columns))
print("universe:", len(UNIVERSE))
DRET = PANEL[UNIVERSE].pct_change()
SPY_RET = SPY_PX.pct_change().reindex(TDAYS)

_tmp = pd.Series(TDAYS, index=TDAYS)
me_td = _tmp.groupby(_tmp.index.to_period("M")).max()
decisions = [m for m in me_td if m >= pd.Timestamp("2006-12-29") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

def weights_at(m):
    i = TDAYS.get_loc(m)
    if i < 252:
        return {}
    win = DRET.iloc[i - 251:i + 1]
    spy_w = SPY_RET.iloc[i - 251:i + 1]
    # need full history in window
    ok = win.notna().sum() == 252
    cols = [c for c in win.columns if ok[c]]
    if len(cols) < 100:
        return {}
    sub = win[cols]
    vol = sub.std(ddof=1)
    # correlation and beta vs SPY (dropna pairwise -- window is complete for cols)
    spy_arr = spy_w.values
    spy_var = np.var(spy_arr, ddof=1)
    corr, beta = {}, {}
    for c in cols:
        x = sub[c].values
        corr[c] = float(np.corrcoef(x, spy_arr)[0, 1])
        beta[c] = float(np.cov(x, spy_arr, ddof=1)[0, 1] / spy_var)
    df = pd.DataFrame({"vol": vol, "corr": corr, "beta": beta})
    df = df.replace([np.inf, -np.inf], np.nan).dropna()
    if len(df) < 100:
        return {}
    df["vq"] = pd.qcut(df["vol"], 5, labels=False, duplicates="drop")
    w = {}
    for g in sorted(df["vq"].unique()):
        sub_g = df[df["vq"] == g]
        if len(sub_g) < 10:
            continue
        lo_q = sub_g["corr"].quantile(0.2)
        hi_q = sub_g["corr"].quantile(0.8)
        longs = sub_g[sub_g["corr"] <= lo_q].index.tolist()
        shorts = sub_g[sub_g["corr"] >= hi_q].index.tolist()
        if not longs or not shorts:
            continue
        b_l = sub_g.loc[longs, "beta"].mean()
        b_s = sub_g.loc[shorts, "beta"].mean()
        if b_l <= 0.05 or b_s <= 0.05:
            continue
        # group weight 1/5 in the BAC average; side scaled to beta 1
        for t in longs:
            w[t] = w.get(t, 0.0) + (1.0 / 5.0) * (1.0 / len(longs)) * (1.0 / b_l)
        for t in shorts:
            w[t] = w.get(t, 0.0) - (1.0 / 5.0) * (1.0 / len(shorts)) * (1.0 / b_s)
    return w

def next_td(d):
    i = TDAYS.searchsorted(d, side="right")
    return TDAYS[min(i, len(TDAYS) - 1)]

strat_daily = pd.Series(index=TDAYS, dtype=float)
cost_day, legs = {}, 0
prev_w = {}
for i, m in enumerate(decisions):
    w = weights_at(m)
    exec_day = next_td(m)
    for k in set(prev_w) | set(w):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost_day[exec_day] = turnover * 0.0005
    nxt = next_td(decisions[i + 1]) if i + 1 < len(decisions) else TDAYS[-1]
    days = TDAYS[(TDAYS > exec_day) & (TDAYS <= nxt)]
    if len(days) == 0 or not w:
        prev_w = w
        continue
    r = DRET.loc[days, list(w.keys())]
    strat_daily.loc[days] = (r * pd.Series(w)).sum(axis=1, skipna=True)
    prev_w = w
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(SPY_RET.loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
out = report("r19-bac", strat_daily, strat_m.loc[common], 12, SPY_PX, spy_m.loc[common], legs, "2007-01->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_bac.json", "w"), indent=2, ensure_ascii=False)
