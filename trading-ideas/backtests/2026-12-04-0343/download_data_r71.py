"""Download CSI500 (sh000905) + HS300 (sh000300) daily closes via akshare.

Requires akshare 1.20.74 (pip install akshare). The round ran it inside a venv;
this published copy uses the plain installed package. Interface used:
ak.index_zh_daily_sina(symbol="sh000905") — the Sina index daily endpoint
(stock_zh_daily_sina was renamed in 1.20.44).
"""
import akshare as ak
import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
for sym, name in [("sh000905", "CSI500"), ("sh000300", "HS300")]:
    df = ak.index_zh_daily_sina(symbol=sym)
    df = df[["date", "close"]].copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    df.to_csv(os.path.join(BASE, f"{name}_daily.csv"), index=False)
    print(f"{name} {sym}: {len(df)} rows first={df.iloc[0]['date'].date()} "
          f"close={df.iloc[0]['close']} last={df.iloc[-1]['date'].date()} "
          f"close={df.iloc[-1]['close']}")
print("akshare", ak.__version__)
