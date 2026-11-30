"""r23-turtle-soup: Turtle Soup false-breakout fade (Raschke & Connors 1996).
PRE_REGISTER §3a. SPY daily adjusted OHLC.
- Long trigger: day makes a 20-day new low AND the previous 20-day low was
  formed >= 4 trading days earlier. Entry line = prior low x 1.001 (buy-stop).
  Fill: on each of the next 3 trading days, if open >= trigger, fill at
  trigger; else the order stays; unfilled after the 3rd trading day's close
  it expires.
- Short: mirror (20-day new high, prior high x 0.999, fill if open <= trigger).
- Stop: long = signal-day new low x 0.999; short = signal-day new high x 1.001.
  Any holding day with low < stop (long) / high > stop (short) exits at stop.
- Time exit: close of the 3rd trading day after entry (stop first).
- One position at a time; new signals ignored while holding or while an order
  is pending. Cost 5bps on entry and 5bps on exit.
- Price-path returns: entry day close/entry - 1; full days close/close - 1;
  stop-exit day stop/prev-close - 1; shorts mirrored.
Window daily 2006-01-03->2026-11-18. legs = actual trades. Native freq daily."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report
from r23_common import spy_ohlc_adj, load_adj

df = spy_ohlc_adj().loc["2006-01-03":"2026-11-18"]
O, H, L, C = df["open"].values, df["high"].values, df["low"].values, df["close"].values
idx = df.index
n = len(df)
COST = 0.0005

strat = pd.Series(0.0, index=idx)
trades = 0
signals = 0
fills = 0
pending = None   # dict(dir, trigger, stop, expiry_idx)
pos = None       # dict(dir, entry, entry_idx, stop, target_idx)
for i in range(20, n):
    # --- exits first (holding position) ---
    if pos is not None:
        d = pos["dir"]
        exited = False
        if d == 1:
            if L[i] < pos["stop"]:
                r = pos["stop"] / C[i - 1] - 1 if i > pos["entry_idx"] else pos["stop"] / pos["entry"] - 1
                strat.iloc[i] = r - COST
                exited = True
            elif i >= pos["entry_idx"] + 3:
                r = C[i] / C[i - 1] - 1 if i > pos["entry_idx"] else C[i] / pos["entry"] - 1
                strat.iloc[i] = r - COST
                exited = True
            else:
                r = C[i] / C[i - 1] - 1 if i > pos["entry_idx"] else C[i] / pos["entry"] - 1
                strat.iloc[i] = r
        else:
            if H[i] > pos["stop"]:
                r = C[i - 1] / pos["stop"] - 1 if i > pos["entry_idx"] else pos["entry"] / pos["stop"] - 1
                strat.iloc[i] = r - COST
                exited = True
            elif i >= pos["entry_idx"] + 3:
                r = C[i - 1] / C[i] - 1 if i > pos["entry_idx"] else pos["entry"] / C[i] - 1
                strat.iloc[i] = r - COST
                exited = True
            else:
                r = C[i - 1] / C[i] - 1 if i > pos["entry_idx"] else pos["entry"] / C[i] - 1
                strat.iloc[i] = r
        if exited:
            pos = None
        continue
    # --- pending order fill check ---
    if pending is not None:
        d = pending["dir"]
        filled = False
        if d == 1 and O[i] >= pending["trigger"]:
            pos = {"dir": 1, "entry": pending["trigger"], "entry_idx": i,
                   "stop": pending["stop"]}
            if L[i] < pending["stop"]:
                strat.iloc[i] = pending["stop"] / pending["trigger"] - 1 - 2 * COST
                pos = None
            else:
                strat.iloc[i] = C[i] / pending["trigger"] - 1 - COST
            filled = True
        elif d == -1 and O[i] <= pending["trigger"]:
            pos = {"dir": -1, "entry": pending["trigger"], "entry_idx": i,
                   "stop": pending["stop"]}
            if H[i] > pending["stop"]:
                strat.iloc[i] = pending["trigger"] / pending["stop"] - 1 - 2 * COST
                pos = None
            else:
                strat.iloc[i] = pending["trigger"] / C[i] - 1 - COST
            filled = True
        if filled:
            pending = None
            fills += 1
            trades += 1
            continue
        if i > pending["expiry_idx"]:
            pending = None
        else:
            continue
    # --- signal scan (flat, no pending) ---
    win_low = L[i - 20:i]
    win_high = H[i - 20:i]
    pl, ph = win_low.min(), win_high.max()
    if L[i] < pl:
        j = i - 20 + int(np.where(win_low == pl)[0][-1])
        if i - j >= 4:
            signals += 1
            pending = {"dir": 1, "trigger": pl * 1.001, "stop": L[i] * 0.999,
                       "expiry_idx": i + 3}
    elif H[i] > ph:
        j = i - 20 + int(np.where(win_high == ph)[0][-1])
        if i - j >= 4:
            signals += 1
            pending = {"dir": -1, "trigger": ph * 0.999, "stop": H[i] * 1.001,
                       "expiry_idx": i + 3}
print("signals:", signals, "fills (trades):", fills, "open pos at end:", pos is not None,
      "pending at end:", pending is not None)
strat_daily = strat.copy()
# drop the leading flat stretch before first signal? No: flat days are 0-return
# days of the strategy and belong in the sample (cash). Keep full window.
spy = load_adj("SPY")
out = report("r23-turtle-soup", strat_daily, strat_daily, 252, spy,
             spy.pct_change().loc[strat_daily.index], trades,
             "2006-01->2026-11")
out["signals"] = signals
out["fills"] = fills
out["screen_dates"] = [str(strat_daily.index[0].date()),
                       str(strat_daily.index[int(len(strat_daily)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_daily.index[int(len(strat_daily)*0.8)].date()),
                        str(strat_daily.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-turtle-soup.json", "w"), indent=2, ensure_ascii=False)
