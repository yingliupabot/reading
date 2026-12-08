# AlgoCrowding probe — fixed loader (v2): robust ts parsing + threaded downloads.
# Bug in v1: some monthly 1h file carries microsecond timestamps (1.7e15), which
# overflowed pd.to_datetime(unit='ms'). Fix: parse ts as int64, normalize by
# magnitude (ms if 1e12..1e13, us if 1e15..1e16), drop out-of-range rows.
# Also: 2026-11 monthly files 404 (month incomplete) — skipped, window ends 2026-10-31.
import os, io, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_work", "algocrowd")
os.makedirs(WORK, exist_ok=True)
COINS = ["BTCUSDT","ETHUSDT","BNBUSDT","XRPUSDT","DOGEUSDT","ADAUSDT","LTCUSDT",
         "BCHUSDT","LINKUSDT","DOTUSDT","UNIUSDT","XLMUSDT","TRXUSDT","ETCUSDT",
         "ATOMUSDT","SOLUSDT"]
START = pd.Timestamp("2021-01-01", tz="UTC")
END = pd.Timestamp("2026-10-31 23:00", tz="UTC")

def fetch_one(args):
    symbol, p = args
    url = (f"https://data.binance.vision/data/spot/monthly/klines/{symbol}/1h/"
           f"{symbol}-1h-{p.year}-{p.month:02d}.zip")
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
        return df
    except Exception as e:
        print(f"  {symbol} {p}: FAIL {type(e).__name__}", flush=True)
        return None

def load_coin(symbol):
    cache = os.path.join(WORK, f"{symbol}_1h.parquet")
    if os.path.exists(cache):
        d = pd.read_parquet(cache)
        print(f"{symbol}: cache {len(d)} bars", flush=True)
        return d
    months = list(pd.period_range(START.to_period("M"), END.to_period("M"), freq="M"))
    with ThreadPoolExecutor(max_workers=8) as ex:
        parts = list(ex.map(fetch_one, [(symbol, p) for p in months]))
    parts = [p for p in parts if p is not None]
    df = pd.concat(parts, ignore_index=True)
    ts = df[0].astype(np.int64)
    # normalize: ms (1e12) vs us (1e15)
    us = (ts >= 10**15) & (ts < 10**16)
    ms = (ts >= 10**12) & (ts < 10**13)
    print(f"{symbol}: rows {len(df)} us-rows {int(us.sum())} ms-rows {int(ms.sum())} "
          f"other {int((~us & ~ms).sum())}", flush=True)
    ts = ts.where(ms, ts // 1000)  # us -> ms
    ts = ts.where(ms | us, np.nan)
    d = pd.DataFrame({"ts": pd.to_datetime(ts, unit="ms", utc=True),
                      "close": df[4].astype(float),
                      "vol": df[5].astype(float),
                      "taker_buy": df[9].astype(float)})
    d = d.dropna(subset=["ts"])
    d = d[(d["ts"] >= START) & (d["ts"] <= END)].drop_duplicates("ts").sort_values("ts")
    d.to_parquet(cache)
    print(f"  {symbol}: {len(d)} bars {d['ts'].min()} -> {d['ts'].max()}", flush=True)
    return d

def main():
    frames = {}
    for s in COINS:
        d = load_coin(s)
        ofi = (2*d["taker_buy"] - d["vol"]) / d["vol"].replace(0, np.nan)
        frames[s] = pd.DataFrame({"ts": d["ts"].values, "close": d["close"].values, "ofi": ofi.values})
    idx = None
    for s, d in frames.items():
        idx = pd.Index(d["ts"]) if idx is None else idx.union(pd.Index(d["ts"]))
    idx = idx.sort_values()
    ofi_mat = pd.DataFrame(index=idx)
    close = {}
    for s, d in frames.items():
        d2 = d.set_index("ts").reindex(idx)
        ofi_mat[s] = d2["ofi"]
        close[s] = d2["close"]
    print("aligned hours:", len(idx))
    print("coverage per coin:", {s: int(ofi_mat[s].notna().sum()) for s in COINS})
    disp = ofi_mat.std(axis=1, skipna=True)
    crowd = -disp
    crowd.to_csv(os.path.join(WORK, "algocrowding_hourly.csv"))
    q80 = crowd.rolling(720, min_periods=720).quantile(0.80)
    crowded = (crowd > q80)
    pos = pd.Series(np.where(crowded.values, 0.15, 1.0), index=idx).shift(1)
    btc_close = close["BTCUSDT"]
    btc_ret = btc_close.pct_change()
    dpos = pos.diff().abs().fillna(0)
    strat_ret = pos * btc_ret - dpos * 0.0005
    strat_ret = strat_ret.fillna(0)
    res = pd.DataFrame({"pos": pos, "btc_ret": btc_ret, "strat_ret": strat_ret,
                        "crowd": crowd, "q80": q80, "crowded": crowded})
    res.to_csv(os.path.join(WORK, "overlay_hourly.csv"))
    print("hours:", len(res), "crowded hours:", int(crowded.sum()),
          "switches:", int((dpos > 0).sum()))
    print("BTC buy-hold cumulative:", float((1+btc_ret.fillna(0)).prod()-1))
    print("overlay cumulative:", float((1+strat_ret).prod()-1))
    print("overlay mean hourly ret:", float(strat_ret.mean()),
          "vol ann:", float(strat_ret.std()*np.sqrt(8760)))
    print("BTC vol ann:", float(btc_ret.std()*np.sqrt(8760)))
    res.to_parquet(os.path.join(WORK, "overlay_hourly.parquet"))

if __name__ == "__main__":
    main()
