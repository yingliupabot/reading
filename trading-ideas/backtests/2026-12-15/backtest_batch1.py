"""Batch1 2026-12-15: quant-100 untested rows (26) per PRE_REGISTER_batch1.md.
Weights decided at close t, applied t+1 via common_bt.strat_daily. Cash earns RF.
Monthly rules -> monthly gate (70/30); weekly/daily -> daily gate (80/20)."""
import os, json
import numpy as np, pandas as pd
from common_bt import strat_daily, to_monthly, bear_mask_monthly, bear_mask_daily, run_gate, add_bear, summarize, write_results, WORK

panel = pd.read_csv(os.path.join(WORK,"panel24.csv"), index_col=0, parse_dates=True)
panel = panel[panel["SPY"].notna()].sort_index()
VIX = panel.pop("^VIX")
P = panel
R = P.pct_change()
EQ6="SPY QQQ IWM DIA EFA EEM".split(); BOND6="TLT IEF SHY LQD HYG TIP".split()
SECT9="XLK XLF XLE XLV XLY XLP XLI XLB XLU".split(); EQ15=EQ6+SECT9
MA9="SPY EFA EEM TLT IEF LQD GLD DBC VNQ".split(); ALL24=list(P.columns)
def sma(s,n): return s.rolling(n).mean()
def vol(t,n): return R[t].rolling(n).std()*np.sqrt(252)
def ret(t,n): return P[t]/P[t].shift(n)-1
def rsi(s,n=2):
    d=s.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean()
    dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean()
    return 100-100/(1+up/dn.replace(0,np.nan))
def month_ends(idx): return idx.to_series().groupby(idx.to_period("M")).max().values
def week_ends(idx): return idx.to_series().groupby(idx.to_period("W")).max().values
def W(cols): return pd.DataFrame(0.0,index=P.index,columns=cols+["CASH"])
def finish(w):
    w=w.copy(); s=w.drop(columns=["CASH"]).sum(axis=1)
    w["CASH"]=(1-s).clip(lower=0)
    return w
def topk(score,cols,k,weight=None,short_k=0):
    w=W(cols)
    for d,row in score.iterrows():
        r=row.dropna()
        if len(r)<k+short_k: continue
        for t in r.nlargest(k).index: w.loc[d,t]= (weight or 1.0/k)
        if short_k:
            for t in r.nsmallest(short_k).index: w.loc[d,t]= -0.5/short_k
            for t in r.nlargest(k).index: w.loc[d,t]= 0.5/k
    return finish(w)

RULES={}
def rule(name,freq):
    def deco(fn): RULES[name]=(freq,fn); return fn
    return deco

@rule("q050","D")
def _():
    med=VIX.rolling(252).median(); w=W(SECT9)
    hi=VIX>med
    for t in "XLP XLU XLV".split(): w.loc[hi,t]=1/3
    for t in "XLK XLY XLI".split(): w.loc[~hi & med.notna(),t]=1/3
    return finish(w), week_ends(P.index)
@rule("q043","D")
def _():
    p=VIX.rolling(252).apply(lambda x:(x<=x[-1]).mean(),raw=True); w=W(["SPY","IEF"])
    w.loc[p<0.5,"SPY"]=1; m=(p>=0.5)&(p<0.8); w.loc[m,"SPY"]=0.5; w.loc[m,"IEF"]=0.5
    w.loc[p>=0.8,"IEF"]=1; return finish(w), week_ends(P.index)
@rule("q045","D")
def _():
    w=W(["SPY","TLT"]); c=vol("SPY",20)<vol("SPY",120)
    w.loc[c,"SPY"]=1; w.loc[~c & vol("SPY",120).notna(),"TLT"]=1
    return finish(w), week_ends(P.index)
