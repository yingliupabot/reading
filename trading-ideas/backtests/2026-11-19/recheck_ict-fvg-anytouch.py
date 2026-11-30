"""Independent recheck of r23-ict-fvg-anytouch (random draw, seed 20261119).
Does NOT import lib or any backtest module. Recomputes from raw
SPY_ohlc.csv: adjusted OHLC (factor Adj Close / Close), FVG formation
(3-bar gap + middle-bar body >= 1.5x 20-day mean body + close vs SMA50),
entry on any close inside the gap, stop/target/10-day exits, 5bps costs,
monthly native returns, 80/20 split, gates, bear segment (SPY drawdown
>= 20% days, daily, sqrt(252)), full Sharpe/cum/maxDD.
16 items compared to results_r23-ict-fvg-anytouch.json, tolerance 5e-4
(legs exact)."""
import pandas as pd, numpy as np, json

d = pd.read_csv("SPY_ohlc.csv", index_col=0, parse_dates=True)
f = d["Adj Close"] / d["Close"]
O = (d["Open"] * f).values
H = (d["High"] * f).values
L = (d["Low"] * f).values
C = d["Adj Close"].values
idx = d.index
n = len(idx)
COST = 0.0005

body = np.abs(C - O)
sma50 = pd.Series(C).rolling(50).mean().values
strat = np.zeros(n)
trades = 0
formed_bull = formed_bear = 0
pending = []  # [dir, lo, hi, stop, target]
pos = None    # [dir, entry, entry_idx, stop, target]
pend_entry = None  # [dir, stop, target]

for i in range(50, n):
    # formation (before entry/exit checks on the same day)
    avg_body = body[i - 20:i].mean()
    if L[i] > H[i - 2] and body[i - 1] >= 1.5 * avg_body and C[i] > sma50[i]:
        lo, hi = H[i - 2], L[i]
        pending.append([1, lo, hi, lo * 0.999, H[i - 10:i].max()])
        formed_bull += 1
    elif H[i] < L[i - 2] and body[i - 1] >= 1.5 * avg_body and C[i] < sma50[i]:
        lo, hi = H[i], L[i - 2]
        pending.append([-1, lo, hi, hi * 1.001, L[i - 10:i].min()])
        formed_bear += 1
    if pend_entry is not None:
        dd, stop, target = pend_entry
        pos = [dd, O[i], i, stop, target]
        trades += 1
        if dd == 1:
            if L[i] <= stop:
                strat[i] = stop / O[i] - 1 - 2 * COST
                pos = None
            elif H[i] >= target:
                strat[i] = target / O[i] - 1 - 2 * COST
                pos = None
            else:
                strat[i] = C[i] / O[i] - 1 - COST
        else:
            if H[i] >= stop:
                strat[i] = O[i] / stop - 1 - 2 * COST
                pos = None
            elif L[i] <= target:
                strat[i] = O[i] / target - 1 - 2 * COST
                pos = None
            else:
                strat[i] = O[i] / C[i] - 1 - COST
        pend_entry = None
        continue
    if pos is not None:
        dd = pos[0]
        done = False
        if dd == 1:
            if L[i] <= pos[3]:
                strat[i] = pos[3] / C[i - 1] - 1 - COST
                done = True
            elif H[i] >= pos[4]:
                strat[i] = pos[4] / C[i - 1] - 1 - COST
                done = True
            elif i >= pos[2] + 10:
                strat[i] = C[i] / C[i - 1] - 1 - COST
                done = True
            else:
                strat[i] = C[i] / C[i - 1] - 1
        else:
            if H[i] >= pos[3]:
                strat[i] = C[i - 1] / pos[3] - 1 - COST
                done = True
            elif L[i] <= pos[4]:
                strat[i] = C[i - 1] / pos[4] - 1 - COST
                done = True
            elif i >= pos[2] + 10:
                strat[i] = C[i - 1] / C[i] - 1 - COST
                done = True
            else:
                strat[i] = C[i - 1] / C[i] - 1
        if done:
            pos = None
        pending = [g for g in pending
                   if not ((g[0] == 1 and C[i] < g[1]) or (g[0] == -1 and C[i] > g[2]))]
        continue
    # flat: trigger / invalidate
    keep = []
    hit = None
    for g in pending:
        if g[0] == 1:
            if C[i] < g[1]:
                continue
            if g[1] <= C[i] <= g[2]:
                hit = g
                continue
            keep.append(g)
        else:
            if C[i] > g[2]:
                continue
            if g[1] <= C[i] <= g[2]:
                hit = g
                continue
            keep.append(g)
    pending = keep
    if hit is not None:
        pend_entry = [hit[0], hit[3], hit[4]]

