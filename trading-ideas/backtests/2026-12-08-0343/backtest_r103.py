"""r103 DVOL Fear Gauge (BTC) — download + backtest. See PRE_REGISTER_r103.md."""
import json, os, sys, urllib.request
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import load_panel, bear_mask_from_spy, run_gate, write_results, WORK

START = "2021-03-23"
END = "2026-12-01"
WINDOW_START = pd.Timestamp("2021-07-01")
WINDOW_END = pd.Timestamp("2026-11-30")

def fetch_dvol():
    path = os.path.join(WORK, "dvol_btc_daily.csv")
    if os.path.exists(path):
        d = pd.read_csv(path, index_col=0, parse_dates=True)
        print("dvol cache:", d.shape, d.index[0].date(), "->", d.index[-1].date())
        return d
    # Deribit public API, no key. It returns the most recent <=1000 daily bars
    # ending at end_timestamp, so paginate BACKWARDS from the end.
    start_ms = int(pd.Timestamp("2021-03-01", tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp() * 1000)
    rows = []
    cur_end = end_ms
    while cur_end > start_ms:
        url = ("https://www.deribit.com/api/v2/public/get_volatility_index_data"
               f"?currency=BTC&start_timestamp={start_ms}&end_timestamp={cur_end}&resolution=1D")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = json.load(r)
        data = payload["result"]["data"]
        if not data:
            break
        rows.extend(data)
        print(f"  dvol chunk: {len(data)} rows, {data[0][0]} -> {data[-1][0]}")
        cur_end = data[0][0] - 86400000
        if len(data) < 1000:
            break
    d = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"])
    d["date"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.tz_convert(None).dt.normalize()
    d = d.drop_duplicates("date").set_index("date").sort_index()[["close"]].rename(columns={"close": "DVOL"})
    d.to_csv(path)
    print("dvol downloaded:", d.shape, d.index[0].date(), "->", d.index[-1].date())
    return d

def fetch_btc_daily():
    path = os.path.join(WORK, "btc_daily.csv")
    if os.path.exists(path):
        d = pd.read_csv(path, index_col=0, parse_dates=True)
        print("btc cache:", d.shape, d.index[0].date(), "->", d.index[-1].date())
        return d
    # Binance REST klines via data-api.binance.vision (api.binance.com is 451 here)
    start_ms = int(pd.Timestamp("2021-03-01", tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp() * 1000)
    rows = []
    cur = start_ms
    while cur < end_ms:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1d"
               f"&startTime={cur}&endTime={end_ms}&limit=1000")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
        if not data:
            break
        rows.extend(data)
        cur = data[-1][0] + 86400000
    d = pd.DataFrame(rows, columns=["ts", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb", "tq", "ig"])
    d["date"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.tz_convert(None).dt.normalize()
    d = d.drop_duplicates("date").set_index("date").sort_index()
    d["BTC"] = d["c"].astype(float)
    d = d[["BTC"]]
    d.to_csv(path)
    print("btc downloaded:", d.shape, d.index[0].date(), "->", d.index[-1].date())
    return d

def main():
    dvol = fetch_dvol()
    btc = fetch_btc_daily()
    panel = load_panel(["SPY"], "2021-03-01", "2026-12-01", "panel_spy_2021.csv")
    spy = panel["SPY"].dropna()
    # align on BTC trading days (crypto trades every day; SPY only weekdays)
    idx = btc.index[(btc.index >= WINDOW_START) & (btc.index <= WINDOW_END)]
    dv = dvol["DVOL"].reindex(idx).ffill()
    # FearGauge on day t uses DVOL closes through t
    ma = {w: dv.rolling(w).mean() for w in (14, 30, 60, 90)}
    fg = pd.DataFrame({w: (dv > ma[w]).astype(float) for w in (14, 30, 60, 90)}).mean(axis=1)
    fg = fg.dropna()  # 90-day warmup
    btc_c = btc["BTC"].reindex(fg.index)
    btc_ret = btc_c.pct_change()
    # position set at close t applies to return t+1; align: weight for day t+1 = fg[t]
    w = fg.shift(1)
    # SPY daily returns aligned to the same calendar days (ffill SPY close to crypto days)
    spy_c = spy.reindex(fg.index, method="ffill")
    spy_ret = spy_c.pct_change()
    # returns start at second day of fg index
    valid = (~w.isna()) & (~btc_ret.isna()) & (~spy_ret.isna())
    w, btc_ret, spy_ret = w[valid], btc_ret[valid], spy_ret[valid]
    dates = list(w.index)
    dw = w.diff().fillna(w.iloc[0])  # initial entry counts as a trade
    strat = w.values * btc_ret.values - np.abs(dw.values) * 0.0005
    spy_r = spy_ret.values
    n = len(strat)
    split = int(0.8 * n)
    print(f"N={n} days {dates[0].date()}->{dates[-1].date()} split idx {split} date {dates[split].date()}")
    print(f"avg position {w.mean():.3f}, switches (|dw|>0): {int((np.abs(dw.values) > 0).sum())}, "
          f"total |dw| {np.abs(dw.values).sum():.2f}")
    # bear mask: SPY drawdown >=20% from trailing peak (computed on SPY trading
    # days from 2021-03, then carried forward to crypto calendar days)
    spy_dd = spy / spy.cummax() - 1.0
    bear_spy = (spy_dd <= -0.20)
    bear = bear_spy.reindex(dates, method="ffill").fillna(False).values
    print("bear days:", int(bear.sum()))
    out = run_gate(strat, spy_r, dates, split, bear_mask=bear)
    out["strategy"] = "r103 DVOL Fear Gauge (BTC)"
    out["published"] = {"sharpe": 1.01, "spy_sharpe_hunter": 0.737, "cum_1_to": 4.72,
                        "bh_cum": 2.21, "max_dd": -0.44, "avg_position": 0.39,
                        "trials_author": "~70 variants", "source": "AlgoEdge Insights 2026-11-14"}
    out["trades"] = {"switches": int((np.abs(dw.values) > 0).sum()),
                     "total_abs_weight_change": float(np.abs(dw.values).sum()),
                     "avg_position": float(w.mean())}
    write_results("results_r103.json", out)

if __name__ == "__main__":
    main()
