"""Backlog batch 2026-12-24: r869, r875, r853/r853b. Rules in PRE_REGISTER_backlog.md."""
import os
import numpy as np, pandas as pd
import judge_bt, yahoo_fetch, gate
HERE = os.path.dirname(os.path.abspath(__file__))

def fred(s):
    df = pd.read_csv(os.path.join(HERE, "_work", f"fred_{s}.csv"), parse_dates=[0])
    return df.set_index(df.columns[0])[s].astype(float)

# --- r869 net liquidity weekly SPY/SHY ---
walcl, tga, rrp = fred("WALCL"), fred("WTREGEN"), fred("RRPONTSYD") * 1000.0
# weekly grid on WALCL obs dates (Wednesdays); align others as-of
grid = walcl.index[walcl.index >= "2005-01-01"]
nl = walcl.reindex(grid) - tga.reindex(grid, method="ffill") - rrp.reindex(grid, method="ffill").fillna(0.0)  # ON RRP pre-2013 = 0
chg13 = nl - nl.shift(13)
spy = yahoo_fetch.fetch("SPY", start="2005-06-01")
fridays = spy.index[spy.index.dayofweek == 4]
rows = {}
for f in fridays:
    avail = chg13[chg13.index <= f - pd.Timedelta(days=7)].dropna()
    if len(avail) == 0: continue
    rows[f] = {"SPY": 1.0, "SHY": 0.0} if avail.iloc[-1] > 0 else {"SPY": 0.0, "SHY": 1.0}
w869 = pd.DataFrame(rows).T
print("r869 decisions", len(w869), "SPY weeks", int(w869.SPY.sum()))
judge_bt.run("r869-fed-net-liquidity", w869, "2026-12-22", frequency="周频", ours=True,
             cash_like_tickers=("SHY",))

# --- r875 Varadi DV entry SPY ---
df = yahoo_fetch.fetch("SPY", start="2004-01-01")
df = df[df.index < judge_bt.END]
sma10 = df.Close.rolling(10).mean()
dv_raw = df.Close / ((df.High + df.Low) / 2) - 1
dv = dv_raw.rolling(252).apply(lambda x: (x[:-1] < x[-1]).mean() if len(x) > 1 else np.nan, raw=True)
pos, cur = {}, 0.0
for d in df.index:
    if pd.notna(sma10[d]) and pd.notna(dv[d]):
        if df.Close[d] > sma10[d] and dv[d] < 0.25: cur = 1.0
        elif df.Close[d] < sma10[d] and dv[d] > 0.75: cur = 0.0
    pos[d] = cur
w875 = pd.DataFrame({"SPY": pd.Series(pos)})
w875 = w875[w875.index >= "2005-06-01"]
print("r875 in-market frac", float(w875.SPY.mean()))
res = judge_bt.run("r875-varadi-dvi-entry", w875, "2011-11-29", frequency="日频")
if res["tier"]["short_line"]:
    med = float(df.Close.loc["2006-01-01":"2026-12-23"].median())
    c = gate.ib_cost_bps(med, 0.3)
    print("r875 short line, ib cost", c, "median price", med)
    judge_bt.run("r875-varadi-dvi-entry", w875, "2011-11-29", frequency="日频",
                 cost_override=[c], extra={"ib_median_price": med})

# --- r853 Kalman GLD/GDX ---
gld = yahoo_fetch.fetch("GLD", start="2004-01-01")["Close"]
gdx = yahoo_fetch.fetch("GDX", start="2004-01-01")["Close"]
px = pd.DataFrame({"GLD": gld, "GDX": gdx}).dropna()
px = px[px.index < judge_bt.END]
def kalman_weights(k_sd):
    delta, Ve = 0.0001, 0.001
    Vw = delta / (1 - delta) * np.eye(2)
    beta = np.zeros(2); P = np.zeros((2, 2))
    sig, rows, prev = 0.0, {}, None
    for i, (d, row) in enumerate(px.iterrows()):
        x = np.array([row.GLD, 1.0]); y = row.GDX
        if i > 0:
            R = P + Vw
        else:
            R = P
        y_est = x @ beta
        Q = x @ R @ x + Ve
        e = y - y_est
        K = R @ x / Q
        beta = beta + K * e
        P = R - np.outer(K, x @ R)
        if i >= 20 and prev is not None:
            pe, pq = prev
            if e > k_sd * np.sqrt(Q) and pe < k_sd * pq: sig = -1.0
            elif e < -k_sd * np.sqrt(Q) and pe > -k_sd * pq: sig = 1.0
        prev = (e, np.sqrt(Q))
        hedge = beta[0]
        den = row.GDX + abs(hedge) * row.GLD
        rows[d] = {"GLD": -sig * hedge * row.GLD / den, "GDX": sig * row.GDX / den}
    return pd.DataFrame(rows).T
for name, k in [("r853-kalman-gld-gdx-pairs", 1.0), ("r853b-kalman-gld-gdx-pairs-05sd", 0.5)]:
    w = kalman_weights(k)
    w = w[w.index >= "2005-06-01"]
    judge_bt.run(name, w, "2019-09-19", frequency="日频")
