"""Batch1 2026-12-16: r368 Elm EEY (monthly), r437 net liquidity (daily)."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P=panel[panel["SPY"].notna()].sort_index()
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w
def run(name,w,dates,freq,meta):
    w=finish(w.loc[dates])
    res={}
    for bps in (5,10,20):
        s,turn,legs=strat_daily(P,w,cost_bps=bps)
        res[bps]=(s,turn,legs)
    s,turn,legs=res[5]
    spy_d=P["SPY"].pct_change()
    if freq=="M":
        strat=to_monthly(s); spy=to_monthly(spy_d.loc[s.index])
        strat=strat.loc["2006-02":"2026-11"]; spy=spy.loc[strat.index]
        by={bps:to_monthly(res[bps][0]).loc[strat.index] for bps in res}
        bear=bear_mask_monthly(P["SPY"],strat.index)
    else:
        strat=s.loc["2006-06-01":"2026-12-14"]; spy=spy_d.loc[strat.index]
        by={bps:res[bps][0].loc[strat.index] for bps in res}
        bear=bear_mask_daily(P["SPY"],strat.index)
    yrs=len(strat)/(12 if freq=="M" else 252)
    out=run_gate(strat,spy,freq=freq,turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear)
    out=add_bear(out,strat,spy,bear)
    out["legs"]=int(legs); out["turnover_per_year"]=turn/yrs
    out["cost_drag_bps_per_year"]=turn/yrs*5
    out["cash_convention"]="CASH=max(0,1-long_exposure); short rebate=0"
    if legs<100:
        out["tier_before_blocked"]=out["tier"]; out["tier"]="blocked"
        out["reason"]="交易数(腿次)%d<100，判 blocked 探索性；原判定 %s"%(legs,out["tier_before_blocked"])
    print("==",name,"legs",legs); summarize(out)
    write_results("results_%s.json"%name,out,meta)
    return out

# r368
cape=pd.read_csv(os.path.join(WORK,"shiller_cape.csv"),parse_dates=["Date"]).set_index("Date")["PE10"]
dfii=pd.read_csv("fred_DFII10.csv",parse_dates=["observation_date"]).set_index("observation_date")["DFII10"]
me=P.index.to_series().groupby(P.index.to_period("M")).max()
w=pd.DataFrame(0.0,index=P.index,columns=["SPY","TIP","CASH"])
for per,d in me.items():
    c=cape.get(per.to_timestamp()-pd.offsets.MonthBegin(1))
    if c is None or pd.isna(c):
        # cape indexed month-start
        prev=(per-1).to_timestamp(); c=cape.get(prev)
    y=dfii.loc[:d].iloc[-1] if len(dfii.loc[:d]) else np.nan
    if pd.isna(c) or pd.isna(y): continue
    wspy=min(1,max(0,(1/c-y/100)/(2*0.182)))
    w.loc[d,"SPY"]=wspy; w.loc[d,"TIP"]=1-wspy
dates=[d for d in me.values if d>=pd.Timestamp("2006-01-01") and w.loc[d].sum()>0]
run("r368",w,dates,"M",{"id":"r368-elm-eey-valuation","rule":"wSPY=clip((1/CAPE_lag1-DFII10/100)/(2*0.182),0,1), rest TIP, monthly"})

# r437
def fred(f,lag):
    s=pd.read_csv(f,parse_dates=["observation_date"]).set_index("observation_date").iloc[:,0]
    s.index=s.index+pd.Timedelta(days=lag); return s.sort_index()
wal=fred("fred_WALCL.csv",7); tga=fred("fred_WTREGEN.csv",7); rrp=fred("fred_RRPONTSYD.csv",1)*1000
idx=P.index
nl=(wal.reindex(idx,method="ffill")-tga.reindex(idx,method="ffill")-rrp.reindex(idx,method="ffill").fillna(0))
ma30=nl.rolling(30).mean(); ma90=nl.rolling(90).mean()
on=(ma30>ma90)&(ma30>ma30.shift(5))
w2=pd.DataFrame(0.0,index=idx,columns=["SPY","CASH"]); w2.loc[on.fillna(False),"SPY"]=1.0
# only decision dates where signal changes or monthly refresh? daily weights: use change dates
chg=on.fillna(False)!=on.fillna(False).shift(1)
dates2=[d for d in idx[chg] if d>=pd.Timestamp("2006-01-01")]
print("r437 switches",len(dates2))
run("r437",w2,dates2,"D",{"id":"r437-fed-net-liquidity-spy","rule":"NL=WALCL-TGA-RRP*1000, MA30>MA90 & MA30 rising 5d => SPY else CASH, daily"})
