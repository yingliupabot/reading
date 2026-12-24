"""Batch3 2026-12-24: r884-r895. Rules in PRE_REGISTER_batch3.md."""
import os, sys, traceback
import numpy as np, pandas as pd
import judge_bt, yahoo_fetch, gate
HERE = os.path.dirname(os.path.abspath(__file__))
SECTORS = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]

def fred(s):
    df = pd.read_csv(os.path.join(HERE,"_work",f"fred_{s}.csv"), parse_dates=[0])
    return df.set_index(df.columns[0])[s].replace(".", np.nan).astype(float).dropna()

def closes(tickers, start="2004-01-01"):
    out = {}
    for t in tickers:
        df = yahoo_fetch.fetch(t, start=start)
        out[t] = df[df.index < judge_bt.END]["Close"]
    return pd.DataFrame(out)

def month_end_weights(close, decide):
    rows = {}
    idx = close.index
    for d in judge_bt.month_ends(idx):
        d = pd.Timestamp(d)
        r = decide(d)
        if r is not None: rows[d] = r
    return pd.DataFrame(rows).T.fillna(0.0)

def run_maybe_ib(name, w, published, frequency, cash=()):
    res = judge_bt.run(name, w, published, frequency=frequency, cash_like_tickers=cash)
    if res["tier"]["short_line"]:
        tickers = list(w.columns)
        costs = []
        for t in tickers:
            df = yahoo_fetch.fetch(t, start="2004-01-01")
            med = float(df[df.index >= "2006-01-01"]["Close"].median())
            costs.append(gate.ib_cost_bps(med, judge_bt.SPREADS.get(t, 20.0)))
        print(name, "short line -> ib costs", [round(c,2) for c in costs])
        res = judge_bt.run(name, w, published, frequency=frequency, cash_like_tickers=cash,
                           cost_override=costs, extra={"ib_cost_rerun": True})
    return res

def r884():
    tickers = ["LQD","DBC","VTI","ICF"]
    c = closes(tickers + ["SHY"])
    alloc = pd.DataFrame(0.0, index=c.index, columns=tickers)
    for t in tickers:
        p = c[t]
        for n in (60,120,180,252):
            hi = p.rolling(n).quantile(0.75); lo = p.rolling(n).quantile(0.25)
            sig = pd.Series(np.nan, index=c.index)
            sig[(p > hi) & (p.shift(1) <= hi.shift(1))] = 1.0
            sig[(p < lo) & (p.shift(1) >= lo.shift(1))] = -1.0
            alloc[t] += sig.ffill().fillna(0.0)
    alloc /= 4.0
    vol = np.log(c[tickers]).diff().rolling(20).std()
    def decide(d):
        a, v = alloc.loc[d], vol.loc[d]
        if a.isna().any() or v.isna().any() or (v <= 0).any(): return None
        raw = (a / v).abs()
        w = raw / raw.sum() if raw.sum() > 0 else raw * 0
        w[a < 0] = 0.0
        out = {t: float(w[t]) for t in tickers}
        out["SHY"] = 1.0 - sum(out.values())
        return out
    w = month_end_weights(c, decide)
    run_maybe_ib("r884-varadi-percentile-channels", w, "2015-02-09", "月频", cash=("SHY",))

