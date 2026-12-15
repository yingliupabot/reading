"""Batch3 2026-12-15: quant-100 remaining 25 rows. PRE_REGISTER_batch3.md."""
import os, json
import numpy as np, pandas as pd
from backtest_batch1 import P,R,VIX,EQ6,BOND6,SECT9,EQ15,MA9,ALL24,sma,vol,ret,rsi,month_ends,week_ends,W,finish,run_one,RULES
from common_bt import rf_series
RF=rf_series(P.index)
def bill(n): return (1+RF).rolling(n).apply(np.prod,raw=True)-1
def excess(t,n): return ret(t,n)-bill(n)
def cap(w):
    cols=[c for c in w.columns if c!="CASH"]; g=w[cols].abs().sum(axis=1)
    scale=np.where(g>1,1/g,1.0); w[cols]=w[cols].mul(scale,axis=0); return finish(w)
def ema(s,n): return s.ewm(span=n,adjust=False).mean()
def rule(name,freq):
    def deco(fn): RULES[name]=(freq,fn); return fn
    return deco
@rule("q005","D")
def _():
    from backtest_batch1 import state_rule
    return state_rule("SPY",P["SPY"]>1.01*sma(P["SPY"],200),P["SPY"]<0.99*sma(P["SPY"],200))
@rule("q006","D")
def _():
    w=W(MA9)
    for t in MA9: w.loc[ema(P[t],50)>ema(P[t],100),t]=1/9
    return finish(w),week_ends(P.index)
@rule("q016","M")
def _():
    w=W(MA9)
    for t in MA9:
        tt=R[t].rolling(252).mean()/R[t].rolling(252).std()*np.sqrt(252)
        w[t]=tt.clip(-1,1)*(0.10/vol(t,60))/9
    return cap(w.fillna(0)),month_ends(P.index)
@rule("q018","M")
def _():
    w=W(MA9)
    for t in MA9:
        cnt=sum((P[t].shift(21*k)/P[t].shift(21*(k+1))>1).astype(float) for k in range(12))
        ready=P[t].shift(252).notna()
        w.loc[ready&(cnt>=8),t]=1/9; w.loc[ready&(cnt<=4),t]=-1/9
    return finish(w),month_ends(P.index)
@rule("q019","D")
def _():
    w=W(MA9)
    for t in MA9:
        us=[]
        for S,L in [(8,24),(16,48),(32,96)]:
            x=ema(P[t],S)-ema(P[t],L); y=x/P[t].rolling(63).std()
            z=y/y.rolling(252).std(); us.append(z*np.exp(-z**2/4)/0.89)
        s=np.mean(us,axis=0); w[t]=pd.Series(s,index=P.index)*(0.10/vol(t,60))/9
    return cap(w.fillna(0)),P.index.values
@rule("q020","M")
def _():
    w=W(ALL24); iv=pd.DataFrame({t:1/vol(t,60) for t in ALL24})
    ex=pd.DataFrame({t:excess(t,126) for t in ALL24})
    denom=iv.where(ex.notna()).sum(axis=1)
    for t in ALL24: w[t]=np.where(ex[t]>0,iv[t]/denom,0)
    return finish(w.fillna(0)),month_ends(P.index)
@rule("q049","D")
def _():
    target=np.minimum(1,15/VIX); w=W(["SPY"]); cur=np.nan; vals=[]
    for v in target:
        if np.isnan(cur) or abs(v-cur)>0.10: cur=v
        vals.append(cur)
    w["SPY"]=vals; return finish(w),P.index.values
@rule("q055","M")
def _():
    from scipy.optimize import minimize
    w=W(MA9); rets=R[MA9]
    for d in month_ends(P.index):
        sub=rets.loc[:d].tail(120)
        if len(sub)<120 or sub.isna().any().any(): continue
        C=sub.cov().values; n=len(MA9)
        f=lambda x:0.5*x@C@x-(1/n)*np.sum(np.log(x))
        g=lambda x:C@x-(1/n)/x
        res=minimize(f,np.ones(n)/n,jac=g,bounds=[(1e-6,None)]*n,method="L-BFGS-B")
        x=res.x; w.loc[d,MA9]=x/x.sum()
    return finish(w),month_ends(P.index)
@rule("q071","M")
def _():
    w=W(["SPY"]); w.loc[RF<=RF.shift(126),"SPY"]=1
    return finish(w),month_ends(P.index)
def ratio_rule(q,cols,hi_w,lo_w):
    w=W(cols); c=q>sma(q,120)
    for t,v in hi_w.items(): w.loc[c,t]=v
    for t,v in lo_w.items(): w.loc[~c&sma(q,120).notna(),t]=v
    return finish(w),week_ends(P.index)
