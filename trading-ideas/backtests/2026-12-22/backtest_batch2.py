"""Batch2 2026-12-22 r822-r827 + r817 fix + r808 exploratory. PRE_REGISTER_batch2.md"""
import numpy as np, pandas as pd, json, io, requests
import common_bt as cb, yahoo_fetch, gate
from bt_helpers import finish_monthly
from fast_bt import finish_daily_fast as finish_daily
END="2026-11-30"
def ohlc(t):
    df=yahoo_fetch.fetch(t,start="2005-01-01"); return df[df.index<=END]
def panel(ts):
    p=pd.DataFrame({t:ohlc(t)["Close"] for t in ts}); return p
def ibs(t):
    df=ohlc(t); return (df["Close"]-df["Low"])/(df["High"]-df["Low"]).replace(0,np.nan)

# r817 fix monthly manual
p=panel(["SPY","SPYG","SPYV"]); me=p.resample("M").last()
rets=me.pct_change().loc["2006-01-01":END].dropna()
# cash rf monthly approx from factors via gate run: add rf/12? Use cb rf daily compounded monthly
rf_d=cb.rf_series(p.index); rf_m=rf_d.groupby(rf_d.index.to_period("M")).apply(lambda x: float(np.prod(1+x)-1))
rf_m.index=rf_m.index.to_timestamp("M").normalize()+pd.offsets.MonthEnd(0)
# align by period
rf_aligned=pd.Series([rf_m.asof(d) for d in rets.index],index=rets.index)
turn=[]
for i in range(len(rets)):
    rl,rs=rets["SPYG"].iloc[i],rets["SPYV"].iloc[i]
    nav=1+0.5*rl-0.5*rs+0.5*rf_aligned.iloc[i]
    wl,ws=0.5*(1+rl)/nav,-0.5*(1+rs)/nav
    turn.append(abs(wl-0.5)+abs(ws+0.5))
turn=pd.Series(turn,index=rets.index)
strat={}
for b in (5,10,20):
    strat[b]=0.5*rets["SPYG"]-0.5*rets["SPYV"]+0.5*rf_aligned-0.5*0.005/12-turn*b/10000
    strat[b].index=rets.index.to_period("M")
spy_m=rets["SPY"].copy(); spy_m.index=rets.index.to_period("M")
bear=cb.bear_mask_monthly(p["SPY"],list(strat[5].index))
out=cb.run_gate(strat[5],spy_m,freq="M",strat_by_cost={10:strat[10],20:strat[20]},turnover_per_year=float(turn.sum()/(len(rets)/12)),bear=bear,has_short=True)
out=cb.add_bear(out,strat[5],spy_m,bear); out["legs"]=int(len(rets)*2); out["cash_convention"]="CASH=max(0,1-long)=0.5"; out["turnover_per_year"]=float(turn.sum()/(len(rets)/12))
print("r817 legs",out["legs"]); cb.summarize(out); cb.write_results("results_r817.json",out,{"id":"r817-spyg-spyv-broad-style","trials":1})

# r822 IBS breaker
pool=["QQQ","IWM","EWJ","EWH","FXI","EWU","EWG","EWQ","EWP","EWA","EPI","EWD","EWS","EWI","EWY"]
p2=panel(["SPY"]+pool)
w=pd.DataFrame(0.0,index=p2.index,columns=pool+["CASH"])
for t in pool:
    s=ibs(t).reindex(p2.index)
    w[t]=np.where((s<0.80)&p2[t].notna(),1/15,0.0)
w=w[w.index>=pd.Timestamp("2005-12-30")]; w["CASH"]=1-w[pool].sum(axis=1)
finish_daily("r822",p2,w,{"id":"r822-quantpedia-ibs-breaker","trials":4,"relatives":["r20-ibs-country"]})

# r823 bond dual momentum weekly
pool2=["AGG","IEF","HYG","TLT"]; p3=panel(["SPY"]+pool2)
rows={}
wk_idx=p3.resample("W-FRI").last().index
for d in wk_idx:
    if d<pd.Timestamp("2007-05-01"): continue
    cand=p3.index[p3.index<=d]
    if len(cand)==0: continue
    dd=cand[-1]; loc=p3.index.get_loc(dd)
    if loc<127: continue
    scores={}
    for t in pool2:
        s=p3[t].iloc[loc-126:loc+1]
        if s.isna().any(): continue
        r=s.iloc[-1]/s.iloc[0]-1; vol=s.pct_change().std()
        if r>0: scores[t]=r/vol
    top=sorted(scores,key=scores.get,reverse=True)[:2]
    row={t:(0.5 if t in top else 0.0) for t in pool2}; row["CASH"]=1-0.5*len(top)
    rows[dd]=row
w3=pd.DataFrame(rows).T.fillna(0)
finish_daily("r823",p3,w3,{"id":"r823-bond-etf-riskadj-dual-momentum","trials":1,"relatives":["r426-novell-bond-rotation"]})

# r824 XLP
p4=panel(["SPY","XLP"]); c=p4["XLP"]
entry=(c>c.shift(250))&(c>c.shift(22))&(c==c.rolling(3).min())
exit_=(c>c.shift(1))
pos=np.zeros(len(c)); holding=False; entries=0
for i in range(len(c)):
    if holding and exit_.iloc[i]: holding=False
    elif not holding and bool(entry.iloc[i]): holding=True; entries+=1
    pos[i]=1.0 if holding else 0.0
