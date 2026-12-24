"""Batch4 2026-12-24: r896-r907. Rules in PRE_REGISTER_batch4.md."""
import sys, traceback
import numpy as np, pandas as pd
import judge_bt, yahoo_fetch
from backtest_batch3 import closes, month_end_weights, run_maybe_ib, basket_weights, SECTORS

def r896():
    c = closes(["SPY","TLT"])
    w = pd.DataFrame(0.0, index=c.index, columns=["SPY","TLT"])
    months = c.groupby([c.index.year, c.index.month])
    for _, g in months:
        if len(g) < 16: continue
        d15 = g.index[14]
        mtd = g.loc[d15] / g.iloc[0] - 1  # approx MTD from first close of month
        pick = mtd.idxmin()
        # hold from day16 decision (weights set at d15 close) to month-end
        w.loc[d15:g.index[-2], pick] = 1.0
    run_maybe_ib("r896-robot-month-end-flow", w, "2025-01-01", "日频")

def r897():
    df = yahoo_fetch.fetch("SPY", start="2004-01-01")
    df = df[df.index < judge_bt.END]
    rng = df.High - df.Low
    narrow = rng == rng.rolling(7).min()
    cur, rows = 0.0, []
    for i, d in enumerate(df.index):
        if cur == 0 and narrow.iloc[i]: cur = 1.0
        elif cur == 1 and i > 0 and df.Close.iloc[i] > df.High.iloc[i-1]: cur = 0.0
        rows.append(cur)
    w = pd.DataFrame({"SPY": rows}, index=df.index)
    run_maybe_ib("r897-qs-narrow-range-7", w, "2026-12-01", "日频")

EQ15 = ["SPY","QQQ","IWM","DIA","EFA","EEM"] + SECTORS
def r898():
    c = closes(EQ15)
    prox = c / c.rolling(252).max()
    def decide(d):
        s = prox.loc[d]
        if s.isna().any(): return None
        return {t: 1/3 for t in s.nlargest(3).index}
    w = month_end_weights(c, decide)
    run_maybe_ib("r898-quant100-52w-high-top3", w, "2026-12-02", "月频")

def r899():
    c = closes(SECTORS)
    mret = c.resample("M").last().pct_change()
    def decide(d):
        target_month = (d + pd.Timedelta(days=1)).month
        past = mret[(mret.index.month == target_month) & (mret.index < d - pd.Timedelta(days=300))]
        past = past.tail(10)
        if len(past) < 3: return None
        score = past.mean()
        return {t: 1/3 for t in score.nlargest(3).index}
    w = month_end_weights(c, decide)
    run_maybe_ib("r899-quant100-sector-seasonality", w, "2026-12-02", "月频")

def r900():
    df = yahoo_fetch.fetch("SPY", start="2004-01-01")
    df = df[df.index < judge_bt.END]
    rng = df.High - df.Low
    trig = (rng == rng.rolling(7).min()) & (df.Close > df.Close.rolling(200).mean()) & \
           (df.Close > (df.High + df.Low) / 2)
    hold_until, rows = -1, []
    for i in range(len(df)):
        if trig.iloc[i]: hold_until = i + 5
        rows.append(1.0 if i < hold_until else 0.0)
    w = pd.DataFrame({"SPY": rows}, index=df.index)
    run_maybe_ib("r900-quant100-nr7-hold5", w, "2026-12-02", "日频")

def r901():
    c = closes(["DIA","SPY"])
    s = np.log(c.DIA) - np.log(c.SPY)
    z = (s - s.rolling(60).mean()) / s.rolling(60).std()
    cur, rows = 0.0, []
    for v in z:
        if cur == 0 and v > 2: cur = -1.0   # short DIA long SPY
        elif cur == 0 and v < -2: cur = 1.0
        elif cur != 0 and abs(v) < 0.5: cur = 0.0
        rows.append(cur)
    cur_s = pd.Series(rows, index=c.index)
    w = pd.DataFrame({"DIA": 0.5*cur_s, "SPY": -0.5*cur_s})
    run_maybe_ib("r901-quant100-dia-spy-pairs", w, "2026-12-02", "日频")

def r902():
    tickers = ["XLU","XLP","XLV","XLK","XLI","XLB","XLY"]
    c = closes(tickers)
    vix = yahoo_fetch.fetch("^VIX", start="2004-01-01")
    vix = vix[vix.index < judge_bt.END]["Close"].reindex(c.index, method="ffill")
    defensive = {"XLU":1/3,"XLP":1/3,"XLV":1/3}
    cyclical = {"XLK":1/4,"XLI":1/4,"XLB":1/4,"XLY":1/4}
    state, rows = "def", []
    for d in c.index:
        if state == "def" and vix[d] >= 33: state = "cyc"
        elif state == "cyc" and vix[d] <= 12: state = "def"
        rows.append(defensive if state == "def" else cyclical)
    w = pd.DataFrame(rows, index=c.index).fillna(0.0)
    run_maybe_ib("r902-gayed-vix-sector-rotation", w, "2020-12-01", "日频")

