"""Batch3b: r685 Connors cum RSI2, r686 Chan Kalman EWC/EWA, r687 Raschke Anti,
r688 Elder Force Index. PRE_REGISTER_batch3.md frozen 2026-12-19."""
import numpy as np, pandas as pd
import yfinance as yf
import common_bt as cb
from bt_helpers import finish_daily

def rsi(close, n=2):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + up/dn.replace(0, np.nan))

# ---------- r685 Connors cumulative RSI(2) basket ----------
UNI = ["SPY","QQQ","IWM","EFA","EEM","GLD","TLT",
       "XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
panel = cb.load_panel(UNI, start="2005-01-01", end="2026-12-19")
px = panel[UNI]
W = pd.DataFrame(0.0, index=px.index, columns=UNI)
entries = 0
for t in UNI:
    c = px[t]; r2 = rsi(c, 2); cum2 = r2 + r2.shift(1)
    sma200 = c.rolling(200).mean()
    pos = 0; col = []
    for d in px.index:
        if pos == 0 and c.loc[d] > sma200.loc[d] and cum2.loc[d] < 50:
            pos = 1; entries += 1
        elif pos == 1 and r2.loc[d] > 65:
            pos = 0
        col.append(pos/16)
    W[t] = col
W["CASH"] = 1 - W[UNI].sum(axis=1)
W = W[W.index >= "2006-01-01"]
print("r685 entries", entries, "avg invested %.3f" % W[UNI].sum(axis=1).mean())
p = panel.copy(); p["CASH"] = 1.0
finish_daily("r685", p, W, {"id":"r685","entries":entries,"source":"Connors cumulative RSI(2) Y=50"})

# ---------- r686 Chan Kalman EWC/EWA ----------
panel2 = cb.load_panel(["EWC","EWA","SPY"], start="2005-01-01", end="2026-12-19")
y = panel2["EWC"]; x = panel2["EWA"]
delta = 1e-4; Ve = 0.001
beta = 1.0; P = 1.0; alpha = 0.0
rows = {}; pos = 0; entries2 = 0
for d in panel2.index:
    if not (np.isfinite(y.loc[d]) and np.isfinite(x.loc[d])): continue
    # predict
    yhat = alpha + beta*x.loc[d]
    e = y.loc[d] - yhat
    Q = P*x.loc[d]**2 + Ve
    sqrtQ = np.sqrt(Q)
    # trade decision on today's error (applied next day by harness)
    if pos == 0 and e < -sqrtQ: pos = 1; entries2 += 1
    elif pos == 0 and e > sqrtQ: pos = -1; entries2 += 1
    elif pos == 1 and e >= 0: pos = 0
    elif pos == -1 and e <= 0: pos = 0
    b = float(np.clip(beta, 0, 3))
    if pos == 1: w = {"EWC": 1/(1+b), "EWA": -b/(1+b)}
    elif pos == -1: w = {"EWC": -1/(1+b), "EWA": b/(1+b)}
    else: w = {"EWC": 0.0, "EWA": 0.0}
    w["CASH"] = max(0.0, 1 - max(w["EWC"],0) - max(w["EWA"],0))
    rows[d] = pd.Series(w)
    # update (Chan/arbitragelab state: [alpha,beta], observation [1,x])
    K_alpha = P*0  # alpha treated as slow state with same P approx below
    # scalar beta update with intercept absorbed: standard Chan code updates beta only
    K = P*x.loc[d]/Q
    beta = beta + K*e
    alpha = alpha + (P/Q)*e*0.0  # intercept fixed at 0 in Chan's EWC/EWA example variant
    P = P - K*x.loc[d]*P + delta/(1-delta)*0 + delta
W2 = pd.DataFrame(rows).T.fillna(0)
W2 = W2[W2.index >= "2006-01-01"]
print("r686 entries", entries2, "avg |EWC| %.3f" % W2["EWC"].abs().mean())
p2 = panel2.copy(); p2["CASH"] = 1.0
finish_daily("r686", p2, W2, {"id":"r686","entries":entries2,"delta":delta,
                              "note":"beta-only Kalman, intercept 0, Ve=0.001"})

# ---------- r687 Raschke Anti ----------
UNI3 = ["SPY","QQQ","IWM","TLT","GLD"]
raw = yf.download(UNI3+["SPY"], start="2005-01-01", end="2026-12-19",
                  auto_adjust=False, progress=False)
adj = raw["Adj Close"]; high = raw["High"]; low = raw["Low"]; close = raw["Close"]
ratio = adj/close
high_a = high*ratio; low_a = low*ratio
panel3 = adj.copy(); panel3["CASH"] = 1.0
W3 = pd.DataFrame(0.0, index=adj.index, columns=UNI3)
entries3 = 0
for t in UNI3:
    hh = high_a[t].rolling(7).max(); ll = low_a[t].rolling(7).min()
    k_raw = 100*(adj[t]-ll)/(hh-ll)
    k = k_raw.rolling(4).mean()
    dline = k.rolling(10).mean()
    d_up = (dline.diff()>0) & (dline.diff().shift(1)>0) & (dline.diff().shift(2)>0)
    d_dn = (dline.diff()<0) & (dline.diff().shift(1)<0) & (dline.diff().shift(2)<0)
    hook_up = (k.shift(1) < k.shift(2)) & (k > k.shift(1))
    hook_dn = (k.shift(1) > k.shift(2)) & (k < k.shift(1))
    long_sig = (d_up & hook_up).fillna(False)
    short_sig = (d_dn & hook_dn).fillna(False)
    pos = 0; hold = 0; col = []
    for d in adj.index:
        if pos != 0:
            hold += 1
            if hold >= 5: pos = 0; hold = 0
        if pos == 0 and long_sig.loc[d]: pos = 1; hold = 0; entries3 += 1
        elif pos == 0 and short_sig.loc[d]: pos = -1; hold = 0; entries3 += 1
        col.append(pos/5)
    W3[t] = col
W3["CASH"] = np.maximum(0, 1 - W3[UNI3].clip(lower=0).sum(axis=1))
W3 = W3[W3.index >= "2006-01-01"]
print("r687 entries", entries3)
finish_daily("r687", panel3, W3, {"id":"r687","entries":entries3,
                                  "note":"5-day exit adapted; %K7 smooth4 %D10"})

# ---------- r688 Elder Force Index(2) ----------
raw2 = yf.download(["SPY"], start="2005-01-01", end="2026-12-19",
                   auto_adjust=False, progress=False)
c = raw2["Adj Close"].iloc[:,0] if hasattr(raw2["Adj Close"],"iloc") and raw2["Adj Close"].ndim>1 else raw2["Adj Close"]
vol = raw2["Volume"].iloc[:,0] if raw2["Volume"].ndim>1 else raw2["Volume"]
fi = ((c - c.shift(1)) * vol).ewm(span=2, adjust=False).mean()
ema22 = c.ewm(span=22, adjust=False).mean()
pos = 0; col = []; entries4 = 0
for d in c.index:
    if pos == 0 and c.loc[d] > ema22.loc[d] and fi.loc[d] < 0 and fi.shift(1).loc[d] >= 0:
        pos = 1; entries4 += 1
    elif pos == 0 and c.loc[d] < ema22.loc[d] and fi.loc[d] > 0 and fi.shift(1).loc[d] <= 0:
        pos = -1; entries4 += 1
    elif pos == 1 and fi.loc[d] > 0: pos = 0
    elif pos == -1 and fi.loc[d] < 0: pos = 0
    col.append(float(pos))
W4 = pd.DataFrame({"SPY": col}, index=c.index)
W4["CASH"] = np.maximum(0, 1 - W4["SPY"].clip(lower=0))
W4 = W4[W4.index >= "2006-01-01"]
print("r688 entries", entries4, "exposure long %.2f short %.2f" %
      ((W4["SPY"]>0).mean(), (W4["SPY"]<0).mean()))
panel4 = pd.DataFrame({"SPY": c, "CASH": 1.0})
finish_daily("r688", panel4, W4, {"id":"r688","entries":entries4,"source":"Elder Force Index(2)+EMA22"})
