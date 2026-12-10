"""Common harness for daily-strategy backtests, 2026-12-08 round (new gate).

Usage per candidate:
  from common_backtest import *
  panel = load_panel(tickers, start, end)          # yfinance Adj Close
  strat_rets, spy_rets, dates, meta = ...          # candidate builds daily simple returns (costs in)
  out = run_gate(strat_rets, spy_rets, dates, split_date, label=...)
  write_results("results_<id>.json", out)

Conventions (per task body):
  - costs 5bps/side charged inside the candidate's return series.
  - split: first 80% of return days = screen, last 20% = holdout; split date fixed
    in PRE_REGISTER before running.
  - bear mask: days where SPY is in a >=20% drawdown from trailing peak
    (computed on SPY closes; bear segment = union of those days).
  - Sharpe rf=0; gate via shared gate.py (t = min(OLS, NW); RF from Ken French).
"""
import json, os, sys
import numpy as np
import pandas as pd
import yfinance as yf

_HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in (_HERE,
              os.path.join(_HERE, "..", "common"),
              os.path.join(_HERE, "..", "_repo-staging", "backtests", "common")):
    if os.path.exists(os.path.join(_cand, "gate.py")):
        sys.path.insert(0, _cand)
        break
import gate

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")
os.makedirs(WORK, exist_ok=True)
RF_CACHE = os.path.join(WORK, "ff_rf_daily.csv")  # Ken French official direct download 2026-12-10, through 2026-10-30

def load_panel(tickers, start, end, cache_name):
    path = os.path.join(WORK, cache_name)
    if os.path.exists(path):
        p = pd.read_csv(path, index_col=0, parse_dates=True)
        print("panel cache:", path, p.shape, p.index[0].date(), "->", p.index[-1].date())
        return p
    df = yf.download(tickers, start=start, end=end, auto_adjust=False, progress=False)
    adj = df["Adj Close"].copy()
    if isinstance(adj.columns, pd.MultiIndex):
        adj.columns = [c[0] if isinstance(c, tuple) else c for c in adj.columns]
    adj.columns = [str(c).replace("^", "") for c in adj.columns]
    adj.to_csv(path)
    print("panel downloaded:", adj.shape, adj.index[0].date(), "->", adj.index[-1].date())
    return adj

def bear_mask_from_spy(spy_close):
    """True on days where SPY close is >=20% below trailing peak."""
    peak = spy_close.cummax()
    dd = spy_close / peak - 1.0
    return (dd <= -0.20).values

def run_gate(strat_rets, spy_rets, dates, split_index, self_financing=False,
             bear_mask=None, periods_per_year=252):
    """strat_rets/spy_rets: np arrays of daily simple returns (costs already in strat).
    dates: list of date objects (period-end dates, ascending)."""
    rf_daily = gate.load_rf_daily(RF_CACHE)
    rf_p, filled = gate.rf_for_periods(dates, rf_daily)
    out = gate.evaluate(np.asarray(strat_rets, float), np.asarray(spy_rets, float),
                        rf_p, split_index, periods_per_year=periods_per_year,
                        bear_mask=bear_mask, rf_filled=filled,
                        self_financing=self_financing, n_eff=450)
    out["window"] = {"start": str(dates[0]), "end": str(dates[-1]),
                     "n_periods": len(dates), "split_index": int(split_index),
                     "split_date": str(dates[split_index])}
    # cumulative returns (annualized where labelled)
    def cum(r):
        return float(np.prod(1.0 + np.asarray(r, float)) - 1.0)
    out["cumulative"] = {"strategy_total": cum(strat_rets), "spy_total": cum(spy_rets)}
    n_years = len(dates) / periods_per_year
    out["annualized"] = {
        "strategy": float((1 + cum(strat_rets)) ** (1 / n_years) - 1),
        "spy": float((1 + cum(spy_rets)) ** (1 / n_years) - 1)}
    out["max_drawdown"] = {
        "strategy": float(max_dd(strat_rets)), "spy": float(max_dd(spy_rets))}
    out["cost"] = "5bps one-way"
    return out

def max_dd(rets):
    w = np.cumprod(1.0 + np.asarray(rets, float))
    peak = np.maximum.accumulate(w)
    return float(np.min(w / peak - 1.0))

def write_results(name, out):
    path = os.path.join(ROUND, name)
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", path)
    print("tier:", out.get("tier"), "|", out.get("reason"), "| label:", out.get("label"))
    print("full t_gate: %.2f (ols %.2f, nw %.2f) alpha_ann %.2f%% beta %.2f" % (
        out["full"]["t_gate"], out["full"]["t_ols"], out["full"]["t_nw"],
        out["full"]["alpha_annual"] * 100, out["full"]["beta"]))
    print("holdout alpha_ann: %.2f%%" % (out["holdout"]["alpha_annual"] * 100))
    for k in ("screen", "holdout", "full", "bear", "non_bear"):
        v = out["segments"].get(k)
        if isinstance(v, dict) and "sharpe" in v:
            print("  %-8s n=%4d sharpe %6.3f vs spy %6.3f" % (k, v["n"], v["sharpe"], v["spy_sharpe"]))
    return path
