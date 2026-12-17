"""Batch1 2026-12-17: backlog dividend-hedged r610-r613, Pragmatic r425, Novell r426.
Gate v2026-12-09 n_eff=450 via common_bt.run_gate. Cash CASH=max(0,1-longs), rebate=0."""
import os, numpy as np, pandas as pd
from common_bt import load_panel, strat_daily, to_monthly, bear_mask_monthly, run_gate, add_bear, summarize, write_results

TICKERS = "SPY DVY VIG SCHD HDV ACWI QQQ EEM IEF GLD BIL SHY TLT TIP LQD HYG EMB BWX BNDX ^TNX ^IRX".split()
panel = load_panel(TICKERS, start="2005-01-01", end="2026-12-17")
P = panel[panel["SPY"].notna()].sort_index()
spy_m_all = to_monthly(P["SPY"].pct_change())
me_dates = P.groupby(P.index.to_period("M")).tail(1).index  # last trading day each month
monthly_close = P.loc[me_dates].copy(); monthly_close.index = monthly_close.index.to_period("M")

def finish(w):
    w = w.copy()
    longs = w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"] = (1 - longs).clip(lower=0)
    return w

def run_monthly(name, weights_by_period, meta, has_short=False):
    """weights_by_period: DataFrame indexed by decision Period (month-end), cols tickers+CASH.
    Held from next trading day; monthly returns start the month after first decision."""
    w = weights_by_period.copy()
    w.index = [monthly_close.index.get_loc(p) is not None and me_dates[list(monthly_close.index).index(p)] for p in w.index]
    w = finish(w)
    res = {}
    for bps in (5, 10, 20):
        res[bps] = strat_daily(P, w, cost_bps=bps)
    s_daily, turn, legs = res[5]
    by = {}
    for bps in res:
        m = to_monthly(res[bps][0])
        by[bps] = m
    first_hold = weights_by_period.index[0] + 1
    idx = [p for p in by[5].index if first_hold <= p <= pd.Period("2026-11", "M")]
    idx = pd.PeriodIndex(idx)
    strat = by[5].loc[idx]; spy = spy_m_all.loc[idx]
    by = {bps: by[bps].loc[idx] for bps in by}
    bear = bear_mask_monthly(P["SPY"], idx)
    yrs = len(idx) / 12
    out = run_gate(strat, spy, freq="M", turnover_per_year=turn / yrs,
                   strat_by_cost=by, bear=bear, has_short=has_short)
    out = add_bear(out, strat, spy, bear)
    out["legs"] = int(legs); out["turnover_per_year"] = turn / yrs
    out["cost_drag_bps_per_year"] = turn / yrs * 5
    out["cash_convention"] = "CASH=max(0,1-long_exposure); short rebate=0; borrow 0.5%/yr"
    print("==", name, "n_months", len(idx), idx[0], idx[-1], "legs", legs)
    summarize(out)
    write_results("results_%s.json" % name, out, meta)
    return out

# --- r610-r613 dividend ETF long / SPY short, monthly rebalance to +1/-1 ---
for name, etf, start in [("r610", "DVY", "2006-01"), ("r611", "VIG", "2006-05"),
                         ("r612", "SCHD", "2011-11"), ("r613", "HDV", "2011-04")]:
    periods = [p for p in monthly_close.index if pd.Period(start, "M") - 1 <= p <= pd.Period("2026-10", "M")
               and pd.notna(monthly_close.loc[p, etf])]
    w = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=[etf, "SPY", "CASH"])
    w[etf] = 1.0; w["SPY"] = -1.0
    run_monthly(name, w, {"id": name, "rule": f"long {etf} +1 / short SPY -1, monthly rebalance",
                          "source": "backlog r61x dividend family, r601 representative killed"}, has_short=True)

# --- r426 Novell tactical bond: top3 6m return, hurdle >0 and >BIL ---
bond_cols = ["SHY", "IEF", "TLT", "TIP", "LQD", "HYG", "EMB"]  # + intl leg below
intl = monthly_close["BNDX"].copy()
intl.loc[intl.isna()] = monthly_close["BWX"].loc[intl.isna()]  # BWX proxy pre-BNDX (level splice only for returns within leg: use return series)
# build return-based price for intl leg to avoid level jump at splice
intl_ret = monthly_close["BWX"].pct_change()
bndx_ret = monthly_close["BNDX"].pct_change()
intl_ret.loc[bndx_ret.notna()] = bndx_ret.loc[bndx_ret.notna()]
mc = monthly_close.copy()
mc["INTL"] = (1 + intl_ret.fillna(0)).cumprod()
cols426 = bond_cols + ["INTL"]
ret6 = mc[cols426 + ["BIL"]] / mc[cols426 + ["BIL"]].shift(6) - 1
periods = [p for p in mc.index if pd.Period("2008-06", "M") <= p <= pd.Period("2026-10", "M")
           and ret6.loc[p, cols426].notna().all()]
w = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=cols426 + ["CASH"])
# strat_daily needs panel columns; INTL not in P -> emulate INTL via BWX/BNDX switch in weights
w2 = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=bond_cols + ["BWX", "BNDX", "CASH"])
for p in periods:
    top = ret6.loc[p, cols426].sort_values(ascending=False).index[:3]
    for t in top:
        if ret6.loc[p, t] > 0 and ret6.loc[p, t] > ret6.loc[p, "BIL"]:
            if t == "INTL":
                w2.loc[p, "BNDX" if pd.notna(monthly_close.loc[p, "BNDX"]) else "BWX"] = 1 / 3
            else:
                w2.loc[p, t] = 1 / 3
run_monthly("r426", w2, {"id": "r426-novell-tactical-bond",
                         "rule": "8 bond ETFs 6m return top3 x1/3, hurdle >0 and >BIL 6m else cash; INTL=BWX pre-2013-06 then BNDX"})

# --- r425 Pragmatic Asset Allocation ---
risk = ["ACWI", "QQQ", "EEM"]; defe = ["IEF", "GLD", "BIL"]
ret12 = mc[risk + defe] / mc[risk + defe].shift(12) - 1
ma12 = mc[risk + defe].rolling(12).mean()
tnx = mc["^TNX"]; irx = mc["^IRX"]
def select(p, assets):
    """top2 by 12m return among close>12m MA; returns list"""
    order = ret12.loc[p, assets].sort_values(ascending=False).index
    return [t for t in order[:2] if mc.loc[p, t] > ma12.loc[p, t]]
# tranche state: each tranche dict asset->(weight_share_of_tranche, since_period)
tranches = [dict() for _ in range(4)]  # trade months 1,4,7,10 -> tranche idx 0..3
trade_month = {1: 0, 4: 1, 7: 2, 10: 3}
periods = [p for p in mc.index if pd.Period("2009-04", "M") <= p <= pd.Period("2026-10", "M")
           and ret12.loc[p, risk + defe].notna().all() and pd.notna(tnx.loc[p]) and pd.notna(irx.loc[p])]
w = pd.DataFrame(0.0, index=pd.PeriodIndex(periods), columns=risk + defe + ["CASH"])
for p in periods:
    # signal period = previous month-end; trade at end of p (p month in 1/4/7/10), weights held next month
    sig = p - 1
    if p.month in trade_month:
        ti = trade_month[p.month]
        new = {}
        if tnx.loc[sig] > irx.loc[sig]:
            sel = select(sig, risk)
            for t in sel: new[t] = 0.5
            rem = 1.0 - 0.5 * len(sel)
            if rem > 0:
                dsel = select(sig, defe)
                for t in dsel: new[t] = new.get(t, 0) + rem / 2
        else:
            dsel = select(sig, defe)
            for t in dsel: new[t] = 0.5
        tranches[ti] = {t: (wt, p) for t, wt in new.items()}
        # stop-loss check for other tranches
        for j, tr in enumerate(tranches):
            if j == ti: continue
            for t in list(tr):
                wt, since = tr[t]
                held_months = (p.year - since.year) * 12 + (p.month - since.month)
                if held_months > 12 and mc.loc[sig, t] < ma12.loc[sig, t]:
                    del tr[t]
    total = {}
    for tr in tranches:
        for t, (wt, since) in tr.items():
            if t == "BIL": continue  # BIL share -> cash
            total[t] = total.get(t, 0) + wt * 0.25
    for t, wt in total.items():
        w.loc[p, t] = wt
run_monthly("r425", w, {"id": "r425-pragmatic-asset-allocation",
                        "rule": "4 tranches quarterly staggered, signal prev month-end; 10y>3m risk ACWI/QQQ/EEM top2 12m & >12mMA else defensive IEF/GLD/BIL(cash); stop >12m held & below MA -> cash; monthly rebalance to target"})
print("batch1 done")
