"""Batch3 r769-r778. See PRE_REGISTER_batch3.md."""
import io, os, zipfile
import numpy as np, pandas as pd, requests
import common_bt as cb
from backtest_batch1 import finish, panel, ohlc, SPY, spy_d, simulate

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work")

def expiry_event(rid, long_t, start):
    p = panel([long_t, "USO", "SPY"], start=start).dropna(subset=[long_t, "USO"])
    idx = p.index
    # D dates: for each delivery month, 25th of prior month -> back to business day -> minus 2 more business days (3rd business day counting?)
    # Frozen: 25th, if weekend roll back to Friday, then D = that day minus 2 business days.
    ds = []
    for per in pd.period_range(p.index[0], p.index[-1], freq="M"):
        d25 = (per - 1).to_timestamp() + pd.Timedelta(days=24)
        while d25.weekday() >= 5: d25 -= pd.Timedelta(days=1)
        d = d25 - pd.offsets.BDay(2)
        ds.append(d)
    ret_l = p[long_t].pct_change(); ret_s = p["USO"].pct_change()
    rf = cb.rf_series(idx)
    w_l = pd.Series(0.0, index=idx); events = 0
    for d in ds:
        pos = idx.searchsorted(d)
        # D must be trading day <= d within 4 days; hold D close -> D+1 close
        cand = [i for i in range(max(0, pos-4), min(len(idx), pos+1)) if idx[i] <= d]
        if not cand: continue
        i = cand[-1]
        if i + 1 < len(idx):
            w_l.iloc[i+1] = 1.0; events += 1
    dw = w_l.diff().abs().fillna(0)
    strat = {}
    for b in (5, 10, 20):
        # long 100 + short 100 on event day; cash 0 that day (1-long=0), else rf
        s = w_l*(ret_l - ret_s) + (1-w_l)*rf - w_l*0.005/252 - dw*2*b/10000
        strat[b] = s.dropna()
    meta = {"id": rid, "freq": "D", "events": events, "trials": 8,
            "note": "WTI expiry D close long %s short USO, D+1 close flat" % long_t}
    return finish(rid.split("-")[0], strat, spy_d, "D", meta, events*4,
                  float(dw.sum()*2), len(strat[5])/252, bear_close=SPY, has_short=True)

def r769(): return expiry_event("r769-wti-expiry-bno-uso", "BNO", "2010-01-01")
def r770(): return expiry_event("r770-wti-expiry-uga-uso", "UGA", "2008-01-01")

def kf_industry(n=49, freq="monthly"):
    cache = os.path.join(WORK, "kf%d_%s.csv" % (n, freq))
    if os.path.exists(cache):
        return pd.read_csv(cache, index_col=0, parse_dates=True)
    if freq == "monthly":
        url = ("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
               "%d_Industry_Portfolios_CSV.zip" % n)
    else:
        url = ("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
               "%d_Industry_Portfolios_Daily_CSV.zip" % n)
    r = requests.get(url, timeout=120); r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    txt = z.read(z.namelist()[0]).decode("latin-1")
    lines = txt.splitlines()
    # find first section: header line starting with comma, then date rows
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith(",") and "Agric" in ln or ln.startswith(",Agric"):
            start = i; break
    if start is None:
        for i, ln in enumerate(lines):
            if ln.startswith(","):
                start = i; break
    header = [h.strip() for h in lines[start].split(",")[1:]]
    rows = []
    for ln in lines[start+1:]:
        parts = ln.split(",")
        if len(parts) < len(header)+1: break
        d = parts[0].strip()
        if not d.isdigit(): break
        vals = []
        for v in parts[1:len(header)+1]:
            try: vals.append(float(v))
            except Exception: vals.append(np.nan)
        rows.append((d, vals))
    if freq == "monthly":
        idx = pd.to_datetime([r[0] for r in rows], format="%Y%m") + pd.offsets.MonthEnd(0)
    else:
        idx = pd.to_datetime([r[0] for r in rows], format="%Y%m%d")
    df = pd.DataFrame([r[1] for r in rows], index=idx, columns=header) / 100.0
    df = df.replace([-99.99, -999], np.nan)
    df.to_csv(cache)
    print("KF", n, freq, df.shape, df.index[0], df.index[-1], list(df.columns)[:5])
    return df

def monthly_from_returns(rid, ret_df_weights, meta, has_short=False):
    """ret_df_weights: (monthly returns DataFrame, weights DataFrame decision month-end)"""
    rets, w = ret_df_weights
    # strat month m uses weights decided end of m-1
    held = w.shift(1)
    gross = (held * rets).sum(axis=1)
    dw = held.diff().abs().sum(axis=1).fillna(held.abs().sum(axis=1).iloc[0])
    # cash leg: max(0,1-long) earns monthly rf approx from factors via gate rf? add here
    loaded = __import__("factors").load_factors("M", cache_dir=WORK)
    fac, _ = __import__("factors").factors_for_periods(
        [d.date() for d in rets.index], loaded)
    rf_m = pd.Series(fac["RF"], index=rets.index)
    long_exp = held.clip(lower=0).sum(axis=1)
    cash = (1 - long_exp).clip(lower=0)
    short_exp = -held.clip(upper=0).sum(axis=1)
    strat = {}
    for b in (5, 10, 20):
        s = gross + cash*rf_m - short_exp*0.005/12 - dw*b/10000
        strat[b] = s
    # convert index to Period for gate monthly
    strat = {b: pd.Series(s.values, index=s.index) for b, s in strat.items()}  # month-end stamps; finish aggregates
    legs = int((held.diff().abs() > 1e-9).sum().sum())
    return finish(rid, strat, spy_d, "M", meta, legs, float(dw.sum()),
                  len(strat[5])/12, bear_close=SPY, has_short=has_short)