w4=pd.DataFrame({"XLP":pos,"CASH":1-pos},index=c.index); w4=w4[w4.index>=pd.Timestamp("2005-12-30")]
print("r824 entries",entries)
finish_daily("r824",p4,w4,{"id":"r824-qs-xlp-multitimeframe","trials":1,"entries":entries,"relatives":["r648-xlp-rubber-band"]})

# r825 bear short
p5=panel(["SPY"]); c=p5["SPY"]; sma=c.rolling(200).mean()
sig=((c>c.shift(1))&(c<sma)).fillna(False)
w5=pd.DataFrame({"SPY":np.where(sig,-1.0,0.0),"CASH":1.0},index=c.index); w5=w5[w5.index>=pd.Timestamp("2005-12-30")]
print("r825 signals",int(sig.loc["2006-01-01":].sum()))
finish_daily("r825",p5,w5,{"id":"r825-qs-bear-1day-short-spy","trials":1,"relatives":["r792-spy-bear-regime-short"]})

# r826 IBS QQQ
p6=panel(["SPY","QQQ"]); s=ibs("QQQ").reindex(p6.index)
pos=np.zeros(len(s)); holding=False; entries=0
for i in range(len(s)):
    if holding and s.iloc[i]>0.8: holding=False
    elif not holding and s.iloc[i]<0.2: holding=True; entries+=1
    pos[i]=1.0 if holding else 0.0
w6=pd.DataFrame({"QQQ":pos,"CASH":1-pos},index=p6.index); w6=w6[w6.index>=pd.Timestamp("2005-12-30")]
print("r826 entries",entries)
finish_daily("r826",p6,w6,{"id":"r826-empiricalab-ibs-qqq","trials":1,"entries":entries,"relatives":["r822-quantpedia-ibs-breaker"]})

# r827 Donchian
pool3=["SPY","TLT","GLD"]; p7=panel(pool3)
w7=pd.DataFrame(0.0,index=p7.index,columns=pool3+["CASH"])
for t in pool3:
    c=p7[t]; hi=c.shift(1).rolling(75).max(); lo=c.shift(1).rolling(75).min()
    pos=np.zeros(len(c)); holding=False; entries=0
    for i in range(len(c)):
        if holding and c.iloc[i]<lo.iloc[i]: holding=False
        elif not holding and c.iloc[i]>hi.iloc[i]: holding=True; entries+=1
        pos[i]=(1/3) if holding else 0.0
    print("r827",t,"entries",entries); w7[t]=pos
w7=w7[w7.index>=pd.Timestamp("2005-12-30")]; w7["CASH"]=1-w7[pool3].sum(axis=1)
finish_daily("r827",p7,w7,{"id":"r827-qs-donchian-3asset","trials":2,"relatives":["r595-qs-six-etf-channel"]})

# r808 exploratory
r=requests.get("https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx",timeout=30,headers={"User-Agent":"Mozilla/5.0"})
df=pd.read_excel(io.BytesIO(r.content)); df.columns=["ym","debit","free_cash","free_margin"]
df["date"]=pd.to_datetime(df["ym"])+pd.offsets.MonthEnd(0); df=df.sort_values("date").set_index("date")
mc=(df["debit"]-df["free_margin"]).dropna(); ratio=mc/mc.rolling(60).mean()-1
z=(ratio-ratio.expanding(60).mean())/ratio.expanding(60).std()
p8=panel(["SPY"]); rows={}
for d in p8.resample("M").last().index:
    if d>pd.Timestamp(END): continue
    cand=p8.index[p8.index<=d]
    if len(cand)==0: continue
    zz=z.asof(d-pd.offsets.MonthEnd(1))
    if pd.isna(zz): continue
    wgt=float(np.clip(0.5+0.5*zz,0,1)); rows[cand[-1]]={"SPY":wgt,"CASH":1-wgt}
w8=pd.DataFrame(rows).T; print("r808 months decisions",len(w8),w8.index[0],w8.index[-1])
from bt_helpers import run_monthly
strat,spy,legs,tpy=run_monthly(p8,w8,p8["SPY"])
# exploratory alpha t full only (holdout <30)
import factors
dates=[pp.end_time.date() for pp in strat[5].index]
loaded=factors.load_factors("M",cache_dir=cb.WORK); fac,filled=factors.factors_for_periods(dates,loaded)
at=gate.alpha_test(strat[5].values,spy.values,fac["RF"],12)
res={"tier":"blocked_exploratory","months":len(strat[5]),"legs":int(legs),"alpha_test":at,
 "sharpe":float(gate.sharpe(strat[5].values,12)),"spy_sharpe":float(gate.sharpe(spy.values,12)),
 "cum_strategy":float(np.prod(1+strat[5].values)-1),"cum_spy":float(np.prod(1+spy.values)-1),
 "window":[str(dates[0]),str(dates[-1])],"meta":{"id":"r808-margin-credit-timing","trials":1}}
print("r808 exploratory",res)
json.dump(res,open("results_r808.json","w"),indent=1,ensure_ascii=False,default=str)
