"""Batch2 daily strategies. See PRE_REGISTER_batch2.md"""
import numpy as np, pandas as pd, calendar
import common_bt as cb
import yfinance as yf

def ohlcv(t):
    df = yf.download(t, start="2005-01-01", end="2026-12-17", auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    ratio = df["Adj Close"] / df["Close"]
    for c in ("Open", "High", "Low", "Close"): df[c] = df[c] * ratio
    return df[["Open", "High", "Low", "Close", "Volume"]].dropna()

SPY = ohlcv("SPY"); QQQ = ohlcv("QQQ"); XLP = ohlcv("XLP"); EWA = ohlcv("EWA")
spy_r = SPY["Close"].pct_change()

def finish_daily(rid, make_ret, legs, meta, start="2006-01-01"):
    strat = {}; 
    for bps in (5, 10, 20):
        s = make_ret(bps)
        s = s.loc[start:].dropna()
        strat[bps] = s
    idx = strat[5].index.intersection(spy_r.dropna().index)
    strat = {k: v.loc[idx] for k, v in strat.items()}; spy = spy_r.loc[idx]
    bear = cb.bear_mask_daily(SPY["Close"], idx)
    yrs = len(idx) / 252
    out = cb.run_gate(strat[5], spy, freq="D", strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=meta.pop("turnover_total", legs) / yrs, bear=bear,
                      has_short=meta.pop("has_short", False))
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(legs); out["cash_convention"] = "CASH=max(0,1-long); short rebate 0, borrow 0.5%/yr"
    print("\n===", rid, "legs", legs); cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

def pos_returns(pos, price_ret, bps, borrow=True):
    """pos: weight held during day t (decided before), price_ret day t return.
    Cash earns RF on max(0,1-long). Cost on |dw| at start of day."""
    idx = price_ret.index
    pos = pos.reindex(idx).fillna(0.0)
    rf = cb.rf_series(idx)
    dw = pos.diff().abs().fillna(pos.abs())
    cash_w = (1 - pos.clip(lower=0)).clip(lower=0)
    r = pos * price_ret + cash_w * rf - dw * bps / 10000.0
    if borrow: r = r + pos.clip(upper=0) * (0.005 / 252)
    return r

def wilder_rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

# r647 opex short QQQ
def make_r647(bps):
    r = pd.Series(0.0, index=QQQ.index)
    rf = cb.rf_series(QQQ.index); r = r + rf  # cash all days (short intraday, cash=1)
    n = 0
    for (y, m), g in QQQ.groupby([QQQ.index.year, QQQ.index.month]):
        fridays = [d for d in g.index if d.weekday() == 4]
        # third Friday of calendar month
        cal = [d for d in pd.date_range(f"{y}-{m:02d}-01", periods=calendar.monthrange(y, m)[1]) if d.weekday() == 4]
        if len(cal) < 3: continue
        d = cal[2]
        if d not in QQQ.index: continue
        r.loc[d] = -(QQQ.loc[d, "Close"] / QQQ.loc[d, "Open"] - 1) + rf.loc[d] - 2 * bps / 10000 - 0.005/252
        n += 1
    make_r647.n = n
    return r
s = make_r647(5); print("r647 trades", make_r647.n)
finish_daily("r647", make_r647, make_r647.n * 2, {"id": "r647", "has_short": True, "turnover_total": make_r647.n * 2})

# r648 XLP rubber band (close signal, held next day)
band = XLP["High"].rolling(10).max() - 2.5 * (XLP["High"] - XLP["Low"]).rolling(10).mean()
pos = pd.Series(0.0, index=XLP.index); cur = 0
for i in range(10, len(XLP)):
    if cur == 0 and XLP["Close"].iloc[i] < band.iloc[i]: cur = 1
    elif cur == 1 and XLP["Close"].iloc[i] > XLP["High"].iloc[i-1]: cur = 0
    pos.iloc[i] = cur
held = pos.shift(1)  # decided close t, held t+1
legs648 = int((held.diff().abs() > 0).sum())
finish_daily("r648", lambda bps: pos_returns(held, XLP["Close"].pct_change(), bps), legs648, {"id": "r648", "turnover_total": legs648})

# r649 SPY 5d low
low5 = SPY["Low"].shift(1).rolling(5).min()
pos = pd.Series(0.0, index=SPY.index); cur = 0
for i in range(6, len(SPY)):
    if cur == 0 and SPY["Close"].iloc[i] < low5.iloc[i]: cur = 1
    elif cur == 1 and SPY["Close"].iloc[i] > SPY["High"].iloc[i-1]: cur = 0
    pos.iloc[i] = cur
held = pos.shift(1); legs = int((held.diff().abs() > 0).sum())
finish_daily("r649", lambda bps: pos_returns(held, spy_r, bps), legs, {"id": "r649", "turnover_total": legs})

# r650 QQQ RSI3+EMA100+VWAP, open execution
rsi3 = wilder_rsi(QQQ["Close"], 3)
ema100 = QQQ["Close"].ewm(span=100, adjust=False).mean()
tp = (QQQ["High"] + QQQ["Low"] + QQQ["Close"]) / 3
vwap10 = (tp * QQQ["Volume"]).rolling(10).sum() / QQQ["Volume"].rolling(10).sum()
entry_sig = (rsi3 < 22) & (ema100 > ema100.shift(5)) & (QQQ["Close"] <= 0.99 * vwap10)
exit_sig = rsi3 > 55
def open_pos(entry_sig, exit_sig, df):
    pos = pd.Series(0.0, index=df.index); cur = 0
    for i in range(len(df)):
        # decision at close i-1 applied open i
        if i > 0:
            if cur == 0 and entry_sig.iloc[i-1]: cur = 1
            elif cur == 1 and exit_sig.iloc[i-1]: cur = 0
        pos.iloc[i] = cur
    return pos
pos = open_pos(entry_sig, exit_sig, QQQ)
open_r = QQQ["Open"].shift(-1) / QQQ["Open"] - 1  # return during day i open->next open, index i
# shift so return realized on day i+1 for alignment with SPY close returns approx: keep index i+1
open_r.index = QQQ.index
ret_series = open_r.shift(1)
legs = int((pos.diff().abs() > 0).sum())
finish_daily("r650", lambda bps: pos_returns(pos.shift(1), ret_series, bps), legs, {"id": "r650", "turnover_total": legs})

# r651 Cutler RSI3
d = QQQ["Close"].diff()
up = d.clip(lower=0).rolling(3).mean(); dn = (-d.clip(upper=0)).rolling(3).mean()
cutler = 100 - 100 / (1 + up / dn.replace(0, np.nan))
entry_sig = cutler < 10
exit_sig = QQQ["Close"] > QQQ["Close"].shift(1)
pos = open_pos(entry_sig, exit_sig, QQQ)
legs = int((pos.diff().abs() > 0).sum())
finish_daily("r651", lambda bps: pos_returns(pos.shift(1), ret_series, bps), legs, {"id": "r651", "turnover_total": legs})

# r652 Markov
r20 = SPY["Close"].pct_change(20)
state = pd.Series(1, index=SPY.index)  # 0 bear 1 flat 2 bull
state[r20 <= -0.05] = 0; state[r20 >= 0.05] = 2
state[r20.isna()] = -1
pos = pd.Series(0.0, index=SPY.index)
counts = np.zeros((3, 3)); prev = None; nobs = 0
states = state.values
for i in range(len(SPY)):
    s = states[i]
    if s >= 0 and prev is not None and prev >= 0:
        counts[prev, s] += 1; nobs += 1
    if s >= 0 and nobs >= 252 and counts[s].sum() > 0:
        p = counts[s] / counts[s].sum()
        pos.iloc[i] = p[2] - p[0]
    prev = s if s >= 0 else prev
held = pos.shift(1)
legs = int((held.diff().abs() > 0.01).sum()); turnover = float(held.diff().abs().sum())
finish_daily("r652", lambda bps: pos_returns(held, spy_r, bps), legs, {"id": "r652", "has_short": True, "turnover_total": turnover})

# r653 Connors TPS
rsi2 = wilder_rsi(SPY["Close"], 2); sma200 = SPY["Close"].rolling(200).mean()
pos = pd.Series(0.0, index=SPY.index); cur = 0.0; entries = []
for i in range(200, len(SPY)):
    c = SPY["Close"].iloc[i]
    if cur > 0 and rsi2.iloc[i] > 70:
        cur = 0.0; entries = []
    elif cur == 0:
        if c > sma200.iloc[i] and rsi2.iloc[i] < 25 and rsi2.iloc[i-1] < 25:
            cur = 0.10; entries = [c]
    else:
        if c < entries[-1] and c > sma200.iloc[i] and len(entries) < 4:
            add = [0.10, 0.20, 0.30, 0.40][len(entries)]
            cur += add; entries.append(c)
    pos.iloc[i] = cur
held = pos.shift(1); legs = int((held.diff().abs() > 1e-9).sum()); turnover = float(held.diff().abs().sum())
finish_daily("r653", lambda bps: pos_returns(held, spy_r, bps), legs, {"id": "r653", "turnover_total": turnover})

# r654 Chan EWA BB long/short
ma = EWA["Close"].rolling(20).mean(); sd = EWA["Close"].rolling(20).std()
z = (EWA["Close"] - ma) / sd
pos = pd.Series(0.0, index=EWA.index); cur = 0
for i in range(20, len(EWA)):
    if cur == 0:
        if z.iloc[i] < -2: cur = 1
        elif z.iloc[i] > 2: cur = -1
    elif cur == 1 and z.iloc[i] >= 0: cur = 0
    elif cur == -1 and z.iloc[i] <= 0: cur = 0
    pos.iloc[i] = cur
held = pos.shift(1); legs = int((held.diff().abs() > 0).sum()); turnover = float(held.diff().abs().sum())
finish_daily("r654", lambda bps: pos_returns(held, EWA["Close"].pct_change(), bps), legs, {"id": "r654", "has_short": True, "turnover_total": turnover})

# r655 Elder Impulse
ema13 = SPY["Close"].ewm(span=13, adjust=False).mean()
macd = SPY["Close"].ewm(span=12, adjust=False).mean() - SPY["Close"].ewm(span=26, adjust=False).mean()
hist = macd - macd.ewm(span=9, adjust=False).mean()
green = (ema13 > ema13.shift(1)) & (hist > hist.shift(1))
red = (ema13 < ema13.shift(1)) & (hist < hist.shift(1))
pos = pd.Series(0.0, index=SPY.index); pos[green] = 1; pos[red] = -1
held = pos.shift(1); legs = int((held.diff().abs() > 0).sum()); turnover = float(held.diff().abs().sum())
finish_daily("r655", lambda bps: pos_returns(held, spy_r, bps), legs, {"id": "r655", "has_short": True, "turnover_total": turnover})
