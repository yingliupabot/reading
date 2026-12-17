"""Batch5 2026-12-17: CEFG1 510300 grid, CEFG6 pivot fade, CEFG7 session VWAP. Gate v2026-12-09."""
import numpy as np, pandas as pd, yfinance as yf
from common_bt import load_panel, strat_daily, bear_mask_daily, run_gate, add_bear, summarize, write_results, rf_series

panel = load_panel(["SPY"], start="2005-01-01", end="2026-12-17")
P = panel[panel["SPY"].notna()].sort_index()
spy_d = P["SPY"].pct_change()

def run_daily_returns(name, strat_by_cost, meta, legs, turnover_total):
    s = strat_by_cost[5].dropna()
    spy = spy_d.reindex(s.index)
    ok = spy.notna() & s.notna()
    s = s[ok]; spy = spy[ok]
    by = {bps: strat_by_cost[bps].reindex(s.index) for bps in strat_by_cost}
    bear = bear_mask_daily(P["SPY"], s.index); yrs = len(s) / 252
    try:
        out = run_gate(s, spy, freq="D", turnover_per_year=turnover_total / yrs, strat_by_cost=by, bear=bear)
    except ValueError as e:
        # degenerate (e.g. grid permanently in cash in holdout): blocked exploratory, hand stats
        print("gate degenerate:", e)
        rf = rf_series(s.index)
        def stats(y, x):
            X = np.column_stack([np.ones(len(y)), x]); beta = np.linalg.lstsq(X, y, rcond=None)[0]
            resid = y - X @ beta; dof = max(len(y) - 2, 1)
            cov = np.linalg.inv(X.T @ X) * (resid @ resid) / dof
            tstat = beta[0] / np.sqrt(cov[0, 0]) if cov[0, 0] > 0 else float("nan")
            return {"n": len(y), "alpha_annual": float(beta[0] * 252), "beta": float(beta[1]),
                    "corr": float(np.corrcoef(y, x)[0, 1]) if np.std(y) > 0 else 0.0,
                    "t_ols": float(tstat), "t_nw": float(tstat), "t_gate": float(tstat)}
        y = (s - rf).values; x = (spy - rf).values; split = int(len(s) * 0.8)
        def seg(mask):
            return {"n": int(mask.sum()),
                    "sharpe": float(s.values[mask].mean() / s.values[mask].std() * np.sqrt(252)) if mask.sum() > 2 and s.values[mask].std() > 0 else 0.0,
                    "spy_sharpe": float(spy.values[mask].mean() / spy.values[mask].std() * np.sqrt(252)) if mask.sum() > 2 else 0.0}
        idx = np.arange(len(s))
        cum = lambda r: float(np.prod(1 + np.asarray(r, float)) - 1)
        out = {"tier": "blocked", "label": "只当组合零件", "reason": str(e),
               "full": stats(y, x), "holdout": stats(y[split:], x[split:]),
               "segments": {"screen": seg(idx < split), "holdout": seg(idx >= split),
                            "full": seg(idx >= 0), "bear": seg(bear), "non_bear": seg(~bear)},
               "window": {"start": str(s.index[0].date()), "end": str(s.index[-1].date()),
                          "n_periods": len(s), "split_index": split, "split_date": str(s.index[split].date())},
               "cumulative": {"strategy_total": cum(s.values), "spy_total": cum(spy.values)},
               "annualized": {"strategy": float((1 + cum(s.values)) ** (1 / yrs) - 1),
                              "spy": float((1 + cum(spy.values)) ** (1 / yrs) - 1)},
               "max_drawdown": {"strategy": float((pd.Series(1 + s.values).cumprod() / pd.Series(1 + s.values).cumprod().cummax() - 1).min()),
                                "spy": float((pd.Series(1 + spy.values).cumprod() / pd.Series(1 + spy.values).cumprod().cummax() - 1).min())},
               "cost_sensitivity": {}, "ff": None}
        out.update(legs=int(legs), turnover_per_year=turnover_total / yrs,
                   cost_drag_bps_per_year=turnover_total / yrs * 5,
                   cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
        print("== %s BLOCKED exploratory" % name, out["full"], out["holdout"])
        write_results("results_%s.json" % name, out, meta); return
    out = add_bear(out, s, spy, bear)
    out.update(legs=int(legs), turnover_per_year=turnover_total / yrs,
               cost_drag_bps_per_year=turnover_total / yrs * 5,
               cash_convention="CASH=max(0,1-long_exposure); short rebate=0")
    print("==", name, len(s), s.index[0].date(), s.index[-1].date(), "legs", legs); summarize(out)
    write_results("results_%s.json" % name, out, meta)

# ---- CEFG1 grid 510300.SS ----
df = yf.download("510300.SS", start="2012-01-01", end="2026-12-17", auto_adjust=False, progress=False)
if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
df = df.dropna(subset=["Close"])
scale = (df["Adj Close"] / df["Close"]).fillna(1.0)
o = df["Open"] * scale; c = df["Adj Close"]
print("510300", len(df), df.index[0].date(), df.index[-1].date())
# weights held each day; signal at close t, trade open t+1 (weight changes for day t+1, return approx close-to-close with open execution ignored beyond anchor)
# Implement holdings value simulation: position weight w, cash 1-w; daily return = w*ret + (1-w)*rf; trade at open: return that day = w_new*(close/open-1)+(1-w_new)*rf + w_old*(open/prevclose-1) approx via segment returns
rf = rf_series(df.index)
def grid_run(cost_bps):
    w = 0.40; anchor = c.iloc[0]; rets = []; legs = 1; turn = 0.40
    pending = 0.0
    for i in range(1, len(df)):
        # execute pending trade at open i
        w_old = w
        if pending != 0:
            w = min(1.0, max(0.0, w + pending)); anchor = o.iloc[i]
            legs += 1; turn += abs(w - w_old); pending = 0.0
        r = w_old * (o.iloc[i] / c.iloc[i-1] - 1) + w * (c.iloc[i] / o.iloc[i] - 1) + (1 - w) * rf.iloc[i]
        if w != w_old: r -= abs(w - w_old) * cost_bps / 10000
        rets.append((df.index[i], r))
        # signal at close i
        if c.iloc[i] <= anchor * 0.97 and w < 1.0: pending = 0.10
        elif c.iloc[i] >= anchor * 1.03 and w > 0.0: pending = -0.10
    return pd.Series(dict(rets)), legs, turn
by = {}; legs = turn = None
for bps in (5, 10, 20):
    by[bps], legs, turn = grid_run(bps)
print("grid legs", legs, "turn", turn)
run_daily_returns("CEFG1", by, {"id": "CEFG1-510300-grid",
    "rule": "base40% anchor last trade, close -3% buy10% next open / +3% sell10%, cap100 floor0, cash RF"}, legs, turn)

# ---- intraday SPY 5m ----
m = pd.read_csv("_work/spy-5m.tsv", sep="\t")
m["ts"] = pd.to_datetime(m["Date"])
m = m.sort_values("ts")
m["day"] = m["ts"].dt.normalize(); m["hm"] = m["ts"].dt.strftime("%H:%M")
print("5m rows", len(m), m.ts.iloc[0], m.ts.iloc[-1], "days", m.day.nunique())
days = {d: g for d, g in m.groupby("day")}
sorted_days = sorted(days)
# daily RTH H/L/C
daily = pd.DataFrame({d: (g.High.max(), g.Low.min(), g.Close.iloc[-1]) for d, g in days.items()},
                     index=["H", "L", "C"]).T
rf_all = rf_series(pd.DatetimeIndex(sorted_days))

def pivot_run(cost_bps):
    rets = {}; legs = 0; turn = 0.0
    for i in range(1, len(sorted_days)):
        d, prev = sorted_days[i], sorted_days[i-1]
        H, L, C = daily.loc[prev, ["H", "L", "C"]]
        Pv = (H + L + C) / 3; R1 = 2*Pv - L; S1 = 2*Pv - H; R2 = Pv + (H - L); S2 = Pv - (H - L)
        g = days[d]
        ret = float(rf_all.loc[d])  # cash day
        entered = None
        bars = list(g.itertuples())
        for j, b in enumerate(bars):
            if b.Low <= S1 and b.High >= R1:
                entered = None; break  # ambiguous same bar both: skip (conservative, declared in code)
            if b.Low <= S1: entered = ("long", S1, j); break
            if b.High >= R1: entered = ("short", R1, j); break
        if entered:
            side, entry, j = entered; legs += 1; turn += 2.0
            target, stop = Pv, (S2 if side == "long" else R2)
            exit_px = bars[-1].Close
            for b in bars[j+1:]:
                if side == "long":
                    if b.Low <= stop: exit_px = stop; break
                    if b.High >= target: exit_px = target; break
                else:
                    if b.High >= stop: exit_px = stop; break
                    if b.Low <= target: exit_px = target; break
            r = (exit_px / entry - 1) if side == "long" else (1 - exit_px / entry)
            ret = r - 2 * cost_bps / 10000
        rets[d] = ret
    return pd.Series(rets), legs, turn
by = {}
for bps in (5, 10, 20): by[bps], legs, turn = pivot_run(bps)
print("pivot legs", legs)
run_daily_returns("CEFG6", by, {"id": "CEFG6-spy-pivot-fade",
    "rule": "floor pivot first touch S1 long/R1 short target P stop S2/R2, 15:55 flat, max1/day, same-bar both skip, stop before target"}, legs, turn)

def vwap_run(cost_bps):
    rets = {}; legs = 0; turn = 0.0
    for d in sorted_days:
        g = days[d]
        g1030 = g[g.hm <= "10:30"]
        if len(g1030) < 5 or len(g) < 20: continue
        tp = (g1030.High + g1030.Low + g1030.Close) / 3
        vwap = float((tp * g1030.Volume).sum() / g1030.Volume.sum())
        entry = float(g1030.Close.iloc[-1]); exit_px = float(g.Close.iloc[-1])
        side = 1 if entry > vwap else -1
        r = side * (exit_px / entry - 1) - 2 * cost_bps / 10000
        rets[d] = r; legs += 1; turn += 2.0
    return pd.Series(rets), legs, turn
by = {}
for bps in (5, 10, 20): by[bps], legs, turn = vwap_run(bps)
print("vwap legs", legs)
run_daily_returns("CEFG7", by, {"id": "CEFG7-spy-session-vwap",
    "rule": "10:30 price vs session VWAP direction, 15:55 flat, 1/day"}, legs, turn)
print("batch5 done")
