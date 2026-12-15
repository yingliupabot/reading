"""BTC 日收盘：GitHub ff137/bitstamp-btcusd-minute-data 的分钟线，取每个 UTC 日 21:00 之前最后一分钟的 close
（约等于美股 16:00 ET 收盘），vol = 当日（UTC 日界 00:00–20:59）成交量合计。
用法：python3 -I make_btc.py <历史 csv.gz> <更新 csv> <输出 csv>
原始文件下载（只读 GitHub）：
  https://github.com/ff137/bitstamp-btcusd-minute-data 仓库 data/historical/ 下的 gz 与 data/updates/ 下的 csv（仓库 README 写有路径）。
"""
import sys
import pandas as pd

h = pd.read_csv(sys.argv[1])
u = pd.read_csv(sys.argv[2])
d = pd.concat([h, u]).drop_duplicates("timestamp", keep="last").sort_values("timestamp")
t = pd.to_datetime(d["timestamp"], unit="s", utc=True)
d = d.assign(date=t.dt.strftime("%Y-%m-%d"), hm=t.dt.hour * 60 + t.dt.minute)
d = d[d["hm"] < 21 * 60]
g = d.groupby("date")
out = pd.DataFrame({"close": g["close"].last(), "vol": g["volume"].sum()})
out.index.name = "date"
out.to_csv(sys.argv[3])
print(len(out), out.index[0], out.index[-1])
