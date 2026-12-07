"""2026-12-07-0445 claude: copied unchanged from 2026-12-06-0445/lib.py. Shared backtest helpers. 2026-12-06-0445 claude: copied from 2026-12-05-0450/lib.py; ONLY change: gate SPY+0.5 -> SPY+0.2 (user rule 2026-12-05). Original docstring follows:
2026-12-04: monthly_returns resample("M") -> ("ME") only, for pandas 3 compatibility (same month-end bins).
Conventions (PRE_REGISTER.md): cost 5bps one-way on traded notional;
Sharpe rf=0 (mean/std*sqrt(freq)); baseline = contemporaneous SPY buy-and-hold.
"""
import pandas as pd, numpy as np, json, os

BASE = os.path.dirname(os.path.abspath(__file__))
COST = 0.0005
# 2026-11-30 claude：云端连不上 Yahoo，价格改读 Johnbrick123/sp500-data 的 prices.parquet
# （download_data.sh 拉到 DATA 目录；默认 _work/data）。其余函数照抄 2026-11-23/lib.py，未改。
DATA = os.environ.get("DATA", os.path.join(BASE, "_work", "data"))
_PX = None

def load_panel(start="2005-06-01"):
    """全部 ticker 的复权收盘价宽表（date x ticker），时点 S&P 500 成员含退市公司。"""
    global _PX
    if _PX is None:
        p = pd.read_parquet(os.path.join(DATA, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
        p = p[p.date >= start]
        _PX = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    return _PX

def load_daily(ticker):
    return load_panel()[ticker].dropna()

def sharpe(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def maxdd(r):
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return None
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())

def monthly_returns(daily_rets):
    """daily return series (indexed by date) -> month-end compounded monthly returns."""
    s = pd.Series(daily_rets).dropna()
    return s.resample("ME").apply(lambda x: (1 + x).prod() - 1)

def weekly_returns(daily_rets):
    """daily return series -> Friday-anchored weekly compounded returns."""
    s = pd.Series(daily_rets).dropna()
    return (1 + s).resample("W-FRI").prod() - 1

def split80(s):
    """Split a return series (Series) into first 80% / last 20% by observation count."""
    s = pd.Series(s).dropna()
    n = len(s)
    k = int(n * 0.8)
    return s.iloc[:k], s.iloc[k:]

def bear_mask(spy_daily_close):
    """Boolean mask of days inside a SPY drawdown >= 20% (from running peak)."""
    px = pd.Series(spy_daily_close).sort_index()
    dd = px / px.cummax() - 1
    return dd <= -0.20

def report(name, strat_daily, strat_native, native_freq, spy_daily, spy_native,
           legs, window_label, strat_freq=None, spy_freq=None):
    """Full gate report. strat_daily: daily return Series; strat_native: native-freq Series.
    strat_freq/spy_freq override native_freq for annualization (needed for crypto:
    strategy daily returns occur 365 days/yr, SPY 252 days/yr)."""
    strat_freq = native_freq if strat_freq is None else strat_freq
    spy_freq = native_freq if spy_freq is None else spy_freq
    out = {"id": name, "window": window_label, "legs": int(legs)}
    s_scr, s_hold = split80(strat_native)
    b_scr, b_hold = split80(spy_native)
    out["n_native"] = len(strat_native)
    out["screen"] = {"n": len(s_scr),
                     "strat_sharpe": sharpe(s_scr, strat_freq),
                     "spy_sharpe": sharpe(b_scr, spy_freq)}
    out["holdout"] = {"n": len(s_hold),
                      "strat_sharpe": sharpe(s_hold, strat_freq),
                      "spy_sharpe": sharpe(b_hold, spy_freq)}
    out["screen"]["gate"] = max(0.6, (out["screen"]["spy_sharpe"] or 0) + 0.2)
    out["holdout"]["gate"] = max(0.6, (out["holdout"]["spy_sharpe"] or 0) + 0.2)
    out["screen"]["pass"] = (out["screen"]["strat_sharpe"] is not None and
        out["screen"]["strat_sharpe"] >= out["screen"]["gate"])
    out["holdout"]["pass"] = (out["holdout"]["strat_sharpe"] is not None and
        out["holdout"]["strat_sharpe"] >= out["holdout"]["gate"])
    # bear segment (daily, merged bear days). NOTE 2026-11-06 fix: bear returns are
    # DAILY, so annualize with 252 regardless of native freq. The previous code
    # used strat_freq/spy_freq (e.g. 12 for monthly strategies), understating
    # bear Sharpe magnitudes by sqrt(252/freq). Verdicts were unaffected (both
    # legs shared the same wrong factor), but reported values were wrong.
    bm = bear_mask(spy_daily)
    idx = strat_daily.index.intersection(bm[bm].index)
    s_bear = strat_daily.loc[idx]
    b_bear = pd.Series(spy_daily).pct_change().loc[idx]
    out["bear"] = {"n_days": int(len(s_bear)),
                   "strat_sharpe": sharpe(s_bear, 252),
                   "spy_sharpe": sharpe(b_bear, 252)}
    out["bear"]["pass"] = (out["bear"]["strat_sharpe"] is not None and
        out["bear"]["spy_sharpe"] is not None and
        out["bear"]["strat_sharpe"] >= out["bear"]["spy_sharpe"])
    out["full"] = {"strat_sharpe": sharpe(strat_native, strat_freq),
                   "spy_sharpe": sharpe(spy_native, spy_freq),
                   "strat_cum": cumret(strat_native),
                   "spy_cum": cumret(spy_native),
                   "strat_maxdd": maxdd(strat_native),
                   "spy_maxdd": maxdd(spy_native)}
    out["compliant"] = bool(out["screen"]["pass"] and out["holdout"]["pass"]
                            and out["bear"]["pass"] and legs >= 100)
    out["blocked"] = bool(legs < 100)
    return out

def fmt(x, nd=3):
    return None if x is None else round(float(x), nd)
