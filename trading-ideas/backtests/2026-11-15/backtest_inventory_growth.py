"""r19-inventory-growth: Belo & Lin (2012) inventory growth spread, decile L/S.
S&P 500 all sectors; signal = (Inv_t - Inv_{t-1})/Inv_{t-1} (EDGAR InventoryNet,
annual frame); missing inventory -> excluded from ranking.
June last trading day rebalance, long lowest decile / short highest decile,
equal weight, hold 12m. Also reports the long leg alone.
First rebalance 2011-06 (FY2010: 155 rankable >= 100; FY2009: 79).
Pre-registered.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

holdings_list, cohort = [], []
for y in range(2011, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None or (fy - 1) not in df.index:
            continue
        inv = df.at[fy, "inv"]; inv1 = df.at[fy - 1, "inv"]
        if pd.isna(inv) or pd.isna(inv1) or inv1 == 0:
            continue
        rows.append((t, float(inv - inv1) / float(inv1)))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "g"]).set_index("t")
    lo = d["g"].quantile(0.1)
    hi = d["g"].quantile(0.9)
    longs = sorted(d[d["g"] <= lo].index)
    shorts = sorted(d[d["g"] >= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r19-inventory-growth", strat_daily, legs, "2011-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_inventory_growth.json", "w"), indent=2, ensure_ascii=False)
