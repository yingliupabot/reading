"""Common harness for 2026-12-11 daily-idea-digging round (gate v2026-12-09).

Adapted from 2026-12-10 common_bt.py. Conventions:
  - costs 5bps/side charged inside the candidate's return series (base);
    10bps stress is a hard gate (re-run evaluate at 10bps; tier killed -> killed);
    20bps only downgrades.
  - split: monthly strategies 70/30, daily/intraday 80/20; split fixed in PRE_REGISTER.
  - bear mask: days/months where SPY is >=20% below trailing peak (on SPY closes).
  - Sharpe rf=0; gate via shared gate.py (t = min(OLS, NW); n_eff=450 -> threshold 3.69).
  - RF: Ken French daily (dartmouth, through 2026-10-30); later periods filled with
    last value, count reported via gate.rf_for_periods.
"""
import json, os, sys, zipfile
import numpy as np
import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import gate

ROUND = _HERE
WORK = os.path.join(ROUND, "_work")
RF_CACHE = os.path.join(WORK, "ff_daily_raw.csv")  # raw Ken French text (gate._parse_ff_rf format)

def load_panel():
    adj = pd.read_csv(os.path.join(WORK, "panel_adj.csv"), index_col=0, parse_dates=True)
    close = pd.read_csv(os.path.join(WORK, "panel_close.csv"), index_col=0, parse_dates=True)
    open_ = pd.read_csv(os.path.join(WORK, "panel_open.csv"), index_col=0, parse_dates=True)
    for df in (adj, close, open_):
        df.columns = [str(c).replace("^", "") for c in df.columns]
    return adj, close, open_

def load_ff_daily():
    return pd.read_csv(RF_CACHE, index_col=0, parse_dates=True)

def bear_mask_from_spy(spy_close):
    # non-trading days (crypto 7-day calendar) carry the last traded close
    spy_close = spy_close.ffill()
    peak = spy_close.cummax()
    dd = spy_close / peak - 1.0
    return (dd <= -0.20).values

def max_dd(rets):
    w = np.cumprod(1.0 + np.asarray(rets, float))
    peak = np.maximum.accumulate(w)
    return float(np.min(w / peak - 1.0))

def cum(r):
    return float(np.prod(1.0 + np.asarray(r, float)) - 1.0)

def _parse_ff_zip(path, cols):
    z = zipfile.ZipFile(path)
    raw = z.read(z.namelist()[0]).decode("latin-1")
    lines = raw.splitlines()
    hi = next(i for i, l in enumerate(lines) if l.startswith(","))
    rows = [l.split(",") for l in lines[hi+1:] if l.strip() and l[0].isdigit()]
    d = pd.DataFrame(rows, columns=["date"] + cols)
    first = str(d["date"].iloc[0])
    if len(first) == 6:  # monthly files: YYYYMM -> month-end
        d = d[d["date"].str.match(r"^\d{6}$")]
        d["date"] = pd.to_datetime(d["date"], format="%Y%m") + pd.offsets.MonthEnd(0)
    else:
        d = d[d["date"].str.match(r"^\d{8}$")]
        d["date"] = pd.to_datetime(d["date"], format="%Y%m%d")
    for c in cols:
        d[c] = pd.to_numeric(d[c], errors="coerce") / 100.0
    return d.set_index("date").sort_index()

def ff_factors_for(dates, freq):
    """Return dict of FF5+Mom excess factors aligned to dates (pd DatetimeIndex).
    freq 'D' or 'M'. RF filled with last value where the file lags."""
    if freq == "D":
        f3 = _parse_ff_zip(os.path.join(WORK, "ff_daily.zip"), ["Mkt-RF", "SMB", "HML", "RF"])
        f5 = _parse_ff_zip(os.path.join(WORK, "ff5_daily.zip"), ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"])
        mom = _parse_ff_zip(os.path.join(WORK, "mom_daily.zip"), ["Mom"])
    else:
        f3 = _parse_ff_zip(os.path.join(WORK, "ff_daily.zip"), ["Mkt-RF", "SMB", "HML", "RF"])
        f5 = _parse_ff_zip(os.path.join(WORK, "ff5_monthly.zip"), ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "RF"])
        mom = _parse_ff_zip(os.path.join(WORK, "mom_monthly.zip"), ["Mom"])
    # monthly files use YYYYMM dates; normalise to month-end
    def _norm(df):
        df = df.copy()
        if freq == "M":
            df.index = df.index + pd.offsets.MonthEnd(0)
        return df
    f5, mom = _norm(f5), _norm(mom)
    idx = pd.DatetimeIndex(dates)
    out = {}
    for name, src in (("Mkt-RF", f5), ("SMB", f5), ("HML", f5), ("RMW", f5), ("CMA", f5), ("Mom", mom)):
        s = src[name] if name in src else src.iloc[:, 0]
        s = s.reindex(idx, method="ffill")
        out[name] = np.asarray(s, float)
    # RF for the gate regression itself (daily file, compounded per period handled by caller)
    return out