@rule("q072","D")
def _(): return ratio_rule(P["TIP"]/P["IEF"],["GLD","DBC","IEF"],{"GLD":0.5,"DBC":0.5},{"IEF":1})
@rule("q073","D")
def _(): return ratio_rule(P["DBC"]/P["GLD"],["SPY","TLT"],{"SPY":1},{"TLT":1})
@rule("q074","D")
def _(): return ratio_rule(P["XLY"]/P["XLP"],["SPY","XLP"],{"SPY":1},{"XLP":1})
@rule("q077","D")
def _():
    w=W(["GLD"]); w.loc[P["TIP"]>sma(P["TIP"],200),"GLD"]=1
    return finish(w),week_ends(P.index)
@rule("q078","M")
def _():
    G=ret("SPY",126)>0; q=P["TIP"]/P["IEF"]; I=q>sma(q,126)
    w=W(["DBC","XLE","QQQ","GLD","TLT"]); ready=sma(q,126).notna()
    w.loc[ready&G&I,["DBC","XLE"]]=0.5; w.loc[ready&G&~I,"QQQ"]=1
    w.loc[ready&~G&I,"GLD"]=1; w.loc[ready&~G&~I,"TLT"]=1
    return finish(w),month_ends(P.index)
def sleeve_state(enter_fn,exit_fn,short=False):
    w=W(MA9)
    for t in MA9:
        e=enter_fn(t).fillna(False).values; x=exit_fn(t).fillna(False).values
        pos=np.zeros(len(P)); cur=0
        for i in range(len(P)):
            if cur==0 and e[i]: cur=1
            elif cur==1 and x[i]: cur=0
            pos[i]=cur
        w[t]=pos/9
    return finish(w),P.index.values
@rule("q079","D")
def _(): return sleeve_state(lambda t:P[t]>P[t].rolling(55).max().shift(1),lambda t:P[t]<P[t].rolling(20).min().shift(1))
@rule("q080","D")
def _():
    w=W(MA9)
    for t in MA9:
        hi20=P[t].rolling(20).max().shift(1); lo20=P[t].rolling(20).min().shift(1)
        hi10=P[t].rolling(10).max().shift(1); lo10=P[t].rolling(10).min().shift(1)
        pos=np.zeros(len(P)); cur=0
        for i in range(len(P)):
            c=P[t].iloc[i]
            if cur==0:
                if c>hi20.iloc[i]: cur=1
                elif c<lo20.iloc[i]: cur=-1
            elif cur==1 and c<lo10.iloc[i]: cur=0
            elif cur==-1 and c>hi10.iloc[i]: cur=0
            pos[i]=cur
        w[t]=pos/9
    return finish(w),P.index.values
@rule("q082","D")
def _(): return sleeve_state(lambda t:P[t]>sma(P[t],50)+2*P[t].rolling(50).std(),lambda t:P[t]<sma(P[t],50))
def atr(t,n):
    df=pd.read_csv(os.path.join("..","2026-12-15-daily-digging","_work","yh_%s.csv"%t),index_col=0,parse_dates=True) if False else None
    from backtest_batch2 import ohlc
    d=ohlc(t)
    tr=pd.concat([d["h"]-d["l"],(d["h"]-d["c"].shift()).abs(),(d["l"]-d["c"].shift()).abs()],axis=1).max(axis=1)
    return tr.ewm(alpha=1/n,adjust=False).mean(),d
@rule("q083","D")
def _():
    from backtest_batch1 import state_rule
    a,d=atr("QQQ",20); e=ema(P["QQQ"],20)
    return state_rule("QQQ",P["QQQ"]>e+2*a,P["QQQ"]<e)
@rule("q084","D")
def _():
    a,d=atr("SPY",22); w=W(["SPY"]); pos=np.zeros(len(P)); cur=0; peak=0
    hi50=P["SPY"].rolling(50).max().shift(1)
    for i in range(len(P)):
        if cur==0 and P["SPY"].iloc[i]>hi50.iloc[i]: cur=1; peak=d["h"].iloc[i]
        elif cur==1:
            peak=max(peak,d["h"].iloc[i])
            if P["SPY"].iloc[i]<peak-3*a.iloc[i]: cur=0
        pos[i]=cur
    w["SPY"]=pos; return finish(w),P.index.values
@rule("q086","D")
def _():
    w=W(MA9)
    for t in MA9:
        hi=P[t].rolling(160).max(); lo=P[t].rolling(160).min()
        x=(P[t]-(hi+lo)/2)/(hi-lo); f=ema(x,40)
        w[t]=(2*f).clip(-1,1)/9
    return finish(w.fillna(0)),P.index.values
def gem_pick():
    pick=pd.Series(index=P.index,dtype=object)
    cond=excess("SPY",252)>0; better=ret("SPY",252)>=ret("EFA",252)
    pick[:]="IEF"; pick[cond&better]="SPY"; pick[cond&~better]="EFA"
    pick[excess("SPY",252).isna()]=None
    return pick
