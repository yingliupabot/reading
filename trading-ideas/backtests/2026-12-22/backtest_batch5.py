"""Batch5 rescues r835-r839. PRE_REGISTER_batch5.md"""
import numpy as np, pandas as pd
import yahoo_fetch
from fast_bt import finish_daily_fast as finish_daily
END="2026-11-30"
def ohlc(t):
    df=yahoo_fetch.fetch(t,start="2005-01-01"); return df[df.index<=END]
def panel(ts): return pd.DataFrame({t:ohlc(t)["Close"] for t in ts})
def ibs(t):
    df=ohlc(t); return (df["Close"]-df["Low"])/(df["High"]-df["Low"]).replace(0,np.nan)

# r835 Donchian 75/25
pool=["SPY","TLT","GLD"]; p=panel(pool)
w=pd.DataFrame(0.0,index=p.index,columns=pool+["CASH"])
for t in pool:
    c=p[t]; hi=c.shift(1).rolling(75).max(); lo=c.shift(1).rolling(25).min()
    pos=np.zeros(len(c)); holding=False
    for i in range(len(c)):
        if holding and c.iloc[i]<lo.iloc[i]: holding=False
        elif not holding and c.iloc[i]>hi.iloc[i]: holding=True
        pos[i]=(1/3) if holding else 0.0
    w[t]=pos
w=w[w.index>=pd.Timestamp("2005-12-30")]; w["CASH"]=1-w[pool].sum(axis=1)
finish_daily("r835",p,w,{"id":"r835-qs-donchian-75-25-rescue","trials":3,"relatives":["r827-qs-donchian-3asset"]})

# r836 IBS QQQ +200DMA
p2=panel(["SPY","QQQ"]); s=ibs("QQQ").reindex(p2.index); ma=p2["QQQ"].rolling(200).mean()
pos=np.zeros(len(s)); holding=False; entries=0
for i in range(len(s)):
    if holding and s.iloc[i]>0.8: holding=False
    elif not holding and s.iloc[i]<0.2 and p2["QQQ"].iloc[i]>ma.iloc[i]: holding=True; entries+=1
    pos[i]=1.0 if holding else 0.0
print("r836 entries",entries)
w2=pd.DataFrame({"QQQ":pos,"CASH":1-pos},index=p2.index); w2=w2[w2.index>=pd.Timestamp("2005-12-30")]
finish_daily("r836",p2,w2,{"id":"r836-ibs-qqq-200dma-rescue","trials":2,"entries":entries,"relatives":["r826-empiricalab-ibs-qqq"]})

# r837 Earl hysteresis
pool3=["510300.SS","513100.SS","518880.SS","511010.SS"]
p3=panel(["SPY"]+pool3); p3[pool3]=p3[pool3].ffill(); rows={}; cur=None
for d in p3.resample("W-FRI").last().index:
    if d<pd.Timestamp("2013-08-01"): continue
    cand=p3.index[p3.index<=d]; dd=cand[-1]; loc=p3.index.get_loc(dd)
    rets={t:p3[t].iloc[loc]/p3[t].iloc[loc-20]-1 for t in pool3}
    if any(pd.isna(v) for v in rets.values()): continue
    best=max(rets,key=rets.get)
    if cur is None or rets[best]>rets[cur]+0.02: cur=best
    row={t:(1.0 if t==cur else 0.0) for t in pool3}; row["CASH"]=0.0; rows[dd]=row
w3=pd.DataFrame(rows).T.fillna(0)
finish_daily("r837",p3,w3,{"id":"r837-earl-weekly-hysteresis-rescue","trials":3,"relatives":["r829-earl-weekly-4asset-rotation"]})

# r838 bond monthly
pool4=["AGG","IEF","HYG","TLT"]; p4=panel(["SPY"]+pool4); rows={}
for d in p4.resample("M").last().index:
    if d<pd.Timestamp("2007-05-01"): continue
    cand=p4.index[p4.index<=d]; dd=cand[-1]; loc=p4.index.get_loc(dd)
    if loc<127: continue
    scores={}
    for t in pool4:
        s=p4[t].iloc[loc-126:loc+1]
        if s.isna().any(): continue
        r=s.iloc[-1]/s.iloc[0]-1
        if r>0: scores[t]=r/s.pct_change().std()
    top=sorted(scores,key=scores.get,reverse=True)[:2]
    row={t:(0.5 if t in top else 0.0) for t in pool4}; row["CASH"]=1-0.5*len(top); rows[dd]=row
w4=pd.DataFrame(rows).T.fillna(0)
finish_daily("r838",p4,w4,{"id":"r838-bond-dual-momentum-monthly-rescue","trials":2,"relatives":["r823-bond-etf-riskadj-dual-momentum"]})

# r839 bear short + VIX>20
p5=panel(["SPY","^VIX"]); c=p5["SPY"]; sma=c.rolling(200).mean()
sig=((c>c.shift(1))&(c<sma)&(p5["^VIX"]>20)).fillna(False)
print("r839 signals",int(sig.loc["2006-01-01":].sum()))
w5=pd.DataFrame({"SPY":np.where(sig,-1.0,0.0),"CASH":1.0},index=c.index); w5=w5[w5.index>=pd.Timestamp("2005-12-30")]
finish_daily("r839",p5,w5,{"id":"r839-bear-short-vix-rescue","trials":2,"relatives":["r825-qs-bear-1day-short-spy"]})
