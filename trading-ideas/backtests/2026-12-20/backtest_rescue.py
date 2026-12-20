"""Rescue r697b: breakout-IBS entry, exit close>prev high AND held>=3 trading days."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import backtest_batch1 as b1

df = b1.load_spy_ohlc()
sig, exit_, ibs = b1.signals(df)
e, x = sig["breakout_ibs"].fillna(False).values, exit_.fillna(False).values
pos = np.zeros(len(df)); held = False; days = 0
for i in range(len(df)):
    if held:
        days += 1
        if x[i] and days >= 3:
            held = False; days = 0
    elif e[i]:
        held = True; days = 0
    pos[i] = 1.0 if held else 0.0
b1.run("r697b", pd.Series(pos, index=df.index), df)
