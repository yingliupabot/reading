"""Batch5 rescues + r789-r798. See PRE_REGISTER_batch5.md."""
import numpy as np, pandas as pd
import common_bt as cb
from backtest_batch1 import finish, panel, ohlc, SPY, spy_d, spy_asof
from backtest_batch3 import wilder_rsi
from backtest_batch2 import btc_metrics, binance_klines, btc_funding, load_5m

def pos_finish(rid, close, held, meta, has_short=False, borrow=True):
    df = pd.DataFrame({"c": close, "held": held}).dropna()
    ret = df["c"].pct_change(); h = df["held"]
    rf = cb.rf_series(df.index); dw = h.diff().abs().fillna(0)
    strat = {}
    for b in (5, 10, 20):
        s = h*ret + (1-h.clip(lower=0))*rf - dw*b/10000
        if borrow and has_short:
            s = s + h.clip(upper=0)*(0.005/252)
        strat[b] = s.dropna()
    meta = dict(meta)
    return finish(rid, strat, spy_d, "D", meta, int((dw>1e-9).sum()),
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY, has_short=has_short)

# rescues
def r774b():
    mv = ohlc("^MOVE", start="2006-01-01")["Close"]
    p = panel(["SPY"], start="2006-01-01")
    df = pd.DataFrame({"spy": p["SPY"], "move": mv}).dropna()
    thresh = df["move"].rolling(756).quantile(0.75)
    ma20 = df["move"].rolling(20).mean()
    state = 1; pos = pd.Series(1.0, index=df.index)
    for i in range(len(df)):
        if np.isnan(thresh.iloc[i]): continue
        if state == 1 and df["move"].iloc[i] > thresh.iloc[i]: state = 0
        elif state == 0 and ma20.iloc[i] < thresh.iloc[i] and ma20.iloc[i-1] >= thresh.iloc[i-1]:
            state = 1
        pos.iloc[i] = state
    held = pos.shift(1).loc["2010-01-01":]
    return pos_finish("r774b", df["spy"].loc[held.index], held,
                      {"id": "r774b-move-exit-reentry-ma20", "freq": "D",
                       "note": "rescue of r774: re-entry on MOVE MA20 cross below q75"})

def r768b():
    df = ohlc("000001.SS", start="2005-01-01")
    df = df[df.index >= "2005-06-01"]
    c, v = df["Close"], df["Volume"]
    sig = (v > v.shift(1)) & (v.shift(1) > v.shift(2)) & (c > c.shift(1)) & \
          (c.shift(1) > c.shift(2)) & (c > c.rolling(200).mean())
    idx = df.index[df.index >= "2006-01-01"]
    w = pd.Series(0.0, index=df.index); events = 0
    for i in np.where(sig.values)[0]:
        if df.index[i] < pd.Timestamp("2006-01-01"): continue
        events += 1
        for k in range(1, 21):
            if i+k < len(df): w.iloc[i+k] = min(1.0, w.iloc[i+k]+0.05)
    ret = c.pct_change(); rf = cb.rf_series(df.index)
    dw = w.diff().abs().fillna(0)
    strat = {b: (w*ret + (1-w)*rf - dw*b/10000).loc[idx].dropna() for b in (5,10,20)}
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    meta = {"id": "r768b-sse-volume-trend-filter", "freq": "D", "events": events,
            "note": "rescue of r768: +SSE>MA200 filter"}
    return finish("r768b", strat, spy, "D", meta, events, float(dw.loc[idx].sum()),
                  len(strat[5])/252, bear_close=SPY)

