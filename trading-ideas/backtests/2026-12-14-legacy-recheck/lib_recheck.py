"""legacy_win 复核共用小库（2026-12-14）。合规门 v2026-12-09，n_eff=450。
判定一律走线上 common/gate.py 的 evaluate()；这里只做数据对齐、成本三档、分段与落盘。"""
import json, os, sys, datetime
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "common"))  # gate.py / factors.py 在 backtests/common/
import gate, factors
WORK = os.path.join(HERE, "_work")
N_EFF = 450

def load_px(name="px_etf.csv"):
    return pd.read_csv(os.path.join(WORK, name), index_col=0, parse_dates=True).sort_index()

_rf = None
def rf_daily_dict():
    """Ken French 日度 RF（官网直下，失败回退缓存/FRED），返回 (dict{date: r}, source)。"""
    global _rf
    if _rf is None:
        cache = os.path.join(WORK, "ff_rf_daily.csv")
        _rf = gate.load_rf_daily_with_source(cache if os.path.exists(cache) else None)
    return _rf

def rf_daily_series(index):
    d, src = rf_daily_dict()
    s = pd.Series(d); s.index = pd.to_datetime(s.index); s = s.sort_index()
    last = s.index[-1]
    filled = int((index > last).sum())
    return s.reindex(index, method="ffill").fillna(0.0).values.astype(float), filled, src

def ff_monthly(period_end_dates):
    loaded = factors.load_factors("M", cache_dir=WORK)
    fac, filled = factors.factors_for_periods(period_end_dates, loaded)
    return fac, filled

def ff_daily(dates):
    loaded = factors.load_factors("D", cache_dir=WORK)
    fac, filled = factors.factors_for_periods(dates, loaded)
    return fac, filled

def bear_mask(spy_level, grid):
    """spy_level: 在判定网格上的 SPY 复权价（含网格之前的历史，用来定高点）。回撤 ≤ -20% 记熊市。"""
    dd = spy_level / spy_level.cummax() - 1
    return (dd.reindex(grid) <= -0.20).fillna(False).values

def run_gate(strat_by_cost, spy, rf, dates, ppy, split, bear, ff, rf_filled, rf_source,
             turnover_per_year, n_legs, meta, out_name, has_short=False):
    """strat_by_cost: {5: arr, 10: arr, 20: arr, ...}；spy/rf: arr；dates: 每期期末日期。"""
    base = np.asarray(strat_by_cost[5], float); spy = np.asarray(spy, float); rf = np.asarray(rf, float)
    ffd = {k: ff[k] for k in factors.FACTOR_NAMES} if ff is not None else None
    cs = {}
    for bps, s in strat_by_cost.items():
        if bps == 5: continue
        o = gate.evaluate(np.asarray(s, float), spy, rf, split, periods_per_year=ppy, n_eff=N_EFF,
                          ff_factors=ffd, rf_filled=rf_filled, rf_source=rf_source, sensitivity=False)
        cs[str(bps)] = {"t_gate": o["full"]["t_gate"], "tier": o["tier"], "alpha_annual": o["full"]["alpha_annual"],
                        "holdout_t": o["holdout"]["t_gate"], "holdout_alpha_annual": o["holdout"]["alpha_annual"],
                        "holdout_sharpe": float(gate.sharpe(np.asarray(s, float)[split:], ppy)), "reason": o["reason"]}
    out = gate.evaluate(base, spy, rf, split, periods_per_year=ppy, bear_mask=bear, n_eff=N_EFF,
                        ff_factors=ffd, rf_filled=rf_filled, rf_source=rf_source,
                        cost_sensitivity=cs, turnover_per_year=turnover_per_year, cost_bps=5.0)
    out["cost_10bps_pass"] = cs["10"]["tier"] in ("win", "provisional", "candidate")
    if not out["cost_10bps_pass"] and out["tier"] != "killed":
        out["tier_before_10bps"] = out["tier"]; out["tier"] = "killed"
        out["reason"] += "；10bps 压力档不过硬门（该档：%s），判 killed" % cs["10"]["reason"]
    nb = ~np.asarray(bear)
    for name, m in (("bear", np.asarray(bear)), ("non_bear", nb)):
        if m.sum() > 2:
            out["segments"][name] = {"n": int(m.sum()), "sharpe": float(gate.sharpe(base[m], ppy)),
                                     "spy_sharpe": float(gate.sharpe(spy[m], ppy))}
    n = len(base); yrs = n / ppy
    cum = lambda r: float(np.prod(1 + np.asarray(r, float)) - 1)
    out["window"] = {"start_first_period_end": str(dates[0]), "end": str(dates[-1]), "n_periods": n,
                     "split_index": int(split), "split_first_holdout_period_end": str(dates[split])}
    out["cumulative"] = {"strategy_total": cum(base), "spy_total": cum(spy)}
    out["annualized"] = {"strategy": float((1 + cum(base)) ** (1 / yrs) - 1), "spy": float((1 + cum(spy)) ** (1 / yrs) - 1)}
    out["trades_legs"] = int(n_legs)
    out["min_trades_pass"] = bool(n_legs >= 100)
    out["meta"] = meta
    with open(os.path.join(HERE, out_name), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str); f.write("\n")
    summarize(out, out_name)
    return out

def summarize(out, name=""):
    f, h = out["full"], out["holdout"]
    print("==", name, "tier=%s label=%s | t_gate=%.2f (ols %.2f / nw %.2f) alpha_ann=%+.2f%% beta=%.2f corr=%.2f" % (
        out["tier"], out.get("label"), f["t_gate"], f["t_ols"], f["t_nw"], f["alpha_annual"] * 100, f["beta"], f.get("corr", float("nan"))))
    print("   holdout alpha_ann=%+.2f%% t=%.2f sharpe=%.2f" % (h["alpha_annual"] * 100, h["t_gate"], out["segments"]["holdout"]["sharpe"]))
    for k, v in (out.get("cost_sensitivity") or {}).items():
        print("   %sbps: tier=%s t=%.2f holdout_t=%.2f holdout_sharpe=%s" % (k, v["tier"], v["t_gate"], v["holdout_t"], v.get("holdout_sharpe")))
    for k in ("screen", "holdout", "bear", "non_bear", "full"):
        v = out["segments"].get(k)
        if isinstance(v, dict) and "sharpe" in v:
            print("   %-8s n=%5d sharpe %6.3f vs spy %6.3f" % (k, v["n"], v["sharpe"], v["spy_sharpe"]))
    print("   cum %.2f%% vs spy %.2f%% | ann %.2f%% vs %.2f%% | maxdd %.2f%% vs %.2f%% | legs %s | turn/yr %s drag %s bps/yr" % (
        out["cumulative"]["strategy_total"] * 100, out["cumulative"]["spy_total"] * 100,
        out["annualized"]["strategy"] * 100, out["annualized"]["spy"] * 100,
        out["max_drawdown"]["strategy"] * 100, out["max_drawdown"]["spy"] * 100, out["trades_legs"],
        out.get("turnover_per_year"), out.get("cost_drag_bps_per_year")))
    print("   reason:", out["reason"]); print("   label_checks:", out.get("label_checks"))
    if out.get("ff"): print("   FF:", {k: out["ff"].get(k) for k in ("ff_alpha_ann", "ff_alpha_t_ols", "ff_alpha_t_nw", "factor_tilt", "error")})
