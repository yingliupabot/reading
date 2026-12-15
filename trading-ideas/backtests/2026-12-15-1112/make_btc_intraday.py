"""BTC 按 UTC 日的日内片段收益（第六批 r580/r581 用）。输入同 make_btc.py 的两份 GitHub 分钟线文件。
输出列：date（UTC 日）、first30 = close(00:29)/close(前一日 23:59)−1、last30 = close(23:59)/close(23:29)−1、
day = close(23:59)/close(前一日 23:59)−1。分钟缺失时取该时刻之前最近一笔。
用法：python3 -I make_btc_intraday.py <历史 csv.gz> <更新 csv> <输出 csv>"""
import sys
import pandas as pd

h = pd.read_csv(sys.argv[1], usecols=["timestamp", "close"])
u = pd.read_csv(sys.argv[2], usecols=["timestamp", "close"])
d = pd.concat([h, u]).drop_duplicates("timestamp", keep="last").sort_values("timestamp")
s = pd.Series(d["close"].values, index=pd.to_datetime(d["timestamp"], unit="s"))
s = s[~s.index.duplicated()]
days = pd.date_range(s.index[0].normalize() + pd.Timedelta(days=1), s.index[-1].normalize() - pd.Timedelta(days=1), freq="D")
def at(offset_min):
    t = days + pd.Timedelta(minutes=offset_min)
    return pd.Series(s.asof(t).values, index=days)
c_prev = at(-1)          # 前一日 23:59 分钟线的收盘
c_0029 = at(29)
c_2329 = at(23 * 60 + 29)
c_2359 = at(23 * 60 + 59)
out = pd.DataFrame({"first30": c_0029 / c_prev - 1, "last30": c_2359 / c_2329 - 1, "day": c_2359 / c_prev - 1})
out.index.name = "date"
out.to_csv(sys.argv[3])
print(out.shape, out.index[0], out.index[-1]); print(out.describe())