def r754b():
    ls, _ = btc_metrics()
    btc = binance_klines("spot", "BTCUSDT", "1d", "2020-09")
    close = btc["Close"]
    pct = ls.rolling(365).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    pos = (pct.shift(1) <= 0.20).astype(float)
    df = pd.DataFrame({"close": close, "pos": pos}).dropna()
    df = df[df.index >= "2021-09-01"]
    ret = df["close"].pct_change(); held = df["pos"]
    rf = cb.rf_series(df.index); dw = held.diff().abs().fillna(held.iloc[0])
    strat = {b: (held*ret + (1-held)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    legs = int((dw > 0).sum())
    print("r754b in-market", held.mean(), "legs", legs)
    meta = {"id": "r754b-btc-longshort-ratio-20pct", "freq": "D",
            "note": "rescue of r754: pct<=20pct"}
    return finish("r754b", strat, spy, "D", meta, legs, float(dw.sum()),
                  len(strat[5])/365, bear_close=SPY)

def r758b():
    # same as r758 with size cap 1.0: monkeypatch by copying logic with cap param
    import backtest_batch2 as b2
    src = open(b2.__file__).read()
    # reuse cached data via functions; replicate loop quickly
    _, oi = btc_metrics()
    k = binance_klines("futures", "BTCUSDT", "1h", "2020-09")
    fund = btc_funding()
    df = k.copy(); df["oi"] = oi.reindex(df.index, method="ffill")
    df = df.dropna(subset=["oi"]); df = df[df.index >= "2020-10-01"]
    ema5 = df["Close"].ewm(span=5, adjust=False).mean()
    ema25 = df["Close"].ewm(span=25, adjust=False).mean()
    vol_ratio = df["Volume"] / df["Volume"].shift(1).rolling(168).mean()
    oi_chg = df["oi"]/df["oi"].shift(3) - 1
    ret = df["Close"].pct_change()
    fund_h = fund.reindex(df.index).fillna(0.0)
    pos = 0.0; trades = 0; turnover = 0.0
    pnl = {b: pd.Series(0.0, index=df.index) for b in (5,10,20)}
    for i in range(1, len(df)):
        if pos != 0:
            base = pos*ret.iloc[i] - pos*fund_h.iloc[i]
            for b in pnl: pnl[b].iloc[i] += base
            if (pos > 0 and ema5.iloc[i] < ema25.iloc[i]) or (pos < 0 and ema5.iloc[i] > ema25.iloc[i]):
                turnover += abs(pos); trades += 1
                for b in pnl: pnl[b].iloc[i] -= abs(pos)*b/10000
                pos = 0.0
        if pos == 0 and vol_ratio.iloc[i] > 6 and oi_chg.iloc[i] > 0.001:
            pos = (1 if ema5.iloc[i] > ema25.iloc[i] else -1) * min(1.0, vol_ratio.iloc[i]/6)
            turnover += abs(pos); trades += 1
            for b in pnl: pnl[b].iloc[i] -= abs(pos)*b/10000
    daily = {b: s.resample("D").apply(lambda x: float(np.prod(1+x)-1)) for b, s in pnl.items()}
    rf = cb.rf_series(daily[5].index)
    strat = {b: s + rf*0.9 for b, s in daily.items()}
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    meta = {"id": "r758b-alphapilot-btc-volume-oi-cap1", "freq": "D", "trades": trades,
            "note": "rescue of r758: size cap 1.0"}
    return finish("r758b", strat, spy, "D", meta, trades, turnover,
                  len(strat[5])/365, bear_close=SPY, has_short=True)

# new
SECTORS = ["XLK","XLF","XLE","XLV","XLI","XLP","XLU","XLY","XLB"]

def basket_finish(rid, pnl_by_bps, idx, meta, trades, turnover, has_short=True):
    rf = cb.rf_series(idx)
    strat = {b: s + rf*0.9 for b, s in pnl_by_bps.items()}  # idle cash approx disclosed
    return finish(rid, strat, spy_d, "D", meta, trades, turnover,
                  len(idx)/252, bear_close=SPY, has_short=has_short)

def r789():
    idx = SPY[SPY.index >= "2006-01-01"].index
    pnl = {b: pd.Series(0.0, index=idx) for b in (5,10,20)}
    trades = 0; turnover = 0.0; slot = 1/9
    for t in SECTORS:
        df = ohlc(t, start="2005-01-01").reindex(idx)
        ema = df["Close"].ewm(span=13, adjust=False).mean()
        bull = df["High"] - ema; bear = df["Low"] - ema
        long_sig = (ema > ema.shift(1)) & (bear < 0) & (bear > bear.shift(1))
        short_sig = (ema < ema.shift(1)) & (bull > 0) & (bull < bull.shift(1))
        pos = pd.Series(0.0, index=idx); state = 0
        for i in range(len(idx)):
            if state == 0 and long_sig.iloc[i]: state = 1
            elif state == 0 and short_sig.iloc[i]: state = -1
            elif state == 1 and (short_sig.iloc[i] or ema.iloc[i] < ema.iloc[i-1]): state = 0
            elif state == -1 and (long_sig.iloc[i] or ema.iloc[i] > ema.iloc[i-1]): state = 0
            pos.iloc[i] = state
        held = pos.shift(1).fillna(0) * slot
        ret = df["Close"].pct_change()
        dw = held.diff().abs().fillna(0)
        trades += int((dw > 1e-9).sum()); turnover += float(dw.sum())
        for b in pnl:
            pnl[b] += (held*ret + held.clip(upper=0)*(0.005/252) - dw*b/10000).fillna(0)
    meta = {"id": "r789-elder-ray-basket", "freq": "D", "note": "9 sector slots, idle rf approx 90pct"}
    return basket_finish("r789", pnl, idx, meta, trades, turnover)

def r790():
    idx = SPY[SPY.index >= "2006-01-01"].index
    pnl = {b: pd.Series(0.0, index=idx) for b in (5,10,20)}
    trades = 0; turnover = 0.0; slot = 1/9
    for t in SECTORS:
        df = ohlc(t, start="2005-01-01").reindex(idx)
        ema12 = df["Close"].ewm(span=12, adjust=False).mean()
        ema26 = df["Close"].ewm(span=26, adjust=False).mean()
        tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift(1)).abs(),
                        (df["Low"]-df["Close"].shift(1)).abs()], axis=1).max(axis=1)
        atr26 = tr.ewm(alpha=1/26, adjust=False).mean()
        macdv = (ema12-ema26)/atr26*100
        cross = (macdv > 70) & (macdv.shift(1) <= 70)
        pos = pd.Series(0.0, index=idx); state = 0; entry_px = None; days = 0
        for i in range(len(idx)):
            if state == 0 and cross.iloc[i]:
                state = 1; entry_px = df["Close"].iloc[i]; days = 0
            elif state == 1:
                days += 1
                gain = df["Close"].iloc[i]/entry_px - 1
                if gain >= 0.0285 or (days >= 15 and gain > 0) or days >= 77:
                    state = 0
            pos.iloc[i] = state
        held = pos.shift(1).fillna(0) * slot
        ret = df["Close"].pct_change()
        dw = held.diff().abs().fillna(0)
        trades += int((dw > 1e-9).sum()); turnover += float(dw.sum())
        for b in pnl:
            pnl[b] += (held*ret - dw*b/10000).fillna(0)
    meta = {"id": "r790-macdv-70-77-basket", "freq": "D", "note": "MACD-V cross +70, TP2.85pct/15d-profit/77d exits"}
    return basket_finish("r790", pnl, idx, meta, trades, turnover, has_short=False)