def r885():
    c = closes(["SPY","BIL"])
    macro = {}
    for s in ("RRSFS","INDPRO","HOUST"):
        m = fred(s); macro[s] = m.pct_change(12)
    dgs10, dgs3 = fred("DGS10"), fred("DGS3MO")
    spy, bil = c.SPY, c.BIL
    excess = spy.pct_change() - bil.pct_change()
    def rachev(d):
        x = excess.loc[:d].tail(200).dropna()
        if len(x) < 200: return np.nan
        med = x.median()
        up = x[x > med].mean() - med; dn = med - x[x < med].mean()
        return up / dn if dn > 0 else np.nan
    state = {"long": False}
    def decide(d):
        vals = []
        for s, m in macro.items():
            avail = m[m.index <= d - pd.Timedelta(days=30)].dropna()
            if len(avail) == 0: return None
            vals.append(avail.iloc[-1])
        sma200 = spy.loc[:d].tail(200).mean()
        y10 = dgs10[dgs10.index <= d].iloc[-1]; y3 = dgs3[dgs3.index <= d].iloc[-1]
        if all(v > 0 for v in vals) and state["long"]:
            pass
        elif spy.loc[d] > sma200 and rachev(d) > 1 and y10 > y3:
            state["long"] = True
        else:
            state["long"] = False
        return {"SPY": 1.0, "BIL": 0.0} if state["long"] else {"SPY": 0.0, "BIL": 1.0}
    w = month_end_weights(c, decide)
    w.loc[w.index < c.BIL.first_valid_index()] = 0.0
    run_maybe_ib("r885-trendycmacro", w, "2023-08-18", "月频", cash=("BIL",))

def r886():
    c = closes(["SPY","BIL"]); spy = c.SPY
    vol = np.log(spy).diff().rolling(21).std() * np.sqrt(252)
    def decide(d):
        i = spy.index.get_loc(d)
        if i < 252: return None
        chg = spy.iloc[i]/spy.iloc[i-21]-1 if vol.loc[d] >= 0.17 else spy.iloc[i]/spy.iloc[i-252]-1
        return {"SPY":1.0,"BIL":0.0} if chg > 0 else {"SPY":0.0,"BIL":1.0}
    w = month_end_weights(c, decide)
    run_maybe_ib("r886-trending-fast-slow", w, "2022-05-01", "月频", cash=("BIL",))

def r887():
    c = closes(["SPY","HYG","SHY"])
    sma = c.SPY.rolling(20).mean()
    w = pd.DataFrame({"HYG": (c.SPY > sma).astype(float), "SHY": (c.SPY <= sma).astype(float)})
    w.loc[w.index < c.HYG.first_valid_index()] = 0.0
    run_maybe_ib("r887-si-high-yield-timing", w, "2014-11-10", "日频", cash=("SHY",))

def r888():
    c = closes(["SPY","TLT","GLD"])
    idx = c.index
    curve = (fred("DGS10") - fred("DGS2")).reindex(idx, method="ffill")
    real = fred("DFII20").reindex(idx, method="ffill")
    bei = fred("T10YIE").reindex(idx, method="ffill")
    sig = pd.DataFrame({"SPY": curve, "TLT": real, "GLD": bei - curve})
    sig = sig.rolling(5).mean().shift(3)
    pick = sig.idxmax(axis=1)
    w = pd.get_dummies(pick).reindex(columns=["SPY","TLT","GLD"]).fillna(0.0).astype(float)
    w[sig.isna().any(axis=1)] = 0.0
    run_maybe_ib("r888-yield-based-rotation", w, "2020-01-01", "日频")

def mom13612(c, t, d):
    i = c.index.get_loc(d)
    if i < 252: return np.nan
    r = lambda n: c[t].iloc[i]/c[t].iloc[i-n]-1
    return 12*r(21) + 4*r(63) + 2*r(126) + r(252)

def r889():
    tickers = ["SPY","BND","VWO","SHV","IEF","UST"]
    c = closes(tickers)
    def decide(d):
        can = [mom13612(c,t,d) for t in ("BND","VWO")]
        if any(np.isnan(can)): return None
        if all(x > 0 for x in can):
            return {"SPY":1.0}
        scores = {t: mom13612(c,t,d) for t in ("SHV","IEF","UST")}
        if any(np.isnan(list(scores.values()))): return None
        return {max(scores, key=scores.get): 1.0}
    w = month_end_weights(c, decide)
    for t in ["SPY","SHV","IEF","UST"]:
        if t not in w: w[t] = 0.0
    run_maybe_ib("r889-keller-trend-steroids", w[["SPY","SHV","IEF","UST"]], "2018-12-07", "月频", cash=("SHV",))

