"""Batch7 2026-12-14: C/E candidates r429-r435 daily. PRE_REGISTER_batch7.md."""
import json, os, time, urllib.request
import numpy as np, pandas as pd
from common_bt import *

def fetch_daily(ticker):
    path = os.path.join(WORK, f"yd_{ticker}.csv")
    if os.path.exists(path):
        return pd.read_csv(path, index_col=0, parse_dates=True)
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1=1104537600&period2=1798761600&interval=1d&events=div,splits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    r = data["chart"]["result"][0]
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"],
                       "adj": r["indicators"]["adjclose"][0]["adjclose"]}, index=idx)
    df = df[~df.index.duplicated(keep="last")].sort_index().dropna(subset=["adj"])
    df = df.loc["2005-01-01":"2026-12-11"]
    df.to_csv(path)
    print(ticker, len(df), df.index[0].date(), df.index[-1].date())
    time.sleep(0.3)
    return df

def run_daily(num, strat_by_bps, spy_ret, legs, turnover, meta):
    s = strat_by_bps[5].dropna()
    spy = spy_ret.reindex(s.index)
    ok = spy.notna(); s, spy = s[ok], spy[ok]
    outs = {b: v.reindex(s.index) for b, v in strat_by_bps.items()}
    panel_spy = load_panel(["SPY"])["SPY"]
    bear = bear_mask_daily(panel_spy, s.index)
    out = run_gate(s, spy, freq="D", self_financing=False, turnover_per_year=turnover,
                   strat_by_cost={10: outs[10], 20: outs[20]},
                   has_short=meta.get("has_short", False), bear=bear)
    out = add_bear(out, s, spy, bear)
    print(f"r{num} {meta.get('name')} tier={out['tier']} t={out['full']['t_gate']:.2f} "
          f"ho_alpha={out['holdout']['alpha_annual']*100:.2f}% ho_t={out['holdout']['t_gate']:.2f} "
          f"n={len(s)} legs={legs}")
    meta.update({"id": f"r{num}", "n_days": int(len(s)), "trades_legs": int(legs)})
    write_results(f"results_r{num}.json", out, meta)

def weights_to_strat(weights, rets, rf):
    """weights decision at close t, held t+1. rets daily panel, rf daily series."""
    w = weights.shift(1)
    dw = weights.diff().abs().shift(1)
    dw.iloc[1] = weights.iloc[0].abs()
    gross = (w * rets).sum(axis=1)
    cash_w = 1 - w.sum(axis=1)
    gross = gross + cash_w * rf.reindex(w.index)
    short_w = w.clip(upper=0).sum(axis=1)
    gross = gross + short_w * (0.005 / 252)  # short_w negative: subtract borrow
    cost_unit = dw.sum(axis=1)
    outs = {bps: gross - cost_unit * bps / 10000 for bps in (5, 10, 20)}
    legs = int((dw > 0.01).sum().sum())
    turnover = float(cost_unit.sum() / (len(w) / 252))
    return outs, legs, turnover

def rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def main():
    spy_df = fetch_daily("SPY")
    spy_ret = spy_df["adj"].pct_change()
    rf = rf_series(spy_df.index)
    close = spy_df["adj"]
    start = "2006-01-01"

    # r429 risk control 10%
    r = spy_ret.fillna(0)
    var94 = (r ** 2).ewm(alpha=1 - 0.94, adjust=False).mean()
    var97 = (r ** 2).ewm(alpha=1 - 0.97, adjust=False).mean()
    vol = np.sqrt(np.maximum(var94, var97) * 252)
    K = (0.10 / vol).clip(upper=1.5)
    w = pd.DataFrame({"SPY": K}).loc[start:]
    outs, legs, turn = weights_to_strat(w, pd.DataFrame({"SPY": spy_ret}), rf)
    run_daily(429, outs, spy_ret, legs, turn, {"name": "SPX Daily Risk Control 10%"})

    # Connors state machines
    sma200, sma5 = close.rolling(200).mean(), close.rolling(5).mean()
    def connors(entry, exit_):
        pos = np.zeros(len(close)); state = 0
        e, x = entry.fillna(False).values, exit_.fillna(False).values
        for i in range(len(close)):
            if state == 0 and e[i]: state = 1
            elif state == 1 and x[i]: state = 0
            pos[i] = state
        return pd.DataFrame({"SPY": pos}, index=close.index).loc[start:]
    r4 = rsi(close, 4)
    w = connors((close > sma200) & (r4 < 25), r4 > 55)
    outs, legs, turn = weights_to_strat(w, pd.DataFrame({"SPY": spy_ret}), rf)
    run_daily(430, outs, spy_ret, legs, turn, {"name": "Connors RSI4 25/55"})
    r2 = rsi(close, 2)
    entry = (close > sma200) & (r2 < r2.shift(1)) & (r2.shift(1) < r2.shift(2)) & \
            (r2.shift(2) < r2.shift(3)) & (r2.shift(3) < 60) & (r2 < 10)
    w = connors(entry, r2 > 70)
    outs, legs, turn = weights_to_strat(w, pd.DataFrame({"SPY": spy_ret}), rf)
    run_daily(431, outs, spy_ret, legs, turn, {"name": "Connors R3"})
    ll = (close < close.shift(1)) & (close.shift(1) < close.shift(2)) & (close.shift(2) < close.shift(3))
    hh = (spy_df["high"] < spy_df["high"].shift(1)) & (spy_df["high"].shift(1) < spy_df["high"].shift(2)) & \
         (spy_df["high"].shift(2) < spy_df["high"].shift(3))
    w = connors((close > sma200) & (close < sma5) & ll & hh, close > sma5)
    outs, legs, turn = weights_to_strat(w, pd.DataFrame({"SPY": spy_ret}), rf)
    run_daily(432, outs, spy_ret, legs, turn, {"name": "Connors 3-Day High/Low"})

    # basket
    tickers = ["SPY", "QQQ", "EEM", "EWJ", "GLD", "TLT", "IEF", "USO"]
    dfs = {t: fetch_daily(t) for t in tickers}
    adj = pd.DataFrame({t: dfs[t]["adj"] for t in tickers})
    rets = adj.pct_change()
    rf_b = rf_series(adj.index)

    # r433 EWMAC
    speeds = [(2, 8, 10.6), (4, 16, 7.5), (8, 32, 5.3), (16, 64, 3.75), (32, 128, 2.65), (64, 256, 1.87)]
    W = pd.DataFrame(0.0, index=adj.index, columns=tickers)
    for t in tickers:
        price = adj[t]
        pvol = price.diff().rolling(35).std()
        F = sum(np.clip(scalar * (price.ewm(span=f, adjust=False).mean() -
                                  price.ewm(span=s, adjust=False).mean()) / pvol, -20, 20)
                for f, s, scalar in speeds) / 6
        avol = rets[t].rolling(35).std() * np.sqrt(252)
        W[t] = ((F / 10) * (0.15 / avol) / 8).clip(-0.5, 0.5)
    W = W.loc[start:].fillna(0)
    outs, legs, turn = weights_to_strat(W, rets, rf_b)
    run_daily(433, outs, spy_ret, legs, turn, {"name": "Carver EWMAC basket", "has_short": True})

    # r434 Clenow breakout
    W = pd.DataFrame(0.0, index=adj.index, columns=tickers)
    for t in tickers:
        df = dfs[t].reindex(adj.index)
        c = df["close"]
        ema50, ema100 = c.ewm(span=50, adjust=False).mean(), c.ewm(span=100, adjust=False).mean()
        tr = pd.concat([df["high"] - df["low"], (df["high"] - c.shift()).abs(),
                        (df["low"] - c.shift()).abs()], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1 / 20, adjust=False).mean()
        hi50, lo50 = c.rolling(50).max(), c.rolling(50).min()
        pos = np.zeros(len(c)); state = 0; stop = np.nan; extreme = np.nan
        cv, e50, e100 = c.values, ema50.values, ema100.values
        hiv, lov, atrv = hi50.values, lo50.values, atr.values
        for i in range(len(c)):
            if np.isnan(cv[i]) or np.isnan(atrv[i]):
                pos[i] = 0; continue
            if state == 1:
                extreme = max(extreme, cv[i]); stop = extreme - 3 * atrv[i]
                if cv[i] < stop: state = 0
            elif state == -1:
                extreme = min(extreme, cv[i]); stop = extreme + 3 * atrv[i]
                if cv[i] > stop: state = 0
            if state == 0:
                if e50[i] > e100[i] and cv[i] >= hiv[i]:
                    state = 1; extreme = cv[i]
                elif e50[i] < e100[i] and cv[i] <= lov[i]:
                    state = -1; extreme = cv[i]
            size = min(0.01 / (atrv[i] / cv[i]) / 8, 0.25) if atrv[i] > 0 else 0
            pos[i] = state * size
        W[t] = pos
    W = W.loc[start:].fillna(0)
    outs, legs, turn = weights_to_strat(W, rets, rf_b)
    run_daily(434, outs, spy_ret, legs, turn, {"name": "Clenow breakout basket", "has_short": True})

    # r435 Chan gap fade intraday
    gap = spy_df["open"] / spy_df["close"].shift(1) - 1
    gstd = gap.shift(1).rolling(20).std()
    trig = gap.abs() > gstd
    intraday = spy_df["close"] / spy_df["open"] - 1
    outs = {}
    for bps in (5, 10, 20):
        s = pd.Series(rf.values, index=spy_df.index)
        s[trig] = -np.sign(gap[trig]) * intraday[trig] - 2 * bps / 10000
        outs[bps] = s.loc[start:]
    legs = int(trig.loc[start:].sum())
    run_daily(435, outs, spy_ret, legs, legs / 20.9, {"name": "Chan gap fade", "has_short": True})

if __name__ == "__main__":
    main()
