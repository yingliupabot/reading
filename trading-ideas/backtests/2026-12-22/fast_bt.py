"""Vectorized equivalent of common_bt.strat_daily + finish_daily/monthly.
Weights indexed by decision date (close), applied next trading day.
Cost on first holding day: one-way bps * sum|dw| excl CASH. Borrow 0.5%/yr on short weight daily.
Cash leg earns RF. Verified against strat_daily in backtest_batch2_fast.py."""
import numpy as np, pandas as pd
import common_bt as cb

def strat_daily_fast(panel, weights, cost_bps=5.0, borrow_ann=0.005):
    dret = panel.pct_change()
    idx = panel.index
    rf = cb.rf_series(idx)
    # expand weights to daily holding weights: decision d -> holding from next day
    w = weights.reindex(idx).ffill()
    # shift: holding weight on day t = decision at t-1 (weights rows are decision dates in idx)
    # But if weights only on subset dates, ffill then shift 1 gives correct next-day start.
    hold = w.shift(1)
    # only from first decision+1
    first = weights.index[0]
    hold = hold[hold.index > first]
    cols = [c for c in weights.columns if c != "CASH"]
    r = pd.Series(0.0, index=hold.index)
    for t in cols:
        r = r + hold[t].fillna(0) * dret[t].reindex(hold.index).fillna(0)
        short = hold[t].clip(upper=0)
        r = r + short * (borrow_ann/252.0)
    if "CASH" in weights.columns:
        r = r + hold["CASH"].fillna(0) * rf.reindex(hold.index)
    # turnover / legs / cost: dw at each decision vs prev decision
    dw = weights[cols].diff().abs()
    dw.iloc[0] = weights[cols].iloc[0].abs()
    turnover = float(dw.sum().sum())
    legs = int((dw > 1e-9).sum().sum())
    # cost charged first holding day after decision
    cost = dw.sum(axis=1) * cost_bps/10000.0
    for d, cv in cost.items():
        if cv == 0: continue
        pos = idx.searchsorted(d, side="right")
        if pos < len(idx):
            day = idx[pos]
            if day in r.index:
                r.loc[day] -= cv
    return r.dropna(), turnover, legs

def finish_daily_fast(rid, panel, weights, meta, cash_note="CASH=max(0,1-long)"):
    strat = {}; legs = turnover = None
    for bps in (5,10,20):
        d,to,lg = strat_daily_fast(panel, weights, cost_bps=bps)
        strat[bps]=d; legs,turnover=lg,to
    spy_d = panel["SPY"].pct_change().dropna()
    idx = strat[5].index.intersection(spy_d.index)
    strat = {k:v.loc[idx] for k,v in strat.items()}; spy = spy_d.loc[idx]
    yrs=len(idx)/252; bear=cb.bear_mask_daily(panel["SPY"], idx)
    has_short=bool((weights.drop(columns=["CASH"],errors="ignore")<-1e-9).any().any())
    out=cb.run_gate(strat[5],spy,freq="D",strat_by_cost={10:strat[10],20:strat[20]},
                    turnover_per_year=turnover/yrs,bear=bear,has_short=has_short)
    out=cb.add_bear(out,strat[5],spy,bear); out["legs"]=int(legs); out["cash_convention"]=cash_note
    out["turnover_per_year"]=float(turnover/yrs)
    print("\n===",rid,"legs",legs,"turnover/yr %.2f"%(turnover/yrs),"days",len(idx),flush=True)
    cb.summarize(out); cb.write_results("results_%s.json"%rid,out,meta)
    return out
