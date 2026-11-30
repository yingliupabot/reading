"""r23-turtle-soup-plusone: RESCUE of r23-turtle-soup (RUN_LOG pre-registration).
Diagnosis: the buy-stop trigger line (prior low x 1.001) fills only 216/359
signals and the 3-day hold exits into chop; screen Sharpe 0.630 vs gate 1.052.
Fix (Turtle Soup Plus One, Raschke & Connors): require the false-breakout
day to CLOSE back above the prior 20-day low (long) / below the prior
20-day high (short) -- the breakout is confirmed false by the close -- then
enter at the next day's open, no trigger line. Stop = signal-day new low x
0.999 / new high x 1.001; forced exit at close of the 3rd trading day after
entry. Prior-extreme >= 4 trading days rule, one position at a time, 5bps
entry + 5bps exit, price-path returns as in turtle-soup.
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

strat = pd.Series(0.0, index=idx)
trades = 0
signals = 0
pos = None
pending_entry = None  # (dir, stop)
for i in range(20, n):
    if pending_entry is not None:
        d, stop = pending_entry
        pos = {"dir": d, "entry": O[i], "entry_idx": i, "stop": stop}
        exited = False
        if d == 1:
            if L[i] <= stop:
                strat.iloc[i] = stop / O[i] - 1 - 2 * COST
                exited = True
            else:
                strat.iloc[i] = C[i] / O[i] - 1 - COST
        else:
            if H[i] >= stop:
                strat.iloc[i] = O[i] / stop - 1 - 2 * COST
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
            if L[i] < pos["stop"]:
                strat.iloc[i] = pos["stop"] / C[i - 1] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 3:
                strat.iloc[i] = C[i] / C[i - 1] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i] / C[i - 1] - 1
        else:
            if H[i] > pos["stop"]:
                strat.iloc[i] = C[i - 1] / pos["stop"] - 1 - COST
                exited = True
            elif i >= pos["entry_idx"] + 3:
                strat.iloc[i] = C[i - 1] / C[i] - 1 - COST
                exited = True
            else:
                strat.iloc[i] = C[i - 1] / C[i] - 1
        if exited:
            pos = None
        continue
    win_low = L[i - 20:i]
    win_high = H[i - 20:i]
    pl, ph = win_low.min(), win_high.max()
    if L[i] < pl:
        j = i - 20 + int(np.where(win_low == pl)[0][-1])
        if i - j >= 4 and C[i] > pl:
            signals += 1
            pending_entry = (1, L[i] * 0.999)
    elif H[i] > ph:
        j = i - 20 + int(np.where(win_high == ph)[0][-1])
        if i - j >= 4 and C[i] < ph:
            signals += 1
            pending_entry = (-1, H[i] * 1.001)
print("signals:", signals, "trades:", trades, "open pos at end:", pos is not None)
spy = load_adj("SPY")
out = report("r23-turtle-soup-plusone", strat, strat, 252, spy,
             spy.pct_change().loc[strat.index], trades, "2006-01->2026-11")
out["signals"] = signals
out["screen_dates"] = [str(strat.index[0].date()), str(strat.index[int(len(strat)*0.8)-1].date())]
out["holdout_dates"] = [str(strat.index[int(len(strat)*0.8)].date()), str(strat.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-turtle-soup-plusone.json", "w"), indent=2, ensure_ascii=False)
