"""Batch2 backlog r754/r758/r759/r760. See PRE_REGISTER_batch2.md."""
import io, os, zipfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests
import common_bt as cb
from backtest_batch1 import finish, spy_asof, SPY, spy_d

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work")
HDR = {"User-Agent": "Mozilla/5.0"}

def fetch_zip_csv(url):
    r = requests.get(url, headers=HDR, timeout=60)
    if r.status_code != 200: return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    return pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))

def btc_metrics():
    """Daily mean count_long_short_ratio + hourly OI (last in hour), cached."""
    f1 = os.path.join(WORK, "btc_ls_daily.csv"); f2 = os.path.join(WORK, "btc_oi_hourly.csv")
    if os.path.exists(f1) and os.path.exists(f2):
        return (pd.read_csv(f1, index_col=0, parse_dates=True)["ls"],
                pd.read_csv(f2, index_col=0, parse_dates=True)["oi"])
    dates = pd.date_range("2020-09-01", "2026-12-18", freq="D")
    def one(d):
        url = ("https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/"
               "BTCUSDT-metrics-%s.zip" % d.date())
        try:
            df = fetch_zip_csv(url)
            if df is None: return None
            df["create_time"] = pd.to_datetime(df["create_time"])
            ls = df["count_long_short_ratio"].mean()
            oi = df.set_index("create_time")["sum_open_interest"].resample("h").last()
            return d, ls, oi
        except Exception:
            return None
    ls_rows = {}; oi_parts = []
    with ThreadPoolExecutor(max_workers=24) as ex:
        for res in ex.map(one, dates):
            if res:
                ls_rows[res[0]] = res[1]; oi_parts.append(res[2])
    ls = pd.Series(ls_rows).sort_index(); ls.name = "ls"
    oi = pd.concat(oi_parts).sort_index(); oi = oi[~oi.index.duplicated(keep="last")]
    oi.name = "oi"
    ls.to_csv(f1); oi.to_csv(f2)
    print("metrics ls", len(ls), ls.index[0], ls.index[-1], "oi", len(oi))
    return ls, oi

def binance_klines(market, symbol, interval, start, end="2026-12"):
    cache = os.path.join(WORK, "bn_%s_%s_%s.csv" % (market, symbol, interval))
    if os.path.exists(cache):
        return pd.read_csv(cache, index_col=0, parse_dates=True)
    frames = []
    for per in pd.period_range(start, end, freq="M"):
        if market == "spot":
            url = ("https://data.binance.vision/data/spot/monthly/klines/%s/%s/%s-%s-%s.zip"
                   % (symbol, interval, symbol, interval, per))
        else:
            url = ("https://data.binance.vision/data/futures/um/monthly/klines/%s/%s/%s-%s-%s.zip"
                   % (symbol, interval, symbol, interval, per))
        try:
            r = requests.get(url, headers=HDR, timeout=60)
            if r.status_code != 200: continue
            z = zipfile.ZipFile(io.BytesIO(r.content))
            df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
            df = df[pd.to_numeric(df[0], errors="coerce").notna()]
        except Exception:
            df = None
        if df is not None and len(df):
            frames.append(df)
    raw = pd.concat(frames)
    raw.columns = ["t","o","h","l","c","v","ct","qv","n","tb","tq","x"][:len(raw.columns)]
    ts = raw["t"].astype(float); ts = ts.where(ts < 1e15, ts/1000)
    raw.index = pd.to_datetime(ts.values, unit="ms", utc=True).tz_localize(None)
    out = raw[["o","h","l","c","v"]].astype(float)
    out.columns = ["Open","High","Low","Close","Volume"]
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out.to_csv(cache)
    print(symbol, interval, len(out), out.index[0], out.index[-1])
    return out

def btc_funding():
    cache = os.path.join(WORK, "btc_funding.csv")
    if os.path.exists(cache):
        return pd.read_csv(cache, index_col=0, parse_dates=True)["rate"]
    frames = []
    for per in pd.period_range("2020-09", "2026-12", freq="M"):
        url = ("https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/"
               "BTCUSDT-fundingRate-%s.zip" % per)
        try: df = fetch_zip_csv(url)
        except Exception: df = None
        if df is not None and len(df): frames.append(df)
    raw = pd.concat(frames)
    print("funding cols", list(raw.columns), len(raw))
    tcol = [c for c in raw.columns if "time" in c.lower()][0]
    rcol = [c for c in raw.columns if "rate" in c.lower()][0]
    ts = raw[tcol].astype(float); ts = ts.where(ts < 1e15, ts/1000)
    s = pd.Series(raw[rcol].astype(float).values,
                  index=pd.to_datetime(ts.values, unit="ms", utc=True).tz_localize(None))
    s = s[~s.index.duplicated(keep="last")].sort_index(); s.name = "rate"
    s.to_csv(cache)
    return s