def r890():
    tickers = ["IWB","IEV","EWJ","EPP","IEF","SHY","GLD"]
    c = closes(tickers)
    def decide(d):
        i = c.index.get_loc(d)
        if i < 126: return None
        ret = c.iloc[i]/c.iloc[i-126]-1
        if ret.isna().any(): return None
        top = ret.nlargest(2).index
        return {t: 0.5 for t in top}
    w = month_end_weights(c, decide)
    run_maybe_ib("r890-antonacci-regional-top2", w, "2011-05-10", "月频", cash=("SHY",))

def basket_weights(signals):
    """signals: DataFrame date x sector in {-1,0,1}; each sleeve 1/9."""
    return signals / len(signals.columns)

def r891():
    c = closes(SECTORS)
    sig = pd.DataFrame(0.0, index=c.index, columns=SECTORS)
    for t in SECTORS:
        p = c[t]; sma200 = p.rolling(200).mean()
        mid = p.rolling(5).mean(); sd = p.rolling(5).std()
        pctb = (p - (mid - sd)) / (2*sd)
        cur, rows = 0.0, []
        low3 = (pctb < 0.2).rolling(3).sum() == 3
        high3 = (pctb > 0.8).rolling(3).sum() == 3
        for d in c.index:
            if cur == 0 and p[d] > sma200[d] and low3[d]: cur = 1.0
            elif cur == 0 and p[d] < sma200[d] and high3[d]: cur = -1.0
            elif cur == 1 and pctb[d] > 0.8: cur = 0.0
            elif cur == -1 and pctb[d] < 0.2: cur = 0.0
            rows.append(cur)
        sig[t] = rows
    run_maybe_ib("r891-connors-percentb-basket", basket_weights(sig), "2009-01-01", "日频")

def r892():
    c = closes(SECTORS)
    sig = pd.DataFrame(0.0, index=c.index, columns=SECTORS)
    for t in SECTORS:
        p = c[t]; sma200 = p.rolling(200).mean(); sma5 = p.rolling(5).mean()
        down = (p < p.shift(1)).rolling(5).sum() >= 4
        up = (p > p.shift(1)).rolling(5).sum() >= 4
        cur, rows = 0.0, []
        for d in c.index:
            if cur == 0 and p[d] > sma200[d] and p[d] < sma5[d] and down[d]: cur = 1.0
            elif cur == 0 and p[d] < sma200[d] and p[d] > sma5[d] and up[d]: cur = -1.0
            elif cur == 1 and p[d] > sma5[d]: cur = 0.0
            elif cur == -1 and p[d] < sma5[d]: cur = 0.0
            rows.append(cur)
        sig[t] = rows
    run_maybe_ib("r892-connors-multiple-days-basket", basket_weights(sig), "2009-01-01", "日频")