print("formed bull/bear:", formed_bull, formed_bear, "trades:", trades)
strat_s = pd.Series(strat, index=idx)
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_daily = spy.pct_change(fill_method=None).loc[idx]

def sharpe(r, freq):
    r = pd.Series(r).dropna()
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def maxdd(r):
    r = pd.Series(r).dropna()
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())

# NOTE: the backtest reports this daily strategy on its NATIVE (daily) frequency,
# so the recheck splits and annualizes the daily series with freq 252, exactly
# as lib.report does for strat_native = strat_daily, native_freq = 252.
sm = strat_s
bm = spy_daily
common = sm.index.intersection(bm.index)
sm, bm = sm.loc[common], bm.loc[common]

def split80(s):
    s = pd.Series(s).dropna()
    k = int(len(s) * 0.8)
    return s.iloc[:k], s.iloc[k:]

s_scr, s_hold = split80(sm)
b_scr, b_hold = split80(bm)
dd = spy / spy.cummax() - 1
bear_days = dd[dd <= -0.20].index.intersection(idx)
s_bear = strat_s.loc[bear_days]
b_bear = spy_daily.loc[bear_days]

mine = {
    "legs": trades,
    "screen_strat_sharpe": sharpe(s_scr, 252),
    "screen_spy_sharpe": sharpe(b_scr, 252),
    "screen_gate": max(0.6, sharpe(b_scr, 252) + 0.5),
    "holdout_strat_sharpe": sharpe(s_hold, 252),
    "holdout_spy_sharpe": sharpe(b_hold, 252),
    "holdout_gate": max(0.6, sharpe(b_hold, 252) + 0.5),
    "bear_n_days": int(len(bear_days)),
    "bear_strat_sharpe": sharpe(s_bear, 252),
    "bear_spy_sharpe": sharpe(b_bear, 252),
    "full_strat_sharpe": sharpe(sm, 252),
    "full_spy_sharpe": sharpe(bm, 252),
    "strat_cum": cumret(sm),
    "spy_cum": cumret(bm),
    "strat_maxdd": maxdd(sm),
    "spy_maxdd": maxdd(bm),
}
orig = json.load(open("results_r23-ict-fvg-anytouch.json"))
theirs = {
    "legs": orig["legs"],
    "screen_strat_sharpe": orig["screen"]["strat_sharpe"],
    "screen_spy_sharpe": orig["screen"]["spy_sharpe"],
    "screen_gate": orig["screen"]["gate"],
    "holdout_strat_sharpe": orig["holdout"]["strat_sharpe"],
    "holdout_spy_sharpe": orig["holdout"]["spy_sharpe"],
    "holdout_gate": orig["holdout"]["gate"],
    "bear_n_days": orig["bear"]["n_days"],
    "bear_strat_sharpe": orig["bear"]["strat_sharpe"],
    "bear_spy_sharpe": orig["bear"]["spy_sharpe"],
    "full_strat_sharpe": orig["full"]["strat_sharpe"],
    "full_spy_sharpe": orig["full"]["spy_sharpe"],
    "strat_cum": orig["full"]["strat_cum"],
    "spy_cum": orig["full"]["spy_cum"],
    "strat_maxdd": orig["full"]["strat_maxdd"],
    "spy_maxdd": orig["full"]["spy_maxdd"],
}
n_ok = 0
for k in mine:
    a, b = mine[k], theirs[k]
    ok = (a == b) if k in ("legs", "bear_n_days") else (a is not None and b is not None and abs(a - b) <= 5e-4)
    n_ok += int(ok)
    print(f"{k:24s} mine={a!r:>22} theirs={b!r:>22} {'OK' if ok else 'MISMATCH'}")
print(f"RESULT: {n_ok}/16 match")
json.dump({"mine": mine, "theirs": theirs, "n_match": n_ok},
          open("recheck_ict-fvg-anytouch.json", "w"), indent=2)
