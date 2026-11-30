"""Step 0: download Yahoo adjusted closes and compute pre-registered split points.

Split rule (fixed BEFORE any strategy is run): observations are ordered
chronologically; the first 80% (by count) are the selection segment, the
last 20% the holdout segment. For monthly strategies the observation unit
is a holding month; for the daily strategy it is a trading day.
Bear segment: periods whose last trading day has SPY drawdown from its
running peak >= 20% (daily SPY adjusted close, full history from
1993-01-29 for the peak series).
"""
import pandas as pd, numpy as np, yfinance as yf, json, os

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas")
os.makedirs(BASE + "/common", exist_ok=True)

tickers = ["SPY", "TLT", "XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
raw = yf.download(tickers, start="1993-01-29", end="2026-11-01",
                  auto_adjust=True, progress=False)
close = raw["Close"].copy()
close.columns = [c for c in close.columns]
close.to_csv(BASE + "/common/prices_daily.csv")
print("daily rows:", len(close), "cols:", list(close.columns))
print("SPY range:", close["SPY"].first_valid_index(), "->", close["SPY"].last_valid_index())
for t in tickers[1:]:
    s = close[t].dropna()
    print(t, "first:", s.index[0].date(), "n:", len(s))

# month-end closes
me = close.resample("M").last()
me.to_csv(BASE + "/common/prices_monthend.csv")

spy = close["SPY"].dropna()
peak = spy.cummax()
dd = spy / peak - 1.0
bear_day = dd <= -0.20
print("SPY bear days (dd<=-20%):", int(bear_day.sum()),
      "first:", bear_day[bear_day].index[0].date(),
      "last:", bear_day[bear_day].index[-1].date())

# TOM holding days: 1993-01-29 -> 2026-10-30, all trading days
n_days = len(spy)
cut = int(n_days * 0.8)
print("TOM: n_days:", n_days, "split idx:", cut,
      "selection:", spy.index[0].date(), "->", spy.index[cut - 1].date(),
      "| holdout:", spy.index[cut].date(), "->", spy.index[-1].date())

# Monthly holding months: sector strategies first holding month 1999-07
# (6m formation on month-ends 1998-12..1999-06); last holding month 2026-10.
months = pd.period_range("1999-07", "2026-10", freq="M")
n_m = len(months)
cut_m = int(n_m * 0.8)
print("SECTOR monthly: n_months:", n_m, "split idx:", cut_m,
      "selection:", months[0], "->", months[cut_m - 1],
      "| holdout:", months[cut_m], "->", months[-1])

# SPY/TLT: first holding month 2003-08 (12m formation 2002-08..2003-07)
months2 = pd.period_range("2003-08", "2026-10", freq="M")
n_m2 = len(months2)
cut_m2 = int(n_m2 * 0.8)
print("SPY/TLT monthly: n_months:", n_m2, "split idx:", cut_m2,
      "selection:", months2[0], "->", months2[cut_m2 - 1],
      "| holdout:", months2[cut_m2], "->", months2[-1])

# Bear months (month-end SPY drawdown <= -20%)
me_spy = me["SPY"].dropna()
me_peak = me_spy.cummax()
me_dd = me_spy / me_peak - 1.0
bear_months = me_dd[me_dd <= -0.20]
print("bear month-ends:", len(bear_months))
print([str(p) for p in bear_months.index.to_period("M")])
