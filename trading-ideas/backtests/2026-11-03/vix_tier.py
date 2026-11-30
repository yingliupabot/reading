"""r8-vix-tier (transcribed from the 2026-11-03 run; same logic, pre-registered in
SUPPLEMENT_PRE_REGISTER_3.md). VIX close sets NEXT trading day's SPY exposure:
<15 -> 100%, 15-25 -> 75%, 25-35 -> 50%, >=35 -> 25%, remainder SHY.
Cost 5bps one-way on weight-vector turnover; Sharpe rf=0 x sqrt(252);
baseline contemporaneous SPY; 80/20 split; bear = SPY DD >= 20% days.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import segment_report
import yfinance as yf

BASE = "."
vix = yf.download("^VIX", start="2002-01-01", end="2026-11-01", auto_adjust=True, progress=False)
vix_close = vix["Close"] if "Close" in vix.columns else vix.iloc[:, 0]
vix_close = pd.Series(np.asarray(vix_close).ravel(), index=pd.to_datetime(vix_close.index)).dropna()
vix_close.to_csv(BASE + "/vix_daily.csv")
d = pd.read_csv(BASE + "/prices_daily.csv", index_col=0, parse_dates=True)
dret = d.pct_change()
spy = d["SPY"].dropna(); dd = spy / spy.cummax() - 1; bear_day = dd <= -0.20

def tier(v):
    if v < 15: return 1.0
    if v < 25: return 0.75
    if v < 35: return 0.5
    return 0.25

rows = []; legs = 0; prev = None
common = sorted(set(vix_close.index) & set(d.index))
for i, dt in enumerate(common):
    if i == 0: continue
    w_spy = tier(float(vix_close.loc[common[i - 1]]))
    w = np.array([w_spy, 1 - w_spy])
    if prev is None:
        cost = 0.0005 * 1.0; legs += int((w != 0).sum())
    else:
        cost = 0.0005 * float(np.abs(w - prev).sum()); legs += int((np.abs(w - prev) > 1e-12).sum())
    r_spy, r_shy = dret.loc[dt, "SPY"], dret.loc[dt, "SHY"]
    if pd.isna(r_spy) or pd.isna(r_shy):
        prev = w; continue
    rows.append((dt, w_spy * r_spy + (1 - w_spy) * r_shy - cost))
    prev = w
s = pd.Series({dt: v for dt, v in rows})
spy_s = dret["SPY"].reindex(s.index)
bm = bear_day.reindex(s.index).fillna(False).astype(bool)
n = len(s); split = int(n * 0.8)
rep = segment_report("r8-vix-tier", s, spy_s, 252, bm, split)
print(f"window {s.index[0].date()}->{s.index[-1].date()} n={n} split@{split} legs={legs} bear_days={int(bm.sum())}")
for k, v in rep.items():
    print(f"  {k}: strat={v['strategy_sharpe']} spy={v['spy_sharpe']} gate={v['gate']} pass={v['pass']}")
