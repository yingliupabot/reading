"""Independent recheck r304 q5 R_EG: hand-written OLS + Newey-West, no gate.py."""
import json, numpy as np, pandas as pd, urllib.request, io, zipfile
q5=pd.read_csv("_work/q5_monthly.csv")
q5.index=pd.PeriodIndex(year=q5.year,month=q5.month,freq="M")
strat=(q5.R_EG/100).loc["2006-01":"2025-12"].values-0.0010-0.005/12
panel=pd.read_csv("_work/panel_SPY.csv",index_col=0,parse_dates=True)
spy_m=panel.SPY.pct_change().groupby(panel.index.to_period("M")).apply(lambda x: float(np.prod(1+x.dropna())-1))
spy=spy_m.reindex(q5.loc["2006-01":"2025-12"].index).values
# RF monthly from Ken French via factors cache? use q5 R_F as RF proxy check + note
rf=(q5.R_F/100).loc["2006-01":"2025-12"].values
def alpha_t(y,x):
    X=np.column_stack([np.ones(len(y)),x]); beta,res,_,_=np.linalg.lstsq(X,y,rcond=None)
    e=y-X@beta; T=len(y); XtXi=np.linalg.inv(X.T@X)
    s2=e@e/(T-2); se_ols=np.sqrt(s2*XtXi[0,0])
    L=int(np.floor(4*(T/100)**(2/9)))
    S=np.zeros((2,2))
    for t in range(T): S+=e[t]**2*np.outer(X[t],X[t])
    for lag in range(1,L+1):
        w=1-lag/(L+1)
        for t in range(lag,T):
            S+=w*e[t]*e[t-lag]*(np.outer(X[t],X[t-lag])+np.outer(X[t-lag],X[t]))
    cov=XtXi@S@XtXi; se_nw=np.sqrt(cov[0,0])
    return beta[0]*12,beta[0]/se_ols,beta[0]/se_nw,beta[1]
y=strat  # self-financing
x=spy-rf; x=spy-rf
full=alpha_t(y,x); ho=alpha_t(y[168:],x[168:])
main=json.load(open("results_r304.json"))
out={"recheck_alpha_ann":full[0],"t_ols":full[1],"t_nw":full[2],"beta":full[3],
 "holdout_alpha_ann":ho[0],"holdout_t_min":min(ho[1],ho[2]),
 "main_alpha_ann":main["full"]["alpha_annual"],"main_t":main["full"]["t_gate"],
 "note":"RF from q5 R_F vs main Ken French monthly; small diff expected"}
print(json.dumps(out,indent=1)); json.dump(out,open("recheck_r304.json","w"),indent=1)
