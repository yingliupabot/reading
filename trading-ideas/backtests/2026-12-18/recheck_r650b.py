"""Independent recheck r650b: hand-written OLS/NW, no gate/common_bt imports."""
import json, math
import numpy as np, pandas as pd
import yfinance as yf

def dl(t):
    df = yf.download(t, start="2005-01-01", end="2026-12-17", auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    ratio = df["Adj Close"] / df["Close"]
    for c in ("Open", "High", "Low", "Close"): df[c] = df[c] * ratio
    return df.dropna()

qqq, spy = dl("QQQ"), dl("SPY")
close = qqq["Close"]
# Wilder RSI3 via recursion
def rsi_wilder(c, n=3):
    d = c.diff().values; out = np.full(len(c), np.nan)
    up = dn = 0.0
    for i in range(1, len(c)):
        up = up + (max(d[i], 0) - up) / n
        dn = dn + (max(-d[i], 0) - dn) / n
        if dn > 0: out[i] = 100 - 100 / (1 + up / dn)
    return pd.Series(out, index=c.index)
rsi3 = rsi_wilder(close)
d = close.diff()
cutler = 100 - 100 / (1 + d.clip(lower=0).rolling(3).mean() / (-d.clip(upper=0)).rolling(3).mean())
ema100 = close.ewm(span=100, adjust=False).mean()
tp = (qqq["High"] + qqq["Low"] + close) / 3
vwap = (tp * qqq["Volume"]).rolling(10).sum() / qqq["Volume"].rolling(10).sum()
entry = (((rsi3 < 22) & (ema100 > ema100.shift(5)) & (close <= 0.99 * vwap)) | (cutler < 10)).values
exit_ = (rsi3 > 55).values
pos = np.zeros(len(qqq)); cur = 0
for i in range(1, len(qqq)):
    if cur == 0 and entry[i-1]: cur = 1
    elif cur == 1 and exit_[i-1]: cur = 0
    pos[i] = cur
open_r = (qqq["Open"].shift(-1) / qqq["Open"] - 1).shift(1).values
# RF from cached FF daily in _work
ff = pd.read_csv("_work/ff5_daily.csv", skiprows=4, index_col=0)
ff.index = pd.to_datetime(ff.index.astype(str), format="%Y%m%d", errors="coerce")
ff = ff.apply(pd.to_numeric, errors="coerce").dropna() / 100.0
print("ff cols", list(ff.columns), ff.index[0], ff.index[-1])
rf = ff["RF"].reindex(qqq.index, method="ffill").fillna(0).values
if np.nanmax(np.abs(rf)) > 0.01: rf = rf / 100.0
held = np.roll(pos, 1); held[0] = 0
dw = np.abs(np.diff(held, prepend=0))
strat = held * np.nan_to_num(open_r) + (1 - np.clip(held, 0, None)) * rf - dw * 5 / 10000
spy_r = spy["Close"].pct_change().reindex(qqq.index).values
mask = (qqq.index >= "2006-01-01") & ~np.isnan(spy_r)
y_all, x_all, rf_all = strat[mask], spy_r[mask], rf[mask]
dates = qqq.index[mask]

def ols_nw(y, x, rf):
    ye, xe = y - rf, x - rf
    X = np.column_stack([np.ones(len(y)), xe])
    beta, *_ = np.linalg.lstsq(X, ye, rcond=None)
    resid = ye - X @ beta
    XtX_inv = np.linalg.inv(X.T @ X)
    s2 = resid @ resid / (len(y) - 2)
    se_ols = math.sqrt(s2 * XtX_inv[0, 0])
    T = len(y); L = int(math.floor(4 * (T / 100) ** (2 / 9)))
    S = np.zeros((2, 2))
    for lag in range(L + 1):
        w = 1 - lag / (L + 1)
        for t in range(lag, T):
            g = np.outer(X[t] * resid[t], X[t - lag] * resid[t - lag])
            S += w * (g if lag == 0 else g + g.T)
    cov = XtX_inv @ S @ XtX_inv
    se_nw = math.sqrt(cov[0, 0])
    return beta[0] * 252, beta[0] / se_ols, beta[0] / se_nw, beta[1]

for name, sl in (("full", slice(None)), ("holdout", slice(int(len(y_all)*0.8), None))):
    a, t_o, t_n, b = ols_nw(y_all[sl], x_all[sl], rf_all[sl])
    print(name, "alpha_ann=%.4f t_ols=%.3f t_nw=%.3f beta=%.3f" % (a, t_o, t_n, b))
main = json.load(open("results_r650b.json"))
print("main full alpha_ann=%.4f t_ols=%.3f t_nw=%.3f beta=%.3f" % (
    main["full"]["alpha_annual"], main["full"]["t_ols"], main["full"]["t_nw"], main["full"]["beta"]))
print("main holdout alpha_ann=%.4f t=%.3f" % (main["holdout"]["alpha_annual"], main["holdout"]["t_gate"]))
sharpe = lambda r: r.mean() / r.std(ddof=1) * math.sqrt(252)
print("sharpe full strat=%.3f spy=%.3f | holdout strat=%.3f spy=%.3f" % (
    sharpe(y_all), sharpe(x_all), sharpe(y_all[int(len(y_all)*0.8):]), sharpe(x_all[int(len(y_all)*0.8):])))
