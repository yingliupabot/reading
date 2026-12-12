"""Common harness, 2026-12-12 daily-idea-digging round. Gate v2026-12-09, n_eff=450.
Monthly strategies: weights decided at month-end close, held next month (daily
returns aggregated to month). Daily strategies: weight decided at close t,
applied t+1. Costs one-way bps * sum|dw| charged on first day of holding.
Cash leg 'CASH' earns RF (Ken French daily, compounded). Short legs charged
borrow 0.5%/yr daily on short weight.
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate, factors
WORK = os.path.join(HERE, "_work"); os.makedirs(WORK, exist_ok=True)
PY = sys.executable

def load_panel(tickers, start="2005-01-01", end="2026-12-12"):
    path = os.path.join(WORK, "panel_%s.csv" % "_".join(sorted(tickers))[:120])
    if os.path.exists(path):
        p = pd.read_csv(path, index_col=0, parse_dates=True)
        if set(tickers) <= set(p.columns):
            print("panel cache", p.shape, p.index[0].date(), p.index[-1].date()); return p[tickers]
    import yfinance as yf
    df = yf.download(tickers, start=start, end=end, auto_adjust=False, progress=False)
    adj = df["Adj Close"].copy()
    if isinstance(adj, pd.Series): adj = adj.to_frame(tickers[0])
    adj.columns = [str(c) for c in adj.columns]
    adj.to_csv(path)
    print("panel downloaded", adj.shape, adj.index[0].date(), adj.index[-1].date())
    for t in tickers:
        s = adj[t].dropna(); print(" ", t, s.index[0].date(), "->", s.index[-1].date(), len(s))
    return adj[tickers]

_rf = None
def rf_daily():
    global _rf
    if _rf is None:
        cache = os.path.join(WORK, "ff_rf_daily.csv")
        _rf = gate.load_rf_daily_with_source(cache if os.path.exists(cache) else None)
        print("rf source", _rf[1] if isinstance(_rf, tuple) else type(_rf))
    return _rf

def rf_series(index):
    """Daily RF aligned to index (last-value fill)."""
    r = rf_daily()
    s = r[0] if isinstance(r, tuple) else r
    if isinstance(s, dict):
        s = pd.Series(s)
    s.index = pd.to_datetime(s.index)
    return s.sort_index().reindex(index, method="ffill").fillna(0.0)

def daily_returns(panel):
    return panel.pct_change()

def strat_daily(panel, weights, cost_bps=5.0, borrow_ann=0.005):
    """weights: DataFrame indexed by decision date (close), columns tickers
    (+ optional CASH), applied from next trading day until next decision.
    Returns (daily strat returns Series, turnover_total_oneway, n_legs_changed)."""
    dret = daily_returns(panel)
    idx = panel.index
    rf = rf_series(idx)
    out = pd.Series(np.nan, index=idx)
    prev = pd.Series(0.0, index=weights.columns)
    turnover = 0.0; legs = 0
    wdates = [d for d in weights.index if d < idx[-1]]
    for i, d in enumerate(wdates):
        w = weights.loc[d].fillna(0.0)
        dw = (w - prev).abs()
        dw_trade = dw.drop(labels=["CASH"], errors="ignore")  # cash leg is not a trade
        turnover += dw_trade.sum(); legs += int((dw_trade > 1e-9).sum())
        start = idx.searchsorted(d, side="right")
        end = idx.searchsorted(wdates[i+1], side="right") if i+1 < len(wdates) else len(idx)
        days = idx[start:end]
        if len(days) == 0: prev = w; continue
        r = pd.Series(0.0, index=days)
        for t, wi in w.items():
            if abs(wi) < 1e-12: continue
            if t == "CASH":
                r = r + wi * rf.loc[days]
            else:
                r = r + wi * dret[t].loc[days].fillna(0.0)
                if wi < 0: r = r + wi * (borrow_ann/252.0)  # wi negative: subtract fee
        r.iloc[0] -= dw_trade.sum() * cost_bps / 10000.0
        out.loc[days] = r
        prev = w
    return out.dropna(), turnover, legs

def to_monthly(daily):
    return daily.groupby(daily.index.to_period("M")).apply(lambda x: float(np.prod(1+x)-1))

def bear_mask_monthly(spy_close, months):
    me = spy_close.resample("ME").last()
    dd = me / me.cummax() - 1
    dd.index = dd.index.to_period("M")
    return np.array([bool(dd.get(pd.Period(m, freq="M"), 0) <= -0.20) for m in months])

def bear_mask_daily(spy_close, index):
    dd = spy_close / spy_close.cummax() - 1
    return (dd.reindex(index).fillna(0) <= -0.20).values

def run_gate(strat, spy, freq="M", self_financing=False, turnover_per_year=None,
             cost_bps=5.0, strat_by_cost=None, has_short=False, bear=None):
    """strat/spy: pd.Series period returns (monthly period-index or daily)."""
    if freq == "M":
        dates = [p.end_time.date() for p in strat.index]
        ppy = 12; split = int(len(strat) * 0.7)
        loaded = factors.load_factors("M", cache_dir=WORK)
        fac, filled = factors.factors_for_periods(dates, loaded)
        rf = fac["RF"]; ff = {k: fac[k] for k in factors.FACTOR_NAMES}
        rf_src = "dartmouth-monthly"
    else:
        dates = [d.date() for d in strat.index]
        ppy = 252; split = int(len(strat) * 0.8)
        rfd = rf_series(strat.index)
        rf = rfd.values.astype(float)
        raw = rf_daily()[0]; last = max(raw)
        filled = int(sum(1 for d in dates if d > last))
        loaded = factors.load_factors("D", cache_dir=WORK)
        fac, ffilled = factors.factors_for_periods(dates, loaded)
        ff = {k: fac[k] for k in factors.FACTOR_NAMES}
        rf_src = "dartmouth-daily"
    cs = None
    if strat_by_cost:
        cs = {}
        for bps, s in strat_by_cost.items():
            o = gate.evaluate(s.values, spy.values, rf, split, periods_per_year=ppy,
                              self_financing=self_financing, n_eff=450,
                              ff_factors=ff, rf_filled=filled, rf_source=rf_src,
                              has_short_leg=has_short, borrow_fee_ann=0.005 if has_short else None)
            cs[str(bps)] = {"t_gate": o["full"]["t_gate"], "tier": o["tier"],
                            "holdout_t": o["holdout"]["t_gate"],
                            "holdout_alpha_annual": o["holdout"]["alpha_annual"]}
    out = gate.evaluate(strat.values, spy.values, rf, split, periods_per_year=ppy,
                        bear_mask=bear, self_financing=self_financing, n_eff=450,
                        ff_factors=ff, rf_filled=filled, rf_source=rf_src,
                        cost_sensitivity=cs, turnover_per_year=turnover_per_year,
                        cost_bps=cost_bps, has_short_leg=has_short,
                        borrow_fee_ann=0.005 if has_short else None)
    # 10bps hard gate
    if cs and "10" in cs:
        out["cost_10bps_pass"] = cs["10"]["tier"] in ("win", "provisional", "candidate")
        if not out["cost_10bps_pass"] and out["tier"] != "killed":
            out["tier_before_10bps"] = out["tier"]; out["tier"] = "killed"
            out["reason"] += "；但 10bps 压力档 t=%.2f 不过硬门，判 killed" % cs["10"]["t_gate"]
    n = len(strat); yrs = n / ppy
    cum = lambda r: float(np.prod(1+np.asarray(r, float)) - 1)
    out["window"] = {"start": str(dates[0]), "end": str(dates[-1]), "n_periods": n,
                     "split_index": int(split), "split_date": str(dates[split])}
    out["cumulative"] = {"strategy_total": cum(strat.values), "spy_total": cum(spy.values)}
    out["annualized"] = {"strategy": float((1+cum(strat.values))**(1/yrs)-1),
                         "spy": float((1+cum(spy.values))**(1/yrs)-1)}
    out["max_drawdown"] = {"strategy": float(gate.max_drawdown(strat.values)),
                           "spy": float(gate.max_drawdown(spy.values))}
    return out

def add_bear(out, strat, spy, bear):
    """Recompute bear/non-bear segment Sharpe (rf=0) and inject."""
    ppy = 12 if out["window"]["n_periods"] < 600 else 252
    for name, m in (("bear", bear), ("non_bear", ~np.asarray(bear))):
        if m.sum() > 2:
            out["segments"][name] = {
                "n": int(m.sum()),
                "sharpe": float(gate.sharpe(strat.values[m], ppy)),
                "spy_sharpe": float(gate.sharpe(spy.values[m], ppy))}
    return out

def summarize(out):
    f, h = out["full"], out["holdout"]
    print("tier=%s label=%s t=%.2f (ols %.2f nw %.2f) alpha_ann=%.2f%% beta=%.2f corr=%.2f" % (
        out["tier"], out.get("label"), f["t_gate"], f["t_ols"], f["t_nw"],
        f["alpha_annual"]*100, f["beta"], f.get("corr", float("nan"))))
    print("holdout alpha_ann=%.2f%% t=%.2f sharpe=%.2f | 10bps=%s" % (
        h["alpha_annual"]*100, h["t_gate"], h.get("sharpe", float("nan")),
        out.get("cost_sensitivity", {}).get("10")))
    for k in ("screen", "holdout", "full", "bear", "non_bear"):
        v = out["segments"].get(k)
        if isinstance(v, dict) and "sharpe" in v:
            print("  %-8s n=%4d sharpe %6.3f vs spy %6.3f" % (k, v["n"], v["sharpe"], v["spy_sharpe"]))
    print("cum strat %.1f%% spy %.1f%% | ann %.2f%% vs %.2f%% | maxdd %.1f%% vs %.1f%%" % (
        out["cumulative"]["strategy_total"]*100, out["cumulative"]["spy_total"]*100,
        out["annualized"]["strategy"]*100, out["annualized"]["spy"]*100,
        out["max_drawdown"]["strategy"]*100, out["max_drawdown"]["spy"]*100))
    if out.get("ff"): print("FF", out["ff"])

def write_results(name, out, meta):
    out = dict(out); out["meta"] = meta
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=str); f.write("\n")
    print("wrote", name)
