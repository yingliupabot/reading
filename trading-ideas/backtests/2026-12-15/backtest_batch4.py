"""Batch4 2026-12-15: r419 ACM, r420 GPR, rescues q069b/q099b/q045b."""
import os, json
import numpy as np, pandas as pd
from backtest_batch1 import P,R,MA9,vol,ret,sma,month_ends,W,finish,run_one,RULES,calendar_rule
from common_bt import WORK
def rule(name,freq):
    def deco(fn): RULES[name]=(freq,fn); return fn
    return deco
@rule("r419","M")
def _():
    acm=pd.read_csv(os.path.join(WORK,"acm.csv"),parse_dates=["date"])
    acm["per"]=acm["date"].dt.to_period("M"); sig=acm.set_index("per")["ACMTP10"]
    w=W(["IEF"])
    for d in P.index:
        per=d.to_period("M")-1
        if per in sig.index and sig[per]>0: w.loc[d,"IEF"]=1
    return finish(w),month_ends(P.index)
@rule("r420","M")
def _():
    g=pd.read_csv(os.path.join(WORK,"gpr.csv")); g["per"]=pd.PeriodIndex(g["month"],freq="M")
    s=g.set_index("per")["GPR"]; med=s.expanding(min_periods=60).median()
    w=W(["SPY"])
    for d in P.index:
        per=d.to_period("M")-1
        if per in s.index and pd.notna(med.get(per,np.nan)) and s[per]<=med[per]: w.loc[d,"SPY"]=1
    return finish(w),month_ends(P.index)
@rule("q069b","D")
def _(): return calendar_rule("TLT",{-5,-4,-3,-2,-1,0,1,2})
@rule("q099b","M")
def _():
    w,dec=RULES["q099"][1]()
    cols=[c for c in w.columns if c!="CASH"]
    daily_ret=(w[cols].shift(1)*R[cols]).sum(axis=1)
    sv=daily_ret.rolling(126).std()*np.sqrt(252)
    scale=np.minimum(1,0.12/sv)
    w2=w.copy(); w2[cols]=w[cols].mul(scale,axis=0)
    return finish(w2.fillna(0)),dec
@rule("q045b","M")
def _():
    w=W(["SPY","TLT"]); c=vol("SPY",20)<vol("SPY",120)
    w.loc[c,"SPY"]=1; w.loc[~c&vol("SPY",120).notna(),"TLT"]=1
    return finish(w),month_ends(P.index)
if __name__=="__main__":
    import sys; summary={}
    for n in (sys.argv[1:] or ["r419","r420","q069b","q099b","q045b"]):
        o=run_one(n); summary[n]={"tier":o["tier"],"t":o["full"]["t_gate"],"holdout_t":o["holdout"]["t_gate"],
            "holdout_alpha":o["holdout"]["alpha_annual"],"legs":o["trades_legs"],"label":o.get("label")}
    print(json.dumps(summary,indent=1)); json.dump(summary,open("batch4_summary.json","w"),indent=1)
