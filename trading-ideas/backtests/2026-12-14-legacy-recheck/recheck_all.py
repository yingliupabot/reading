"""三条 legacy_win 的独立复核（2026-12-14）。不 import gate.py / lib_recheck.py / common_bt.py / factors.py。
从原始数据独立重建策略收益，用 statsmodels 重算 alpha、OLS t、NW t、分段 Sharpe，并在旧窗口上对旧发布数字。
RF：Ken French 日度文件（_work/ff5_daily.csv，本脚本自己解析）。"""
import os, json, glob, math
import numpy as np, pandas as pd, statsmodels.api as sm
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(H, "_work")
px = pd.read_csv(os.path.join(W, "px_etf.csv"), index_col=0, parse_dates=True)

def french_rf_daily():
    rows = []
    for line in open(os.path.join(W, "ff5_daily.csv")):
        p = [x.strip() for x in line.strip().split(",")]
        if len(p) >= 7 and len(p[0]) == 8 and p[0].isdigit():
            rows.append((pd.Timestamp(p[0]), float(p[6]) / 100))
    return pd.Series(dict(rows)).sort_index()
RF = french_rf_daily()

def rf_between(a, b):
    """(a, b] 上复利；超出文件末尾的工作日用最后一个值。"""
    s = RF[(RF.index > a) & (RF.index <= b)]
    g = float(np.prod(1 + s.values))
    if b > RF.index[-1]:
        extra = pd.bdate_range(max(a, RF.index[-1]) + pd.Timedelta(days=1), b)
        g *= (1 + RF.iloc[-1]) ** len(extra)
    return g - 1