def adx_di(df, n_adx=12, n_di=28):
    up = df["High"].diff(); down = -df["Low"].diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift(1)).abs(),
                    (df["Low"]-df["Close"].shift(1)).abs()], axis=1).max(axis=1)
    def wilder(s, n): return pd.Series(s, index=df.index).ewm(alpha=1/n, adjust=False).mean()
    atr = wilder(tr.values, n_di)
    plus_di = 100*wilder(plus_dm, n_di)/atr
    minus_di = 100*wilder(minus_dm, n_di)/atr
    dx = 100*(plus_di-minus_di).abs()/(plus_di+minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=1/n_adx, adjust=False).mean()
    return adx, plus_di, minus_di

def r791():
    idx = SPY[SPY.index >= "2006-01-01"].index
    pnl = {b: pd.Series(0.0, index=idx) for b in (5,10,20)}
    trades = 0; turnover = 0.0; slot = 1/9
    for t in SECTORS:
        df = ohlc(t, start="2005-01-01").reindex(idx)
        adx, pdi, mdi = adx_di(df)
        for i in range(1, len(idx)):
            d = idx[i]
            if adx.iloc[i-1] > 30 and pdi.iloc[i-1] > mdi.iloc[i-1] and \
               df["Open"].iloc[i] < df["Low"].iloc[i-1] and df["High"].iloc[i] > df["Low"].iloc[i-1]*1.0001:
                fill = max(df["Open"].iloc[i], df["Low"].iloc[i-1]*1.0001)
                r = slot*(df["Close"].iloc[i]/fill - 1); trades += 1; turnover += 2*slot
                for b in pnl: pnl[b].loc[d] += r - 2*slot*b/10000
            elif adx.iloc[i-1] > 30 and mdi.iloc[i-1] > pdi.iloc[i-1] and \
               df["Open"].iloc[i] > df["High"].iloc[i-1] and df["Low"].iloc[i] < df["High"].iloc[i-1]*0.9999:
                fill = min(df["Open"].iloc[i], df["High"].iloc[i-1]*0.9999)
                r = slot*(1 - df["Close"].iloc[i]/fill); trades += 1; turnover += 2*slot
                for b in pnl: pnl[b].loc[d] += r - 2*slot*b/10000 - slot*0.005/252
    meta = {"id": "r791-raschke-adx-gapper-basket", "freq": "D", "trades": trades,
            "note": "ADX12>30 DI28 gap fade stop entry, same-day close exit"}
    return basket_finish("r791", pnl, idx, meta, trades, turnover)

