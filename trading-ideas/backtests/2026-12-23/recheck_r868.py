"""Independent recheck r868: no gate/common imports. Hand OLS + NW."""
import json, math
import numpy as np, pandas as pd

def load(kind, sym):
    return pd.read_csv(f"_work/binance_{kind}_{sym}.csv", index_col=0, parse_dates=True).iloc[:,0]
px = pd.DataFrame({"BTC": load("perp","BTCUSDT"), "ETH": load("perp","ETHUSDT")}).dropna()
fund = pd.DataFrame({"BTC": load("funding","BTCUSDT"), "ETH": load("funding","ETHUSDT")}).reindex(px.index).fillna(0)
rets = px.pct_change()
# weights via explicit loops on numpy
P = px.values; R = rets.values; F = fund.values
W = np.zeros_like(P)
for i in range(50, len(px)):
    lr = np.log(P[i]/P[i-40])
    leader, laggard = int(np.argmax(lr)), int(np.argmin(lr))
    vl = np.mean([P[i,leader] > P[i-n+1:i+1,leader].mean() for n in (35,40,45,50)])
    vs = np.mean([P[i,laggard] < P[i-n+1:i+1,laggard].mean() for n in (35,40,45,50)])
    vol = R[i-29:i+1].std(axis=0, ddof=1)*math.sqrt(365)
    wl = vl*min(0.40/vol[leader], 2); ws = vs*min(0.40/vol[laggard], 2)
    if wl+ws > 2.9: wl, ws = wl*2.9/(wl+ws), ws*2.9/(wl+ws)
    W[i,leader], W[i,laggard] = wl, -ws
# RF approx: use ff daily cache if present else 0 (alpha t insensitive, report)
try:
    rf_df = pd.read_csv("_work/ff5_daily.csv", skiprows=4, index_col=0)
    rf_df.index = pd.to_datetime(rf_df.index.astype(str), format="%Y%m%d", errors="coerce")
    rf_df = rf_df[rf_df.index.notna()]
    rf = (rf_df["RF"].astype(float)/100).reindex(px.index, method="ffill").fillna(0).values
    print("rf mean", rf.mean())
except Exception as e:
    print("rf fallback 0", e); rf = np.zeros(len(px))
cash = np.clip(1-np.clip(W,0,None).sum(axis=1), 0, None)
dw = np.abs(np.diff(W, axis=0)).sum(axis=1)
strat_cal = np.zeros(len(px))
for i in range(1, len(px)):
    strat_cal[i] = W[i-1]@R[i] - W[i-1]@F[i] + cash[i-1]*rf[i] - (dw[i-2] if i>=2 else 0)*0.0005
# SPY from yahoo cache
spy = pd.read_csv("_work/yahoo_SPY.csv", index_col=0, parse_dates=True)["Close"]
spy_r = spy.pct_change()
spy_days = [d for d in spy_r.index if px.index[60] <= d <= px.index[-1]]
s_vals, b_vals, dates = [], [], []
prev = None
cal = pd.Series(strat_cal, index=px.index)
for d in spy_days:
    seg = cal.loc[(cal.index>prev)&(cal.index<=d)] if prev is not None else cal.loc[cal.index<=d]
    if len(seg):
        s_vals.append(np.prod(1+seg.values)-1); b_vals.append(spy_r[d]); dates.append(d)
    prev = d
s, b = np.array(s_vals), np.array(b_vals)
rf_d = pd.Series(rf, index=px.index).reindex(dates).fillna(0).values
def alpha_t(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X@beta
    # OLS se
    s2 = resid@resid/(len(y)-2); cov_ols = s2*np.linalg.inv(X.T@X)
    t_ols = beta[0]/math.sqrt(cov_ols[0,0])
    # NW
    L = int(math.floor(4*(len(y)/100)**(2/9)))
    u = X*resid[:,None]; S = u.T@u
    for lag in range(1, L+1):
        wgt = 1-lag/(L+1)
        S += wgt*(u[lag:].T@u[:-lag] + u[:-lag].T@u[lag:])
    cov_nw = np.linalg.inv(X.T@X)@S@np.linalg.inv(X.T@X)
    t_nw = beta[0]/math.sqrt(cov_nw[0,0])
    return beta[0]*252, beta[1], t_ols, t_nw, L
for name, sl in [("full", slice(None)), ("holdout", slice(int(len(s)*0.8), None))]:
    a, beta, to, tn, L = alpha_t(s[sl]-rf_d[sl], b[sl]-rf_d[sl])
    sharpe = s[sl].mean()/s[sl].std(ddof=1)*math.sqrt(252)
    print(name, "n", len(s[sl]), "alpha_ann %.4f beta %.3f t_ols %.2f t_nw %.2f L %d sharpe %.3f" % (a,beta,to,tn,L,sharpe))
main = json.load(open("results_r868.json"))
print("main full t", main["full"]["t_gate"], "alpha_ann", main["full"]["alpha_annual"],
      "holdout t", main["holdout"]["t_gate"], "window", main["window"])
# author window diagnostic 2023-06..2026-11
mask = np.array([pd.Timestamp("2023-06-01") <= d <= pd.Timestamp("2026-11-30") for d in dates])
print("author-window cum strat %.1f%% sharpe %.2f n %d" % ((np.prod(1+s[mask])-1)*100,
      s[mask].mean()/s[mask].std(ddof=1)*math.sqrt(252), mask.sum()))
json.dump({"recheck_full_t_gate": float(min(alpha_t(s-rf_d,b-rf_d)[2], alpha_t(s-rf_d,b-rf_d)[3]))},
          open("recheck_r868.json","w"), indent=1)
