"""Independent recheck r766 + r785: hand-written OLS/NW, no gate import.
Rebuilds strategy returns from raw Yahoo cache files independently."""
import json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work")

def load(ticker):
    safe = ticker.replace("/", "_").replace("^", "IDX_").replace("=", "_")
    df = pd.read_csv(os.path.join(WORK, "yahoo_%s.csv" % safe), index_col=0, parse_dates=True)
    return df[df.index < "2026-12-19"]

def ols_nw(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    T = len(y); lag = int(np.floor(4*(T/100)**(2/9)))
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = X.T @ np.diag(resid**2) @ X
    for l in range(1, lag+1):
        w = 1 - l/(lag+1)
        g = X[l:].T @ np.diag(resid[l:]*resid[:-l]) @ X[:-l]
        meat += w*(g + g.T)
    cov_nw = XtX_inv @ meat @ XtX_inv
    s2 = (resid**2).sum()/(T-2)
    cov_ols = s2 * XtX_inv
    return {"alpha_daily": float(beta[0]), "alpha_ann": float(beta[0]*252),
            "beta": float(beta[1]),
            "t_ols": float(beta[0]/np.sqrt(cov_ols[0,0])),
            "t_nw": float(beta[0]/np.sqrt(cov_nw[0,0])), "nw_lag": lag, "n": T}

def rf_daily(index):
    # Ken French daily RF from factors cache ff5_daily.csv if present
    ff = pd.read_csv(os.path.join(WORK, "ff5_daily.csv"), skiprows=4, index_col=0)
    ff.index = pd.to_datetime(ff.index.astype(str), format="%Y%m%d", errors="coerce")
    ff = ff[ff.index.notna()]
    col = [c for c in ff.columns if c.strip().upper() == "RF"][0]
    s = ff[col].astype(float)
    if s.abs().median() > 0.01: s = s/100
    return s.reindex(index, method="ffill").fillna(0.0)

def report(name, strat, spy):
    df = pd.DataFrame({"s": strat, "b": spy}).dropna()
    idx = df.index; strat, spy = df["s"], df["b"]
    rf = rf_daily(idx)
    y = (strat - rf).values; x = (spy - rf).values
    full = ols_nw(y, x)
    split = int(len(idx)*0.8)
    ho = ols_nw(y[split:], x[split:])
    sharpe = lambda r: float(r.mean()/r.std(ddof=1)*np.sqrt(252))
    out = {"full": full, "holdout": ho, "split_date": str(idx[split].date()),
           "sharpe_full": sharpe(strat.values), "spy_sharpe_full": sharpe(spy.values),
           "sharpe_holdout": sharpe(strat.values[split:]),
           "cum_strat": float(np.prod(1+strat.values)-1),
           "cum_spy": float(np.prod(1+spy.values)-1)}
    print(name, json.dumps(out, indent=1))
    return out

# r766 rebuild
ticks = ["510180.SS", "159915.SZ", "513100.SS", "518880.SS"]
panel = pd.DataFrame({t: load(t)["Close"] for t in ticks}).dropna()
logp = np.log(panel); w = np.linspace(1, 2, 25); x = np.arange(25)
xw = (w*x).sum()/w.sum()
scores = pd.DataFrame(index=panel.index, columns=ticks, dtype=float)
for t in ticks:
    y = logp[t].values
    for i in range(24, len(panel)):
        yy = y[i-24:i+1]; yw = (w*yy).sum()/w.sum()
        beta = (w*(x-xw)*(yy-yw)).sum()/(w*(x-xw)**2).sum()
        fit = yw + beta*(x-xw)
        r2 = 1 - (w*(yy-fit)**2).sum()/(w*(yy-yw)**2).sum()
        scores.iloc[i][t] = (np.exp(252*beta)-1)*r2
pick = []
for d in panel.index:
    s = scores.loc[d].dropna(); s = s[(s > 0) & (s <= 5)]
    pick.append(s.idxmax() if len(s) else None)
pick = pd.Series(pick, index=panel.index)
rets = panel.pct_change()
held = pick.shift(1)
strat_ret = pd.Series([rets.iloc[i][held.iloc[i]] if held.iloc[i] else 0.0
                       for i in range(len(panel))], index=panel.index)
# costs: switch turnover 2 * 5bps; cash rf when None (approx rf added below via report? add here)
rf = rf_daily(panel.index)
prev = held.shift(1)
turn = pd.Series([0.0 if a == b else (1.0 if (a is None or b is None or (isinstance(a,float) and np.isnan(a)) or (isinstance(b,float) and np.isnan(b))) else 2.0)
                  for a, b in zip(held, prev)], index=held.index)
strat766 = strat_ret + (held.isna()).astype(float)*rf - turn*5/10000
strat766 = strat766.iloc[26:]
spy_close = load("SPY")["Close"]
spy_asof = spy_close.reindex(spy_close.index.union(strat766.index)).ffill().reindex(strat766.index)
res766 = report("r766", strat766, spy_asof.pct_change())

# r785 rebuild
aapl = load("AAPL"); c = aapl["Close"]
hh = aapl["High"].rolling(2).max(); ll = aapl["Low"].rolling(2).min()
wr = -100*(hh-c)/(hh-ll)
pos = pd.Series(0.0, index=c.index); state = 0
for i in range(len(c)):
    if state == 0 and wr.iloc[i] < -90: state = 1
    elif state == 1 and (c.iloc[i] > aapl["High"].iloc[i-1] or wr.iloc[i] > -30): state = 0
    pos.iloc[i] = state
held = pos.shift(1).loc["2006-01-01":]
df = pd.DataFrame({"c": c, "held": held}).dropna()
ret = df["c"].pct_change(); h = df["held"]
rf2 = rf_daily(df.index); dw = h.diff().abs().fillna(0)
strat785 = (h*ret + (1-h)*rf2 - dw*5/10000).dropna()
res785 = report("r785", strat785, spy_close.pct_change())

json.dump({"r766": res766, "r785": res785},
          open(os.path.join(HERE, "recheck_r766_r785.json"), "w"), indent=1)
print("main r766 t_gate 3.62 holdout t 1.96; r785 t_gate 3.35 holdout t 1.57")