def r792():
    s = ohlc("SPY", start="2005-01-01")
    c = s["Close"]; sma250 = c.rolling(250).mean(); sma5 = c.rolling(5).mean()
    rsi3 = wilder_rsi(c, 3)
    entry = (c < sma250) & (c > sma5) & (rsi3 > 70) & (rsi3.shift(1) <= 70) & (c < sma250*0.98)
    exit_ = (c < sma5) | (c > sma250)
    pos = pd.Series(0.0, index=c.index); state = 0
    for i in range(len(c)):
        if state == 0 and entry.iloc[i]: state = -1
        elif state == -1 and exit_.iloc[i]: state = 0
        pos.iloc[i] = state
    held = pos.shift(1).loc["2006-01-01":]
    print("r792 entries", int(entry.loc["2006-01-01":].sum()))
    return pos_finish("r792", c.loc[held.index], held,
                      {"id": "r792-spy-bear-regime-short", "freq": "D",
                       "note": "bear rally overbought short, next-day approx"}, has_short=True)

def monthly_switch(rid, sig_monthly, asset_close, note):
    """sig_monthly: Series month-end bool for next month; asset_close daily."""
    me = asset_close.resample("M").last()
    rets = me.pct_change()
    held = sig_monthly.shift(1).astype(float)
    df = pd.DataFrame({"ret": rets, "held": held}).dropna()
    df = df.loc["2006-01-01":"2026-11-30"]
    flips = int((df["held"].diff().abs() > 0).sum())
    print(rid, "months", len(df), "flips", flips, "in", df["held"].mean())
    import factors
    loaded = factors.load_factors("M", cache_dir=cb.WORK)
    fac, _ = factors.factors_for_periods([d.date() for d in df.index], loaded)
    rf_m = pd.Series(fac["RF"], index=df.index)
    dw = df["held"].diff().abs().fillna(df["held"].iloc[0])
    strat = {b: df["held"]*df["ret"] + (1-df["held"])*rf_m - dw*b/10000 for b in (5,10,20)}
    meta = {"id": rid, "freq": "M", "flips": flips, "note": note}
    return finish(rid.split("-")[0], strat, spy_d, "M", meta, flips,
                  float(dw.sum()), len(df)/12, bear_close=SPY)

def r793():
    me = SPY.resample("M").last()
    mret = me.pct_change()
    slow = mret.rolling(12).mean(); fast = mret
    sig = (0.5*slow + 0.5*fast) > 0
    return monthly_switch("r793-notfinancial-med-momentum", sig, SPY,
                          "MED alpha=0.5 slow/fast monthly SPY/cash")

def r794():
    p = panel(["GLD", "IEF"], start="2005-01-01")
    me = p.resample("M").last()
    r12 = me.pct_change(12)
    sig = (r12["GLD"] > 0) & (r12["IEF"] > 0)
    return monthly_switch("r794-gold-cross-asset-momentum", sig, p["GLD"],
                          "GLD+IEF 12m both positive -> GLD else cash")