@rule("q087","D")
def _():
    q=pd.read_csv(os.path.join(WORK,"yh_QQQ.csv"),index_col=0,parse_dates=True).reindex(P.index)
    scale=q["adj"]/q["close"]; hi=q["high"]*scale; lo=q["low"]*scale
    wk=P.index.to_period("W")
    prev_hi=hi.groupby(wk).max().shift(1); prev_lo=lo.groupby(wk).min().shift(1)
    ph=pd.Series(wk).map(prev_hi).values; pl=pd.Series(wk).map(prev_lo).values
    pos=np.zeros(len(P)); cur=0
    for i in range(len(P)):
        if np.isnan(ph[i]): cur=0
        elif cur==0 and P["QQQ"].iloc[i]>ph[i]: cur=1
        elif cur==1 and P["QQQ"].iloc[i]<pl[i]: cur=0
        pos[i]=cur
    w=W(["QQQ"]); w["QQQ"]=pos; return finish(w), P.index.values
def calendar_rule(ticker,offsets):
    # invested for returns of days whose position-in-month in offsets (neg = from end)
    pos_in=np.zeros(len(P),dtype=int); pos_end=np.zeros(len(P),dtype=int)
    per=P.index.to_period("M")
    for _,idx in pd.Series(range(len(P))).groupby(per):
        for j,i in enumerate(idx): pos_in[i]=j; pos_end[i]=j-len(idx)
    inv=np.array([(pos_in[i] in offsets) or (pos_end[i] in offsets) for i in range(len(P))])
    w=W([ticker]); w[ticker].iloc[:-1]=inv[1:].astype(float)  # decide close before return day
    return finish(w), P.index.values
@rule("q069","D")
def _(): return calendar_rule("TLT",{-5,-4,-3,-2,-1})
@rule("q061","D")
def _(): return calendar_rule("SPY",{-1,0,1,2})
@rule("q040","M")
def _():
    score=pd.DataFrame({t:P[t].shift(252)/P[t].shift(756)-1 for t in SECT9})
    w=W(SECT9)
    for d,row in score.iterrows():
        r=row.dropna()
        if len(r)<3: continue
        for t in r.nsmallest(3).index: w.loc[d,t]=1/3
    return finish(w), month_ends(P.index)
@rule("q093","M")
def _():
    v=pd.DataFrame({t:vol(t,126) for t in SECT9}); m=pd.DataFrame({t:ret(t,126) for t in SECT9})
    gate=P["SPY"]>sma(P["SPY"],200); w=W(SECT9+["IEF"])
    for d in P.index:
        if pd.isna(gate[d]) or v.loc[d].isna().any(): continue
        if not gate[d]: w.loc[d,"IEF"]=1; continue
        keep=[t for t in SECT9 if v.loc[d,t]<=v.loc[d].median()]
        for t in m.loc[d,keep].nlargest(3).index: w.loc[d,t]=1/3
    return finish(w), month_ends(P.index)
@rule("q099","M")
def _():
    uni=MA9+"QQQ IWM TIP HYG".split()
    score=pd.DataFrame({t:np.mean([ret(t,n) for n in (21,63,126,252)],axis=0) for t in uni},index=P.index)
    w=W(uni)
    for d,row in score.iterrows():
        r=row.dropna()
        if len(r)<3: continue
        for t in r.nlargest(3).index:
            if P[t][d]>sma(P[t],210)[d]: w.loc[d,t]=1/3
    return finish(w), month_ends(P.index)
@rule("q030","M")
def _():
    mom=pd.DataFrame({t:(P[t].shift(21)/P[t].shift(252)-1)/vol(t,252) for t in ALL24})
    return topk(mom,ALL24,6,short_k=6), month_ends(P.index)
@rule("q028","M")
def _():
    # excess(252)/vol(252): bill approx subtracted uniformly, ranking uses ret/vol (rf small, note in meta)
    score=pd.DataFrame({t:ret(t,252)/vol(t,252) for t in ALL24})
    return topk(score,ALL24,5), month_ends(P.index)
@rule("q024","M")
def _():
    score=pd.DataFrame({t:ret(t,126) for t in EQ6}); return topk(score,EQ6,2), month_ends(P.index)