# ---------- r754 ----------
def r754():
    ls, _ = btc_metrics()
    btc = binance_klines("spot", "BTCUSDT", "1d", "2020-09")
    close = btc["Close"]
    pct = ls.rolling(365).apply(lambda x: (x[:-1] < x[-1]).mean() if len(x) == 365 else np.nan,
                                raw=True)
    # pct at t uses window t-364..t; shift signal definition: use prior-365 pct computed at t-1
    pos = (pct.shift(1) <= 0.10).astype(float)
    df = pd.DataFrame({"close": close, "pos": pos}).dropna()
    df = df[df.index >= "2021-09-01"]
    ret = df["close"].pct_change()
    held = df["pos"].shift(1)  # decision at close t-1? pos known at t-1 close, held day t
    # pos[t] already from ls up to t-1; held during t should be pos[t]
    held = df["pos"]
    rf = cb.rf_series(df.index)
    dw = held.diff().abs().fillna(held.iloc[0])
    strat = {b: (held * ret + (1-held)*rf - dw*b/10000).dropna() for b in (5,10,20)}
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    legs = int((dw > 0).sum())
    print("r754 in-market", held.mean(), "switch legs", legs)
    meta = {"id": "r754-btc-longshort-ratio-contrarian", "freq": "D",
            "note": "ls pct<=10 long BTC spot else cash; legs=%d" % legs}
    return finish("r754", strat, spy, "D", meta, legs, float(dw.sum()),
                  len(strat[5])/365, bear_close=SPY)

# ---------- r758 ----------
def r758():
    _, oi = btc_metrics()
    k = binance_klines("futures", "BTCUSDT", "1h", "2020-09")
    fund = btc_funding()
    df = k.copy()
    df["oi"] = oi.reindex(df.index, method="ffill")
    df = df.dropna(subset=["oi"])
    df = df[df.index >= "2020-10-01"]
    ema5 = df["Close"].ewm(span=5, adjust=False).mean()
    ema25 = df["Close"].ewm(span=25, adjust=False).mean()
    vol_ma = df["Volume"].shift(1).rolling(168).mean()
    vol_ratio = df["Volume"] / vol_ma
    oi_chg = df["oi"] / df["oi"].shift(3) - 1
    ret = df["Close"].pct_change()
    fund_h = fund.reindex(df.index, method=None).fillna(0.0)
    # funding timestamp is settlement time; charge position held into that hour
    pos = 0.0; trades = 0; turnover = 0.0
    pnl = {b: pd.Series(0.0, index=df.index) for b in (5,10,20)}
    for i in range(1, len(df)):
        # return of hour i earned by pos decided before
        if pos != 0:
            base = pos * ret.iloc[i] - pos * fund_h.iloc[i]
            for b in pnl: pnl[b].iloc[i] += base
            # exit check at close i
            if (pos > 0 and ema5.iloc[i] < ema25.iloc[i]) or (pos < 0 and ema5.iloc[i] > ema25.iloc[i]):
                turnover += abs(pos); trades += 1
                for b in pnl: pnl[b].iloc[i] -= abs(pos)*b/10000
                pos = 0.0
        if pos == 0 and vol_ratio.iloc[i] > 6 and oi_chg.iloc[i] > 0.001:
            direction = 1 if ema5.iloc[i] > ema25.iloc[i] else -1
            pos = direction * min(2.0, vol_ratio.iloc[i]/6)
            turnover += abs(pos); trades += 1
            for b in pnl: pnl[b].iloc[i] -= abs(pos)*b/10000
    daily = {b: s.resample("D").apply(lambda x: float(np.prod(1+x)-1)) for b, s in pnl.items()}
    # idle cash rf approx: add rf * 0.9 (mostly flat) disclosed
    rf = cb.rf_series(daily[5].index)
    strat = {b: s + rf*0.9 for b, s in daily.items()}
    spy = spy_asof(strat[5].index); ok = spy.notna()
    strat = {b: s[ok] for b, s in strat.items()}; spy = spy[ok]
    print("r758 trades", trades, "turnover", turnover)
    meta = {"id": "r758-alphapilot-btc-volume-oi-trend", "freq": "D (hourly decisions)",
            "trades": trades, "note": "vol>6x168h & OI3h>0.1pct, EMA5/25 dir, size min(2,vr/6), funding charged, idle rf approx 90pct"}
    return finish("r758", strat, spy, "D", meta, trades, turnover,
                  len(strat[5])/365, bear_close=SPY, has_short=True)

