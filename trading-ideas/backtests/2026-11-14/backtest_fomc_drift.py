"""r18-fomc-drift: Pre-FOMC announcement drift (Lucca & Moench 2015, JF).
Pre-registered in PRE_REGISTER.md. Scheduled FOMC meetings only (r3
fomc_calendar.csv, 189 dates 2003-2026-09-16, verified against Fed calendar;
plus 2026-10-28 and 2026-12-09, verified via Fed calendar listings 2026-11-14).
Buy SPY at the close of the trading day before the meeting (statement) day,
sell at the close of the meeting day; cash otherwise (BIL daily return, 0
before BIL inception 2007-05-30). Daily close-to-close adaptation of the
paper's 24h pre-announcement window (no free intraday history, noted).
Cost 5bps each way on full capital, charged on execution days.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

spy = load("SPY")
bil = load("BIL")
idx = spy.index
spy_ret = spy.pct_change()
bil_ret = bil.pct_change().reindex(idx).fillna(0.0)

cal = pd.read_csv("_work/trading-ideas/sweeps/marathon/r3-announcement-day-premium/fomc_calendar.csv")
dates = sorted(pd.to_datetime(cal["date"]))
extra = [pd.Timestamp("2026-10-28"), pd.Timestamp("2026-12-09")]
dates = sorted(set(dates) | set(extra))
dates = [d for d in dates if pd.Timestamp("2006-01-01") <= d <= pd.Timestamp("2026-11-13")]
print("meetings in window:", len(dates), dates[0].date(), "->", dates[-1].date())

strat = bil_ret.copy()
legs = 0
for m in dates:
    # meeting day = first trading day on/after the statement date
    j = idx.searchsorted(m, side="left")
    if j >= len(idx):
        continue
    meet = idx[j]
    if j == 0:
        continue
    entry = idx[j - 1]
    legs += 1
    strat.loc[entry] -= 0.0005  # buy cost at entry close
    r = spy_ret.loc[meet]
    strat.loc[meet] = r - 0.0005  # sell cost at meeting-day close
print("legs:", legs)

# truncate leading all-cash prefix (first entry day)
first_entry = min(idx.searchsorted(m, side="left") - 1 for m in dates
                  if idx.searchsorted(m, side="left") >= 1)
strat = strat.iloc[first_entry:]
print("strat daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date())

spy_daily = spy_ret.loc[strat.index]
out = report("r18-fomc-drift", strat, strat, 252, spy, spy_daily,
             legs, "2006-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_fomc_drift.json", "w"), indent=2, ensure_ascii=False)
