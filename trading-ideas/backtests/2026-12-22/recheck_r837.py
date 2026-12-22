"""Independent recheck r837: no gate/common_bt imports. Hand OLS + NW."""
import numpy as np, pandas as pd, json, os, zipfile, io, requests
# prices from cache csvs written by yahoo_fetch
def close(t):
    safe=t.replace("/","_").replace("^","IDX_").replace("=","_")
    df=pd.read_csv(f"_work/yahoo_{safe}.csv",index_col=0,parse_dates=True)
    return df["Close"]
pool=["510300.SS","513100.SS","518880.SS","511010.SS"]
p=pd.DataFrame({t:close(t) for t in ["SPY"]+pool}); p=p[p.index<="2026-11-30"]; p[pool]=p[pool].ffill()
rows={}; cur=None
for d in p.resample("W-FRI").last().index:
    if d<pd.Timestamp("2013-08-01"): continue
    cand=p.index[p.index<=d]; dd=cand[-1]; loc=p.index.get_loc(dd)
    rets={t:p[t].iloc[loc]/p[t].iloc[loc-20]-1 for t in pool}
    if any(pd.isna(v) for v in rets.values()): continue
    best=max(rets,key=rets.get)
    if cur is None or rets[best]>rets[cur]+0.02: cur=best
    rows[dd]=cur
# daily strat: holding from day after decision
dret=p.pct_change(); strat=pd.Series(0.0,index=p.index); prev=None; turn=0.0
decisions=sorted(rows)
for i,dd in enumerate(decisions):
    start=p.index.searchsorted(dd,side="right")
    end=p.index.searchsorted(decisions[i+1],side="right") if i+1<len(decisions) else len(p.index)
    days=p.index[start:end]; t=rows[dd]
    strat.loc[days]=dret[t].loc[days].fillna(0)
    if prev is not None and t!=prev:
        strat.loc[days[0]]-=2*5/10000; turn+=2
    elif prev is None:
        strat.loc[days[0]]-=1*5/10000; turn+=1
    prev=t
strat=strat[strat.index>decisions[0]]
spy=dret["SPY"].reindex(strat.index)
# RF from French daily file via factors cache? use _work ff file if exists else download
rf=None
for f in os.listdir("_work"):
    if "rf" in f.lower() or "FF" in f: print("cache",f)
# gate rf cache format unknown; use Fama French daily factors zip directly
u="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
r=requests.get(u,timeout=60,headers={"User-Agent":"Mozilla/5.0"})
z=zipfile.ZipFile(io.BytesIO(r.content)); txt=z.read(z.namelist()[0]).decode(errors="ignore")
rf_rows={}
for line in txt.splitlines():
    parts=[x.strip() for x in line.split(",")]
    if len(parts)>=5 and parts[0].isdigit() and len(parts[0])==8:
        rf_rows[pd.Timestamp(parts[0])]=float(parts[4])/100
rf=pd.Series(rf_rows).sort_index().reindex(strat.index,method="ffill").fillna(0)
def alpha_t(y,x):
    X=np.column_stack([np.ones(len(y)),x]); b=np.linalg.lstsq(X,y,rcond=None)[0]
    e=y-X@b; n=len(y); XtX_inv=np.linalg.inv(X.T@X)
    # OLS se
    s2=(e@e)/(n-2); se_ols=np.sqrt(s2*XtX_inv[0,0])
    L=int(np.floor(4*(n/100)**(2/9)))
    # NW meat
    u=X*e[:,None]; S=u.T@u
    for lag in range(1,L+1):
        wgt=1-lag/(L+1); G=u[lag:].T@u[:-lag]; S+=wgt*(G+G.T)
    V=XtX_inv@S@XtX_inv; se_nw=np.sqrt(V[0,0])
    return b[0]*252,b[1],b[0]/se_ols,b[0]/se_nw,L
y=(strat-rf).values; x=(spy-rf).values
full=alpha_t(y,x); split=int(len(y)*0.8); hold=alpha_t(y[split:],x[split:])
res={"full_alpha_ann":full[0],"beta":full[1],"t_ols":full[2],"t_nw":full[3],"nw_lag":full[4],
     "holdout_alpha_ann":hold[0],"holdout_t_ols":hold[2],"holdout_t_nw":hold[3],
     "sharpe":float(strat.mean()/strat.std()*np.sqrt(252)),"spy_sharpe":float(spy.mean()/spy.std()*np.sqrt(252)),
     "n":len(y),"turnover_total":turn}
print(json.dumps(res,indent=1))
json.dump(res,open("recheck_r837.json","w"),indent=1)
main=json.load(open("results_r837.json"))
print("main t",main["full"]["t_gate"],"alpha_ann",main["full"]["alpha_annual"],"holdout t",main["holdout"]["t_gate"])