@rule("q029","M")
def _():
    score=pd.DataFrame({t:ret(t,63) for t in BOND6}); return topk(score,BOND6,2), month_ends(P.index)
@rule("q046","M")
def _():
    v=pd.DataFrame({t:vol(t,60) for t in SECT9}); w=W(SECT9)
    for d,row in v.iterrows():
        r=row.dropna()
        if len(r)<3: continue
        for t in r.nsmallest(3).index: w.loc[d,t]=1/3
    return finish(w), month_ends(P.index)
@rule("q054","M")
def _():
    iv=pd.DataFrame({t:1/vol(t,60) for t in MA9}); w=W(MA9)
    ok=iv.notna().all(axis=1); w.loc[ok,MA9]=iv[ok].div(iv[ok].sum(axis=1),axis=0)
    return finish(w), month_ends(P.index)
@rule("q056","M")
def _():
    w=W(SECT9); rets=R[SECT9]
    for d in month_ends(P.index):
        sub=rets.loc[:d].tail(120)
        if len(sub)<120 or sub.isna().any().any(): continue
        C=sub.cov().values; C=0.5*C+0.5*np.diag(np.diag(C))
        try: x=np.linalg.solve(C,np.ones(len(SECT9)))
        except np.linalg.LinAlgError: continue
        x=np.clip(x,0,None)
        if x.sum()>0: w.loc[d,SECT9]=x/x.sum()
    return finish(w), month_ends(P.index)
def state_rule(ticker,enter,exit_):
    pos=np.zeros(len(P)); cur=0
    e=enter.fillna(False).values; x=exit_.fillna(False).values
    for i in range(len(P)):
        if cur==0 and e[i]: cur=1
        elif cur==1 and x[i]: cur=0
        pos[i]=cur
    w=W([ticker]); w[ticker]=pos; return finish(w), P.index.values
@rule("q032","D")
def _():
    r=rsi(P["SPY"]); return state_rule("SPY",(P["SPY"]>sma(P["SPY"],200))&(r+r.shift(1)<35),r>65)
@rule("q035","D")
def _():
    down=(P["SPY"].diff()<0); return state_rule("SPY",down&down.shift(1)&down.shift(2)&(P["SPY"]>sma(P["SPY"],200)),P["SPY"].diff()>0)
@rule("q038","D")
def _():
    c=VIX>1.05*sma(VIX,10); e=c&c.shift(1)&c.shift(2)&(P["SPY"]>sma(P["SPY"],200))
    return state_rule("SPY",e,rsi(P["SPY"])>65)
@rule("q039","D")
def _():
    w=W(EQ15); active={}
    for i,d in enumerate(P.index):
        for t in list(active):
            if P[t].iloc[i]>sma(P[t],5).iloc[i]: del active[t]
        cands=[]
        for t in EQ15:
            if t in active: continue
            r=rsi(P[t]).iloc[i]
            if P[t].iloc[i]>sma(P[t],200).iloc[i] and r<10: cands.append((r,t))
        for r,t in sorted(cands):
            if len(active)>=5: break
            active[t]=r
        for t in active: w.loc[d,t]=0.2
    return finish(w), P.index.values
@rule("q063","D")
def _():
    w=W(["SPY"]); w["SPY"]=1.0
    # cash Fri close->Mon close: weight 0 on Friday decision (Monday return)
    w.loc[P.index.dayofweek==4,"SPY"]=0
    return finish(w), P.index.values
@rule("q076","D")
def _():
    w=W(["HYG","IEF"]); c=P["HYG"]>sma(P["HYG"],100)
    w.loc[c,"HYG"]=1; w.loc[~c & sma(P["HYG"],100).notna(),"IEF"]=1
    return finish(w), P.index.values
@rule("q081","D")
def _():
    w=W(["SPY","IEF"]); c=P["SPY"]>=0.95*P["SPY"].rolling(252).max()
    w.loc[c,"SPY"]=1; w.loc[~c & P["SPY"].rolling(252).max().notna(),"IEF"]=1
    return finish(w), P.index.values
