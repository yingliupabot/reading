"""Batch5: KST, Laguerre RSI, factor timing, bear regime short exploratory."""
import os, numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK
panel=pd.read_csv(os.path.join(WORK,"panel.csv"),index_col=0,parse_dates=True)
P=panel[panel["SPY"].notna()].sort_index(); spy_d=P["SPY"].pct_change(); spy=P["SPY"]
def finish(w):
    w=w.copy(); longs=w.drop(columns=["CASH"]).clip(lower=0).sum(axis=1)
    w["CASH"]=(1-longs).clip(lower=0); return w
def run_daily(name,w,dates,meta,blocked_legs=None,has_short=False):
    w=finish(w.loc[dates]); res={bps:strat_daily(P,w,cost_bps=bps) for bps in (5,10,20)}
    s,turn,legs=res[5]; s=s.loc["2006-06-01":"2026-12-14"]; spy_r=spy_d.loc[s.index]
    by={bps:res[bps][0].loc[s.index] for bps in res}; bear=bear_mask_daily(spy,s.index); yrs=len(s)/252
    out=run_gate(s,spy_r,freq="D",turnover_per_year=turn/yrs,strat_by_cost=by,bear=bear,has_short=has_short)
    out=add_bear(out,s,spy_r,bear); out["legs"]=int(blocked_legs or legs); out["turnover_per_year"]=turn/yrs
    out["cost_drag_bps_per_year"]=turn/yrs*5; out["cash_convention"]="CASH=max(0,1-long_exposure); short rebate=0"
    if blocked_legs and blocked_legs<100:
        out["tier_before_blocked"]=out["tier"]; out["tier"]="blocked"
        out["reason"]="交易数%d<100，判 blocked 探索性；原判定 %s"%(blocked_legs,out["tier_before_blocked"])
    print("==",name,"legs",out["legs"]); summarize(out); write_results("results_%s.json"%name,out,meta)

# KST
def roc(n): return (spy/spy.shift(n)-1)*100
kst=1*roc(10).rolling(10).mean()+2*roc(15).rolling(10).mean()+3*roc(20).rolling(10).mean()+4*roc(30).rolling(15).mean()
sig=kst.rolling(9).mean(); on=(kst>sig)
w=pd.DataFrame(0.0,index=P.index,columns=["SPY","CASH"]); w.loc[on.fillna(False),"SPY"]=1.0
chg=on.fillna(False)!=on.fillna(False).shift(1)
run_daily("r605",w,[d for d in P.index[chg] if d>=pd.Timestamp("2006-01-01")],{"id":"r605","rule":"Pring KST>signal SPY else cash"})

# Laguerre
g=0.5; L0=np.zeros(len(spy)); L1=np.zeros(len(spy)); L2=np.zeros(len(spy)); L3=np.zeros(len(spy)); price=spy.values
for i in range(1,len(spy)):
    L0[i]=(1-g)*price[i]+g*L0[i-1]; L1[i]=-g*L0[i]+L0[i-1]+g*L1[i-1]
    L2[i]=-g*L1[i]+L1[i-1]+g*L2[i-1]; L3[i]=-g*L2[i]+L2[i-1]+g*L3[i-1]
Ls=[L0,L1,L2,L3]; cu=np.zeros(len(spy)); cd=np.zeros(len(spy))
for a,b in [(0,1),(1,2),(2,3)]:
    diff=Ls[a]-Ls[b]; cu+=np.clip(diff,0,None); cd+=np.clip(-diff,0,None)
larsi=pd.Series(np.where(cu+cd>0,cu/(cu+cd),0.5),index=spy.index)
held=False; on2=pd.Series(False,index=spy.index); buys=0
for i,d in enumerate(spy.index):
    if i>0:
        if not held and larsi.iloc[i-1]<=0.2 and larsi.iloc[i]>0.2: held=True; buys+=1
        elif held and larsi.iloc[i-1]>=0.8 and larsi.iloc[i]<0.8: held=False
    on2.iloc[i]=held
