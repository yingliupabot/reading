"""Rescue batch: r424d, r614b, r673b, r686b, r685b. PRE_REGISTER_rescue.md 2026-12-19."""
import numpy as np, pandas as pd
import common_bt as cb
from bt_helpers import month_ends, finish_monthly, finish_daily

# r424d Virag model4 3m lookback
UNI = ["SPY","EFA","IEF","TIP","EEM","IWM","XLB","IYR","TLT"]
panel = cb.load_panel(UNI, start="2005-06-01", end="2026-12-19")
me = month_ends(panel[UNI]); mret3 = me.pct_change(3)
rows = {}
for d in me.index:
    r = mret3.loc[d]
    if r.isna().any() or d < pd.Timestamp("2006-01-01"): continue
    vals = np.sort(np.append(r.values, 0.0)); base = vals[1]
    s = (r-base).clip(lower=0); cash_s = max(0.0, -base)
    w = s/(s.sum()+cash_s); w["CASH"] = cash_s/(s.sum()+cash_s)
    rows[d] = w
W = pd.DataFrame(rows).T.fillna(0)[UNI+["CASH"]]
p = panel.copy(); p["CASH"] = 1.0
finish_monthly("r424d", p, W, {"id":"r424d","rescue_of":"r424","lookback_m":3})

# r614b MAP monthly: reuse daily weight logic sampled at month ends
# (import MAP spec from batch2 by exec of its definitions section is fragile; re-declare)
MAP = {
 "SPY":(.25,11,"eq",1),"QQQ":(.25,11,"eq",1),"IWM":(.25,11,"eq",1),
 "EFA":(.05,2,"eq",1),"EEM":(.05,2,"eq",1),
 "USMV":(.05,2,"eq",2),"IBB":(.05,2,"eq",2),"DVY":(.03,1,"eq",2),
 "TLT":(.25,11,"fi",2),"IEF":(.25,11,"fi",2),"HYG":(.25,11,"fi",2),
 "LQD":(.05,2,"fi",2),"AGG":(.05,2,"fi",2),
 "TIP":(.05,2,"fi",3),"EMB":(.05,2,"fi",3),"PFF":(.03,1,"fi",3),
 "GLD":(.10,4,"alt",1),"USO":(.10,4,"alt",1),"VNQ":(.10,4,"alt",1),"UUP":(.10,4,"alt",1),
}
PARAMS = {"eq":(1,200,5),"fi":(5,20,1),"alt":(5,200,5)}
tickers = list(MAP)+["SHY"]
panel2 = cb.load_panel(tickers, start="2005-01-01", end="2026-12-19")
px = panel2[tickers]; dret = px.pct_change()
vol252 = dret.rolling(252).std()*np.sqrt(252); count = px.notna().cumsum()
signals = {}
for t,(cap,rb,cls,sm) in MAP.items():
    s,l,lag = PARAMS[cls]
    ema_s = px[t].ewm(span=s, adjust=False).mean(); ema_l = px[t].ewm(span=l, adjust=False).mean()
    spot = px[t].shift(lag)
    sig = pd.Series(np.where((spot>ema_s)&(spot>ema_l),1.0,
                    np.where((spot<ema_s)&(spot<ema_l),0.0,0.5)), index=px.index)
    if sm>1: sig = sig.rolling(sm).mean()
    signals[t] = sig
SIG = pd.DataFrame(signals)
rows = {}
for d in month_ends(px[["SPY"]]).index:
    d = px.index[px.index <= d][-1]
    if d < pd.Timestamp("2007-03-01"): continue
    active = [t for t in MAP if count.loc[d,t]>=260 and np.isfinite(vol252.loc[d,t]) and vol252.loc[d,t]>0]
    if len(active)<10: continue
    base = pd.Series({t: MAP[t][1]/vol252.loc[d,t] for t in active}); base/=base.sum()
    w = base*SIG.loc[d,active]
    w = pd.Series({t: min(w[t],MAP[t][0]) for t in active})
    hist = dret.loc[:d,active].tail(60).fillna(0)
    pv = [hist.tail(n).values@w.values for n in (30,60)]
    pvol = max(r.std(ddof=1)*np.sqrt(252) for r in pv)
    if pvol>0 and w.sum()>0:
        w = w*min(0.05/pvol, 1.25/w.sum())
        w = pd.Series({t: min(w[t],MAP[t][0]) for t in active})
    full = pd.Series(0.0,index=tickers); full.update(w)
    full["SHY"] = max(0.0,1-w.sum())
    rows[d] = full
W2 = pd.DataFrame(rows).T.fillna(0)
print("r614b", W2.shape, "avg SHY %.3f"%W2["SHY"].mean())
finish_monthly("r614b", panel2, W2, {"id":"r614b","rescue_of":"r614","note":"monthly rebalance"})

