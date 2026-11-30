"""r18-sector-daily-reversal: Industry ETF daily reversal (HN Show HN).
Pre-registered in PRE_REGISTER.md. Rule: each day close, take the previous
day's top-gaining sector ETF; short it for 1 trading day (close-to-close
adaptation of the HN open-to-close rule -- Yahoo has no free intraday history
10-20y, noted). Entry at next day's close, exit at the following day's close.
Cash days: BIL. Cost 5bps each way on full capital, charged on execution days.
Universe: 11 sector ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, XLC,
VNQ); XLC starts 2018-06, 10 ETFs before that.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "XLC", "VNQ"]
px = {t: load(t) for t in SECTORS}
spy = load("SPY")
bil = load("BIL")
idx = spy.index
ret = {t: s.pct_change().reindex(idx) for t, s in px.items()}
spy_ret = spy.pct_change().reindex(idx)
bil_ret = bil.pct_change().reindex(idx).fillna(0.0)

R = pd.DataFrame(ret)
strat = pd.Series(index=idx, dtype=float)
legs = 0
# day t (position in idx): signal from returns on day t-1; enter close t+1;
# earn return on day t+2 (short the top gainer of day t-1).
for i in range(1, len(idx) - 2):
    prev = R.iloc[i - 1].dropna()
    if len(prev) < 5:
        continue
    top = prev.idxmax()
    entry = i + 1
    exitd = i + 2
    # cost: enter at close of entry day, exit at close of exit day
    # strat return on entry day is cash (BIL) minus entry cost; on exit day
    # it is the short return minus exit cost. Other days are untouched here
    # (filled with BIL below); overlapping signals overwrite the same day
    # only if two signals target the same holding day -- impossible: each
    # holding day belongs to exactly one signal (signal day i -> hold i+2).
    r = R.iloc[exitd].get(top, np.nan)
    if pd.isna(r):
        continue
    legs += 1
    strat.iloc[entry] = strat.iloc[entry] if pd.notna(strat.iloc[entry]) else bil_ret.iloc[entry]
    strat.iloc[entry] -= 0.0005
    strat.iloc[exitd] = -r - 0.0005

strat = strat.fillna(bil_ret)
# truncate leading all-cash prefix (first holding day)
mask = strat != bil_ret
first_hold = strat.index[mask][0] if mask.any() else strat.index[0]
strat = strat.loc[first_hold:]
print("legs:", legs, "strat daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date())

spy_daily = spy_ret.loc[strat.index]
out = report("r18-sector-daily-reversal", strat, strat, 252, spy, spy_daily,
             legs, "2006-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_sector_daily_reversal.json", "w"), indent=2, ensure_ascii=False)