def r903():
    c = closes(SECTORS)
    sig = pd.DataFrame(0.0, index=c.index, columns=SECTORS)
    for t in SECTORS:
        p = c[t]; mid = p.rolling(80).mean(); sd = p.rolling(80).std()
        up, dn = mid + 2*sd, mid - 2*sd
        cur, rows = 0.0, []
        for i, d in enumerate(c.index):
            if cur == 0 and i > 0 and p.iloc[i] > up.iloc[i] and p.iloc[i-1] <= up.iloc[i-1]: cur = 1.0
            elif cur == 0 and i > 0 and p.iloc[i] < dn.iloc[i] and p.iloc[i-1] >= dn.iloc[i-1]: cur = -1.0
            elif cur == 1 and p.iloc[i] < mid.iloc[i]: cur = 0.0
            elif cur == -1 and p.iloc[i] > mid.iloc[i]: cur = 0.0
            rows.append(cur)
        sig[t] = rows
    run_maybe_ib("r903-fitschen-aberration-basket", basket_weights(sig), "2013-01-01", "日频")

def r904():
    sig = {}
    for t in SECTORS:
        df = yahoo_fetch.fetch(t, start="2004-01-01")
        df = df[df.index < judge_bt.END]
        tr = pd.concat([df.High-df.Low, (df.High-df.Close.shift()).abs(),
                        (df.Low-df.Close.shift()).abs()], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1/7, adjust=False).mean()
        cur, sic, rows = 0.0, np.nan, []
        for i, d in enumerate(df.index):
            cl = df.Close.iloc[i]
            if cur == 0 and i >= 7:
                cur = 1.0 if cl > df.Close.iloc[i-7] else -1.0
                sic = cl
            elif cur == 1:
                sic = max(sic, cl)
                if cl < sic - 3*atr.iloc[i]: cur, sic = -1.0, cl
            elif cur == -1:
                sic = min(sic, cl)
                if cl > sic + 3*atr.iloc[i]: cur, sic = 1.0, cl
            rows.append(cur)
        sig[t] = pd.Series(rows, index=df.index)
    sig = pd.DataFrame(sig).fillna(0.0)
    run_maybe_ib("r904-wilder-volatility-basket", basket_weights(sig), "1978-01-01", "日频")

def r905():
    c = closes(["SPY"] + SECTORS)
    growth_up = c.SPY > c.SPY.rolling(200).mean()
    pos = c.XLE/2 + c.XLI/6 + c.XLF/6 + c.XLB/6
    neg = (c.XLU + c.XLV + c.XLP) / 3
    ratio = pos / neg
    infl_up = ratio > ratio.rolling(200).median()
    pick = pd.Series(index=c.index, dtype=object)
    pick[growth_up & ~infl_up] = "XLK"
    pick[growth_up & infl_up] = "XLE"
    pick[~growth_up & infl_up] = "XLV"
    pick[~growth_up & ~infl_up] = "XLP"
    w = pd.get_dummies(pick).reindex(columns=["XLK","XLE","XLV","XLP"]).fillna(0.0).astype(float)
    w[c.SPY.rolling(200).mean().isna()] = 0.0
    run_maybe_ib("r905-cssa-growth-inflation-sector", w, "2025-03-20", "日频")

def r906():
    c = closes(["JNK","SHY"])
    on = c.JNK.rolling(3).mean() > c.JNK.rolling(12).mean()
    w = pd.DataFrame({"JNK": on.astype(float), "SHY": (~on).astype(float)})
    w.loc[w.index < c.JNK.first_valid_index()] = 0.0
    run_maybe_ib("r906-empirica-jnk-credit-switch", w, "2026-10-11", "日频", cash=("SHY",))

def r907():
    df = yahoo_fetch.fetch("SPY", start="2004-01-01")
    df = df[df.index < judge_bt.END]
    tr = pd.concat([df.High-df.Low, (df.High-df.Close.shift()).abs(),
                    (df.Low-df.Close.shift()).abs()], axis=1).max(axis=1)
    atr6 = tr.rolling(6).mean()
    ema6 = df.Close.ewm(span=6, adjust=False).mean()
    typ = (df.High + df.Low + df.Close) / 3
    cur, rows = 0.0, []
    for i in range(len(df)):
        if cur == 0 and df.Close.iloc[i] < ema6.iloc[i] - 1.3*atr6.iloc[i]: cur = 1.0
        elif cur == 1 and df.Close.iloc[i] > typ.iloc[i]: cur = 0.0
        rows.append(cur)
    w = pd.DataFrame({"SPY": rows}, index=df.index)
    run_maybe_ib("r907-empirica-keltner-spy", w, "2026-10-11", "日频")

if __name__ == "__main__":
    names = sys.argv[1:] or [f"r{i}" for i in range(896, 908)]
    for n in names:
        try: globals()[n]()
        except Exception:
            print(n, "FAILED"); traceback.print_exc()