def r893():
    dfs = {t: yahoo_fetch.fetch(t, start="2004-01-01") for t in SECTORS}
    sig = {}
    for t, df in dfs.items():
        df = df[df.index < judge_bt.END]
        price = (df.High + df.Low) / 2
        smooth = (price + 2*price.shift(1) + 2*price.shift(2) + price.shift(3)) / 6
        alpha = 0.07
        cycle = np.zeros(len(df)); signal = np.zeros(len(df))
        sm = smooth.values; cl = df.Close.values
        cur, entry_i, entry_p, rows = 0.0, -99, 0.0, []
        for i in range(len(df)):
            if i < 10 or not np.isfinite(sm[i]):
                rows.append(0.0); continue
            if i < 7:
                cycle[i] = (sm[i] - 2*sm[i-1] + sm[i-2]) / 4 if i >= 2 else 0.0
            else:
                cycle[i] = ((1-0.5*alpha)**2 * (sm[i]-2*sm[i-1]+sm[i-2])
                            + 2*(1-alpha)*cycle[i-1] - (1-alpha)**2*cycle[i-2])
            signal[i] = 0.1*cycle[i] + 0.9*(signal[i-1] if i else 0.0)
            if i >= 10:
                if signal[i] < signal[i-1] and cur != 1:
                    cur, entry_i, entry_p = 1.0, i, cl[i]
                elif signal[i] > signal[i-1] and cur != -1:
                    cur, entry_i, entry_p = -1.0, i, cl[i]
                elif cur != 0 and i - entry_i > 8 and cur*(cl[i]-entry_p) < 0:
                    cur = 0.0
            rows.append(cur)
        sig[t] = pd.Series(rows, index=df.index)
    sig = pd.DataFrame(sig).fillna(0.0)
    run_maybe_ib("r893-ehlers-cyber-cycle-basket", basket_weights(sig), "2004-01-01", "日频")

def r894():
    c = closes(["SPY","BIL"], start="1989-01-01")
    oil_m = fred("DCOILWTICO").resample("M").mean()
    gspc = yahoo_fetch.fetch("^GSPC", start="1989-01-01")
    spy_m = gspc[gspc.index < judge_bt.END]["Close"].resample("M").last()
    oil_chg = oil_m.pct_change()
    spy_ret = spy_m.pct_change()
    rf_daily, _src, _filled = judge_bt.rf_series(c.index)
    rf_m = rf_daily.resample("M").sum()
    rows = {}
    # expanding regression: y_t on x_{t-1}; at month-end m predict m+1 using x_m
    for m in spy_m.index:
        if m < pd.Timestamp("2005-12-31"): continue
        y = spy_ret.loc["1990-01-01":m]
        x = oil_chg.shift(1).loc[y.index]
        df = pd.DataFrame({"y": y, "x": x}).dropna()
        if len(df) < 120 or pd.isna(oil_chg.get(m, np.nan)): continue
        X = np.column_stack([np.ones(len(df)), df.x.values])
        beta, *_ = np.linalg.lstsq(X, df.y.values, rcond=None)
        pred = beta[0] + beta[1] * oil_chg.loc[m]
        # decision date = last trading day of month m
        d = c.index[c.index <= m][-1]
        hurdle = rf_m.loc[:m].iloc[-1] if len(rf_m.loc[:m]) else 0.0
        rows[d] = {"SPY":1.0,"BIL":0.0} if pred > hurdle else {"SPY":0.0,"BIL":1.0}
    w = pd.DataFrame(rows).T
    w.loc[w.index < c.BIL.first_valid_index()] = 0.0
    run_maybe_ib("r894-driesprong-oil-timing", w, "2008-08-01", "月频", cash=("BIL",))

def r895():
    c = closes(["SPY","SVXY","VXX"], start="2010-01-01")
    vix = yahoo_fetch.fetch("^VIX", start="2010-01-01")
    vix = vix[vix.index < judge_bt.END]["Close"].reindex(c.index, method="ffill")
    hv10 = np.log(c.SPY).diff().rolling(10).std() * np.sqrt(252) * 100
    sig = (vix - hv10).rolling(5).mean()
    w = pd.DataFrame({"SVXY": (sig > 0).astype(float), "VXX": (sig <= 0).astype(float)})
    w[sig.isna()] = 0.0
    w.loc[w.index < c.VXX.first_valid_index()] = 0.0
    run_maybe_ib("r895-cooper-vrp-switch", w, "2013-04-01", "日频")

if __name__ == "__main__":
    names = sys.argv[1:] or ["r884","r885","r886","r887","r888","r889","r890","r891","r892","r893","r894","r895"]
    for n in names:
        try:
            globals()[n]()
        except Exception:
            print(n, "FAILED"); traceback.print_exc()