def reg(y, x, rf, ppy):
    ye, xe = np.asarray(y) - rf, np.asarray(x) - rf
    X = sm.add_constant(xe)
    o = sm.OLS(ye, X).fit()
    L = int(math.floor(4 * (len(ye) / 100) ** (2 / 9)))
    nw = sm.OLS(ye, X).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": False})
    return {"alpha_annual": float(o.params[0] * ppy), "beta": float(o.params[1]), "t_ols": float(o.tvalues[0]), "t_nw": float(nw.tvalues[0]),
            "t_nw_small_sample_corr": float(sm.OLS(ye, X).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": True}).tvalues[0]), "nw_lag": L, "n": len(ye)}

def sh(r, ppy):
    r = np.asarray(r, float); return float(r.mean() / r.std(ddof=1) * math.sqrt(ppy))

def pack(y, x, rf, ppy, split, bear):
    y, x, rf, bear = map(np.asarray, (y, x, rf, bear))
    out = {"full": reg(y, x, rf, ppy), "holdout": reg(y[split:], x[split:], rf[split:], ppy), "split": int(split)}
    out["holdout"]["sharpe"] = sh(y[split:], ppy)
    seg = {"screen": slice(0, split), "holdout": slice(split, None), "full": slice(None)}
    out["sharpe"] = {k: [sh(y[v], ppy), sh(x[v], ppy)] for k, v in seg.items()}
    out["sharpe"]["bear"] = [sh(y[bear], ppy), sh(x[bear], ppy)]; out["sharpe"]["non_bear"] = [sh(y[~bear], ppy), sh(x[~bear], ppy)]
    out["n_bear"] = int(bear.sum())
    eq = np.cumprod(1 + y); eqx = np.cumprod(1 + x)
    out["cum"] = [float(eq[-1] - 1), float(eqx[-1] - 1)]
    out["maxdd"] = [float((eq / np.maximum.accumulate(eq) - 1).min()), float((eqx / np.maximum.accumulate(eqx) - 1).min())]
    return out

res = {}
# ===================== 1. momentum-regime-overlay =====================
SECT = ["XLC","XLY","XLP","XLE","XLF","XLV","XLI","XLB","XLRE","XLK","XLU"]
mpx = px.groupby([px.index.year, px.index.month]).tail(1)           # 每月最后一个交易日
mpx = mpx[mpx.index <= "2026-11-30"]
dates = list(mpx.index)
rets, spyr, rfr, flags, prev_w, tc = [], [], [], [], {}, []
for i in range(6, len(dates) - 1):
    d0, d1 = dates[i], dates[i + 1]
    if d1 < pd.Timestamp("2006-01-01"): continue
    mom = {}
    for s in SECT:
        a, b = mpx[s].iloc[i - 6], mpx[s].iloc[i]
        if not (np.isnan(a) or np.isnan(b)): mom[s] = b / a - 1
    neg = sum(1 for v in mom.values() if v < 0)
    if neg >= 6:
        top = sorted(mom, key=mom.get, reverse=True)[:3]; w = {t: 1 / 3 for t in top}
    else:
        w = {"SPY": 1.0}
    r = sum(wt * (mpx[t].iloc[i + 1] / mpx[t].iloc[i] - 1) for t, wt in w.items())
    turn = sum(abs(w.get(t, 0) - prev_w.get(t, 0)) for t in set(w) | set(prev_w))
    rets.append(r - turn * 5e-4); tc.append(turn); flags.append(neg >= 6)
    spyr.append(mpx["SPY"].iloc[i + 1] / mpx["SPY"].iloc[i] - 1)
    # 月度 RF：该日历月内 French 日度 RF 复利
    ms = d1.replace(day=1) - pd.Timedelta(days=1); me = d1 + pd.offsets.MonthEnd(0)
    rfr.append(rf_between(ms, me)); prev_w = w
n = len(rets); split = int(n * 0.7)
lvl = mpx["SPY"]; ddn = (lvl / lvl.cummax() - 1)
bear = (ddn.iloc[-n:] <= -0.2).values
res["momentum-regime-overlay"] = pack(rets, spyr, rfr, 12, split, bear); res["momentum-regime-overlay"].update({"n": n, "bear_regime_months": int(sum(flags))})

# ===================== 2. r3-fallen-angels =====================
p = px[["ANGL", "SPY", "HYG"]].dropna().loc[:"2026-11-30"]
r = p.pct_change().dropna()
y = r["ANGL"].values.copy(); y[0] -= 5e-4
rf = RF.reindex(r.index).ffill().values
n = len(y); split = int(n * 0.8)
spy_all = px["SPY"].dropna(); bear = ((spy_all / spy_all.cummax() - 1).reindex(r.index) <= -0.2).values
res["r3-fallen-angels"] = pack(y, r["SPY"].values, rf, 252, split, bear); res["r3-fallen-angels"]["n"] = n
# 旧窗口对账（发布：ANGL +152.30%、HYG +90.73%、Sharpe 0.745 / 0.616、回撤 -29.31%）
po = p.loc["2012-04-11":"2026-09-24"]; ro = po.pct_change().dropna()
ya = ro["ANGL"].values.copy(); ya[0] -= 5e-4
eq = np.cumprod(1 + ya)
res["r3-fallen-angels"]["old_window"] = {"angl_cum": float(eq[-1] - 1), "hyg_cum": float(po["HYG"].iloc[-1] / po["HYG"].iloc[0] - 1),
    "angl_sharpe": sh(ya, 252), "hyg_sharpe": sh(ro["HYG"].values, 252), "angl_maxdd": float((eq / np.maximum.accumulate(eq) - 1).min()),
    "spy_cum": float(po["SPY"].iloc[-1] / po["SPY"].iloc[0] - 1), "spy_sharpe": sh(ro["SPY"].values, 252),
    "published": {"angl_cum": 1.5230, "hyg_cum": 0.9073, "angl_sharpe": 0.7453, "hyg_sharpe": 0.6161, "angl_maxdd": -0.2931}}

# ===================== 3. r5-cef-discount-quintile =====================
cpx = pd.read_csv(os.path.join(W, "px_cef.csv"), index_col=0, parse_dates=True)
disc = {}
for f in glob.glob(os.path.join(W, "cef_orig", "data", "discount_weekly", "*.parquet")):
    t = os.path.basename(f)[:-8]; d = pd.read_parquet(f); d["date"] = pd.to_datetime(d["date"]); d = d.dropna(subset=["discount"])
    if len(d): disc[t] = d.set_index("date")["discount"].sort_index()
def last_disc(t, me):
    """截至月末 me 的「最后一个有折价的月份」的月内最后一条（与原脚本 resample('M').last() 后取最后一行一致：该行=me所在月或更早月）。"""
    s = disc[t]; s = s[s.index <= me]
    return (s.iloc[-1], s.index[-1]) if len(s) else (np.nan, None)
days = cpx.index
def first_td(per):
    m = days[(days >= per.start_time) & (days <= per.end_time.normalize())]
    return m[0] if len(m) else None
sig = pd.period_range("2005-12", "2026-08", freq="M")
me0 = sig[0].end_time.normalize()
# 原脚本 universe：折价面板在 ≤首个信号月末 的最后一行（按月 resample，行=月）里非空
panel_last_month = max(s[s.index <= me0].index.max() for s in disc.values() if len(s[s.index <= me0])).to_period("M")
univ = [t for t in disc if t in cpx.columns and len(disc[t][disc[t].index <= me0]) and disc[t][disc[t].index <= me0].index[-1].to_period("M") == panel_last_month
        and cpx.loc[:me0, t].notna().sum() > 100]
rows = []; wprev = None
for mp in sig:
    me = mp.end_time.normalize(); td, tn = first_td(mp + 1), first_td(mp + 2)
    if td is None: continue
    if tn is None: tn = days[-1]
    # 原脚本：面板里 ≤me 的最后一行 = 最近一个「至少有一只基金有数据」的月；该月没值的基金为 NaN → 不可投
    cand = {}
    for t in univ:
        s = disc[t]; s = s[s.index <= me]
        if len(s) and s.index[-1].to_period("M") == mp and not (np.isnan(cpx.at[td, t]) or np.isnan(cpx.at[tn, t])): cand[t] = s.iloc[-1]
    if len(cand) < 10: continue
    k = max(1, int(round(len(cand) * 0.2)))
    longs = sorted(cand, key=lambda t: (cand[t], list(cpx.columns).index(t)))[:k]
    rr = {t: cpx.at[tn, t] / cpx.at[td, t] - 1 for t in longs}
    g = float(np.mean(list(rr.values())))
    if wprev is None: dw = 1.0
    else:
        tot = sum(wprev.values()); dr = {t: v / tot for t, v in wprev.items()}
        dw = sum(abs((1 / k if t in rr else 0) - dr.get(t, 0)) for t in set(rr) | set(dr))
    rows.append((td, tn, g, dw)); wprev = {t: (1 / k) * (1 + rr[t]) for t in longs}
df = pd.DataFrame(rows, columns=["td", "tn", "g", "dw"])
y = (df.g - df.dw * 5e-4).values
spy_d = px["SPY"].dropna(); x = spy_d.reindex(df.tn).values / spy_d.reindex(df.td).values - 1
rf = np.array([rf_between(a, b) for a, b in zip(df.td, df.tn)])
grid = pd.DatetimeIndex([df.td.iloc[0]] + list(df.tn)); lv = spy_d.reindex(grid); bear = ((lv / lv.cummax() - 1) <= -0.2).values[1:]
n = len(y); split = int(n * 0.7)
res["r5-cef-discount-quintile"] = pack(y, x, rf, 12, split, bear); res["r5-cef-discount-quintile"].update({"n": n, "n_universe": len(univ)})
y10 = (df.g - df.dw * 10e-4).values
res["r5-cef-discount-quintile"]["cost_10bps"] = {"full": reg(y10, x, rf, 12), "holdout": reg(y10[split:], x[split:], rf[split:], 12)}

json.dump(res, open(os.path.join(H, "recheck_all.json"), "w"), indent=1, ensure_ascii=False)
# ---------- 与主脚本对比 ----------
bad = 0
for k, fn in (("momentum-regime-overlay", "results_momentum-regime-overlay.json"), ("r3-fallen-angels", "results_r3-fallen-angels.json"), ("r5-cef-discount-quintile", "results_r5-cef-discount-quintile.json")):
    m = json.load(open(os.path.join(H, fn))); a = res[k]
    pairs = [("alpha_annual", m["full"]["alpha_annual"], a["full"]["alpha_annual"], 2e-4), ("t_ols", m["full"]["t_ols"], a["full"]["t_ols"], 0.02), ("t_nw", m["full"]["t_nw"], a["full"]["t_nw"], 0.02),
             ("beta", m["full"]["beta"], a["full"]["beta"], 2e-3), ("ho_alpha", m["holdout"]["alpha_annual"], a["holdout"]["alpha_annual"], 2e-4), ("ho_t_ols", m["holdout"]["t_ols"], a["holdout"]["t_ols"], 0.02),
             ("ho_t_nw", m["holdout"]["t_nw"], a["holdout"]["t_nw"], 0.02)]
    for s in ("screen", "holdout", "bear", "non_bear", "full"):
        pairs.append(("sharpe_" + s, m["segments"][s]["sharpe"], a["sharpe"][s][0], 2e-3)); pairs.append(("spy_sharpe_" + s, m["segments"][s]["spy_sharpe"], a["sharpe"][s][1], 2e-3))
    pairs.append(("cum", m["cumulative"]["strategy_total"], a["cum"][0], 1e-3)); pairs.append(("maxdd", m["max_drawdown"]["strategy"], a["maxdd"][0], 1e-3))
    print("==", k, "n", m["window"]["n_periods"], a["n"], "split", m["window"]["split_index"], a["split"])
    for nm, u, v, tol in pairs:
        ok = abs(u - v) <= tol; bad += (not ok)
        print("  %-20s main %10.5f  indep %10.5f  %s" % (nm, u, v, "OK" if ok else "MISMATCH"))
print("MISMATCHES:", bad); print(json.dumps(res["r3-fallen-angels"]["old_window"], indent=0))
