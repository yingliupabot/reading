"""Monthly/daily finish helpers, 2026-12-19 round. See PRE_REGISTER files."""
import numpy as np, pandas as pd
import common_bt as cb

def month_ends(panel):
    return panel.resample("M").last()

def run_monthly(panel, weights, spy_close):
    out = {}
    legs = turnover = None
    for bps in (5, 10, 20):
        daily, to, lg = cb.strat_daily(panel, weights, cost_bps=bps)
        out[bps] = cb.to_monthly(daily)
        legs, turnover = lg, to
    spy_m = cb.to_monthly(spy_close.pct_change().dropna())
    idx = out[5].index.intersection(spy_m.index)
    first_dec = weights.index[0]
    idx = [p for p in idx if p.end_time > first_dec + pd.Timedelta(days=20) and p.end_time <= panel.index[-1] + pd.Timedelta(days=3)]
    strat = {k: v.loc[idx] for k, v in out.items()}
    spy = spy_m.loc[idx]
    yrs = len(idx) / 12
    return strat, spy, legs, turnover / yrs

def finish_monthly(rid, panel, weights, meta, cash_note="CASH=max(0,1-long)"):
    strat, spy, legs, tpy = run_monthly(panel, weights, panel["SPY"])
    bear = cb.bear_mask_monthly(panel["SPY"], list(strat[5].index))
    has_short = bool((weights.drop(columns=["CASH"], errors="ignore") < -1e-9).any().any())
    out = cb.run_gate(strat[5], spy, freq="M", strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=tpy, bear=bear, has_short=has_short)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["cash_convention"] = cash_note
    out["turnover_per_year"] = float(tpy)
    print("\n===", rid, "legs", legs, "turnover/yr %.2f" % tpy, "months", len(strat[5]))
    cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

def finish_daily(rid, panel, weights, meta, cash_note="CASH=max(0,1-long)"):
    """weights: daily decision-date weights (applied next day by strat_daily)."""
    strat = {}
    legs = turnover = None
    for bps in (5, 10, 20):
        d, to, lg = cb.strat_daily(panel, weights, cost_bps=bps)
        strat[bps] = d; legs, turnover = lg, to
    spy_d = panel["SPY"].pct_change().dropna()
    idx = strat[5].index.intersection(spy_d.index)
    strat = {k: v.loc[idx] for k, v in strat.items()}
    spy = spy_d.loc[idx]
    yrs = len(idx) / 252
    bear = cb.bear_mask_daily(panel["SPY"], idx)
    has_short = bool((weights.drop(columns=["CASH"], errors="ignore") < -1e-9).any().any())
    out = cb.run_gate(strat[5], spy, freq="D", strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=turnover / yrs, bear=bear, has_short=has_short)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["cash_convention"] = cash_note
    out["turnover_per_year"] = float(turnover / yrs)
    print("\n===", rid, "legs", legs, "turnover/yr %.2f" % (turnover / yrs), "days", len(idx))
    cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out