# r673b efficiency ratio, 21d rebalance only
GROUPS = [(["RSP","XLI","XLE","SMH"],2),(["GLD","DBC","IEF"],2),(["XLP","XLV"],1)]
BASE = {"GLD":.10,"SHY":.16,"XLP":.08,"XLV":.08,"IEF":.10}
UNI3 = ["RSP","XLI","XLE","SMH","GLD","DBC","IEF","XLP","XLV","SHY","SPY"]
panel3 = cb.load_panel(UNI3, start="2005-06-01", end="2026-12-19")
px3 = panel3[UNI3]; dr3 = px3.pct_change()
ret120 = px3/px3.shift(120)-1
eff = ret120/dr3.abs().rolling(120).sum()
rows={}; cur=None; last=-999
for i,d in enumerate(px3.index):
    if d < pd.Timestamp("2006-08-01"): continue
    e=eff.loc[d]; r=ret120.loc[d]
    if e.drop(labels=["SHY","SPY"]).isna().any(): continue
    if cur is None or i-last>=21:
        sel=[]
        for group,k in GROUPS:
            cand=[t for t in group if r[t]>0]; cand.sort(key=lambda t:-e[t]); sel+=cand[:k]
        w=pd.Series(0.0,index=UNI3)
        for t,v in BASE.items(): w[t]+=v
        for t in sel: w[t]+=.10
        tot=w.drop(labels=["SPY"]).sum()
        if tot>0.98: w=w*(0.98/tot)
        w["CASH"]=max(0.0,1-w.drop(labels=["SPY"]).sum())
        cur=w; last=i
    rows[d]=cur
W3=pd.DataFrame(rows).T.fillna(0)
p3=panel3.copy(); p3["CASH"]=1.0
finish_daily("r673b", p3, W3.drop(columns=["SPY"]), {"id":"r673b","rescue_of":"r673"})

# r686b Kalman frozen weights during holding
panel4 = cb.load_panel(["EWC","EWA","SPY"], start="2005-01-01", end="2026-12-19")
y=panel4["EWC"]; x=panel4["EWA"]; delta=1e-4; Ve=0.001
beta=1.0; P=1.0; pos=0; frozen=None; rows={}; entries=0
for d in panel4.index:
    if not (np.isfinite(y.loc[d]) and np.isfinite(x.loc[d])): continue
    e=y.loc[d]-beta*x.loc[d]; Q=P*x.loc[d]**2+Ve; sqrtQ=np.sqrt(Q)
    if pos==0 and e<-sqrtQ: pos=1; entries+=1; frozen=float(np.clip(beta,0,3))
    elif pos==0 and e>sqrtQ: pos=-1; entries+=1; frozen=float(np.clip(beta,0,3))
    elif pos==1 and e>=0: pos=0
    elif pos==-1 and e<=0: pos=0
    b=frozen if frozen is not None else float(np.clip(beta,0,3))
    if pos==1: w={"EWC":1/(1+b),"EWA":-b/(1+b)}
    elif pos==-1: w={"EWC":-1/(1+b),"EWA":b/(1+b)}
    else: w={"EWC":0.0,"EWA":0.0}
    w["CASH"]=max(0.0,1-max(w["EWC"],0)-max(w["EWA"],0))
    rows[d]=pd.Series(w)
    K=P*x.loc[d]/Q; beta=beta+K*e; P=P-K*x.loc[d]*P+delta
W4=pd.DataFrame(rows).T.fillna(0); W4=W4[W4.index>="2006-01-01"]
print("r686b entries",entries)
p4=panel4.copy(); p4["CASH"]=1.0
finish_daily("r686b", p4, W4, {"id":"r686b","rescue_of":"r686","entries":entries})

# r685b Connors Y=35
def rsi(close,n=2):
    d=close.diff()
    up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean()
    dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
UNI5=["SPY","QQQ","IWM","EFA","EEM","GLD","TLT","XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
panel5=cb.load_panel(UNI5,start="2005-01-01",end="2026-12-19")
px5=panel5[UNI5]; W5=pd.DataFrame(0.0,index=px5.index,columns=UNI5); entries5=0
for t in UNI5:
    c=px5[t]; r2=rsi(c,2); cum2=r2+r2.shift(1); sma200=c.rolling(200).mean()
    pos=0; col=[]
    for d in px5.index:
        if pos==0 and c.loc[d]>sma200.loc[d] and cum2.loc[d]<35: pos=1; entries5+=1
        elif pos==1 and r2.loc[d]>65: pos=0
        col.append(pos/16)
    W5[t]=col
W5["CASH"]=1-W5[UNI5].sum(axis=1); W5=W5[W5.index>="2006-01-01"]
print("r685b entries",entries5,"avg invested %.3f"%W5[UNI5].sum(axis=1).mean())
p5=panel5.copy(); p5["CASH"]=1.0
finish_daily("r685b", p5, W5, {"id":"r685b","rescue_of":"r685","entries":entries5})
