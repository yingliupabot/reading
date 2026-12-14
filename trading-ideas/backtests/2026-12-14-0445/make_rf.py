"""2026-12-14（claude，0445 PT）原样沿用 2026-12-13-0445/make_rf.py。"""
"""拼接国库券日收益，写成 Ken French 文件格式（gate.load_rf_daily 能读）：
2021-11-30 及以前用 Ken French 日度 RF；之后用 FRED DTB3 / 252（年化百分比 → 每交易日百分比）。"""
import sys, os
import pandas as pd
W = sys.argv[1] if len(sys.argv) > 1 else "_work"
ff = pd.read_csv(os.path.join(W, "rf", "ff_daily.csv"), skiprows=4, names=["d", "m", "s", "h", "rf"], dtype=str)
ff = ff[ff.d.str.strip().str.match(r"^\d{8}$", na=False)].copy()
ff["date"] = pd.to_datetime(ff.d.str.strip()); ff["rf"] = ff.rf.astype(float)
ff = ff[ff.date <= "2021-11-30"]
x = pd.read_csv(os.path.join(W, "rf", "DTB3.csv")); x.columns = ["date", "v"]
x["date"] = pd.to_datetime(x.date); x["v"] = pd.to_numeric(x.v, errors="coerce"); x = x.dropna()
x = x[x.date > "2021-11-30"]
rows = ["%s,0,0,0,%.4f" % (d.strftime("%Y%m%d"), r) for d, r in zip(ff.date, ff.rf)]
rows += ["%s,0,0,0,%.5f" % (d.strftime("%Y%m%d"), v / 252) for d, v in zip(x.date, x.v)]
open(os.path.join(W, "rf_daily_hybrid.csv"), "w").write(
    "RF daily (%): Ken French to 2021-11-30, then FRED DTB3/252\n,Mkt-RF,SMB,HML,RF\n" + "\n".join(rows) + "\n")
print(len(rows), rows[0], rows[-1])
