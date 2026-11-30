"""r15-oops-longonly: Larry Williams Oops pattern, daily SPY (original daily rules).
Pre-registered in PRE_REGISTER.md. Long: open < yesterday's low and high >=
yesterday's low -> buy stop @ yesterday's low; stop = today's low; exit at First
Profitable Open (first later day whose open > entry) or stop-out at stop price.
Short: mirror. One position at a time; re-entry only from the next day after exit.
Cost 5bps each way. Daily returns built trade by trade (see PRE_REGISTER).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

raw = pd.read_csv("SPY_ohlc_full.csv", header=[0, 1], index_col=0, parse_dates=True)
raw.columns = [c[0] for c in raw.columns]
ohlc = raw[["Open", "High", "Low", "Close"]].loc["2006-01-03":"2026-10-30"].dropna()
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-10-30"]
print("days:", len(ohlc), ohlc.index.min().date(), "->", ohlc.index.max().date())

O, H, L, C = ohlc["Open"].values, ohlc["High"].values, ohlc["Low"].values, ohlc["Close"].values
dates = ohlc.index
n = len(ohlc)

strat_daily = pd.Series(0.0, index=dates)
trades = []  # (entry_date, exit_date, side, ret)
i = 1
while i < n:
    # flat at open of day i: check signal vs day i-1
    sig = None
    if O[i] < L[i - 1] and H[i] >= L[i - 1]:
        sig = ("long", L[i - 1], L[i])  # entry, stop
    elif O[i] > H[i - 1] and L[i] <= H[i - 1]:
        sig = None  # long-only rescue: ignore short signals
    if sig is None:
        i += 1
        continue
    side, entry, stop = sig
    # entry day i: return from entry to close i, minus entry cost
    if side == "long":
        strat_daily.iloc[i] += C[i] / entry - 1 - 0.0005
    else:
        strat_daily.iloc[i] += entry / C[i] - 1 - 0.0005
    exited = False
    j = i + 1
    while j < n:
        # FPO first (open of day j)
        if side == "long" and O[j] > entry:
            strat_daily.iloc[j] += O[j] / C[j - 1] - 1 - 0.0005
            trades.append((dates[i], dates[j], side, "fpo"))
            exited = True
            break
        if side == "short" and O[j] < entry:
            strat_daily.iloc[j] += C[j - 1] / O[j] - 1 - 0.0005
            trades.append((dates[i], dates[j], side, "fpo"))
            exited = True
            break
        # stop-out during day j
        if side == "long" and L[j] < stop:
            strat_daily.iloc[j] += stop / C[j - 1] - 1 - 0.0005
            trades.append((dates[i], dates[j], side, "stop"))
            exited = True
            break
        if side == "short" and H[j] > stop:
            strat_daily.iloc[j] += C[j - 1] / stop - 1 - 0.0005
            trades.append((dates[i], dates[j], side, "stop"))
            exited = True
            break
        # holding day: close-to-close
        if side == "long":
            strat_daily.iloc[j] += C[j] / C[j - 1] - 1
        else:
            strat_daily.iloc[j] += C[j - 1] / C[j] - 1
        j += 1
    if not exited:
        # still open at window end: mark to close, no exit cost
        pass
    i = (j + 1) if exited else n

print("round trips:", len(trades))
from collections import Counter
print(Counter([t[2] + "/" + t[3] for t in trades]))
strat_d = strat_daily.loc["2006-01-03":"2026-10-30"]
spy_d = spy_px.pct_change().loc[strat_d.index]
common = strat_d.index.intersection(spy_d.index)
strat_d, spy_d = strat_d.loc[common], spy_d.loc[common]
out = report("r15-oops-longonly", strat_d, strat_d, 252, spy_px, spy_d, len(trades),
             "2006-01->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_oops_long.json", "w"), indent=2, ensure_ascii=False)
