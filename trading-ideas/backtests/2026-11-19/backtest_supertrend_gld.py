"""r21-supertrend-gld-daily: Kivanc SuperTrend (ATR 10 x3) on GLD daily.
Pre-registered in PRE_REGISTER.md §3d. Long/short flip, next-day open execution.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, sharpe, cumret, maxdd

ohlc = pd.read_csv("GLD_ohlc.csv", index_col=0, parse_dates=True).sort_index()
ohlc = ohlc["2006-01-03":"2026-11-16"]
high, low, close = ohlc["High"], ohlc["Low"], ohlc["Close"]
adj = ohlc["Adj Close"]
open_adj = ohlc["Open"] * adj / close

# Wilder ATR(10) on True Range
prev_close = close.shift(1)
tr = pd.concat([(high - low).abs(), (high - prev_close).abs(),
                (low - prev_close).abs()], axis=1).max(axis=1)
atr = tr.ewm(alpha=1 / 10, adjust=False).mean()
hl2 = (high + low) / 2
basic_ub = hl2 + 3 * atr
basic_lb = hl2 - 3 * atr

final_ub = pd.Series(index=ohlc.index, dtype=float)
final_lb = pd.Series(index=ohlc.index, dtype=float)
trend = pd.Series(index=ohlc.index, dtype=int)
for i in range(len(ohlc)):
    if i == 0:
        final_ub.iloc[i] = basic_ub.iloc[i]
        final_lb.iloc[i] = basic_lb.iloc[i]
        trend.iloc[i] = 1
        continue
    pu, pl = final_ub.iloc[i - 1], final_lb.iloc[i - 1]
    pc = close.iloc[i - 1]
    final_ub.iloc[i] = basic_ub.iloc[i] if (basic_ub.iloc[i] < pu or pc > pu) else pu
    final_lb.iloc[i] = basic_lb.iloc[i] if (basic_lb.iloc[i] > pl or pc < pl) else pl
    t = trend.iloc[i - 1]
    if t == -1 and close.iloc[i] > final_ub.iloc[i]:
        t = 1
    elif t == 1 and close.iloc[i] < final_lb.iloc[i]:
        t = -1
    trend.iloc[i] = t

# Position held during day t: signal from close of t-1 (flip -> enter at open of t)
pos = pd.Series(0, index=ohlc.index, dtype=int)
cur = 0
flips = 0
entry_days = []
for i in range(1, len(ohlc)):
    sig = trend.iloc[i - 1]
    if cur == 0:
        cur = sig
        flips += 1
        entry_days.append(ohlc.index[i])
    elif sig != cur:
        cur = sig
        flips += 1
        entry_days.append(ohlc.index[i])
    pos.iloc[i] = cur

daily_ret = pd.Series(0.0, index=ohlc.index)
cc_ret = adj.pct_change()
open_ret = adj / open_adj - 1  # open->close return of the day
prev_pos = pos.shift(1).fillna(0)
is_entry = (pos != prev_pos) & (pos != 0)
for i in range(1, len(ohlc)):
    if pos.iloc[i] == 0:
        continue
    if is_entry.iloc[i]:
        daily_ret.iloc[i] = pos.iloc[i] * open_ret.iloc[i]
    else:
        daily_ret.iloc[i] = pos.iloc[i] * cc_ret.iloc[i]
# costs: initial entry 5bps, each flip 10bps (exit + enter), charged on entry day
cost = pd.Series(0.0, index=ohlc.index)
for j, d in enumerate(entry_days):
    cost.loc[d] = 0.0005 if j == 0 else 0.001
daily_ret = daily_ret - cost
strat_daily = daily_ret[daily_ret.index >= ohlc.index[1]].copy()
strat_daily = strat_daily[strat_daily.index >= pd.Timestamp("2006-01-03")]

legs_simple = len(entry_days)            # 1 per new position entry
legs_r6 = 1 + 2 * max(0, len(entry_days) - 1)  # r6 switching convention
legs = max(legs_simple, legs_r6)
print("flips/entries:", len(entry_days), "legs_simple:", legs_simple, "legs_r6:", legs_r6)
print("trend up days:", int((trend == 1).sum()), "down days:", int((trend == -1).sum()))

spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_native = spy.pct_change().loc[strat_daily.index]
out = report("r21-supertrend-gld-daily", strat_daily, strat_daily, 252,
             spy, spy_native, legs, "2006-01->2026-11")
out["flips"] = len(entry_days)
out["legs_simple"] = legs_simple
out["legs_r6"] = legs_r6
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_supertrend_gld.json", "w"), indent=2, ensure_ascii=False)
