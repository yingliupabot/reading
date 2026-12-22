"""Batch1 2026-12-22: r817, r810, r809, r808. See PRE_REGISTER_batch1.md"""
import numpy as np, pandas as pd, io, requests
import common_bt as cb, yahoo_fetch
from bt_helpers import finish_monthly, finish_daily

END="2026-11-30"
def panel(tickers):
    cols={}
    for t in tickers: cols[t]=yahoo_fetch.fetch(t,start="2005-01-01")["Close"]
    p=pd.DataFrame(cols); return p[p.index<=END].dropna(how="all")

# r817
p=panel(["SPY","SPYG","SPYV"])
me=p.resample("M").last().index
me=[d for d in me if d>=pd.Timestamp("2005-12-01") and d<=pd.Timestamp(END)]
# decision dates = last trading day of each month
dec=[]
for d in me:
    cand=p.index[p.index<=d]
    if len(cand): dec.append(cand[-1])
dec=sorted(set(dec))
w=pd.DataFrame({"SPYG":0.5,"SPYV":-0.5,"CASH":0.5},index=dec)
finish_monthly("r817",p,w,{"id":"r817-spyg-spyv-broad-style","trials":1,"relatives":["r781-rpg-rpv-pure-style"]})

# r810 Weinstein
sectors=["XLK","XLF","XLE","XLV","XLI","XLP","XLY","XLU","XLB"]
p2=panel(["SPY"]+sectors)
vol={t:yahoo_fetch.fetch(t,start="2005-01-01")["Volume"] for t in sectors}
vol=pd.DataFrame(vol); vol=vol[vol.index<=END]
wk=p2.resample("W-FRI").last()
wvol=vol.resample("W-FRI").sum()
# map week label to last trading day <= label
rows={}
for i in range(35,len(wk)):
    d=wk.index[i]
    if d<pd.Timestamp("2006-01-01"): continue
    sel=[]
    spy26=wk["SPY"].iloc[i]/wk["SPY"].iloc[i-26]-1
    for t in sectors:
        s=wk[t].iloc[:i+1]; ma=s.rolling(30).mean()
        if not (s.iloc[-1]>ma.iloc[-1] and ma.iloc[-1]>ma.iloc[-5]): continue
        if s.iloc[-1] < 0.98*s.iloc[-30:].max(): continue
        if s.iloc[-1]/s.iloc[-27]-1 <= spy26: continue
        v=wvol[t].iloc[:i+1]
        if v.iloc[-1] <= v.iloc[-11:-1].mean(): continue
        sel.append(t)
    cand=p2.index[p2.index<=d]
    if len(cand)==0: continue
    dd=cand[-1]
    row={t:(1.0/len(sel) if t in sel else 0.0) for t in sectors}
    row["CASH"]=0.0 if sel else 1.0
    rows[dd]=row
w2=pd.DataFrame(rows).T.fillna(0.0)
print("r810 weeks",len(w2),"avg invested",(1-w2["CASH"]).mean())
finish_daily("r810",p2,w2,{"id":"r810-weinstein-stage2-breakout","trials":1,"relatives":[]})

# r809 Ultimate Oscillator divergence
basket=["SPY","QQQ","IWM","DIA"]
p3=panel(basket)
def uo(t):
    df=yahoo_fetch.fetch(t,start="2005-01-01"); df=df[df.index<=END]
    pc=df["Close"].shift(1)
    bp=df["Close"]-pd.concat([df["Low"],pc],axis=1).min(axis=1)
    tr=pd.concat([df["High"],pc],axis=1).max(axis=1)-pd.concat([df["Low"],pc],axis=1).min(axis=1)
    def avg(n): return bp.rolling(n).sum()/tr.rolling(n).sum()
    return 100*(4*avg(7)+2*avg(14)+avg(28))/7
weights=pd.DataFrame(0.0,index=p3.index,columns=basket+["CASH"])
entries=0
for t in basket:
    u=uo(t).reindex(p3.index); c=p3[t]
    sig=(c==c.rolling(20).min()) & (u>=u.rolling(20).min()+5) & (u<50)
    sig=sig.fillna(False)
    hold_until=-1
    idx=list(p3.index)
    for i,d in enumerate(idx):
        if d<pd.Timestamp("2006-01-01"): continue
        if sig.iloc[i] and i>hold_until:
            entries+=1; hold_until=i+10
            for j in range(i, min(i+10,len(idx))):
                weights.iloc[j, weights.columns.get_loc(t)]=0.25
print("r809 entries",entries)
weights=weights[weights.index>=pd.Timestamp("2005-12-30")]
weights["CASH"]=1-weights[basket].sum(axis=1)
# only keep rows where weight changes or first, to count legs correctly strat_daily handles all
finish_daily("r809",p3,weights,{"id":"r809-williams-ultimate-oscillator-divergence","trials":1,"entries":entries,"relatives":[]})

# r808 margin credit
r=requests.get("https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx",timeout=30,headers={"User-Agent":"Mozilla/5.0"})
df=pd.read_excel(io.BytesIO(r.content))
df.columns=["ym","debit","free_cash","free_margin"]
df["date"]=pd.to_datetime(df["ym"])+pd.offsets.MonthEnd(0)
df=df.sort_values("date").set_index("date")
mc=(df["debit"]-df["free_margin"]).dropna()
ratio=mc/mc.rolling(60).mean()-1
z=(ratio-ratio.expanding(60).mean())/ratio.expanding(60).std()
print("r808 mc",mc.index[0],mc.index[-1],len(mc),"z valid",z.dropna().index[0],z.dropna().index[-1])
p4=panel(["SPY"])
dec=[]
rows={}
for d in p4.resample("M").last().index:
    if d<pd.Timestamp("2011-01-01") or d>pd.Timestamp(END): continue
    cand=p4.index[p4.index<=d]
    if len(cand)==0: continue
    dd=cand[-1]
    # lag1: use z at previous month-end
    prev=d-pd.offsets.MonthEnd(1)
    zz=z.asof(prev)
    if pd.isna(zz): continue
    wgt=float(np.clip(0.5+0.5*zz,0,1))
    rows[dd]={"SPY":wgt,"CASH":1-wgt}
w4=pd.DataFrame(rows).T
print("r808 decisions",len(w4),w4["SPY"].describe().to_dict())
finish_monthly("r808",p4,w4,{"id":"r808-margin-credit-timing","trials":1,"relatives":[]})
