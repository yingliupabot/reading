"""Independent recheck r595 QS channel: hand OLS/NW, no gate import."""
import json, numpy as np, pandas as pd, os
# rebuild strat monthly? daily series from scratch simplified: use results + recompute regression from stored? Instead rebuild weights
panel=pd.read_csv("_work/panel.csv",index_col=0,parse_dates=True)
P=panel[panel["SPY"].notna()].sort_index()
cols="SPY TLT GLD EEM EFA DBC".split()
hi=P[cols].rolling(50).max().shift(1); lo=P[cols].rolling(40).min().shift(1)
held=[]; W=pd.DataFrame(0.0,index=P.index,columns=cols)
for d in P.index:
    if d<pd.Timestamp("2006-03-01"): continue
    held=[t for t in held if not (P.loc[d,t]<lo.loc[d,t])]
    cands=[t for t in cols if t not in held and pd.notna(hi.loc[d,t]) and P.loc[d,t]>hi.loc[d,t]]
    cands.sort(key=lambda t:-(P.loc[d,t]/hi.loc[d,t]-1))
    for t in cands:
        if len(held)<3: held.append(t)
    for t in held: W.loc[d,t]=1/3
R=P[cols].pct_change()
# weight at close t applied t+1; cash earns 0 in recheck approx? Use RF from factors cache if exists
strat=(W.shift(1)*R).sum(axis=1)
# costs 5bps on turnover
turn=W.diff().abs().sum(axis=1).shift(1).fillna(0)
strat=strat-turn*0.0005
strat=strat.loc["2006-03-02":"2026-12-14"]; spy=P["SPY"].pct_change().loc[strat.index]
lines=open("_work/ff5_daily.csv").read().splitlines()
hdr=[i for i,l in enumerate(lines) if l.startswith(",Mkt")][0]
rows={}
for l in lines[hdr+1:]:
    p=l.split(",")
    if len(p)==7 and p[0].strip().isdigit() and len(p[0].strip())==8:
        rows[pd.Timestamp(p[0].strip())]=float(p[6])/100.0
rf=pd.Series(rows).sort_index().reindex(strat.index,method="ffill").fillna(0).values
# cash weight earns RF: add cash_w*rf to strat, then excess = strat-rf, spy-rf
cash_w=(1-W.sum(axis=1)).shift(1).loc[strat.index].values
y=strat.values+cash_w*rf-rf; x=spy.values-rf
X=np.column_stack([np.ones(len(y)),x]); beta=np.linalg.lstsq(X,y,rcond=None)[0]
resid=y-X@beta; T=len(y); L=int(np.floor(4*(T/100)**(2/9)))
XtX_inv=np.linalg.inv(X.T@X)
# NW meat
S=np.zeros((2,2))
for t in range(T): S+=resid[t]**2*np.outer(X[t],X[t])
for l in range(1,L+1):
    wgt=1-l/(L+1)
    for t in range(l,T): S+=wgt*resid[t]*resid[t-l]*(np.outer(X[t],X[t-l])+np.outer(X[t-l],X[t]))
cov=XtX_inv@S@XtX_inv; se=np.sqrt(np.diag(cov))
out={"alpha_daily":float(beta[0]),"alpha_ann":float(beta[0]*252),"beta":float(beta[1]),"t_nw":float(beta[0]/se[0]),"nw_lag":L,"n":T,
"sharpe":float(y.mean()/y.std(ddof=1)*np.sqrt(252)),"spy_sharpe":float(x.mean()/x.std(ddof=1)*np.sqrt(252)),
"note":"excess vs KF daily RF, cash earns RF; main alpha +3.67%/yr t_gate1.61 beta0.16"}
print(out); json.dump(out,open("recheck_r595.json","w"),indent=1)
