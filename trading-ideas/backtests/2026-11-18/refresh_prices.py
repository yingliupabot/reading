"""Refresh local Yahoo daily/OHLC CSVs to latest close (2026-11-17). Appends only new rows."""
import yfinance as yf, pandas as pd, glob, os, time

for f in sorted(glob.glob("*_daily.csv")) + sorted(glob.glob("*_ohlc.csv")):
    ticker = f.replace("_daily.csv","").replace("_ohlc.csv","")
    # BTC file is named BTC_USD_daily.csv -> ticker BTC-USD
    yf_t = "BTC-USD" if ticker == "BTC_USD" else ticker
    try:
        df = pd.read_csv(f, index_col=0, parse_dates=True)
        last = df.index.max()
        new = yf.download(yf_t, start=(last + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
                          end="2026-11-19", auto_adjust=False, progress=False)
        if new is None or len(new) == 0:
            print(f, "no new rows (last", last.date(), ")")
            continue
        new.columns = [c[0] if isinstance(c, tuple) else c for c in new.columns]
        if "_daily.csv" in f:
            add = pd.DataFrame({"Adj Close": new["Adj Close"]})
        else:
            add = new[["Adj Close","Close","High","Low","Open","Volume"]]
        add = add[~add.index.isin(df.index)]
        if len(add):
            pd.concat([df, add]).to_csv(f)
            print(f, "appended", len(add), "rows -> last", add.index.max().date())
        else:
            print(f, "no new rows")
    except Exception as e:
        print(f, "FAIL", type(e).__name__, str(e)[:120])
    time.sleep(0.3)
