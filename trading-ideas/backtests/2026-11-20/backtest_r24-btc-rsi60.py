"""r24-btc-rsi60: BTC RSI>60 momentum continuation (daily adaptation of the
4h original). PRE_REGISTER §4c.
RSI(14) Wilder on BTC-USD daily closes. Cross up through 60 -> buy at next
day's open; cross down through 60 -> sell at next day's open (cash). Long
only. Execution is OHLC-precise: entry day earns open->close, exit day earns
prev-close->open on the old position, other days close->close. Cost 5bps
one-way on each entry/exit.
Crypto convention: strategy daily returns on the 365-day calendar (freq 365);
SPY baseline on its own trading calendar (freq 252) via lib.report overrides.
Window: full BTC history 2014-09-17 -> 2026-11-19. legs = executed entries.
Threshold 60 (rescue of the 70 version). Cross-up count is printed at run time."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

btc = pd.read_csv("BTC_USD_ohlc.csv", index_col=0, parse_dates=True)
close = btc["Adj Close"]
open_ = btc["Open"]
# RSI(14) Wilder
d = close.diff()
up = d.clip(lower=0)
dn = (-d).clip(lower=0)
rs = up.ewm(alpha=1/14, adjust=False).mean() / dn.ewm(alpha=1/14, adjust=False).mean()
rsi = 100 - 100 / (1 + rs)
rsi = rsi.dropna()
print("RSI range:", rsi.index.min().date(), "->", rsi.index.max().date(),
      "n:", len(rsi))
above = rsi > 60
cross_up = ((~above.shift(1).fillna(False)) & above).reindex(
    close.index, fill_value=False)
cross_dn = ((above.shift(1).fillna(False)) & (~above)).reindex(
    close.index, fill_value=False)
print("cross up:", int(cross_up.sum()), "cross down:", int(cross_dn.sum()))

# state machine: position effective from next day's open after a signal close
pos = pd.Series(0.0, index=close.index)
cur = 0.0
entries = 0
exits = 0
exec_days = {}  # date -> ('entry'|'exit')
for i in range(1, len(close)):
    day = close.index[i]
    prev_day = close.index[i - 1]
    if cross_up.loc[prev_day]:
        if cur == 0.0:
            cur = 1.0
            entries += 1
            exec_days[day] = "entry"
    elif cross_dn.loc[prev_day]:
        if cur == 1.0:
            cur = 0.0
            exits += 1
            exec_days[day] = "exit"
    pos.loc[day] = cur
# last day: a signal on the final close has no next open -> not executed
print("entries:", entries, "exits:", exits, "final pos:", cur)

ret = pd.Series(index=close.index, dtype=float)
prev_close = close.shift(1)
for i in range(1, len(close)):
    day = close.index[i]
    p = pos.loc[day]
    prev_p = pos.loc[close.index[i - 1]]
    if exec_days.get(day) == "entry":
        ret.loc[day] = (close.loc[day] / open_.loc[day] - 1) - 0.0005
    elif exec_days.get(day) == "exit":
        # old position held prev close -> open, then flat
        ret.loc[day] = (open_.loc[day] / prev_close.loc[day] - 1) - 0.0005
    else:
        ret.loc[day] = p * (close.loc[day] / prev_close.loc[day] - 1)
ret = ret.dropna()
print("strat daily n:", len(ret), ret.index.min().date(), "->",
      ret.index.max().date())
print("days long:", int((pos == 1).sum()), "/", len(pos),
      "=", round(float((pos == 1).mean()), 3))

spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_r = spy.pct_change().dropna()
out = report("r24-btc-rsi60", ret, ret, 365, spy, spy_r, entries,
             "2014-09->2026-11", strat_freq=365, spy_freq=252)
out["exits"] = exits
out["cross_ups"] = int(cross_up.sum())
out["cross_downs"] = int(cross_dn.sum())
out["days_long_pct"] = round(float((pos == 1).mean()), 3)
out["screen_dates"] = [str(ret.index[0].date()),
                       str(ret.index[int(len(ret)*0.8)-1].date())]
out["holdout_dates"] = [str(ret.index[int(len(ret)*0.8)].date()),
                        str(ret.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-btc-rsi60.json", "w"), indent=2,
          ensure_ascii=False)
