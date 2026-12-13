"""Batch5 rescues r337/r338. See PRE_REGISTER_batch5.md."""
import json, numpy as np, pandas as pd
from common_bt import *
from backtest_batch4 import fetch_ohlc, weights_gate, gate_daily, END
spy=fetch_ohlc("SPY"); qqq=fetch_ohlc("QQQ")
panel=pd.DataFrame({"SPY":spy.adj,"QQQ":qqq.adj})
lr=np.log(qqq.adj).diff().dropna()
def ewvol(hl,W):
    x=np.arange(W); wt=0.5**(x/hl)
    var=(lr**2).rolling(W).apply(lambda a: np.sum(wt*a[::-1])/(wt.sum()-(wt**2).sum()/wt.sum()),raw=True)
    return np.sqrt(252*var)
vol=pd.concat([ewvol(6.5,45),ewvol(10,70)],axis=1).min(axis=1).dropna()
target=(0.40/vol).round(2).clip(0,2)
er,cur={},0.0
for d,t in target.items():
    cur=float(np.clip(t,cur-0.20,cur+0.20)); er[d]=cur
w=pd.DataFrame({"QQQ":pd.Series(er)}); w["CASH"]=1-w.QQQ
w=w.loc["2006-06-01":END]
print(weights_gate("r337-nasdaq-risk-control-20cap",panel,w,
 {"id":"r337-nasdaq-risk-control-20cap","source":"Nasdaq Risk Control 40 cap200 rescue"})["tier"])
import akshare as ak
df=ak.index_zh_daily_sina(symbol="sh000905"); df["date"]=pd.to_datetime(df["date"])
csi500=df.set_index("date").sort_index()
cn_panel=pd.DataFrame({"CSI500":csi500.close,"SPY":spy.adj})
hh,ll=csi500.high,csi500.low
beta=pd.Series(index=csi500.index,dtype=float)
for i in range(18,len(csi500)):
    beta.iloc[i]=np.polyfit(ll.iloc[i-18:i].values,hh.iloc[i-18:i].values,1)[0]
z=(beta-beta.rolling(600).mean())/beta.rolling(600).std()
week_ends=set(csi500.resample("W-FRI").last().index)
state,rows,switches=0,{},0
for d,zv in z.dropna().items():
    if d>END: break
    # weekly check: only on last trading day of each week
    is_week_end = (d==csi500.index[csi500.index<=d+pd.Timedelta(days=7)][-1]) if False else None
    rows[d]=state
# simpler: decide on Fridays present in index, hold otherwise
state=0; rows={}
fridays=[d for d in z.dropna().index if d.weekday()==4]
fri_set=set(fridays)
for d,zv in z.dropna().items():
    if d>END: break
    if d in fri_set:
        new=1 if zv>0.7 else (0 if zv<-0.7 else state)
        if new!=state: switches+=1; state=new
    rows[d]=state
w=pd.DataFrame({"CSI500":pd.Series(rows)}); w["CASH"]=1-w.CSI500
outs={}
for bps in (5,10,20):
    s,turn,legs=strat_daily(cn_panel,w,cost_bps=bps); outs[bps]=s
print(gate_daily("r338-rsrs-csi500-weekly",outs,spy.adj,
 {"id":"r338-rsrs-csi500-weekly","trades_legs":int(legs),"switches":switches,
  "source":"akshare sina CSI500 weekly rescue"},turnover=turn)["tier"])
