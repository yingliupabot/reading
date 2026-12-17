"""Independent recheck of B5: no gate/common imports. Hand OLS + Newey-West."""
import io, json, zipfile, requests, numpy as np, pandas as pd, yfinance as yf

df = yf.download("SPY", start="2005-01-01", end="2026-12-17", auto_adjust=False, progress=False)
if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
adj = df["Adj Close"]; spy_ret = adj.pct_change()
sig = (df["High"] < df["High"].shift(1)) & (df["Low"] < df["Low"].shift(1))
hold = sig.shift(1).fillna(False).astype(bool)  # buy close signal day, earn next day
# RF daily from Ken French directly
url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
z = zipfile.ZipFile(io.BytesIO(requests.get(url, timeout=60).content))
raw = z.read(z.namelist()[0]).decode(errors="ignore").splitlines()
rows = []
for ln in raw:
    p = [x.strip() for x in ln.split(",")]
    if len(p) >= 5 and p[0].isdigit() and len(p[0]) == 8:
        rows.append((pd.Timestamp(p[0]), float(p[4]) / 100.0))
rf = pd.Series(dict(rows)).sort_index().reindex(df.index, method="ffill").fillna(0)
strat = rf.copy()  # cash earns RF
strat.loc[hold] = spy_ret.loc[hold]
# costs 5bps one-way on entry+exit: charge on hold day start approx as main harness (dw on first holding day)
chg = hold.astype(int).diff().fillna(0)
strat = strat - chg.abs() * 0.0005  # entry cost on hold day; exit cost next day approx in chg too
s = strat.loc["2006-01-03":"2026-12-16"]; spy = spy_ret.loc[s.index]; r = rf.loc[s.index]
y = (s - r).values; x = (spy - r).values
def ols_nw(y, x):
    X = np.column_stack([np.ones(len(y)), x])
    beta = np.linalg.inv(X.T @ X) @ X.T @ y
    e = y - X @ beta
    T = len(y); lag = int(np.floor(4 * (T / 100) ** (2 / 9)))
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lag + 1):
        w = 1 - L / (lag + 1)
        g = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        meat += w * (g + g.T)
    cov_nw = XtX_inv @ meat @ XtX_inv
    cov_ols = XtX_inv * (e @ e) / (T - 2)
    return beta, beta[0] / np.sqrt(cov_ols[0, 0]), beta[0] / np.sqrt(cov_nw[0, 0]), lag
beta, t_ols, t_nw, lag = ols_nw(y, x)
split = int(len(y) * 0.8)
bh, th_ols, th_nw, _ = ols_nw(y[split:], x[split:])
print(f"recheck B5 n={len(y)} alpha_ann={beta[0]*252*100:+.2f}% beta={beta[1]:.3f} t_ols={t_ols:.2f} t_nw={t_nw:.2f} lag={lag}")
print(f"holdout alpha_ann={bh[0]*252*100:+.2f}% t_ols={th_ols:.2f} t_nw={th_nw:.2f}")
main = json.load(open("results_B5.json"))
print("main   B5 alpha_ann=%+.2f%% beta=%.3f t_ols=%.2f t_nw=%.2f holdout_alpha=%+.2f%% holdout_t=%.2f" % (
    main["full"]["alpha_annual"]*100, main["full"]["beta"], main["full"]["t_ols"], main["full"]["t_nw"],
    main["holdout"]["alpha_annual"]*100, main["holdout"]["t_gate"]))
