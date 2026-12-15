"""BTC 会前 24 小时收益（第七批 r588）：每个 FOMC 决议日，取 14:00 美东（声明时间）前 24 小时到前 5 分钟的 BTC 收益。
用法：python3 -I make_btc_fomc.py <历史 csv.gz> <更新 csv> <fomc_dates.txt> <输出 csv>"""
import sys
import pandas as pd

h = pd.read_csv(sys.argv[1], usecols=["timestamp", "close"])
u = pd.read_csv(sys.argv[2], usecols=["timestamp", "close"])
d = pd.concat([h, u]).drop_duplicates("timestamp", keep="last").sort_values("timestamp")
s = pd.Series(d["close"].values, index=pd.to_datetime(d["timestamp"], unit="s"))
s = s[~s.index.duplicated()]
dates = [x for x in open(sys.argv[3]).read().split() if x[:2] == "20"]
rows = []
for x in dates:
    ann = pd.Timestamp(x + " 14:00").tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
    t1 = ann - pd.Timedelta(minutes=6)          # 收盘于 ann−5 分钟的分钟线
    t0 = ann - pd.Timedelta(hours=24) - pd.Timedelta(minutes=1)
    if t0 < s.index[0] or t1 > s.index[-1]:
        continue
    rows.append((x, float(s.asof(t1) / s.asof(t0) - 1)))
out = pd.DataFrame(rows, columns=["date", "ret"])
out.to_csv(sys.argv[4], index=False)
print(len(out), out.ret.describe())