def run_gate(strat_rets, spy_rets, dates, split_index, self_financing=False,
             bear_mask=None, periods_per_year=252, turnover_per_year=None,
             cost_bps=None, label=None, ff_freq=None, has_short_leg=False,
             borrow_fee_ann=None):
    """strat_rets/spy_rets: np arrays of simple returns, costs already in strat (5bps base).
    Returns the gate.evaluate() dict at 5bps plus stress results at 10/20bps
    (stress dicts stored under out['stress'])."""
    rf_daily = gate.load_rf_daily(RF_CACHE)
    rf_p, filled = gate.rf_for_periods(dates, rf_daily)
    ff = None
    if ff_freq:
        try:
            ff = ff_factors_for(dates, ff_freq)
        except Exception as e:
            print("FF factors unavailable:", e)
    out = gate.evaluate(np.asarray(strat_rets, float), np.asarray(spy_rets, float),
                        rf_p, split_index, periods_per_year=periods_per_year,
                        bear_mask=bear_mask, rf_filled=filled,
                        self_financing=self_financing, n_eff=450,
                        ff_factors=ff,
                        turnover_per_year=turnover_per_year, cost_bps=cost_bps,
                        has_short_leg=has_short_leg, borrow_fee_ann=borrow_fee_ann,
                        rf_source="dartmouth")
    out["window"] = {"start": str(pd.Timestamp(dates[0]).date()), "end": str(pd.Timestamp(dates[-1]).date()),
                     "n_periods": len(dates), "split_index": int(split_index),
                     "split_date": str(pd.Timestamp(dates[split_index]).date())}
    out["cumulative"] = {"strategy_total": cum(strat_rets), "spy_total": cum(spy_rets)}
    n_years = len(dates) / periods_per_year
    out["annualized"] = {
        "strategy": float((1 + cum(strat_rets)) ** (1 / n_years) - 1),
        "spy": float((1 + cum(spy_rets)) ** (1 / n_years) - 1)}
    out["max_drawdown"] = {"strategy": float(max_dd(strat_rets)), "spy": float(max_dd(spy_rets))}
    out["cost"] = "5bps one-way"
    # label: gate.evaluate() already computed it from the Sharpe rule; do NOT
    # overwrite with the caller's default (2026-12-11 bug: every entry was forced
    # to "只当组合零件", hiding 4 "可替代 SPY" cases: r195/r196/r198/r206).
    out["rf_filled_periods"] = int(filled)
    return out, rf_p

def stress_test(strat_rets_gross, spy_rets, dates, split_index, turnover_series,
                self_financing=False, bear_mask=None, periods_per_year=252,
                ff_freq=None, has_short_leg=False, borrow_fee_ann=None):
    """strat_rets_gross: returns BEFORE cost. turnover_series: per-period |dw| (one-way
    turnover in units of portfolio value). Rebuilds net returns at 10 and 20 bps and
    re-runs evaluate. Returns dict {10: out, 20: out}."""
    rf_daily = gate.load_rf_daily(RF_CACHE)
    rf_p, filled = gate.rf_for_periods(dates, rf_daily)
    ff = None
    if ff_freq:
        try:
            ff = ff_factors_for(dates, ff_freq)
        except Exception as e:
            print("FF factors unavailable:", e)
    res = {}
    for bps in (10, 20):
        net = np.asarray(strat_rets_gross, float) - np.asarray(turnover_series, float) * bps / 10000.0
        o = gate.evaluate(net, np.asarray(spy_rets, float), rf_p, split_index,
                          periods_per_year=periods_per_year, bear_mask=bear_mask,
                          rf_filled=filled, self_financing=self_financing, n_eff=450,
                          ff_factors=ff, has_short_leg=has_short_leg,
                          borrow_fee_ann=borrow_fee_ann, rf_source="dartmouth")
        res[bps] = o
    return res

def write_results(name, out):
    path = os.path.join(ROUND, name)
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", path)
    print("tier:", out.get("tier"), "|", out.get("reason"), "| label:", out.get("label"))
    print("full t_gate: %.2f (ols %.2f, nw %.2f) alpha_ann %.2f%% beta %.2f corr %.2f" % (
        out["full"]["t_gate"], out["full"]["t_ols"], out["full"]["t_nw"],
        out["full"]["alpha_annual"] * 100, out["full"]["beta"], out["full"].get("corr", float("nan"))))
    print("holdout alpha_ann: %.2f%% t %.2f sharpe %.2f" % (
        out["holdout"]["alpha_annual"] * 100, out["holdout"]["t_gate"],
        out["segments"]["holdout"]["sharpe"]))
    for k in ("screen", "holdout", "full", "bear", "non_bear"):
        v = out["segments"].get(k)
        if isinstance(v, dict) and "sharpe" in v:
            print("  %-8s n=%4d sharpe %6.3f vs spy %6.3f" % (k, v["n"], v["sharpe"], v["spy_sharpe"]))
    if "stress" in out:
        for bps, o in out["stress"].items():
            lbl = str(bps)
            lbl = lbl if lbl.endswith("bps") else lbl + "bps"
            print("  stress %s: tier %s t %.2f holdout t %.2f sharpe %.2f" % (
                lbl, o["tier"], o["t_gate"], o["holdout_t"],
                o["holdout_sharpe"]))
    return path
