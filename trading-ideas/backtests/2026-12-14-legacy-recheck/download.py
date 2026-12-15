"""下载复核用的 Yahoo Adj Close 日线（yfinance）。数据文件不进仓库。
用法：python download.py etf | cef
"""
import os, sys, time, glob
import pandas as pd
import yfinance as yf
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(HERE, "_work"); os.makedirs(WORK, exist_ok=True)
CEF_DD = os.path.join(WORK, "cef_orig", "data", "discount_weekly")  # 原始 CEFConnect 周频折价（本机）
END = "2026-12-12"

def dl(tickers, start, out):
    frames = []
    CH = 40
    for i in range(0, len(tickers), CH):
        ch = tickers[i:i+CH]
        df = yf.download(ch, start=start, end=END, auto_adjust=False, progress=False, threads=True, group_by="ticker")
        for t in ch:
            try: s = df[t]["Adj Close"].dropna()
            except Exception: continue
            if len(s): frames.append(s.rename(t))
        print("chunk", i//CH+1, "got", len(frames), flush=True)
        time.sleep(2)
    px = pd.concat(frames, axis=1).sort_index()
    px.index = pd.to_datetime(px.index).tz_localize(None)
    px.to_csv(out)
    print("saved", out, px.shape, px.index[0].date(), px.index[-1].date())
    miss = [t for t in tickers if t not in px.columns]
    print("missing:", miss)
    return px

if __name__ == "__main__":
    which = sys.argv[1]
    if which == "etf":
        dl(["SPY","HYG","ANGL","XLC","XLY","XLP","XLE","XLF","XLV","XLI","XLB","XLRE","XLK","XLU"], "2005-01-01", os.path.join(WORK, "px_etf.csv"))
    else:
        tick = sorted(os.path.basename(f)[:-8] for f in glob.glob(os.path.join(CEF_DD, "*.parquet")))
        dl(tick, "2005-01-01", os.path.join(WORK, "px_cef.csv"))