def r771():
    ind = kf_industry(49, "monthly")
    ind = ind.loc["2001-01-01":"2026-10-31"]
    cum60 = (1+ind).rolling(60).apply(np.prod, raw=True) - 1
    w = pd.DataFrame(0.0, index=ind.index, columns=ind.columns)
    for d in ind.index:
        s = cum60.loc[d].dropna()
        if len(s) < 40: continue
        w.loc[d, s.nsmallest(10).index] = 0.1
        w.loc[d, s.nlargest(10).index] = -0.1
    rets = ind.loc["2006-01-01":]; w = w.loc["2005-12-01":]
    w = w.reindex(rets.index, method=None).fillna(0)
    # decision Dec-2005 for Jan-2006: shift handled by aligning w index to rets and shifting in helper;
    # set w at 2006-01 row = decision 2005-12
    dec = cum60.loc["2005-12-31"].dropna() if "2005-12-31" in cum60.index.strftime("%Y-%m-%d") else None
    meta = {"id": "r771-kf49-industry-lt-reversal", "freq": "M",
            "note": "60m formation long bottom10 short top10 KF49 VW, paper portfolio"}
    return monthly_from_returns("r771", (rets, w), meta, has_short=True)

def r772():
    ind = kf_industry(49, "monthly")
    cols = [c for c in ind.columns if c.strip() in ("Beer", "Smoke")]
    print("sin cols", cols)
    rets = ind.loc["2006-01-01":"2026-10-31"]
    w = pd.DataFrame(0.0, index=rets.index, columns=ind.columns)
    for c in cols: w[c] = 0.5
    meta = {"id": "r772-sin-industry-beer-smoke", "freq": "M",
            "note": "Beer+Smoke 50/50 monthly rebalance KF49"}
    return monthly_from_returns("r772", (rets, w), meta)

