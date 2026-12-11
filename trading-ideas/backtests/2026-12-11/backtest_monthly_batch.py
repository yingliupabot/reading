"""Monthly batch: r192 Sadek S2, r193 Carlson Adaptive 60/40, r195 HAA Simple Upgrade.
PRE_REGISTER_batch1.md. Monthly decisions at month-end close, held next month.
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
    """Monthly returns: fund where available, else proxy*scale."""
    fr = mret(adj[fund]) if fund in adj else pd.Series(dtype=float)
    pr = mret(adj[proxy]) * scale if proxy in adj else pd.Series(dtype=float)
    out = pr.copy()
    out.loc[fr.dropna().index] = fr.dropna()
    return out.sort_index()

def tot(ret, n):
    """n-month total return from monthly return series."""
    p = (1 + ret).cumprod()
    return p / p.shift(n) - 1

def run_monthly(name, weights_df, spy_ret, start, end, ff="M", has_short=False):
    """weights_df: index=decision month-end, columns=tickers, rows sum to ~1.
    Returns are for the month AFTER the decision month."""
    w = weights_df.loc[start:end]
    # held months = month after each decision; dates are held month-END dates
    held = w.index + pd.offsets.MonthEnd(1)
    # strategy monthly return
    rets = {}
    for t in w.columns:
        rets[t] = mret(adj[t]) if t in adj else None
    # BIL sleeve: fund returns where available, else RF monthly
    bil_ret = mret(adj["BIL"])
    strat = []
    turn = []
    prev_w = None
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
        if prev_w is None:
            turn.append(float(np.abs(w.iloc[i].values).sum()))
        else:
            turn.append(float(np.abs(w.iloc[i].values - prev_w).sum()))
        prev_w = w.iloc[i].values
    dates = held[:len(strat)]
    strat = np.array(strat, float)
    turn = np.array(turn, float)
    sp = spy_r.reindex(dates).values.astype(float)
    n = len(dates)
    split = int(0.7 * n)
    spy_mclose = mclose(adj["SPY"]).reindex(dates)
    bear = (spy_mclose / spy_mclose.cummax() - 1.0 <= -0.20).values
    out, rf_p = cb.run_gate(strat - turn * 0.0005, sp, dates, split,
                            periods_per_year=12, bear_mask=bear,
                            turnover_per_year=float(turn.sum() / (n / 12.0)),
                            cost_bps=5, label="只当组合零件", ff_freq=ff,
                            has_short_leg=has_short)
    stress = cb.stress_test(strat, sp, dates, split, turn, periods_per_year=12,
                            bear_mask=bear, ff_freq=ff, has_short_leg=has_short)
    out["stress"] = {str(k): {"tier": v["tier"], "reason": v["reason"],
                              "t_gate": v["full"]["t_gate"],
                              "holdout_t": v["holdout"]["t_gate"],
                              "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                              "holdout_alpha_ann": v["holdout"]["alpha_annual"]} for k, v in stress.items()}
    if stress[10]["tier"] == "killed" and out["tier"] != "killed":
        out["tier"] = "killed"
        out["reason"] = "10bps 压力测试不过：" + stress[10]["reason"]
        out["killed_by"] = "cost_stress_10bps"
    # legs: count weight-vector changes (library convention: legs = sleeve-change
    # events; r17-haa-simple 105, r124 34, r185 80)
    ch = sum(1 for a, b in zip(w.values, w.values[1:]) if np.abs(a - b).sum() > 1e-9)
    out["trades"] = {"months": int(n), "switches": int(ch), "legs": int(1 + ch)}
    out["turnover_per_year"] = float(turn.sum() / (n / 12.0))
    # trade-count gate (library convention: legs = sleeve-change events;
    # r17-haa-simple 105, r124 34, r185 80): <100 -> blocked, numbers exploratory
    if int(1 + ch) < 100:
        out["tier"] = "blocked"
        out["reason"] = ("交易数 %d 腿 <100 下限，直接判 blocked（点估计仅作探索性参考，"
                         "不算合规、不记 win、不计入本轮 8 条测试量）" % int(1 + ch))
        out["exploratory"] = True
    cb.write_results("results_%s_5bps.json" % name, out)
    print("n months:", n, "split:", split, dates[split].date(), "switches:", ch)
    return out

_RF_MONTH_CACHE = {}
def rf_daily_series(held_month_end):
    """Monthly RF for held month: compound daily RF over (prev month-end, held month-end]."""
    if held_month_end in _RF_MONTH_CACHE:
        return _RF_MONTH_CACHE[held_month_end]
    prev = held_month_end - pd.offsets.MonthEnd(1)
    g = 1.0
    for d, v in rf_daily.items():
        dd = pd.Timestamp(d)
        if prev < dd <= held_month_end:
            g *= 1.0 + v
    # after the file's last date, fill with last value per weekday
    last_d = max(rf_daily)
    if held_month_end > pd.Timestamp(last_d):
        n = sum(1 for j in range(1, (held_month_end - max(prev, pd.Timestamp(last_d))).days + 1)
                if (max(prev, pd.Timestamp(last_d)) + pd.Timedelta(days=j)).weekday() < 5)
        g *= (1.0 + rf_daily[last_d]) ** n
    v = float(g - 1.0)
    _RF_MONTH_CACHE[held_month_end] = v
    return v

# ---------------- r192 Sadek ----------------
UNIV = ["IVW","IWF","VUG","MGK","VOO","FDVV","VEU","VXUS","IXUS","BND","AGG","LQD","IEI","USMV"]
PROXY = {"MGK": ("VUG", 1.0), "USMV": ("SPY", 0.75), "IXUS": ("VEU", 1.0),
         "FDVV": ("DVY", 1.0), "VOO": ("SPY", 1.0), "VXUS": ("VEU", 1.0),
         "VEU": ("EFA", 1.0), "BND": ("AGG", 1.0), "IEI": ("IEF", 0.7)}
rets = {}
for t in UNIV:
    if t in PROXY:
        rets[t] = splice_ret(t, PROXY[t][0], PROXY[t][1])
    else:
        rets[t] = mret(adj[t])
# synthetic price levels for the 6-month average filter
price = {t: (1 + rets[t].dropna()).cumprod() * 100.0 for t in UNIV}
score = {}
for t in UNIV:
    r = rets[t]
    score[t] = 0.4*tot(r,1) + 0.3*tot(r,3) + 0.2*tot(r,6) + 0.1*tot(r,9)
S = pd.DataFrame(score)
W = pd.DataFrame(0.0, index=S.index, columns=UNIV + ["BIL"])
WTS = [0.533, 0.267, 0.133, 0.067]
for d in S.index:
    row = S.loc[d].dropna()
    if len(row) < 4:
        continue
    top4 = row.sort_values(ascending=False).head(4).index.tolist()
    for j, t in enumerate(top4):
        # filter: close below avg of last 6 month-end closes (incl current)
        px = price[t].loc[:d]
        if len(px) >= 6 and px.iloc[-1] < px.iloc[-6:].mean():
            W.loc[d, "BIL"] += WTS[j]
        else:
            W.loc[d, t] += WTS[j]
W = W.loc["2007-01-31":"2026-11-30"]
W = W[(W.sum(axis=1) > 0)]
print("r192 decisions:", len(W), W.index[0].date(), "->", W.index[-1].date())
out188 = run_monthly("r192-sadek-diversified-momentum", W, None, "2007-01-31", "2026-11-30")

# ---------------- r193 Carlson ----------------
r_tlt = mret(adj["TLT"]); r_gld = mret(adj["GLD"]); r_dbc = mret(adj["DBC"])
r_gldm = splice_ret("GLDM", "GLD"); r_pdbc = splice_ret("PDBC", "DBC")
def avg_mom(r):
    return (tot(r,1) + tot(r,3) + tot(r,6) + tot(r,12)) / 4
M = pd.DataFrame({"TLT": avg_mom(r_tlt), "GLDM": avg_mom(r_gldm), "PDBC": avg_mom(r_pdbc)})
Wc = pd.DataFrame(0.0, index=M.index, columns=["SPY","TLT","GLDM","PDBC"])
for d in M.index:
    row = M.loc[d].dropna()
    if len(row) < 3:
        continue
    best = row.sort_values(ascending=False).index[0]
    Wc.loc[d, "SPY"] = 0.6
    Wc.loc[d, best] = 0.4
Wc = Wc.loc["2007-01-31":"2026-11-30"]
Wc = Wc[(Wc.sum(axis=1) > 0)]
print("r193 decisions:", len(Wc), Wc.index[0].date(), "->", Wc.index[-1].date())
out189 = run_monthly("r193-carlson-adaptive-6040", Wc, None, "2007-01-31", "2026-11-30")

# ---------------- r195 HAA Simple Upgrade ----------------
# IEMG proxied by EEM (MSCI EM; IEMG is MSCI EM IMI) - same proxy as canary leg
adj["IEMG"] = adj["EEM"]
def s13612_ret(r):
    return tot(r,1) + tot(r,3) + tot(r,6) + tot(r,12)
def w13612_ret(r):
    return 12*tot(r,1) + 4*tot(r,3) + 2*tot(r,6) + tot(r,12)
r_spy = mret(adj["SPY"]); r_tip = mret(adj["TIP"]); r_ief = mret(adj["IEF"])
r_qqq = mret(adj["QQQ"]); r_eem = mret(adj["EEM"]); r_vea = mret(adj["VEA"])
r_agg = mret(adj["AGG"]); r_bil = mret(adj["BIL"])
# BIL before 2007-05: use RF monthly
r_bil_full = r_bil.copy()
# fill BIL early months with RF
rf_m = pd.Series({d: rf_daily_series(d) for d in pd.date_range("2005-01-31", "2007-06-30", freq="ME")})
r_bil_full = r_bil_full.combine_first(rf_m)
s_tip = s13612_ret(r_tip); s_spy = s13612_ret(r_spy)
s_ief = s13612_ret(r_ief); s_bil = s13612_ret(r_bil_full)
can = pd.DataFrame({"SPY": w13612_ret(r_spy), "IEFA": w13612_ret(r_vea),
                    "IEMG": w13612_ret(r_eem), "AGG": w13612_ret(r_agg)})
avg3 = pd.DataFrame({"SPY": (tot(r_spy,3)+tot(r_spy,6)+tot(r_spy,12))/3,
                     "QQQ": (tot(r_qqq,3)+tot(r_qqq,6)+tot(r_qqq,12))/3,
                     "IEMG": (tot(r_eem,3)+tot(r_eem,6)+tot(r_eem,12))/3})
Wh = pd.DataFrame(0.0, index=can.index, columns=["SPY","QQQ","IEMG","IEF","BIL"])
for d in can.index:
    if pd.isna(s_tip.get(d)) or pd.isna(s_spy.get(d)):
        continue
    if s_tip.get(d) <= 0 or s_spy.get(d) <= 0:
        Wh.loc[d, "IEF" if s_ief.get(d, -9e9) >= s_bil.get(d, -9e9) else "BIL"] = 1.0
    elif can.loc[d].notna().all() and (can.loc[d] > 0).all():
        best = avg3.loc[d].sort_values(ascending=False).index[0]
        Wh.loc[d, best] = 1.0
    else:
        Wh.loc[d, "SPY"] = 1.0
Wh = Wh.loc["2008-08-31":"2026-11-30"]
Wh = Wh[(Wh.sum(axis=1) > 0)]
print("r195 decisions:", len(Wh), Wh.index[0].date(), "->", Wh.index[-1].date())
out191 = run_monthly("r195-haa-simple-upgrade", Wh, None, "2008-08-31", "2026-11-30")