# ---------- intraday 5m ----------
def load_5m(name):
    df = pd.read_csv(os.path.join(WORK, name), sep="\t")
    df["Date"] = pd.to_datetime(df["Date"])
    return df.set_index("Date").sort_index()

def daily_series_from_trades(trade_ret, all_days):
    """trade_ret: Series indexed by trade date (return that day, full position).
    Other days cash rf."""
    rf = cb.rf_series(all_days)
    strat = {}
    for b in (5, 10, 20):
        s = rf.copy()
        tr = trade_ret.copy()
        s.loc[tr.index] = tr - 2*b/10000 + rf.loc[tr.index]*0  # in market that day approx
        strat[b] = s
    return strat

def r759():
    q = load_5m("qqq-5m.tsv")
    q["date"] = q.index.normalize()
    g = q.groupby("date")
    daily = pd.DataFrame({"open": g["Open"].first(), "close": g["Close"].last(),
                          "high": g["High"].max(), "low": g["Low"].min()})
    # sell price 10:30 = close of 10:25 bar
    sell = q[q.index.strftime("%H:%M") == "10:25"].copy()
    sell.index = sell.index.normalize()
    daily["sell1030"] = sell["Close"]
    delta = daily["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/5, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/5, adjust=False).mean()
    rsi5 = 100 - 100/(1 + gain/loss.replace(0, np.nan))
    tr = pd.concat([daily["high"]-daily["low"],
                    (daily["high"]-daily["close"].shift(1)).abs(),
                    (daily["low"]-daily["close"].shift(1)).abs()], axis=1).max(axis=1)
    atr20 = tr.rolling(20).mean()
    sig = (rsi5.shift(1) > 70) & (daily["open"] < daily["close"].shift(1) - 0.2*atr20.shift(1))
    trades = daily[sig.fillna(False)]
    tret = trades["sell1030"]/trades["open"] - 1
    print("r759 trades", len(tret), "mean", tret.mean())
    strat = daily_series_from_trades(tret.dropna(), daily.index[20:])
    meta = {"id": "r759-qs-nq-gap-rebound-60m", "freq": "intraday->daily",
            "trades": int(len(tret)), "note": "QQQ proxy for NQ, RSI5>70 + gap>=0.2ATR, open->10:30"}
    return finish("r759", strat, spy_d, "D", meta, int(len(tret))*2,
                  float(len(tret)*2), len(strat[5])/252, bear_close=SPY)

def r760():
    s5 = load_5m("spy-5m.tsv")
    s5["date"] = s5.index.normalize(); s5["hm"] = s5.index.strftime("%H:%M")
    rows = []
    for d, day in s5.groupby("date"):
        if len(day) < 50: continue
        last = day[day["hm"] >= "15:00"]
        hi_last = last["High"].max() >= day["High"].max() - 1e-9
        lo_last = last["Low"].min() <= day["Low"].min() + 1e-9
        open_px = day["Open"].iloc[0]
        sell = day[day["hm"] == "11:25"]["Close"]
        if len(sell) == 0: continue
        rows.append((d, hi_last, lo_last, open_px, sell.iloc[0]))
    df = pd.DataFrame(rows, columns=["date","hi_last","lo_last","open","px1130"]).set_index("date")
    sig_long = df["lo_last"].shift(1).fillna(False).astype(bool) & ~df["hi_last"].shift(1).fillna(False).astype(bool)
    sig_short = df["hi_last"].shift(1).fillna(False).astype(bool) & ~df["lo_last"].shift(1).fillna(False).astype(bool)
    tret = pd.Series(dtype=float)
    tret = pd.concat([tret, (df.loc[sig_long.fillna(False), "px1130"]/df.loc[sig_long.fillna(False), "open"]-1)])
    tret = pd.concat([tret, -(df.loc[sig_short.fillna(False), "px1130"]/df.loc[sig_short.fillna(False), "open"]-1)
                       - 0.005*0.5/252])
    tret = tret.sort_index()
    print("r760 trades", len(tret), "long", int(sig_long.sum()), "short", int(sig_short.sum()),
          "mean", tret.mean())
    strat = daily_series_from_trades(tret, df.index)
    meta = {"id": "r760-qs-spy-last-hour-extreme-reversal", "freq": "intraday->daily",
            "trades": int(len(tret)), "note": "yday extreme in last hour -> open->11:30 reversal, both-extreme skip"}
    return finish("r760", strat, spy_d, "D", meta, int(len(tret))*2,
                  float(len(tret)*2), len(strat[5])/252, bear_close=SPY, has_short=True)

if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or ["r759", "r760", "r754", "r758"]):
        globals()[name]()
