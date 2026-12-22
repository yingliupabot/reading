"""Batch3 r828-r834 (r821 French separate). PRE_REGISTER_batch3.md"""
import numpy as np, pandas as pd
import common_bt as cb, yahoo_fetch
from bt_helpers import finish_monthly, run_monthly
from fast_bt import finish_daily_fast as finish_daily
END="2026-11-30"
def ohlc(t):
    df=yahoo_fetch.fetch(t,start="2005-01-01"); return df[df.index<=END]
def panel(ts): return pd.DataFrame({t:ohlc(t)["Close"] for t in ts})
def rsi(s,n):
    d=s.diff(); up=d.clip(lower=0); dn=-d.clip(upper=0)
    # Wilder
    au=up.ewm(alpha=1/n,adjust=False).mean(); ad=dn.ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+au/ad.replace(0,np.nan))

# r828 ConnorsRSI
sectors=["XLK","XLF","XLE","XLV","XLI","XLP","XLY","XLU","XLB","SPY","QQQ"]
p=panel(sectors)
w=pd.DataFrame(0.0,index=p.index,columns=sectors+["CASH"]); total_entries=0
for t in sectors:
    c=p[t]; ret=c.pct_change()
    streak=pd.Series(0.0,index=c.index); cur=0
    for i in range(len(c)):
        if i==0 or pd.isna(ret.iloc[i]): cur=0
        elif ret.iloc[i]>0: cur=cur+1 if cur>0 else 1
        elif ret.iloc[i]<0: cur=cur-1 if cur<0 else -1
        else: cur=0
        streak.iloc[i]=cur
    pct=ret.rolling(100).apply(lambda x: (x[-1]>x[:-1]).mean()*100 if len(x)==100 else np.nan,raw=True)
    crsi=(rsi(c,3)+rsi(streak,2)+pct)/3
    ma200=c.rolling(200).mean()
    pos=np.zeros(len(c)); holding=0
    for i in range(len(c)):
        if holding>0:
            holding+=1
            if crsi.iloc[i]>50 or holding>=10: holding=0
        elif crsi.iloc[i]<10 and c.iloc[i]>ma200.iloc[i]:
            holding=1; total_entries+=1
        pos[i]=(1/11) if holding>0 else 0.0
    w[t]=pos
print("r828 entries",total_entries)
w=w[w.index>=pd.Timestamp("2005-12-30")]; w["CASH"]=1-w[sectors].sum(axis=1)
finish_daily("r828",p,w,{"id":"r828-connorsrsi-basket","trials":1,"entries":total_entries,"relatives":["r430-connors-rsi4"]})

# r829 Earl weekly
pool=["510300.SS","513100.SS","518880.SS","511010.SS"]
p2=panel(["SPY"]+pool)
rows={}
for d in p2.resample("W-FRI").last().index:
    if d<pd.Timestamp("2013-08-01"): continue
    cand=p2.index[p2.index<=d]
    if len(cand)==0: continue
    dd=cand[-1]; loc=p2.index.get_loc(dd)
    if loc<21: continue
    rets={t:p2[t].iloc[loc]/p2[t].iloc[loc-20]-1 for t in pool if not pd.isna(p2[t].iloc[loc-20])}
    if len(rets)<4: continue
    best=max(rets,key=rets.get)
    row={t:(1.0 if t==best else 0.0) for t in pool}; row["CASH"]=0.0; rows[dd]=row
w2=pd.DataFrame(rows).T.fillna(0); print("r829 weeks",len(w2))
finish_daily("r829",p2,w2,{"id":"r829-earl-weekly-4asset-rotation","trials":2,"relatives":["r766-cn-four-etf-momentum-score"]})

# r830 PFM monthly long
p3=panel(["SPY","PFM"])
dec=[]
for d in p3.resample("M").last().index:
    if d<pd.Timestamp("2005-12-01") or d>pd.Timestamp(END): continue
    cand=p3.index[p3.index<=d]
    if len(cand): dec.append(cand[-1])
w3=pd.DataFrame({"PFM":1.0,"CASH":0.0},index=sorted(set(dec)))
# legs monthly rebalance count manually after: finish_monthly legs will be 1; fix in catalog from months
out=finish_monthly("r830",p3,w3,{"id":"r830-pfm-dividend-achievers-long","trials":1,"relatives":["r23-div-aristocrats"]})
print("r830 months",out["window"])

# r831 DMFI monthly
p4=panel(["SPY","HYG","LQD","IEF","BIL"])
me=p4.resample("M").last(); rows={}; switches=0; prev=None
for i in range(12,len(me)):
    d=me.index[i]
    if d<pd.Timestamp("2008-06-01") or d>pd.Timestamp(END): continue
    r12={t:me[t].iloc[i]/me[t].iloc[i-12]-1 for t in ["HYG","LQD","IEF","BIL"]}
    if any(pd.isna(v) for v in r12.values()): continue
    strong="HYG" if r12["HYG"]>r12["LQD"] else "LQD"
    hold=strong if r12[strong]>r12["BIL"] else ("IEF" if r12["IEF"]>r12["BIL"] else "BIL")
    if prev is not None and hold!=prev: switches+=1
    prev=hold
    cand=p4.index[p4.index<=d]
    row={t:(1.0 if t==hold else 0.0) for t in ["HYG","LQD","IEF","BIL"]}; row["CASH"]=0.0
    rows[cand[-1]]=row