def r795():
    p = panel(["1321.T", "1306.T"], start="2009-01-01").dropna()
    ratio = p["1321.T"]/p["1306.T"]
    sig_nikkei = ratio > ratio.rolling(200).mean()
    held_ticker = sig_nikkei.shift(1)
    ret = pd.Series(np.where(held_ticker, p["1321.T"].pct_change(),
                             p["1306.T"].pct_change()), index=p.index)
    switches = int((held_ticker.diff().abs() > 0).sum())
    print("r795 switches", switches, "days", len(p))
    rf = cb.rf_series(p.index)
    dw = held_ticker.diff().abs().fillna(0)*2
    strat = {b: (ret - dw*b/10000).dropna() for b in (5,10,20)}
    meta = {"id": "r795-nt-ratio-rotation", "freq": "D", "switches": switches,
            "note": "NT ratio>MA200 Nikkei ETF else TOPIX ETF, JPY"}
    return finish("r795", strat, spy_d, "D", meta, switches*2,
                  float(dw.sum()), len(strat[5])/252, bear_close=SPY)

def r797():
    iwm = ohlc("IWM", start="2005-01-01")["Close"]
    weekly = iwm.resample("W-FRI").last().dropna()
    state = 1; hi = lo = weekly.iloc[0]; pos_w = pd.Series(1.0, index=weekly.index)
    flips = 0
    for i in range(1, len(weekly)):
        px = weekly.iloc[i]
        if state == 1:
            hi = max(hi, px)
            if px <= hi*0.96: state = 0; lo = px; flips += 1
        else:
            lo = min(lo, px)
            if px >= lo*1.04: state = 1; hi = px; flips += 1
        pos_w.iloc[i] = state
    held = pos_w.reindex(iwm.index, method="ffill").shift(1).loc["2006-01-01":]
    print("r797 flips", flips)
    return pos_finish("r797", iwm.loc[held.index], held,
                      {"id": "r797-zweig-4pct-iwm", "freq": "D (weekly signal)",
                       "flips": flips, "note": "4pct swing state machine IWM/cash"})

def r798():
    s5 = load_5m("spy-5m.tsv")
    s5["date"] = s5.index.normalize(); s5["hm"] = s5.index.strftime("%H:%M")
    daily_close = s5.groupby("date")["Close"].last()
    rsi3 = wilder_rsi(daily_close, 3)
    tret = {}
    days = list(daily_close.index)
    for i in range(11, len(days)):
        d, pd_ = days[i], days[i-1]
        day = s5[s5["date"] == d]
        if len(day) < 50: continue
        first_hour = day[day["hm"] < "10:30"]
        fh_hi, fh_lo = first_hour["High"].max(), first_hour["Low"].min()
        rest = day[day["hm"] >= "10:30"]
        rsi_y = rsi3.iloc[i-1]
        long_dir = rsi_y == rsi3.iloc[i-11:i].min() and rsi_y < 30
        short_dir = rsi_y == rsi3.iloc[i-11:i].max() and rsi_y > 70
        close_px = day["Close"].iloc[-1]
        if long_dir:
            hit = rest[rest["High"] > fh_hi]
            if len(hit): tret[d] = close_px/fh_hi - 1
        elif short_dir:
            hit = rest[rest["Low"] < fh_lo]
            if len(hit): tret[d] = 1 - close_px/fh_lo
    tret = pd.Series(tret).sort_index()
    print("r798 trades", len(tret), "mean", tret.mean() if len(tret) else None)
    from backtest_batch2 import daily_series_from_trades
    strat = daily_series_from_trades(tret, daily_close.index[11:])
    meta = {"id": "r798-momentum-pinball-spy", "freq": "intraday->daily",
            "trades": int(len(tret)), "note": "RSI3 extreme direction + first-hour range breakout, close exit"}
    return finish("r798", strat, spy_d, "D", meta, int(len(tret))*2,
                  float(len(tret)*2), len(strat[5])/252, bear_close=SPY, has_short=True)

if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or ["r774b","r768b","r754b","r789","r790","r791","r792",
                                  "r793","r794","r795","r797","r798","r758b"]):
        globals()[name]()