@rule("q088","M")
def _():
    pick=gem_pick(); w=W(["SPY","EFA","IEF"])
    for d in P.index:
        t=pick[d]
        if t: w.loc[d,t]=min(1,0.10/vol(t,20)[d]) if pd.notna(vol(t,20)[d]) else 0
    return finish(w),month_ends(P.index)
@rule("q094","M")
def _():
    mom=pd.DataFrame({t:P[t].shift(21)/P[t].shift(252)-1 for t in SECT9})
    base=W(SECT9)
    for d,row in mom.iterrows():
        r=row.dropna()
        if len(r)<6: continue
        for t in r.nlargest(3).index: base.loc[d,t]=0.5/3
        for t in r.nsmallest(3).index: base.loc[d,t]=-0.5/3
    base=finish(base)
    daily_ret=(base[SECT9].shift(1)*R[SECT9]).sum(axis=1)
    sv=daily_ret.rolling(126).std()*np.sqrt(252)
    scale=np.minimum(1,0.12/sv)
    w=base.copy(); w[SECT9]=base[SECT9].mul(scale,axis=0)
    return finish(w.fillna(0)),month_ends(P.index)
@rule("q096","M")
def _():
    w=W(MA9); rets=pd.DataFrame({t:ret(t,252) for t in MA9})
    ranks=rets.rank(axis=1)
    for t in MA9:
        a=np.sign(excess(t,252)); b=2*(ranks[t]-1)/8-1
        s=0.5*a+0.5*b; w[t]=s*(0.10/vol(t,60))/9
    return cap(w.fillna(0)),month_ends(P.index)
@rule("q097","D")
def _():
    w=W(["SPY","IEF"])
    # decision at close t for return t+1: use next day month
    nxt_month=pd.Series(P.index.month,index=P.index).shift(-1)
    winter=nxt_month.isin([11,12,1,2,3,4]); trend=P["SPY"]>sma(P["SPY"],200)
    w.loc[winter|(trend&sma(P["SPY"],200).notna()),"SPY"]=1
    w.loc[~winter&~trend&sma(P["SPY"],200).notna(),"IEF"]=1
    return finish(w),P.index.values
@rule("q100","D")
def _():
    cols=sorted(set(MA9+EQ15+["SPY","EFA","IEF","DBC","VNQ"]))
    mats=[]
    # 002 GTAA5 monthly
    w2=pd.DataFrame(0.0,index=P.index,columns=cols)
    for t in ["SPY","EFA","IEF","DBC","VNQ"]: w2.loc[P[t]>sma(P[t],210),t]=0.2
    mats.append(w2)
    # 021 GEM monthly
    pick=gem_pick(); w21=pd.DataFrame(0.0,index=P.index,columns=cols)
    for d in month_ends(P.index):
        if pick[d]: w21.loc[d,pick[d]]=1
    w21=w21.replace(0,np.nan).ffill().fillna(0); mats.append(w21)
    # 039 RSI2 multi (reuse batch1)
    w39,_=RULES["q039"][1](); w39=w39.reindex(columns=cols).fillna(0); mats.append(w39)
    # 095 risk parity trend monthly
    iv=pd.DataFrame({t:1/vol(t,60) for t in MA9}); w95=pd.DataFrame(0.0,index=P.index,columns=cols)
    base=iv.div(iv.sum(axis=1),axis=0)
    for t in MA9: w95[t]=np.where(P[t]>sma(P[t],200),base[t],0)
    mats.append(w95.fillna(0))
    # monthly mats forward-fill from month-end decisions: approximate daily matrix as-is for 002/095 (signal daily, monthly rebalance ignored - note)
    base_w=sum(mats)/4
    daily_ret=(base_w.shift(1)*R[cols]).sum(axis=1)
    pv=daily_ret.rolling(60).std()*np.sqrt(252)
    scale=np.minimum(1,0.08/pv)
    w=base_w.mul(scale,axis=0); w["CASH"]=0
    return finish(w.fillna(0)),P.index.values

if __name__=="__main__":
    import sys
    names=sys.argv[1:] or [n for n in RULES if n.startswith("q0") and n not in
        "q050 q043 q045 q087 q069 q061 q040 q093 q099 q030 q028 q024 q029 q046 q054 q056 q032 q035 q038 q039 q063 q076 q081 q004 q008 q009 q010".split()]
    summary={}
    for n in names:
        o=run_one(n); summary[n]={"tier":o["tier"],"t":o["full"]["t_gate"],"holdout_t":o["holdout"]["t_gate"],
            "holdout_alpha":o["holdout"]["alpha_annual"],"legs":o["trades_legs"],"label":o.get("label")}
    print(json.dumps(summary,indent=1)); json.dump(summary,open("batch3_summary.json","w"),indent=1)
