"""r23-the-strat-targetfix: RESCUE of r23-the-strat (RUN_LOG pre-registration).
Diagnosis: the written target (prior-day high/low) sits below the entry price
on 1089/2020 signals (54%), so most trades exit at a loss on the entry day;
compounded over 1492 trades that is cum -99.98%. Fix: target = the SIGNAL
day's high (long) / low (short) -- the breakout bar's extreme, always on the
profitable side of entry. Signals, stops, 5-day forced exit unchanged.
Bar classes vs prior bar: 1 = inside (high < prev high and low > prev low);
2U = breaks only the high; 2D = breaks only the low; 3 = breaks both.
Signals (confirmed at close of day i, enter next day open):
- 2-2 long: class[i-1] == 2D and high[i] > high[i-1]. Stop = low[i-1],
  target = high[i-1] (per PRE_REGISTER).
- 2-1-2 long: class[i-2] == 2D, class[i-1] == 1, high[i] > high[i-1].
  Stop = low[i-1] (inside bar low), target = high[i-2].
- Shorts mirror (2U, low breaks; targets/stops mirrored).
Exits: any holding day low <= stop (long) exits at stop, high >= target
exits at target (stop checked first); forced exit at close of the 5th
trading day after entry. If target <= entry price, the entry day's high
already touches it -> exit at target that day (literal reading, documented).
One position at a time; new signals ignored while holding.
Cost 5bps entry + 5bps exit. Price-path returns as in turtle-soup.
Window daily 2006-01-03->2026-11-18. legs = actual trades. Native daily."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report
from r23_common import spy_ohlc_adj, load_adj

df = spy_ohlc_adj().loc["2006-01-03":"2026-11-18"]
O, H, L, C = df["open"].values, df["high"].values, df["low"].values, df["close"].values
idx = df.index
n = len(df)
COST = 0.0005

cls = np.zeros(n, dtype=int)
for i in range(1, n):
    if H[i] > H[i - 1] and L[i] < L[i - 1]:
        cls[i] = 3
    elif H[i] > H[i - 1]:
        cls[i] = 2
    elif L[i] < L[i - 1]:
        cls[i] = -2
    else:
        cls[i] = 1
print("class counts:", {int(k): int(v) for k, v in zip(*np.unique(cls, return_counts=True))})

strat = pd.Series(0.0, index=idx)
trades = 0
signals = {"2-2": 0, "2-1-2": 0}
pos = None
pending_entry = None  # (dir, stop, target, entry_idx)
for i in range(2, n):
    if pending_entry is not None:
        d, stop, target = pending_entry
        pos = {"dir": d, "entry": O[i], "entry_idx": i, "stop": stop, "target": target}
        # entry-day exit checks apply below via the holding branch next day;
        # handle entry day here: stop/target touch on the entry day itself.
        exited = False
        if d == 1:
            if L[i] <= stop:
                strat.iloc[i] = stop / O[i] - 1 - 2 * COST
                exited = True
            elif H[i] >= target:
                strat.iloc[i] = target / O[i] - 1 - 2 * COST
                exited = True
            else:
                strat.iloc[i] = C[i] / O[i] - 1 - COST
        else:
            if H[i] >= stop:
                strat.iloc[i] = O[i] / stop - 1 - 2 * COST
                exited = True
            elif L[i] <= target:
                strat.iloc[i] = O[i] / target - 1 - 2 * COST
                exited = True
            else:
                strat.iloc[i] = O[i] / C[i] - 1 - COST
        pending_entry = None
        trades += 1
        if exited:
            pos = None
        continue
    if pos is not None:
        d = pos["dir"]
        exited = False
        if d == 1:
            if L[i] <= pos["stop"]:
                strat.iloc[i] = pos["stop"] / C[i - 1] - 1 - COST
                exited = True
            elif H[i] >= pos["target"]:
                strat.iloc[i] = pos["target"] / C[i - 1] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 5:
                strat.iloc[i] = C[i] / C[i - 1] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i] / C[i - 1] - 1
        else:
            if H[i] >= pos["stop"]:
                strat.iloc[i] = C[i - 1] / pos["stop"] - 1 - COST
                exited = True
            elif L[i] <= pos["target"]:
                strat.iloc[i] = C[i - 1] / pos["target"] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 5:
                strat.iloc[i] = C[i - 1] / C[i] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i - 1] / C[i] - 1
        if exited:
            pos = None
        continue
    # signal scan at close of day i
    sig = None
    if cls[i - 1] == -2 and H[i] > H[i - 1]:
        sig = (1, L[i - 1], H[i], "2-2")
    elif cls[i - 1] == 2 and L[i] < L[i - 1]:
        sig = (-1, H[i - 1], L[i], "2-2")
    elif cls[i - 2] == -2 and cls[i - 1] == 1 and H[i] > H[i - 1]:
        sig = (1, L[i - 1], H[i], "2-1-2")
    elif cls[i - 2] == 2 and cls[i - 1] == 1 and L[i] < L[i - 1]:
        sig = (-1, H[i - 1], L[i], "2-1-2")
    if sig is not None:
        d, stop, target, kind = sig
        signals[kind] += 1
        pending_entry = (d, stop, target)
print("signals:", signals, "trades:", trades, "open pos at end:", pos is not None)
spy = load_adj("SPY")
out = report("r23-the-strat-targetfix", strat, strat, 252, spy,
             spy.pct_change().loc[strat.index], trades, "2006-01->2026-11")
out["signals"] = signals
out["screen_dates"] = [str(strat.index[0].date()), str(strat.index[int(len(strat)*0.8)-1].date())]
out["holdout_dates"] = [str(strat.index[int(len(strat)*0.8)].date()), str(strat.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-the-strat-targetfix.json", "w"), indent=2, ensure_ascii=False)
