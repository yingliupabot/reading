"""04 tom-spy: daily, hold SPY only on last trading day of month + first 3
trading days of next month, else cash. Cost 5bps per position change."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas/common"))
from lib import load, segment_report, BASE

d, me = load()
spy = d["SPY"].dropna()
ret = spy.pct_change().dropna()
# calendar position of each trading day within its month
months = ret.index.to_period("M")
pos_in_month = pd.Series(np.zeros(len(ret), dtype=int), index=ret.index)
for m, grp in ret.groupby(months):
    pos_in_month.loc[grp.index] = np.arange(1, len(grp) + 1)
    # last trading day flag
    last = grp.index[-1]
    pos_in_month.loc[last] = 99
tom = ((pos_in_month == 99) | (pos_in_month <= 3)).astype(float)
prev = tom.shift(1).fillna(0)
changes = (tom != prev)
n_trades = int(changes.sum())
net = tom * ret - 0.0005 * changes.astype(float)
spy_r = ret.copy()
dd = spy / spy.cummax() - 1.0
bear = (dd <= -0.20).reindex(net.index).fillna(False)
split_idx = int(len(net) * 0.8)
rep = segment_report("tom-spy", net, spy_r, 252, bear, split_idx)
out = {"strategy": "tom-spy", "window": str(net.index[0].date()) + " -> " + str(net.index[-1].date()),
       "selection": str(net.index[0].date()) + " -> " + str(net.index[split_idx - 1].date()),
       "holdout": str(net.index[split_idx].date()) + " -> " + str(net.index[-1].date()),
       "n_trading_days": len(net), "split_idx": split_idx,
       "trades_position_changes": n_trades,
       "tom_days": int(tom.sum()), "tom_share_pct": round(float(tom.mean()) * 100, 2),
       "bear_days_in_window": int(bear.sum()), "segments": rep}
print(json.dumps(out, indent=1, ensure_ascii=False))
os.makedirs(BASE + "/04-tom-spy", exist_ok=True)
json.dump(out, open(BASE + "/04-tom-spy/results.json", "w"), indent=1, ensure_ascii=False)
net.to_csv(BASE + "/04-tom-spy/net_daily_returns.csv")
