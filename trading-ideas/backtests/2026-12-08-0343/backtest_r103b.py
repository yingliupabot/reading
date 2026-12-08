"""r103b Fear & Trend combo (rescue of r103). See PRE_REGISTER_r103b.md.
Also recomputes r103 truncated at 2026-10-31 to check replication vs published."""
import json, os, sys, urllib.request
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import load_panel, run_gate, write_results, WORK

def fetch_dvol_coin(ccy):
    path = os.path.join(WORK, f"dvol_{ccy.lower()}_daily.csv")
    if os.path.exists(path):
        d = pd.read_csv(path, index_col=0, parse_dates=True)
        print(f"dvol {ccy} cache:", d.shape, d.index[0].date(), "->", d.index[-1].date())
        return d
    start_ms = int(pd.Timestamp("2021-03-01", tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp() * 1000)
    rows, cur_end = [], end_ms
    while cur_end > start_ms:
        url = ("https://www.deribit.com/api/v2/public/get_volatility_index_data"
               f"?currency={ccy}&start_timestamp={start_ms}&end_timestamp={cur_end}&resolution=1D")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            payload = json.load(r)
        data = payload["result"]["data"]
        if not data:
            break
        rows.extend(data)
        cur_end = data[0][0] - 86400000
        if len(data) < 1000:
            break
    d = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close"])
    d["date"] = pd.to_datetime(d["ts"], unit="ms", utc=True).dt.tz_convert(None).dt.normalize()
    d = d.drop_duplicates("date").set_index("date").sort_index()[["close"]].rename(columns={"close": "DVOL"})
    d.to_csv(path)
    print(f"dvol {ccy} downloaded:", d.shape, d.index[0].date(), "->", d.index[-1].date())
    return d

def fetch_coin_daily(symbol):
    path = os.path.join(WORK, f"{symbol.lower()}_daily.csv")
    if os.path.exists(path):
        d = pd.read_csv(path, index_col=0, parse_dates=True)
        print(f"{symbol} cache:", d.shape, d.index[0].date(), "->", d.index[-1].date())
        return d
    start_ms = int(pd.Timestamp("2020-06-01", tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp() * 1000)
    rows, cur = [], start_ms
    while cur < end_ms:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=" + symbol +
               f"&interval=1d&startTime={cur}&endTime={end_ms}&limit=1000")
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
    d["close"] = d["c"].astype(float)
    d = d[["close"]]
    d.to_csv(path)
    print(f"{symbol} downloaded:", d.shape, d.index[0].date(), "->", d.index[-1].date())
    return d

def fear_gauge(dvol):
    ma = {w: dvol.rolling(w).mean() for w in (14, 30, 60, 90)}
    return pd.DataFrame({w: (dvol > ma[w]).astype(float) for w in (14, 30, 60, 90)}).mean(axis=1)

def plateau_trend(price):
    ws = (30, 50, 75, 100, 125, 150, 200)
    ma = {w: price.rolling(w).mean() for w in ws}
    return pd.DataFrame({w: (price > ma[w]).astype(float) for w in ws}).mean(axis=1)

def main():
    dvol_btc = fetch_dvol_coin("BTC")["DVOL"]
    dvol_eth = fetch_dvol_coin("ETH")["DVOL"]
    btc = fetch_coin_daily("BTCUSDT")["close"]
    eth = fetch_coin_daily("ETHUSDT")["close"]
    panel = load_panel(["SPY"], "2021-03-01", "2026-12-01", "panel_spy_2021.csv")
    spy = panel["SPY"].dropna()

    # --- r103 replication check truncated at 2026-10-31 ---
    idx = btc.index[(btc.index >= "2021-07-01") & (btc.index <= "2026-10-31")]
    dv = dvol_btc.reindex(idx).ffill()
    fg = fear_gauge(dv).dropna()
    bc = btc.reindex(fg.index)
    br = bc.pct_change()
    w = fg.shift(1)
    sc = spy.reindex(fg.index, method="ffill")
    sr = sc.pct_change()
    valid = (~w.isna()) & (~br.isna()) & (~sr.isna())
    w2, br2, sr2 = w[valid], br[valid], sr[valid]
    dw = w2.diff().fillna(w2.iloc[0])
    strat = w2.values * br2.values - np.abs(dw.values) * 0.0005
    print("r103 truncated 2021-07->2026-10: N=%d cum=%.3f sharpe=%.3f (published $4.72 / 1.01)" % (
        len(strat), float(np.prod(1 + strat) - 1) + 1, float(strat.mean() / strat.std(ddof=1) * np.sqrt(252))))

    # --- r103b full run ---
    idx = btc.index[(btc.index >= "2021-07-01") & (btc.index <= "2026-11-30")]
    fg_b = fear_gauge(dvol_btc.reindex(idx).ffill())
    fg_e = fear_gauge(dvol_eth.reindex(idx).ffill())
    pt_b = plateau_trend(btc.reindex(idx).ffill())
    pt_e = plateau_trend(eth.reindex(idx).ffill())
    wb = 0.5 * fg_b + 0.5 * pt_b
    we = 0.5 * fg_e + 0.5 * pt_e
    W = pd.DataFrame({"btc": wb, "eth": we}).dropna()
    btc_r = btc.reindex(W.index).pct_change()
    eth_r = eth.reindex(W.index).pct_change()
    spy_c = spy.reindex(W.index, method="ffill")
    spy_r = spy_c.pct_change()
    wb1, we1 = W["btc"].shift(1), W["eth"].shift(1)
    valid = (~wb1.isna()) & (~btc_r.isna()) & (~eth_r.isna()) & (~spy_r.isna())
    wb1, we1 = wb1[valid], we1[valid]
    btc_r, eth_r, spy_r = btc_r[valid], eth_r[valid], spy_r[valid]
    dates = list(wb1.index)
    dwb = wb1.diff().fillna(wb1.iloc[0])
    dwe = we1.diff().fillna(we1.iloc[0])
    strat = (0.5 * wb1.values * btc_r.values + 0.5 * we1.values * eth_r.values
             - (0.5 * np.abs(dwb.values) + 0.5 * np.abs(dwe.values)) * 0.0005)
    spy_rr = spy_r.values
    n = len(strat)
    split = int(0.8 * n)
    print(f"r103b N={n} days {dates[0].date()}->{dates[-1].date()} split idx {split} date {dates[split].date()}")
    print(f"avg w_btc {wb1.mean():.3f} w_eth {we1.mean():.3f}, switches btc {int((np.abs(dwb.values)>0).sum())} eth {int((np.abs(dwe.values)>0).sum())}")
    spy_dd = spy / spy.cummax() - 1.0
    bear_spy = (spy_dd <= -0.20)
    bear = bear_spy.reindex(dates, method="ffill").fillna(False).values
    print("bear days:", int(bear.sum()))
    out = run_gate(strat, spy_rr, dates, split, bear_mask=bear)
    out["strategy"] = "r103b Fear & Trend combo (rescue of r103)"
    out["published"] = {"sharpe": 0.89, "bh_sharpe_5050": 0.45, "cum_1_to": 3.42,
                        "bh_cum": 1.63, "max_dd": -0.39, "avg_position": 0.46,
                        "trials_author": "~70 variants", "source": "AlgoEdge Insights 2026-11-14"}
    out["trades"] = {"switches_btc": int((np.abs(dwb.values) > 0).sum()),
                     "switches_eth": int((np.abs(dwe.values) > 0).sum()),
                     "avg_w_btc": float(wb1.mean()), "avg_w_eth": float(we1.mean())}
    write_results("results_r103b.json", out)

if __name__ == "__main__":
    main()
