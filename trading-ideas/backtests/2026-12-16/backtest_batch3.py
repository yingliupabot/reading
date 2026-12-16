"""Batch3: r595b rescue, r597 ICSA, r598 PERMIT, r599 UMCSENT."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P=panel[panel["SPY"].notna()].sort_index(); spy_d=P["SPY"].pct_change()
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w
def run(name,w,dates,freq,meta):
    w=finish(w.loc[dates]); res={bps:strat_daily(P,w,cost_bps=bps) for bps in (5,10,20)}
    s,turn,legs=res[5]
    if freq=="M":
        strat=to_monthly(s).loc["2006-02":"2026-11"]; spy=to_monthly(spy_d.loc[s.index]).loc[strat.index]
        by={bps:to_monthly(res[bps][0]).loc[strat.index] for bps in res}; bear=bear_mask_monthly(P["SPY"],strat.index)
    else:
        strat=s.loc[:"2026-12-14"]; spy=spy_d.loc[strat.index]
        by={bps:res[bps][0].loc[strat.index] for bps in res}; bear=bear_mask_daily(P["SPY"],strat.index)
    yrs=len(strat)/(12 if freq=="M" else 252)
    out=run_gate(strat,spy,freq=freq,turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear)
    out=add_bear(out,strat,spy,bear); out["legs"]=int(legs); out["turnover_per_year"]=turn/yrs
    out["cost_drag_bps_per_year"]=turn/yrs*5; out["cash_convention"]="CASH=max(0,1-long_exposure)"
    if legs<100:
        out["tier_before_blocked"]=out["tier"]; out["tier"]="blocked"
        out["reason"]="交易数(腿次)%d<100，判 blocked 探索性；原判定 %s"%(legs,out["tier_before_blocked"])
    print("==",name,"legs",legs); summarize(out); write_results("results_%s.json"%name,out,meta)

# r595b
cols="SPY TLT GLD EEM EFA DBC".split()
hi=P[cols].rolling(50).max().shift(1); lo=P[cols].rolling(40).min().shift(1)
held=[]; w=pd.DataFrame(0.0,index=P.index,columns=cols+["CASH"])
for d in P.index:
    if d<pd.Timestamp("2006-03-01"): continue
    held=[t for t in held if not (P.loc[d,t]<lo.loc[d,t])]
    cands=[t for t in cols if t not in held and pd.notna(hi.loc[d,t]) and P.loc[d,t]>hi.loc[d,t]]
    cands.sort(key=lambda t:-(P.loc[d,t]/hi.loc[d,t]-1))
    for t in cands:
        if len(held)<3: held.append(t)
    w.loc[d,"SPY"]=0.5
    for t in held: w.loc[d,t]+=1/6
run("r595b",w,[d for d in w.index if d>=pd.Timestamp("2006-03-01")],"D",{"id":"r595b","rule":"50% SPY core + 50% QS channel sleeve"})

me=P.index.to_series().groupby(P.index.to_period("M")).max()
def fred(f):
    return pd.read_csv(f,parse_dates=["observation_date"]).set_index("observation_date").iloc[:,0].sort_index()
# ICSA
icsa=fred("fred_ICSA.csv"); ma4=icsa.rolling(4).mean()
w=pd.DataFrame(0.0,index=P.index,columns=["SPY","CASH"])
for per,d in me.items():
    s=ma4.loc[:d-pd.Timedelta(days=7)]
    if len(s)<30: continue
    if s.iloc[-1]<=s.iloc[-27]: w.loc[d,"SPY"]=1.0
run("r597",w,[d for d in me.values if d>=pd.Timestamp("2006-01-01")],"M",{"id":"r597","rule":"ICSA 4wma 26w change<=0 SPY else cash monthly"})
# PERMIT / UMCSENT
for name,f,rule in [("r598","fred_PERMIT.csv","permit"),("r599","fred_UMCSENT.csv","sent")]:
    s=fred(f); yoy=s/s.shift(12)-1
    w=pd.DataFrame(0.0,index=P.index,columns=["SPY","SHY","CASH"])
    for per,d in me.items():
        # lag 1 month: latest obs with date <= d-1month approx: obs month <= per-1
        cand=yoy[yoy.index<= (per-1).to_timestamp()+pd.Timedelta(days=27)]
        if len(cand)==0 or pd.isna(cand.iloc[-1]): continue
        v=cand.iloc[-1]
        on = v>0 if rule=="permit" else v<0
        w.loc[d,"SPY" if on else "SHY"]=1.0
    run(name,w,[d for d in me.values if d>=pd.Timestamp("2006-01-01")],"M",{"id":name,"rule":rule+" yoy sign monthly lag1"})
