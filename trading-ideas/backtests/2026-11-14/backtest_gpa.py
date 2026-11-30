"""r18-gpa: Novy-Marx (2013) gross profitability premium, GP/A.
Pre-registered in PRE_REGISTER.md. S&P 500 ex-financials; each June last
trading day, rank by GP/A = GrossProfit / total Assets (latest filed fiscal
year); long top decile, short bottom decile, equal weight, hold 12 months.
$0.5/$0.5, return = (R_long - R_short)/2. Also reports the long leg alone.
First rebalance 2009-06 (needs FY2008). FY2025 coverage is thin (36 GP
values), so the 2026 formation is small -- noted, not excluded (r17 convention).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        if sector(t) == "Financials":
            continue
        fy = latest_fy(t, R)
        if fy is None:
            continue
        gp, assets = df.at[fy, "gp"], df.at[fy, "assets"]
        if pd.isna(gp) or pd.isna(assets) or assets <= 0:
            continue
        rows.append((t, float(gp) / float(assets)))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "gpa"]).set_index("t")
    lo = d["gpa"].quantile(0.9)
    hi = d["gpa"].quantile(0.1)
    longs = sorted(d[d["gpa"] >= lo].index)
    shorts = sorted(d[d["gpa"] <= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r18-gpa", strat_daily, legs, "2009-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_gpa.json", "w"), indent=2, ensure_ascii=False)
