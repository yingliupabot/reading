"""r19-monday-short: French (1980) weekend effect. Short 100% SPY at Friday
close, cover at Monday close (next trading day if Monday is a holiday);
cash (BIL daily return, 0 before BIL inception 2007-05-30) otherwise.
Execution is Friday close (MOC), deviating from the library's next-day
convention -- pre-registered. Borrow cost NOT modelled (noted limitation).
Window daily 2006-01 -> 2026-10 (entries with Friday <= 2026-10-30).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
bil = pd.read_csv("BIL_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
cal = spy_px.index
spy_ret = spy_px.pct_change()
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

fridays = cal[cal.weekday == 4]
fridays = fridays[(fridays >= "2006-01-03") & (fridays <= "2026-10-30")]
exits = {}
for f in fridays:
    i = cal.get_loc(f)
    exits[cal[min(i + 1, len(cal) - 1)]] = f
print("fridays:", len(fridays), "exits:", len(exits))

strat = bil_ret.copy()
for ex in exits:
    strat.loc[ex] = -spy_ret.loc[ex]
strat = strat.loc["2006-01-03":"2026-11-13"].dropna()
print("strat daily n:", len(strat), strat.index.min().date(), "->", strat.index.max().date())
legs = len(fridays)
out = report("r19-monday-short", strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs, "2006-01->2026-10")
out["n_shorts"] = legs
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_monday_short.json", "w"), indent=2, ensure_ascii=False)
