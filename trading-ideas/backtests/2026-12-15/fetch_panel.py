"""Fetch Yahoo daily adjclose+OHLC for quant-100 universe, cache _work/panel24.csv etc."""
import json, os, time, urllib.request
import pandas as pd
HERE=os.path.dirname(os.path.abspath(__file__)); WORK=os.path.join(HERE,"_work")
TICKERS="SPY QQQ IWM DIA EFA EEM TLT IEF SHY LQD HYG TIP XLK XLF XLE XLV XLY XLP XLI XLB XLU GLD DBC VNQ".split()
def fetch(sym):
    url=("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=1072915200&period2=1799000000&interval=1d&events=div,splits"%urllib.request.quote(sym))
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    d=json.load(urllib.request.urlopen(req,timeout=60))["chart"]["result"][0]
    idx=pd.to_datetime(d["timestamp"],unit="s",utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    q=d["indicators"]["quote"][0]; adj=d["indicators"]["adjclose"][0]["adjclose"]
    df=pd.DataFrame({"open":q["open"],"high":q["high"],"low":q["low"],"close":q["close"],"adj":adj},index=idx)
    return df[~df.index.duplicated(keep="last")].sort_index()
def main():
    adj={}; ohlc={}
    for t in TICKERS+["^VIX"]:
        p=os.path.join(WORK,"yh_%s.csv"%t.replace("^",""))
        if os.path.exists(p): df=pd.read_csv(p,index_col=0,parse_dates=True)
        else:
            df=fetch(t); df.to_csv(p); time.sleep(0.3)
        adj[t]=df["adj"]; ohlc[t]=df
        s=df["adj"].dropna(); print(t,s.index[0].date(),s.index[-1].date(),len(s))
    panel=pd.DataFrame(adj); panel.to_csv(os.path.join(WORK,"panel24.csv"))
    print("panel",panel.shape,panel.index[0],panel.index[-1])
if __name__=="__main__": main()
