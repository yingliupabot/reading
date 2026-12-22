"""Fix r829 (CN calendar ffill) and r833 (sleeve weight alignment). Same PRE_REGISTER_batch3 rules.
Bug in batch3: union calendar NaNs made r829 best stuck (legs 53 vs true switches ~253);
r833 weights zero on non-sleeve dates caused false flips (legs 7396)."""
import numpy as np, pandas as pd
import yahoo_fetch
from fast_bt import finish_daily_fast as finish_daily
END="2026-11-30"
def panel(ts):
    p=pd.DataFrame({t:yahoo_fetch.fetch(t,start="2005-01-01")["Close"] for t in ts})
    return p[p.index<=END]
def threshold_sig(stock,bond,df):
    rs=df[stock].pct_change().fillna(0).values; rb=df[bond].pct_change().fillna(0).values
    deltas=np.arange(0,0.0251,0.001); wts=np.full(len(deltas),0.6); S=np.zeros(len(df))
    for i in range(len(df)):
        S[i]=np.mean(wts-0.6)
        nav=wts*(1+rs[i])+(1-wts)*(1+rb[i]); wts=wts*(1+rs[i])/nav
        wts=np.where(np.abs(wts-0.6)>=deltas,0.6,wts)
    return pd.Series(S,index=df.index)

# r829
pool=["510300.SS","513100.SS","518880.SS","511010.SS"]
p2=panel(["SPY"]+pool); p2[pool]=p2[pool].ffill()
rows={}
for d in p2.resample("W-FRI").last().index:
    if d<pd.Timestamp("2013-08-01"): continue
    cand=p2.index[p2.index<=d]; dd=cand[-1]; loc=p2.index.get_loc(dd)
    rets={t:p2[t].iloc[loc]/p2[t].iloc[loc-20]-1 for t in pool}
    if any(pd.isna(v) for v in rets.values()): continue
    best=max(rets,key=rets.get)
    row={t:(1.0 if t==best else 0.0) for t in pool}; row["CASH"]=0.0; rows[dd]=row
w2=pd.DataFrame(rows).T.fillna(0); print("r829 weeks",len(w2))
finish_daily("r829",p2,w2,{"id":"r829-earl-weekly-4asset-rotation","trials":2,"relatives":["r766-cn-four-etf-momentum-score"]})

# r833
p6=panel(["SPY","XIU.TO","XBB.TO","IOZ.AX","IAF.AX"])
cols=["XIU.TO","XBB.TO","IOZ.AX","IAF.AX"]
w6=pd.DataFrame(index=p6.index,columns=cols,dtype=float)
for stock,bond in [("XIU.TO","XBB.TO"),("IOZ.AX","IAF.AX")]:
    sub=p6[[stock,bond]].dropna(); S=threshold_sig(stock,bond,sub)
    pos=pd.Series(np.where(S<0,0.5,np.where(S>0,-0.5,0.0)),index=sub.index)
    w6[stock]=pos.reindex(p6.index).ffill(); w6[bond]=-pos.reindex(p6.index).ffill()
    print(stock,"flips",int((pos.diff()!=0).sum()))
both=p6[["IOZ.AX","IAF.AX"]].dropna().index[0]
w6=w6[w6.index>=both].dropna(); w6["CASH"]=0.0
# compress to change dates only
chg=w6[(w6[cols].diff().abs().sum(axis=1)>0)]
chg=pd.concat([w6.iloc[[0]],chg]).sort_index(); chg=chg[~chg.index.duplicated(keep="last")]
print("r833 decisions",len(chg))
finish_daily("r833",p6,chg,{"id":"r833-rebalancing-threshold-ca-au","trials":2,"relatives":["r832-rebalancing-threshold-us"]})
