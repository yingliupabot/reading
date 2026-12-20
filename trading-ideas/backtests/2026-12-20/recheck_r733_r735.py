"""Independent recheck r733/r735: hand-written OLS + Newey-West, no gate/common imports.
Data: AQR Century xlsx direct, SPY via Yahoo chart API, RF via Ken French zip direct."""
import io, json, zipfile
import numpy as np, pandas as pd, requests

HDR = {"User-Agent": "Mozilla/5.0"}
# AQR series
df = pd.read_excel("_work/aqr_Century-of-Factor-Premia-Monthly.xlsx",
                   sheet_name="Century of Factor Premia", header=18)
df["Date"] = pd.to_datetime(df["Date"])
df = df[(df["Date"] >= "2006-01-01")].copy()
df["period"] = df["Date"].dt.to_period("M")
# SPY monthly
r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/SPY"
                 "?period1=1104537600&period2=1798000000&interval=1d&events=div,split",
                 headers=HDR, timeout=60)
res = r.json()["chart"]["result"][0]
ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
adj = pd.Series(res["indicators"]["adjclose"][0]["adjclose"], index=ts)
spy_m = adj.resample("M").last().pct_change()
spy_m.index = spy_m.index.to_period("M")
# Ken French RF monthly
z = requests.get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip",
                 headers=HDR, timeout=60)
zf = zipfile.ZipFile(io.BytesIO(z.content))
name = zf.namelist()[0]
lines = zf.read(name).decode("latin1").splitlines()
rf = {}
for ln in lines:
    p = [x.strip() for x in ln.split(",")]
    if len(p) >= 5 and len(p[0]) == 6 and p[0].isdigit():
        rf[pd.Period(p[0][:4] + "-" + p[0][4:], freq="M")] = float(p[4]) / 100.0
rf = pd.Series(rf)
print("RF months", rf.index.min(), rf.index.max(), len(rf))

def ols_nw(y, x):
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    T = len(y); XtXi = np.linalg.inv(X.T @ X)
    s2 = resid @ resid / (T - 2)
    se_ols = np.sqrt(np.diag(XtXi * s2))
    L = int(np.floor(4 * (T / 100) ** (2 / 9)))
    S = np.zeros((2, 2))
    for t in range(T):
        S += np.outer(X[t] * resid[t], X[t] * resid[t])
    for lag in range(1, L + 1):
        w = 1 - lag / (L + 1)
        for t in range(lag, T):
            a = X[t] * resid[t]; b = X[t - lag] * resid[t - lag]
            S += w * (np.outer(a, b) + np.outer(b, a))
    cov = XtXi @ S @ XtXi
    se_nw = np.sqrt(np.diag(cov))
    return beta, beta[0] / se_ols[0], beta[0] / se_nw[0], L

out = {}
for rid, col in [("r733", "Intl Stock Selection Momentum"),
                 ("r735", "Intl Stock Selection Multi-style")]:
    s = pd.Series(df[col].values, index=df["period"]).dropna()
    spy = spy_m.reindex(s.index); rfv = rf.reindex(s.index)
    assert spy.notna().all() and rfv.notna().all(), (spy.isna().sum(), rfv.isna().sum())
    for bps in (5, 10, 20):
        strat = s.values - (2 * bps / 10000 + 0.005 / 12)
        y = strat - rfv.values; x = spy.values - rfv.values
        beta, t_ols, t_nw, L = ols_nw(y, x)
        split = int(len(y) * 0.7)
        bh, th_ols, th_nw, _ = ols_nw(y[split:], x[split:])
        sharpe = lambda v: float(np.mean(v) / np.std(v, ddof=1) * np.sqrt(12))
        rec = {"bps": bps, "alpha_ann": float(beta[0] * 12), "beta": float(beta[1]),
               "t_ols": float(t_ols), "t_nw": float(t_nw), "nw_lags": L,
               "holdout_alpha_ann": float(bh[0] * 12), "holdout_t_gate": float(min(th_ols, th_nw)),
               "sharpe_full": sharpe(strat), "sharpe_spy": sharpe(spy.values),
               "sharpe_holdout": sharpe(strat[split:]), "n": int(len(y))}
        out.setdefault(rid, []).append(rec)
        print(rid, rec)
json.dump(out, open("recheck_r733_r735.json", "w"), indent=1)
print("wrote recheck_r733_r735.json")