def r773():
    ticks = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
    p = panel(ticks + ["SPY"], start="2005-01-01").dropna()
    rets = p[ticks].pct_change()
    def avg_corr(window):
        # rolling pairwise corr mean via rolling corr matrices (slow but ok monthly? daily 5200)
        out = pd.Series(np.nan, index=rets.index)
        vals = rets.values
        for i in range(window, len(rets)):
            seg = vals[i-window+1:i+1]
            c = np.corrcoef(seg, rowvar=False)
            iu = np.triu_indices(len(ticks), 1)
            out.iloc[i] = np.nanmean(c[iu])
        return out
    c20 = avg_corr(20); c60 = avg_corr(60)
    stress = (c20 > 1.15*c60)
    pos = (stress.shift(1).fillna(True) == False).astype(float)
    df = pd.DataFrame({"spy": p["SPY"], "pos": pos}).loc["2006-01-01":].dropna()
    ret = df["spy"].pct_change(); held = df["pos"]
    rf = cb.rf_series(df.index); dw = held.diff().abs().fillna(0)
    strat = {b: (held*ret + (1-held)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    meta = {"id": "r773-sector-correlation-acceleration", "freq": "D", "trials": 26,
            "note": "corr20>1.15corr60 next day cash else SPY; stress share %.3f" % stress.mean()}
    return finish("r773", strat, spy_d, "D", meta, int((dw>0).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def r774():
    mv = ohlc("^MOVE", start="2006-01-01")["Close"]
    p = panel(["SPY"], start="2006-01-01")
    df = pd.DataFrame({"spy": p["SPY"], "move": mv}).dropna()
    thresh = df["move"].rolling(756).quantile(0.75)
    pos = (df["move"] <= thresh).astype(float).shift(1)
    df["pos"] = pos
    df = df.dropna()
    ret = df["spy"].pct_change(); held = df["pos"]
    rf = cb.rf_series(df.index); dw = held.diff().abs().fillna(0)
    strat = {b: (held*ret + (1-held)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    meta = {"id": "r774-move-high-exit-spy", "freq": "D",
            "note": "MOVE>756d q75 next day cash; in-market %.3f" % held.mean()}
    return finish("r774", strat, spy_d, "D", meta, int((dw>0).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def r775():
    ind = kf_industry(48, "daily")
    ind = ind.loc["2005-01-01":"2026-12-18"].fillna(0)
    price = (1+ind).cumprod() * 100
    ema20 = price.ewm(span=20, adjust=False).mean()
    ema40 = price.ewm(span=40, adjust=False).mean()
    adp20 = price.diff().abs().rolling(20).mean()
    adp40 = price.diff().abs().rolling(40).mean()
    upper = np.minimum(price.rolling(20).max(), ema20 + 2.8*adp20)
    lower = np.maximum(price.rolling(40).min(), ema40 - 2.8*adp40)
    vol14 = ind.rolling(14).std()
    cols = list(ind.columns)
    pos = pd.DataFrame(0.0, index=ind.index, columns=cols)
    state = pd.Series(0.0, index=cols); stop = pd.Series(np.nan, index=cols)
    for i in range(41, len(ind)):
        d = ind.index[i]
        # exits/entries based on yesterday bands vs yesterday close, effective today
        pc = price.iloc[i-1]
        enter = (state == 0) & (pc >= upper.iloc[i-2])
        state[enter] = 1; stop[enter] = lower.iloc[i-2][enter]
        # update trailing stop
        upd = (state == 1)
        stop[upd] = np.maximum(stop[upd], lower.iloc[i-2][upd])
        exit_ = (state == 1) & (pc < stop)
        state[exit_] = 0; stop[exit_] = np.nan
        w = state * (0.015/48) / vol14.iloc[i-1].replace(0, np.nan)
        w = w.fillna(0)
        if w.sum() > 2: w = w * 2/w.sum()
        pos.iloc[i] = w
    pos = pos.loc["2006-01-01":]; rets = ind.loc[pos.index]
    gross = (pos * rets).sum(axis=1)
    dw = pos.diff().abs().sum(axis=1).fillna(0)
    rf = cb.rf_series(pos.index)
    cash = 1 - pos.sum(axis=1)
    strat = {b: (gross + cash*rf - dw*b/10000).dropna() for b in (5,10,20)}
    legs = int((pos.diff().abs() > 1e-9).sum().sum())
    meta = {"id": "r775-concretum-industry-trends-kf48", "freq": "D",
            "note": "Donchian/Keltner dual channel, vol sizing cap200pct, paper portfolio; avg gross %.2f" % pos.sum(axis=1).mean()}
    return finish("r775", strat, spy_d, "D", meta, legs, float(dw.sum()),
                  len(strat[5])/252, bear_close=SPY)

def r776():
    q = ohlc("QQQ", start="2005-01-01")["Close"]
    pos = sum((q > q.rolling(n).mean()).astype(float) for n in (50,150,200)) / 3
    df = pd.DataFrame({"q": q, "pos": pos.shift(1)}).loc["2006-01-01":].dropna()
    ret = df["q"].pct_change(); held = df["pos"]
    rf = cb.rf_series(df.index); dw = held.diff().abs().fillna(0)
    strat = {b: (held*ret + (1-held)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    meta = {"id": "r776-alphapilot-qqq-trend-score", "freq": "D",
            "note": "50/150/200 MA score /3 position"}
    return finish("r776", strat, spy_d, "D", meta, int((dw>1e-9).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def dip_strategy(rid, ticker, entry_sig, exit_sig, meta):
    df0 = ohlc(ticker, start="2005-01-01")
    pos = pd.Series(0.0, index=df0.index); state = 0
    for i in range(len(df0)):
        if state == 0 and entry_sig.iloc[i]: state = 1
        elif state == 1 and exit_sig.iloc[i]: state = 0
        pos.iloc[i] = state
    # position decided at close i, held i+1
    held = pos.shift(1)
    df = pd.DataFrame({"c": df0["Close"], "held": held}).loc["2006-01-01":].dropna()
    ret = df["c"].pct_change(); h = df["held"]
    rf = cb.rf_series(df.index); dw = h.diff().abs().fillna(0)
    strat = {b: (h*ret + (1-h)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    trades = int((dw > 0).sum()//2)
    meta = dict(meta); meta["trades"] = trades
    return finish(rid, strat, spy_d, "D", meta, int((dw>0).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def wilder_rsi(close, n):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + gain/loss.replace(0, np.nan))

def r777():
    s = ohlc("SPY", start="2005-01-01")
    rsi3 = wilder_rsi(s["Close"], 3)
    entry = rsi3 < 20
    exit_ = s["Close"] > s["High"].shift(1)
    return dip_strategy("r777", "SPY", entry.fillna(False), exit_.fillna(False),
                        {"id": "r777-qs-spy-rsi3-dip", "freq": "D",
                         "note": "RSI3<20 buy close, close>yday high sell"})

def r778():
    s = ohlc("SPY", start="2005-01-01")
    band = s["High"].rolling(10).max() - 2.5*(s["High"]-s["Low"]).rolling(25).mean()
    ibs = (s["Close"]-s["Low"])/(s["High"]-s["Low"]).replace(0, np.nan)
    entry = (s["Close"] < band) & (ibs < 0.3)
    exit_ = s["Close"] > s["High"].shift(1)
    return dip_strategy("r778", "SPY", entry.fillna(False), exit_.fillna(False),
                        {"id": "r778-qs-spy-swing-band-ibs", "freq": "D",
                         "note": "close<10dHigh-2.5*25dRange & IBS<0.3 buy, close>yday high sell"})

if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or ["r769","r770","r771","r772","r774","r776","r777","r778","r773","r775"]):
        globals()[name]()
