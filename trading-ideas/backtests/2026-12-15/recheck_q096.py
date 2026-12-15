"""Independent recheck q096: hand OLS + Newey-West, no gate/common_bt import."""
import json, os
import numpy as np, pandas as pd
WORK=os.path.join(os.path.dirname(os.path.abspath(__file__)),"_work")
panel=pd.read_csv(os.path.join(WORK,"panel24.csv"),index_col=0,parse_dates=True)
panel=panel[panel["SPY"].notna()].sort_index(); P=panel.drop(columns=["^VIX"]); R=P.pct_change()
MA9="SPY EFA EEM TLT IEF LQD GLD DBC VNQ".split()
# RF from ff monthly cache parse manually
raw=open(os.path.join(WORK,"ff5_monthly.csv")).read().splitlines()
rf={}
for l in raw:
    p=[x.strip() for x in l.split(",")]
    if len(p)==7 and p[0].isdigit() and len(p[0])==6: rf[pd.Period(p[0],freq="M")]=float(p[6])/100
rf_m=pd.Series(rf)
# daily rf approx for bill(252): use monthly rf compounded approx via (1+rf_m) trailing 12m
bill12=(1+rf_m).rolling(12).apply(np.prod,raw=True)-1
def vol(t,n): return R[t].rolling(n).std()*np.sqrt(252)
def ret(t,n): return P[t]/P[t].shift(n)-1
rets=pd.DataFrame({t:ret(t,252) for t in MA9}); ranks=rets.rank(axis=1)
w=pd.DataFrame(0.0,index=P.index,columns=MA9)
for t in MA9:
    per=P.index.to_period("M")
    bill=pd.Series(per).map(bill12).values
    a=np.sign(ret(t,252)-bill); b=2*(ranks[t]-1)/8-1
    w[t]=(0.5*a+0.5*b)*(0.10/vol(t,60))/9
w=w.fillna(0)
g=w.abs().sum(axis=1); w=w.mul(np.where(g>1,1/g,1),axis=0)
me=P.index.to_series().groupby(P.index.to_period("M")).max().values
w=w.loc[pd.DatetimeIndex(me)]; w=w[w.index>="2005-12-01"]
invested=w.abs().sum(axis=1)>1e-9; w=w.loc[invested.idxmax():]
# monthly strat returns: weights at month-end held next month; costs 5bps*sum|dw|; borrow 0.5%/yr on shorts; cash rf
spy_m=(1+R["SPY"]).groupby(P.index.to_period("M")).prod()-1
asset_m=pd.DataFrame({t:(1+R[t]).groupby(P.index.to_period("M")).prod()-1 for t in MA9})
rows=[]; prev=pd.Series(0.0,index=MA9)
for d in w.index:
    per=d.to_period("M")+1
    if per not in asset_m.index: continue
    ww=w.loc[d]; r=float((ww*asset_m.loc[per]).sum())
    r+=max(0,1-ww.sum())*rf_m.get(per,0)
    r-= (ww-prev).abs().sum()*0.0005
    r-= ww[ww<0].abs().sum()*0.005/12
    rows.append((per,r)); prev=ww
strat=pd.Series(dict(rows)); spy=spy_m.reindex(strat.index); rfv=rf_m.reindex(strat.index).fillna(0)
y=(strat-rfv).values; x=(spy-rfv).values
def ols_nw(y,x):
    X=np.column_stack([np.ones(len(y)),x]); beta=np.linalg.lstsq(X,y,rcond=None)[0]
    e=y-X@beta; XtXi=np.linalg.inv(X.T@X)
    s2=e@e/(len(y)-2); t_ols=beta[0]/np.sqrt(s2*XtXi[0,0])
    lag=int(np.floor(4*(len(y)/100)**(2/9)))
    S=np.zeros((2,2))
    for i in range(len(y)): S+=e[i]**2*np.outer(X[i],X[i])
    for l in range(1,lag+1):
        wgt=1-l/(lag+1)
        for i in range(l,len(y)): S+=wgt*e[i]*e[i-l]*(np.outer(X[i],X[i-l])+np.outer(X[i-l],X[i]))
    cov=XtXi@S@XtXi; t_nw=beta[0]/np.sqrt(cov[0,0])
    return beta,t_ols,t_nw,lag
beta,t1,t2,lag=ols_nw(y,x)
split=int(len(y)*0.7); bh,th1,th2,_=ols_nw(y[split:],x[split:])
main=json.load(open("results_q096.json"))
out={"n":len(y),"alpha_ann":beta[0]*12,"beta":beta[1],"t_ols":t1,"t_nw":t2,"lag":lag,
 "holdout_alpha_ann":bh[0]*12,"holdout_t":min(th1,th2),
 "main_t":main["full"]["t_gate"],"main_alpha_ann":main["full"]["alpha_annual"],
 "main_holdout_t":main["holdout"]["t_gate"]}
print(json.dumps(out,indent=1))
json.dump(out,open("recheck_q096.json","w"),indent=1)
