"""Batch2 2026-12-16: AQR momentum indices x3, QS channel breakout, VIXM RSI exploratory."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P=panel[panel["SPY"].notna()].sort_index()
spy_d=P["SPY"].pct_change(); spy_m=to_monthly(spy_d)
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w

# AQR
df=pd.read_excel(os.path.join(WORK,"aqr_mom.xlsx"),"Returns",header=1).iloc[:,[0,1,2,3]]
df.columns=["date","LC","SC","INTL"]; df["date"]=pd.to_datetime(df["date"])
df=df.set_index("date").sort_index(); df.index=df.index.to_period("M")
for col,name in [("LC","r592"),("SC","r593"),("INTL","r594")]:
    s=df[col].loc["2006-01":"2026-11"].dropna(); spy=spy_m.loc[s.index]
    by={bps:s-(bps/10000*4.0/12) for bps in (5,10,20)}
    bear=bear_mask_monthly(P["SPY"],s.index)
    out=run_gate(by[5],spy,freq="M",turnover_per_year=4.0,strat_by_cost=by,bear=bear)
    out=add_bear(out,by[5],spy,bear); out["legs"]=int(len(s)); out["turnover_per_year"]=4.0
    out["cost_drag_bps_per_year"]=20.0; out["cash_convention"]="n/a full-invested long-only index"
    print("==",name,col,len(s)); summarize(out)
    write_results("results_%s.json"%name,out,{"id":name,"series":"AQR Momentum Index "+col,"source":"aqr_mom.xlsx 2026-11-30 vintage"})

# QS channel
cols="SPY TLT GLD EEM EFA DBC".split()
hi=P[cols].rolling(50).max().shift(1); lo=P[cols].rolling(40).min().shift(1)
held=[]; w=pd.DataFrame(0.0,index=P.index,columns=cols+["CASH"]); legs=0
for d in P.index:
    if d<pd.Timestamp("2006-03-01"): continue
    # exits first
    held=[t for t in held if not (P.loc[d,t]<lo.loc[d,t])]
    cands=[t for t in cols if t not in held and pd.notna(hi.loc[d,t]) and P.loc[d,t]>hi.loc[d,t]]
    cands.sort(key=lambda t:-(P.loc[d,t]/hi.loc[d,t]-1))
    for t in cands:
        if len(held)<3: held.append(t)
    for t in held: w.loc[d,t]=1/3
w=finish(w)
dates=[d for d in w.index if d>=pd.Timestamp("2006-03-01")]
res={}
for bps in (5,10,20):
    res[bps]=strat_daily(P,w.loc[dates],cost_bps=bps)
s,turn,legs=res[5]; s=s.loc[:"2026-12-14"]; spy=spy_d.loc[s.index]
by={bps:res[bps][0].loc[s.index] for bps in res}
bear=bear_mask_daily(P["SPY"],s.index); yrs=len(s)/252
out=run_gate(s,spy,freq="D",turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear)
out=add_bear(out,s,spy,bear); out["legs"]=int(legs); out["turnover_per_year"]=turn/yrs
out["cost_drag_bps_per_year"]=turn/yrs*5; out["cash_convention"]="CASH=max(0,1-long_exposure)"
print("== r595 QS channel legs",legs); summarize(out)
write_results("results_r595.json",out,{"id":"r595","rule":"6ETF 50d breakout in / 40d breakdown out, max3 slots 1/3"})

# VIXM exploratory
v=pd.read_csv(os.path.join(WORK,"vixm_spy.csv"),index_col=0,parse_dates=True)
Pv=pd.concat([P[["SPY"]],v[["VIXM"]]],axis=1).dropna()
close=Pv["VIXM"]; d=close.diff()
up=d.clip(lower=0).ewm(alpha=1/6,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/6,adjust=False).mean()
rsi=100-100/(1+up/dn.replace(0,np.nan)); sig=(rsi.shift(1)<80)&(rsi>=80)
w2=pd.DataFrame(0.0,index=Pv.index,columns=["SPY","VIXM","CASH"]); w2["SPY"]=1.0; w2.loc[sig,"VIXM"]=1.0
# decision dates: signal dates and day after (exit), plus start
dates2=sorted(set([Pv.index[0]]+[x for x in Pv.index[sig]]+[Pv.index[min(Pv.index.get_loc(x)+1,len(Pv)-1)] for x in Pv.index[sig]]))
res2={bps:strat_daily(Pv,w2.loc[dates2],cost_bps=bps) for bps in (5,10,20)}
s2,turn2,legs2=res2[5]; spy2=Pv["SPY"].pct_change().loc[s2.index]
by2={bps:res2[bps][0].loc[s2.index] for bps in res2}
bear2=bear_mask_daily(Pv["SPY"],s2.index); yrs2=len(s2)/252
out2=run_gate(s2,spy2,freq="D",turnover_per_year=turn2/yrs2,strat_by_cost=by2,bear=bear2)
out2=add_bear(out2,s2,spy2,bear2); out2["legs"]=int(sig.sum()); out2["signals"]=int(sig.sum())
out2["turnover_per_year"]=turn2/yrs2; out2["cost_drag_bps_per_year"]=turn2/yrs2*5
out2["cash_convention"]="CASH=max(0,1-long_exposure)=0 (SPY100%+VIXM100% on signal days, leveraged)"
out2["tier_before_blocked"]=out2["tier"]; out2["tier"]="blocked"
out2["reason"]="信号60次<100，判 blocked 探索性；原判定 %s"%out2["tier_before_blocked"]
print("== r596 VIXM exploratory signals",int(sig.sum())); summarize(out2)
write_results("results_r596.json",out2,{"id":"r596","rule":"SPY100%+VIXM100% 1d on RSI6 cross80, exploratory"})
