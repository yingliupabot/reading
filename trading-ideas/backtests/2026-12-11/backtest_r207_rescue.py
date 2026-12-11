"""Rescue for r192 (Sadek S2 killed: full t=2.10, holdout t=0.83).
PRE_REGISTER_batch1.md r192 §14: single-defect fix = drop the T-bill filter
(pure top-4 hold). This script copies the r192 implementation verbatim
(score, top-4 weights, proxies, windows) and changes ONLY the filter branch:
a sleeve failing the 6-month-average test keeps its weight instead of going to BIL.
New id: r207 (tentative, re-take --next-id before publish).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
extra = pd.read_csv(os.path.join(ROUND, "_work", "panel_adj_extra.csv"), index_col=0, parse_dates=True)
extra2 = pd.read_csv(os.path.join(ROUND, "_work", "panel_adj_extra2.csv"), index_col=0, parse_dates=True)
for c in extra.columns: adj[c] = extra[c]
for c in extra2.columns: adj[c] = extra2[c]
rf_daily = cb.gate.load_rf_daily(cb.RF_CACHE)

def mclose(s):
    return s.resample("ME").last()

def mret(s):
    return mclose(s).pct_change()

def splice_ret(fund, proxy, scale=1.0):
    fr = mret(adj[fund]) if fund in adj else pd.Series(dtype=float)
    pr = mret(adj[proxy]) * scale if proxy in adj else pd.Series(dtype=float)
    out = pr.copy()
    out.loc[fr.dropna().index] = fr.dropna()
    return out.sort_index()

def tot(ret, n):
    p = (1 + ret).cumprod()
    return p / p.shift(n) - 1

_RF_MONTH_CACHE = {}
def rf_daily_series(held_month_end):
    if held_month_end in _RF_MONTH_CACHE:
        return _RF_MONTH_CACHE[held_month_end]
    prev = held_month_end - pd.offsets.MonthEnd(1)
    g = 1.0
    for d, v in rf_daily.items():
        dd = pd.Timestamp(d)
        if prev < dd <= held_month_end:
            g *= 1.0 + v
    last_d = max(rf_daily)
    if held_month_end > pd.Timestamp(last_d):
        n = sum(1 for j in range(1, (held_month_end - max(prev, pd.Timestamp(last_d))).days + 1)
                if (max(prev, pd.Timestamp(last_d)) + pd.Timedelta(days=j)).weekday() < 5)
        g *= (1.0 + rf_daily[last_d]) ** n
    v = float(g - 1.0)
    _RF_MONTH_CACHE[held_month_end] = v
    return v

def run_monthly(name, weights_df, start, end):
    w = weights_df.loc[start:end]
    held = w.index + pd.offsets.MonthEnd(1)
    rets = {t: mret(adj[t]) if t in adj else None for t in w.columns}
    bil_ret = mret(adj["BIL"])
    strat, turn, prev_w = [], [], None
    spy_r = mret(adj["SPY"])
    for i, d in enumerate(w.index):
        hm = held[i]
        if hm > pd.Timestamp(end):
            break
        r = 0.0
        for t in w.columns:
            wt = w.iloc[i][t]
            if wt == 0:
                continue
            if t == "BIL":
                rr = bil_ret.get(hm, np.nan)
                if pd.isna(rr):
                    rr = rf_daily_series(hm)
            else:
                rr = rets[t].get(hm, np.nan)
            if pd.isna(rr):
                rr = 0.0
            r += wt * rr
        strat.append(r)
        turn.append(float(np.abs(w.iloc[i].values).sum()) if prev_w is None
                    else float(np.abs(w.iloc[i].values - prev_w).sum()))
        prev_w = w.iloc[i].values
    dates = held[:len(strat)]
    strat = np.array(strat, float); turn = np.array(turn, float)
    sp = spy_r.reindex(dates).values.astype(float)
    n = len(dates); split = int(0.7 * n)
    spy_mclose = mclose(adj["SPY"]).reindex(dates)
    bear = (spy_mclose / spy_mclose.cummax() - 1.0 <= -0.20).values
    out, rf_p = cb.run_gate(strat - turn * 0.0005, sp, dates, split,
                            periods_per_year=12, bear_mask=bear,
                            turnover_per_year=float(turn.sum() / (n / 12.0)),
                            cost_bps=5, label="只当组合零件", ff_freq="M")
    stress = cb.stress_test(strat, sp, dates, split, turn, periods_per_year=12,
                            bear_mask=bear, ff_freq="M")
    out["stress"] = {str(k): {"tier": v["tier"], "reason": v["reason"],
                              "t_gate": v["full"]["t_gate"],
                              "holdout_t": v["holdout"]["t_gate"],
                              "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                              "holdout_alpha_ann": v["holdout"]["alpha_annual"]} for k, v in stress.items()}
    if stress[10]["tier"] == "killed" and out["tier"] != "killed":
        out["tier"] = "killed"; out["reason"] = "10bps 压力测试不过：" + stress[10]["reason"]
        out["killed_by"] = "cost_stress_10bps"
    ch = sum(1 for a, b in zip(w.values, w.values[1:]) if np.abs(a - b).sum() > 1e-9)
    out["trades"] = {"months": int(n), "switches": int(ch), "legs": int(1 + ch)}
    out["turnover_per_year"] = float(turn.sum() / (n / 12.0))
    cb.write_results("results_%s_5bps.json" % name, out)
    print("n months:", n, "split:", split, dates[split].date(), "switches:", ch)
    return out

# ---------------- r207: r192 minus the T-bill filter ----------------
UNIV = ["IVW", "IWF", "VUG", "MGK", "VOO", "FDVV", "VEU", "VXUS", "IXUS", "BND", "AGG", "LQD", "IEI", "USMV"]
PROXY = {"MGK": ("VUG", 1.0), "USMV": ("SPY", 0.75), "IXUS": ("VEU", 1.0),
         "FDVV": ("DVY", 1.0), "VOO": ("SPY", 1.0), "VXUS": ("VEU", 1.0),
         "VEU": ("EFA", 1.0), "BND": ("AGG", 1.0), "IEI": ("IEF", 0.7)}
rets = {}
for t in UNIV:
    if t in PROXY:
        rets[t] = splice_ret(t, PROXY[t][0], PROXY[t][1])
    else:
        rets[t] = mret(adj[t])
price = {t: (1 + rets[t].dropna()).cumprod() * 100.0 for t in UNIV}
score = {}
for t in UNIV:
    r = rets[t]
    score[t] = 0.4 * tot(r, 1) + 0.3 * tot(r, 3) + 0.2 * tot(r, 6) + 0.1 * tot(r, 9)
S = pd.DataFrame(score)
W = pd.DataFrame(0.0, index=S.index, columns=UNIV + ["BIL"])
WTS = [0.533, 0.267, 0.133, 0.067]
for d in S.index:
    row = S.loc[d].dropna()
    if len(row) < 4:
        continue
    top4 = row.sort_values(ascending=False).head(4).index.tolist()
    for j, t in enumerate(top4):
        # RESCUE CHANGE: filter removed — the sleeve keeps its weight even when
        # its close is below its 6-month average (r192 sent that weight to BIL).
        W.loc[d, t] += WTS[j]
W = W.loc["2007-01-31":"2026-11-30"]
W = W[(W.sum(axis=1) > 0)]
print("r207 decisions:", len(W), W.index[0].date(), "->", W.index[-1].date())
run_monthly("r207-sadek-s2-nofilter-rescue", W, "2007-01-31", "2026-11-30")
