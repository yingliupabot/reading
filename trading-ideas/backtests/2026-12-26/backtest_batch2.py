"""Batch2 2026-12-26: SetupAlpha x6 + Empirica IBS QQQ. Rules in PRE_REGISTER_batch2.md."""
import numpy as np, pandas as pd
import gate, judge_bt, yahoo_fetch

def closes(tickers):
    return pd.DataFrame({t: yahoo_fetch.fetch(t)["Close"] for t in tickers})

def ib_cost(ticker):
    df = yahoo_fetch.fetch(ticker)
    med = float(df["Close"].median())
    return [round(gate.ib_cost_bps(med, judge_bt.SPREADS.get(ticker, 20.0)), 3)]

# 1-2: 126d ROC top1 monthly
for name, pool in [("setupalpha-qld-gld-shy-roc126", ["QLD", "GLD", "SHY"]),
                   ("setupalpha-spy-gld-shy-roc126", ["SPY", "GLD", "SHY"])]:
    c = closes(pool)
    roc = c / c.shift(126) - 1
    rows = {}
    for d in judge_bt.month_ends(c.index):
        d = pd.Timestamp(d)
        if d < pd.Timestamp("2007-01-01") or roc.loc[d].isna().any(): continue
        top = roc.loc[d].idxmax()
        rows[d] = {t: 1.0 if t == top else 0.0 for t in pool}
    w = pd.DataFrame(rows).T.fillna(0.0)
    judge_bt.run(name, w, "2026-12-02", frequency="月频", window_start="2007-01-01")

# 3: 55 TQQQ / 45 GLD monthly rebalance
spy = yahoo_fetch.fetch("SPY")["Close"]
rows = {pd.Timestamp(d): {"TQQQ": 0.55, "GLD": 0.45}
        for d in judge_bt.month_ends(spy.index) if pd.Timestamp(d) >= pd.Timestamp("2010-03-01")}
judge_bt.run("setupalpha-tqqq-gld-55-45", pd.DataFrame(rows).T, "2026-12-02",
             frequency="月频", window_start="2010-03-01")

# 4: regime-protected HFEA
ma200 = spy.rolling(200).mean()
rows = {}
for d in judge_bt.month_ends(spy.index):
    d = pd.Timestamp(d)
    if d < pd.Timestamp("2010-03-01"): continue
    rows[d] = ({"TQQQ": .55, "GLD": .25, "TMF": .20, "SHY": 0.0} if spy[d] > ma200[d]
               else {"TQQQ": 0.0, "GLD": .50, "TMF": 0.0, "SHY": .50})
judge_bt.run("setupalpha-regime-hfea", pd.DataFrame(rows).T.fillna(0.0), "2026-12-02",
             frequency="月频", window_start="2010-03-01", cash_like_tickers=("SHY",))

# 5-7: IBS / RSI2 daily
def rsi2(s):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1/2, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/2, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def dip_weights(ticker, entry):
    df = yahoo_fetch.fetch(ticker)
    df = df[(df.index >= "2005-06-01") & (df.index < "2026-12-26")]
    ibs = (df.Close - df.Low) / (df.High - df.Low)
    sig = entry(df, ibs)
    pos, hold, out = 0.0, 0, []
    prev_high = df.High.shift(1)
    for i, d in enumerate(df.index):
        if pos == 0 and bool(sig.iloc[i]):
            pos, hold = 1.0, 0
        elif pos == 1:
            hold += 1
            if df.Close.iloc[i] > prev_high.iloc[i] or hold >= 7:
                pos = 0.0
        out.append(pos)
    return pd.DataFrame({ticker: out}, index=df.index)

w5 = dip_weights("SPY", lambda df, ibs: (df.Close > df.Close.rolling(200).mean()) &
                 ((ibs < 0.25) | (rsi2(df.Close) < 15)))
judge_bt.run("setupalpha-spy-trend-dip", w5, "2026-12-02", frequency="日频",
             cost_override=ib_cost("SPY"))
w6 = dip_weights("SPY", lambda df, ibs: (ibs < 0.20) & (rsi2(df.Close) < 10))
judge_bt.run("setupalpha-spy-deep-dip", w6, "2026-12-02", frequency="日频",
             cost_override=ib_cost("SPY"))

# 7: IBS QQQ hysteresis
df = yahoo_fetch.fetch("QQQ")
df = df[(df.index >= "2005-06-01") & (df.index < "2026-12-26")]
ibs = (df.Close - df.Low) / (df.High - df.Low)
pos, out = 0.0, []
for v in ibs:
    if pos == 0 and v < 0.2: pos = 1.0
    elif pos == 1 and v > 0.8: pos = 0.0
    out.append(pos)
w7 = pd.DataFrame({"QQQ": out}, index=df.index)
judge_bt.run("empirica-ibs-qqq", w7, "2014-01-01", frequency="日频",
             cost_override=ib_cost("QQQ"))
