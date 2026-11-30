"""r17-asset-growth: Cooper-Gulen-Schill (2008) asset growth anomaly.
Pre-registered in PRE_REGISTER.md. S&P 500 ex-financials; each June-end,
rank by total-asset growth (assets_t / assets_{t-1} - 1, EDGAR annual,
only fiscal years filed before the rebalance date); long lowest decile,
short highest decile, equal weight, hold 12 months. $0.5/$0.5, return =
(R_long - R_short)/2. Cost on exec day = gross turnover x 5bps.
First rebalance 2009-06 (needs FY2007 + FY2008 assets).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy, build_daily,
                          run_report, TDAYS)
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
        if fy is None or fy - 1 not in df.index:
            continue
        a0, a1 = df.at[fy, "assets"], df.at[fy - 1, "assets"]
        if pd.isna(a0) or pd.isna(a1) or a1 <= 0:
            continue
        rows.append((t, float(a0) / float(a1) - 1))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    s = pd.Series({t: g for t, g in rows})
    lo, hi = s.quantile(0.1), s.quantile(0.9)
    longs = sorted(s[s <= lo].index)
    shorts = sorted(s[s >= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)

# long-leg-only stats for the notes
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r17-asset-growth", strat_daily, legs, "2009-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_asset_growth.json", "w"), indent=2, ensure_ascii=False)
