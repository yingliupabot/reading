"""Batch1 2026-12-26: library-first r20 (breakeven TIP/IEF) + r21 (QQQ/QYLD 200d switch)."""
import pandas as pd, requests, io
import judge_bt, yahoo_fetch

# r20: T10YIE 63d change, monthly
be = pd.read_csv("_t10yie.csv", parse_dates=["observation_date"], index_col=0)["T10YIE"]  # fredgraph.csv 2026-12-26 下载，requests 直连超时故用落盘副本
be = pd.to_numeric(be, errors="coerce").dropna()
print("T10YIE", len(be), be.index[0].date(), be.index[-1].date())
spy = yahoo_fetch.fetch("SPY")["Close"]
idx = spy.index[(spy.index >= "2005-06-01") & (spy.index < "2026-12-26")]
sig = be.reindex(idx, method="ffill")
chg = sig - sig.shift(63)
rows = {}
for d in judge_bt.month_ends(idx):
    d = pd.Timestamp(d)
    if d < pd.Timestamp("2006-01-01") or pd.isna(chg.get(d)): continue
    rows[d] = {"TIP": 1.0, "IEF": 0.0} if chg[d] > 0 else {"TIP": 0.0, "IEF": 1.0}
w = pd.DataFrame(rows).T.fillna(0.0)
print("r20 decisions", len(w), "TIP months", int((w.TIP > 0).sum()))
judge_bt.run("r20-breakeven-tip", w, "2026-11-16", frequency="月频", ours=True)

# r21: QQQ vs 200d MA, daily, else QYLD
qqq = yahoo_fetch.fetch("QQQ")["Close"]
idx2 = qqq.index[(qqq.index >= "2013-01-01") & (qqq.index < "2026-12-26")]
ma = qqq.reindex(idx2).rolling(200).mean()
above = (qqq.reindex(idx2) > ma)
w2 = pd.DataFrame({"QQQ": above.astype(float), "QYLD": (~above).astype(float)}, index=idx2)
w2 = w2[w2.index >= "2014-01-01"]
print("r21 days", len(w2), "QQQ days", int(w2.QQQ.sum()))
judge_bt.run("r21-qqq-qyld-switch", w2, "2026-11-17", frequency="日频",
             window_start="2014-01-01")
