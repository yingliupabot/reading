"""Independent recheck of r681 KH-002: rebuild weights/returns with separate code,
OLS + Newey-West via statsmodels. No import of gate.py / common_bt."""
import json
import numpy as np, pandas as pd
import yfinance as yf
import statsmodels.api as sm

UNI = ["TIP","SPY","EFA","EEM","VNQ","IEF","DBC","GLD","TLT","UUP"]
raw = yf.download(UNI, start="2005-06-01", end="2026-12-19", auto_adjust=False, progress=False)
px = raw["Adj Close"][UNI].dropna(how="all")
me = px.resample("ME").last()

def mom(t, d):
    h = me[t].loc[:d].dropna()
    r = {k: h.iloc[-1]/h.iloc[-1-k]-1 for k in (1,3,6,12)}
    return (12*r[1]+4*r[3]+2*r[6]+r[12])/19

weights = {}
for d in px.index:
    if d.weekday() != 4 or d < pd.Timestamp("2007-03-01"): continue
    if len(me.loc[:d]) < 13: continue
    gate = px.loc[d,"TIP"] > me["TIP"].loc[:d].tail(12).mean() and mom("TIP", d) > 0
    w = pd.Series(0.0, index=UNI)
    if gate:
        sc = {t: me[t].loc[:d].iloc[-1]/me[t].loc[:d].iloc[-13]-1
              for t in ["SPY","EFA","EEM","VNQ","IEF","DBC","GLD"]}
        for t in sorted(sc, key=lambda t: -sc[t])[:4]: w[t] = 0.25
    else:
        w["TLT" if px.loc[d,"SPY"] > px["SPY"].loc[:d].tail(10).mean() else "UUP"] = 1.0
    weights[d] = w
W = pd.DataFrame(weights).T

# daily strat returns: weight decided Friday close, applied next trading day, 5bps one-way
dret = px.pct_change()
daily_w = W.reindex(px.index, method="ffill").shift(1)
strat_d = (daily_w * dret).sum(axis=1)
turn = daily_w.diff().abs().sum(axis=1)
strat_d = strat_d - turn * 0.0005
strat_m = strat_d.groupby(strat_d.index.to_period("M")).apply(lambda s: np.prod(1+s.dropna())-1)
spy_m = dret["SPY"].groupby(dret.index.to_period("M")).apply(lambda s: np.prod(1+s.dropna())-1)
idx = [p for p in strat_m.index.intersection(spy_m.index)
       if p.end_time > W.index[0] + pd.Timedelta(days=20) and p.end_time <= px.index[-1] + pd.Timedelta(days=3)]
strat_m, spy_m = strat_m.loc[idx], spy_m.loc[idx]

# RF monthly from cached FF file (dartmouth), percent -> decimal
ff = pd.read_csv("_work/ff5_monthly.csv", skiprows=4)
print("ff cols", list(ff.columns)[:8], ff.shape)
# factors.py cache format: first col date YYYYMM
date_col = ff.columns[0]
ff = ff[ff[date_col].astype(str).str.fullmatch(r"\d{6}")].copy()
ff["period"] = pd.PeriodIndex(pd.to_datetime(ff[date_col].astype(str), format="%Y%m"), freq="M")
rf = pd.to_numeric(ff.set_index("period")["RF"], errors="coerce").reindex(idx)
rf = (rf.ffill()/100).values
y = strat_m.values - rf
x = spy_m.values - rf
X = sm.add_constant(x)
ols = sm.OLS(y, X).fit()
lag = int(np.floor(4*(len(y)/100)**(2/9)))
hac = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lag})
split = int(len(y)*0.7)
ols_h = sm.OLS(y[split:], sm.add_constant(x[split:])).fit()
hac_h = sm.OLS(y[split:], sm.add_constant(x[split:])).fit(cov_type="HAC", cov_kwds={"maxlags": int(np.floor(4*((len(y)-split)/100)**(2/9)))})
out = {
 "n_months": len(y), "alpha_ann_pct": float(ols.params[0]*12*100),
 "t_ols": float(ols.tvalues[0]), "t_nw": float(hac.tvalues[0]), "nw_lag": lag,
 "beta": float(ols.params[1]),
 "holdout_alpha_ann_pct": float(ols_h.params[0]*12*100),
 "holdout_t_ols": float(ols_h.tvalues[0]), "holdout_t_nw": float(hac_h.tvalues[0]),
 "sharpe_full": float(strat_m.mean()/strat_m.std(ddof=1)*np.sqrt(12)),
 "spy_sharpe_full": float(spy_m.mean()/spy_m.std(ddof=1)*np.sqrt(12)),
}
print(json.dumps(out, indent=1))
main = json.load(open("results_r681.json"))
print("main: alpha_ann %.2f%% t_ols %.2f t_nw %.2f holdout alpha %.2f%% t %.2f" % (
    main["full"]["alpha_annual"]*100, main["full"]["t_ols"], main["full"]["t_nw"],
    main["holdout"]["alpha_annual"]*100, main["holdout"]["t_gate"]))
json.dump(out, open("recheck_r681.json","w"), indent=1)