w4=pd.DataFrame(rows).T.fillna(0); print("r831 switches",switches,"months",len(w4))
out=finish_monthly("r831",p4,w4,{"id":"r831-antonacci-dmfi-bond-dual-momentum","trials":1,"switches":switches,"relatives":["p2-dual-momentum-gem"]})

# AH2/AH3 rebalancing threshold
def threshold_weights(stock,bond,panel_df,start):
    # virtual 60/40 portfolios delta grid, daily returns
    rs=panel_df[stock].pct_change().fillna(0).values; rb=panel_df[bond].pct_change().fillna(0).values
    deltas=np.arange(0,0.0251,0.001)
    wts=np.full(len(deltas),0.6); S=np.zeros(len(panel_df))
    for i in range(len(panel_df)):
        S[i]=np.mean(wts-0.6)
        # drift then reset if |w-0.6|>=delta (next day)
        nav=wts*(1+rs[i])+(1-wts)*(1+rb[i]); wts=wts*(1+rs[i])/nav
        reset=np.abs(wts-0.6)>=deltas
        # delta=0 always reset
        wts=np.where(reset,0.6,wts)
    sig=pd.Series(S,index=panel_df.index)
    return sig

p5=panel(["SPY","IEF"]); S=threshold_weights("SPY","IEF",p5,"2006")
w5=pd.DataFrame(index=p5.index)
w5["SPY"]=np.where(S<0,1.0,np.where(S>0,-1.0,0.0)); w5["IEF"]=-w5["SPY"]; w5["CASH"]=0.0
w5=w5[w5.index>=pd.Timestamp("2005-12-30")]
print("r832 flips",int((w5["SPY"].diff()!=0).sum()))
finish_daily("r832",p5,w5,{"id":"r832-rebalancing-threshold-us","trials":2,"relatives":["r3-monthend-rebalance-reversal","r125-month-boundary-sleeve"]})

# r833 Canada/Australia
p6=panel(["SPY","XIU.TO","XBB.TO","IOZ.AX","IAF.AX"])
print(p6.apply(lambda s:(s.first_valid_index(),s.last_valid_index(),s.notna().sum())).to_dict())
w6=pd.DataFrame(0.0,index=p6.index,columns=["XIU.TO","XBB.TO","IOZ.AX","IAF.AX","CASH"])
for stock,bond in [("XIU.TO","XBB.TO"),("IOZ.AX","IAF.AX")]:
    sub=p6[[stock,bond]].dropna()
    S=threshold_weights(stock,bond,sub,"")
    pos=np.where(S<0,0.5,np.where(S>0,-0.5,0.0))
    w6.loc[sub.index,stock]=pos; w6.loc[sub.index,bond]=-pos
# start when both sleeves available
both=p6[["IOZ.AX","IAF.AX"]].dropna().index[0]
w6=w6[w6.index>=both]; print("r833 start",both,"days",len(w6))
finish_daily("r833",p6,w6,{"id":"r833-rebalancing-threshold-ca-au","trials":2,"relatives":["r832-rebalancing-threshold-us"]})

# r834 extreme TSMOM reversal
pool4=["SPY","QQQ","IWM","EFA","EEM","EWJ","EWG","EWU","FXI","TLT","IEF","TIP","LQD"]
p7=panel(pool4)
# events
events=[]  # (date_idx, ticker, direction)
for t in pool4:
    r=p7[t].pct_change()
    xs={}
    for n in (21,126,252):
        xs[n]=r.rolling(n).sum()/(np.sqrt(n)*r.rolling(n).std())
    x=pd.DataFrame(xs)
    for i in range(1,len(p7)):
        prev=x.iloc[i-1]; cur=x.iloc[i]
        for n in (21,126,252):
            if pd.isna(prev[n]) or pd.isna(cur[n]): continue
            if prev[n]<3 and cur[n]>=3: events.append((i,t,-1)); break
            if prev[n]>-3 and cur[n]<=-3: events.append((i,t,1)); break
events=sorted(events); print("r834 raw events",len(events))
w7=pd.DataFrame(0.0,index=p7.index,columns=pool4+["CASH"])
active={}  # ticker -> (end_idx, direction)
entries=0; per_day={}
for i,t,dirn in events:
    if p7.index[i]<pd.Timestamp("2006-01-01"): continue
    # clean expired
    active={k:v for k,v in active.items() if v[0]>=i}
    if t in active: continue
    if len(active)>=6: continue
    if per_day.get(i,0)>=3: continue
    per_day[i]=per_day.get(i,0)+1; entries+=1
    end=min(i+21,len(p7)-1); active[t]=(end,dirn)
    w7.iloc[i:end+1, w7.columns.get_loc(t)] += dirn*0.10
print("r834 entries",entries)
long_sum=w7[pool4].clip(lower=0).sum(axis=1); w7["CASH"]=(1-long_sum).clip(lower=0)
w7=w7[w7.index>=pd.Timestamp("2005-12-30")]
finish_daily("r834",p7,w7,{"id":"r834-extreme-tsmom-reversal","trials":1,"entries":entries,"relatives":["r329-aqr-tsmom"]})