@rule("q004","D")
def _():
    w=W(["SPY","TLT"]); c=P["SPY"]>sma(P["SPY"],200)
    w.loc[c,"SPY"]=1; w.loc[~c & sma(P["SPY"],200).notna(),"TLT"]=1
    return finish(w), week_ends(P.index)
@rule("q008","D")
def _():
    n=sum((P["SPY"]>sma(P["SPY"],k)).astype(float) for k in (50,100,200))
    w=W(["SPY"]); w["SPY"]=np.where(sma(P["SPY"],200).notna(),n/3,0)
    return finish(w), week_ends(P.index)
@rule("q009","M")
def _():
    w=W(MA9)
    for t in MA9:
        c=P[t]>sma(P[t],200); w.loc[c,t]=1/9; w.loc[~c & sma(P[t],200).notna(),t]=-1/9
    return finish(w), month_ends(P.index)
@rule("q010","M")
def _():
    w=W(["TLT","SHY"]); c=P["TLT"]>sma(P["TLT"],210)
    w.loc[c,"TLT"]=1; w.loc[~c & sma(P["TLT"],210).notna(),"SHY"]=1
    return finish(w), month_ends(P.index)

def run_one(name):
    freq,fn=RULES[name]; w,decisions=fn()
    w=w.loc[pd.DatetimeIndex(decisions)]
    w=w[w.index>="2005-12-01"]
    # drop leading all-cash decisions before signal ready (keep first invested decision onward)
    invested=w.drop(columns=["CASH"]).abs().sum(axis=1)>1e-9
    if invested.any(): w=w.loc[invested.idxmax():]
    has_short=bool((w.drop(columns=["CASH"])<-1e-9).any().any())
    outs={}
    for bps in (5,10,20):
        s,turn,legs=strat_daily(P,w,cost_bps=bps)
        outs[bps]=(s,turn,legs)
    s,turn,legs=outs[5]
    spy_d=R["SPY"].reindex(s.index)
    if freq=="M":
        strat=to_monthly(s); spy=to_monthly(spy_d)
        by={bps:to_monthly(outs[bps][0]) for bps in (10,20)}
        # align months
        common=strat.index.intersection(spy.index)
        strat,spy=strat[common],spy[common]; by={k:v[common] for k,v in by.items()}
        bear=bear_mask_monthly(P["SPY"],strat.index)
    else:
        strat,spy=s,spy_d; by={bps:outs[bps][0] for bps in (10,20)}
        bear=bear_mask_daily(P["SPY"],strat.index)
    yrs=len(strat)/(12 if freq=="M" else 252)
    out=run_gate(strat,spy,freq=freq,turnover_per_year=turn/yrs,strat_by_cost=by,has_short=has_short,bear=bear)
    out=add_bear(out,strat,spy,bear)
    out["trades_legs"]=int(legs); out["turnover_total"]=float(turn)
    if legs<100:
        out["tier_before_trades"]=out["tier"]; out["tier"]="blocked"
        out["reason"]="交易数(腿次)%d<100，判 blocked 探索性；原判定 %s"%(legs,out["tier_before_trades"])
    print("\n===",name,freq,"legs",legs,"turn/yr %.2f"%(turn/yrs)); summarize(out)
    write_results("results_%s.json"%name,out,{"rule":name,"source":"quant-100 SPEC.md","trials":100,"freq":freq})
    return out

if __name__=="__main__":
    import sys
    names=sys.argv[1:] or list(RULES)
    summary={}
    for n in names:
        o=run_one(n); summary[n]={"tier":o["tier"],"t":o["full"]["t_gate"],"holdout_t":o["holdout"]["t_gate"],
            "holdout_alpha":o["holdout"]["alpha_annual"],"legs":o["trades_legs"],"label":o.get("label")}
    print(json.dumps(summary,indent=1))
    json.dump(summary,open("batch1_summary.json","w"),indent=1)
