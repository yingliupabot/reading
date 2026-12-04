"""r71 A-share size L/S: long CSI500 / short HS300, monthly rebalance. See PRE_REGISTER_r64.md."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
COST = 0.0005

c500 = pd.read_csv(os.path.join(BASE, "CSI500_daily.csv"), index_col=0, parse_dates=True)["close"]
h300 = pd.read_csv(os.path.join(BASE, "HS300_daily.csv"), index_col=0, parse_dates=True)["close"]
# window 2006-01-03 -> 2026-12-04 (akshare last day); align on common trading days
df = pd.DataFrame({"c500": c500, "h300": h300}).dropna()
df = df.loc["2006-01-03":"2026-12-04"]
r500 = df["c500"].pct_change()
r300 = df["h300"].pct_change()
print(f"common trading days: {len(df)}  first={df.index[0].date()} last={df.index[-1].date()}")

# month-end trading days (Chinese calendar)
me_set = set(df.groupby(df.index.to_period("M")).tail(1).index)

w500, w300 = 0.5, 0.5
strat_daily = pd.Series(0.0, index=df.index)
rebs = 0
cost_total = 0.0
for i, day in enumerate(df.index):
    if i == 0:
        # initial entry: full notional traded once
        strat_daily.loc[day] = -COST * 1.0
        cost_total += COST
        continue
    rp = w500 * r500.loc[day] - w300 * r300.loc[day]
    # drift weights
    v = 1 + rp
    w500 = w500 * (1 + r500.loc[day]) / v
    w300 = w300 * (1 - r300.loc[day]) / v
    c = 0.0
    if day in me_set and day != df.index[-1]:
        turnover = 0.5 * (abs(w500 - 0.5) + abs(w300 - 0.5))
        c = COST * turnover
        cost_total += c
        w500, w300 = 0.5, 0.5
        rebs += 1
    strat_daily.loc[day] = rp - c
print(f"rebalances: {rebs}  total cost drag: {cost_total:.4f}")

strat_m = lib.monthly_returns(strat_daily)
# SPY monthly (Yahoo, from r69 download)
spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
spy_d = spy_px.pct_change().dropna()
spy_m = lib.monthly_returns(spy_d)
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print(f"monthly obs: {len(strat_m)}  first={strat_m.index[0].date()} last={strat_m.index[-1].date()}")
print(f"split month (80%): {strat_m.index[int(len(strat_m)*0.8)]}")

res = lib.report("r71-cn-size-ls", strat_daily, strat_m, 12, spy_px, spy_m,
                 rebs, "2006-01->2026-12")
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r64.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
