"""Batch4: factor ETF long / SPY short monthly hedged."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P0=panel[panel["SPY"].notna()].sort_index()
fe=pd.read_csv(os.path.join(WORK,"factor_etf.csv"),index_col=0,parse_dates=True)
P=P0.join(fe.drop(columns=["SPY"],errors="ignore"),how="left")
spy_d=P["SPY"].pct_change()
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w
me=P.index.to_series().groupby(P.index.to_period("M")).max()
for name,t,start in [("r600","PKW","2007-01-01"),("r601","SDY","2006-01-01"),("r602","SPLV","2011-06-01"),("r603","PRF","2006-01-01"),("r604","PDP","2007-03-01")]:
    w=pd.DataFrame(0.0,index=P.index,columns=[t,"SPY","CASH"])
    dates=[]
    for per,d in me.items():
        if d<pd.Timestamp(start): continue
        if pd.isna(P.loc[d,t]): continue
        w.loc[d,t]=1.0; w.loc[d,"SPY"]=-1.0; dates.append(d)
    w=finish(w.loc[dates])
    res={bps:strat_daily(P,w,cost_bps=bps) for bps in (5,10,20)}
    s,turn,legs=res[5]
    strat=to_monthly(s); strat=strat.loc[:"2026-11"]
    spy=to_monthly(spy_d.loc[s.index]).loc[strat.index]
    by={bps:to_monthly(res[bps][0]).loc[strat.index] for bps in res}
    bear=bear_mask_monthly(P["SPY"],strat.index); yrs=len(strat)/12
    out=run_gate(strat,spy,freq="M",turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear,has_short=True)
    out=add_bear(out,strat,spy,bear); out["legs"]=int(2*len(strat)); out["turnover_per_year"]=turn/yrs
    out["cost_drag_bps_per_year"]=turn/yrs*5
    out["cash_convention"]="CASH=max(0,1-long_exposure)=0; short rebate=0; borrow 0.5%/yr"
    print("==",name,t,"months",len(strat)); summarize(out)
    write_results("results_%s.json"%name,out,{"id":name,"etf":t,"rule":"long 100% ETF / short 100% SPY monthly rebalance"})
