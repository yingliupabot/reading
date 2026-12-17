"""Independent recheck A1 TFAA monthly implementation, hand OLS/NW, no gate/common imports."""
import io, json, zipfile, requests, numpy as np, pandas as pd, yfinance as yf
from scipy.optimize import minimize
OFF = "SPY QQQ IWM EFA EEM VNQ GLD DBC IEF TLT".split()
tickers = OFF + ["TIP", "BIL"]
df = yf.download(tickers, start="2005-01-01", end="2026-12-17", auto_adjust=True, progress=False)
close = df["Close"] if isinstance(df.columns, pd.MultiIndex) else df
mc = close.resample("M").last(); mc.index = mc.index.to_period("M")
mret = mc.pct_change()
def mom(p, t): return np.mean([mc.loc[p, t]/mc.loc[p-k, t]-1 for k in (1,3,6,12)])
# RF monthly Ken French
url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip"
z = zipfile.ZipFile(io.BytesIO(requests.get(url, timeout=60).content))
raw = z.read(z.namelist()[0]).decode(errors="ignore").splitlines()
rf = {}
for ln in raw:
    p = [x.strip() for x in ln.split(",")]
    if len(p) >= 5 and p[0].isdigit() and len(p[0]) == 6:
        rf[pd.Period(p[0], "M")] = float(p[4])/100
rows = []
prev_w = pd.Series(0.0, index=tickers)
for p in [x for x in mc.index if pd.Period("2008-07","M") <= x <= pd.Period("2026-10","M")]:
    w = pd.Series(0.0, index=tickers)
    if mom(p, "TIP") > 0:
        scores = {t: mom(p, t) for t in OFF}
        top = sorted(OFF, key=lambda t: (-scores[t], t))[:6]
        hist = mret.loc[p-35:p, top].dropna()
        if len(hist) >= 36:
            cov = hist.cov().values; cov = 0.5*cov + 0.5*np.diag(np.diag(cov))
            r = minimize(lambda x: x@cov@x, np.repeat(1/6,6), bounds=[(0,0.25)]*6,
                         constraints=[{"type":"eq","fun":lambda x: x.sum()-1}], method="SLSQP")
            ww = r.x if r.success else np.repeat(1/6,6)
        else: ww = np.repeat(1/6,6)
        for t, x in zip(top, ww): w[t] = x
    else:
        if mom(p, "IEF") > mom(p, "BIL"): w["IEF"] = 1.0
        # else cash: earns RF below via cash weight
    cash = max(0.0, 1 - w.clip(lower=0).sum())
    nxt = p + 1
    gross = float((w * mret.loc[nxt]).sum()) + cash * rf.get(nxt, list(rf.values())[-1])
    cost = float((w - prev_w).abs().sum()) * 0.0005
    rows.append((nxt, gross - cost, mret.loc[nxt, "SPY"], rf.get(nxt, list(rf.values())[-1])))
    prev_w = w
d = pd.DataFrame(rows, columns=["p","strat","spy","rf"]).set_index("p")
print("recheck months", len(d), d.index[0], d.index[-1])
def ols_nw(y, x):
    X = np.column_stack([np.ones(len(y)), x]); beta = np.linalg.inv(X.T@X)@X.T@y; e = y - X@beta
    T = len(y); lag = int(np.floor(4*(T/100)**(2/9))); inv = np.linalg.inv(X.T@X)
    meat = (X*e[:,None]).T@(X*e[:,None])
    for L in range(1, lag+1):
        g = (X[L:]*e[L:,None]).T@(X[:-L]*e[:-L,None]); meat += (1-L/(lag+1))*(g+g.T)
    return beta, beta[0]/np.sqrt((inv*(e@e)/(T-2))[0,0]), beta[0]/np.sqrt((inv@meat@inv)[0,0])
y = (d.strat-d.rf).values; x = (d.spy-d.rf).values
b, to, tn = ols_nw(y, x); split = int(len(y)*0.7); bh, tho, thn = ols_nw(y[split:], x[split:])
print(f"recheck A1 alpha_ann={b[0]*12*100:+.2f}% beta={b[1]:.3f} t_ols={to:.2f} t_nw={tn:.2f} holdout_alpha={bh[0]*12*100:+.2f}% holdout_t_ols={tho:.2f} t_nw={thn:.2f}")
m = json.load(open("results_A1.json"))
print("main    A1 alpha_ann=%+.2f%% beta=%.3f t_ols=%.2f t_nw=%.2f holdout_alpha=%+.2f%% holdout_t=%.2f" % (
 m["full"]["alpha_annual"]*100, m["full"]["beta"], m["full"]["t_ols"], m["full"]["t_nw"],
 m["holdout"]["alpha_annual"]*100, m["holdout"]["t_gate"]))
