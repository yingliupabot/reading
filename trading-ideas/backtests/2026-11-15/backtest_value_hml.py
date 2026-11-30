"""r19-value-hml: Fama-French B/M value factor, stock-level decile long-short.
S&P 500 ex-financials; B/M = equity / mktcap (price x shares, latest filed FY);
June last trading day rebalance, long top decile / short bottom decile,
equal weight, hold 12m. Also reports the long leg alone.
First rebalance 2009-06 (FY2008: 149 rankable >= 100). Pre-registered.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy, mktcap,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

holdings_list, cohort = [], []
for y in range(2009, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        if sector(t) == "Financials":
            continue
        fy = latest_fy(t, R)
        if fy is None:
            continue
        eq = df.at[fy, "equity"]
        if pd.isna(eq):
            continue
        mc = mktcap(t, R, fy)
        if mc is None or mc <= 0:
            continue
        rows.append((t, float(eq) / float(mc)))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "bm"]).set_index("t")
    lo = d["bm"].quantile(0.9)
    hi = d["bm"].quantile(0.1)
    longs = sorted(d[d["bm"] >= lo].index)
    shorts = sorted(d[d["bm"] <= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r19-value-hml", strat_daily, legs, "2009-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_value_hml.json", "w"), indent=2, ensure_ascii=False)
