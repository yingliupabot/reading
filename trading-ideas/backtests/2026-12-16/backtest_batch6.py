"""Batch6: EIA gasoline inventory z -> UGA long/short weekly signal, daily gate."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P0=panel[panel["SPY"].notna()].sort_index()
uga=pd.read_csv(os.path.join(WORK,"uga.csv"),index_col=0,parse_dates=True)
print(uga.columns.tolist(),uga.shape)
col=uga.columns[0]
P=P0.join(uga[col].rename("UGA"),how="left"); spy_d=P["SPY"].pct_change()
df=pd.read_excel(os.path.join(WORK,"eia_gasoline.xls"),"Data 1",header=2)
df.columns=["date","stocks"]; df["date"]=pd.to_datetime(df["date"]); df=df.dropna().sort_values("date")
df["week"]=df["date"].dt.isocalendar().week.astype(int); df["year"]=df["date"].dt.year
sig={}
for _,row in df.iterrows():
    hist=df[(df.week==row.week)&(df.year<row.year)&(df.year>=row.year-5)]["stocks"]
    if len(hist)<5: continue
    z=(row.stocks-hist.mean())/hist.std(ddof=1)
    sig[row.date+pd.Timedelta(days=6)]= 1.0 if z<-0.5 else (-1.0 if z>0.5 else 0.0)
w=pd.DataFrame(0.0,index=P.index,columns=["UGA","CASH"]); dates=[]
for d,v in sorted(sig.items()):
    cand=P.index[P.index>=d]
    if len(cand)==0: continue
    td=cand[0]
    if td<pd.Timestamp("2008-03-01") or pd.isna(P.loc[td,"UGA"]): continue
    w.loc[td,"UGA"]=v; dates.append(td)
dates=sorted(set(dates))
# keep only change dates for legs? keep all weekly decisions; strat_daily counts legs on change
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w
w=finish(w.loc[dates])
res={bps:strat_daily(P,w,cost_bps=bps) for bps in (5,10,20)}
s,turn,legs=res[5]; s=s.loc[:"2026-12-14"]; spy=spy_d.loc[s.index]
by={bps:res[bps][0].loc[s.index] for bps in res}; bear=bear_mask_daily(P["SPY"],s.index); yrs=len(s)/252
out=run_gate(s,spy,freq="D",turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear,has_short=True)
out=add_bear(out,s,spy,bear); out["legs"]=int(legs); out["turnover_per_year"]=turn/yrs
out["cost_drag_bps_per_year"]=turn/yrs*5; out["cash_convention"]="CASH=max(0,1-long_exposure); short rebate=0; borrow 0.5%/yr"
print("== r609 EIA gasoline legs",legs,"decisions",len(dates)); summarize(out)
write_results("results_r609.json",out,{"id":"r609","rule":"EIA gasoline stocks seasonal z +/-0.5 -> UGA long/short"})