w=pd.DataFrame(0.0,index=P.index,columns=["SPY","CASH"]); w.loc[on2,"SPY"]=1.0
chg=on2!=on2.shift(1)
print("laguerre buys",buys)
run_daily("r606",w,[d for d in P.index[chg] if d>=pd.Timestamp("2006-01-01")],{"id":"r606","rule":"Laguerre RSI cross0.2 buy cross0.8 sell SPY"})

# Bear regime short exploratory
sma250=spy.rolling(250).mean(); sma5=spy.rolling(5).mean()
dlt=spy.diff(); up=dlt.clip(lower=0).ewm(alpha=1/3,adjust=False).mean(); dn=(-dlt.clip(upper=0)).ewm(alpha=1/3,adjust=False).mean()
rsi=100-100/(1+up/dn.replace(0,np.nan))
entry=(spy<sma250)&(spy>sma5)&(rsi.shift(1)<=70)&(rsi>70)&(spy<sma250*0.98)
held=False; on3=pd.Series(False,index=spy.index); entries=0
for i in range(len(spy)):
    if not held and bool(entry.iloc[i]): held=True; entries+=1
    elif held and (spy.iloc[i]<sma5.iloc[i] or spy.iloc[i]>sma250.iloc[i]): held=False
    on3.iloc[i]=held
w=pd.DataFrame(0.0,index=P.index,columns=["SPY","CASH"]); w.loc[on3,"SPY"]=-1.0
chg=on3!=on3.shift(1)
print("bear entries",entries)
run_daily("r608",w,[d for d in P.index[chg] if d>=pd.Timestamp("2006-01-01")],{"id":"r608","rule":"SPY bear regime short exploratory"},blocked_legs=entries,has_short=True)

# Factor timing monthly
def parse_kf(path):
    lines=open(path).read().splitlines()
    hdr=[i for i,l in enumerate(lines) if l.startswith(",")][0]
    cols=[c.strip() for c in lines[hdr].split(",")[1:]]
    rows={}
    for l in lines[hdr+1:]:
        p=l.split(",")
        if len(p)==len(cols)+1 and p[0].strip().isdigit() and len(p[0].strip())==6:
            rows[pd.Period(p[0].strip(),"M")]={c:float(v)/100 for c,v in zip(cols,p[1:])}
    return pd.DataFrame(rows).T.sort_index()
ff=parse_kf(os.path.join(WORK,"ff5_monthly.csv")); mom=parse_kf(os.path.join(WORK,"mom_monthly.csv"))
fac=pd.concat([ff[["SMB","HML","RMW","CMA"]],mom.iloc[:,[0]].rename(columns={mom.columns[0]:"Mom"})],axis=1)
print("fac",fac.shape,fac.index[0],fac.index[-1])
tstat=fac.rolling(12).mean()/(fac.rolling(12).std(ddof=1)/np.sqrt(12))
hold=(tstat.shift(1)>0).astype(float)/5.0
months=fac.index[(fac.index>=pd.Period("2006-01","M"))&(fac.index<=pd.Period("2026-10","M"))]
hold=hold.loc[months]; gross=(hold*fac.loc[months]).sum(axis=1)
turn_m=hold.diff().abs().sum(axis=1).fillna(hold.iloc[0].abs().sum())
by={bps:gross-turn_m*bps/10000 for bps in (5,10,20)}
spy_m=to_monthly(spy_d).loc[months]
bear=bear_mask_monthly(spy,months)
out=run_gate(by[5],spy_m,freq="M",self_financing=True,turnover_per_year=float(turn_m.mean()*12),strat_by_cost=by,bear=bear,has_short=True)
out=add_bear(out,by[5],spy_m,bear); out["legs"]=int((hold.diff().fillna(hold.iloc[0])!=0).sum().sum())
out["turnover_per_year"]=float(turn_m.mean()*12); out["cost_drag_bps_per_year"]=float(turn_m.mean()*12*5)
out["cash_convention"]="official LS factor series self_financing=True per current AGENT.md; 现金口径待统一重算 (rebate=0 approved 2026-12-16, AGENT.md not yet updated)"
print("== r607 factor timing legs",out["legs"]); summarize(out)
write_results("results_r607.json",out,{"id":"r607","rule":"KF 5 factors hold if trailing12m t>0, 1/5 each monthly"})
