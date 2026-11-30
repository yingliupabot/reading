"""r18-sloan: Sloan (1996) accruals anomaly, cash-flow version.
Pre-registered in PRE_REGISTER.md. S&P 500 ex-financials; each June last
trading day, rank by accrual ratio = (NetIncome - CFO) / average total assets
(latest filed fiscal year vs prior year); long lowest decile, short highest
decile, equal weight, hold 12 months. $0.5/$0.5, return = (R_long - R_short)/2.
Also reports the long leg alone. First rebalance 2009-06 (needs FY2007-2008).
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
        if fy is None or fy - 1 not in df.index:
            continue
        ni, cfo = df.at[fy, "ni"], df.at[fy, "cfo"]
        a_t, a_p = df.at[fy, "assets"], df.at[fy - 1, "assets"]
        if any(pd.isna(v) for v in (ni, cfo, a_t, a_p)) or a_t <= 0 or a_p <= 0:
            continue
        acc = (float(ni) - float(cfo)) / ((float(a_t) + float(a_p)) / 2)
        rows.append((t, acc))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "acc"]).set_index("t")
    lo = d["acc"].quantile(0.1)
    hi = d["acc"].quantile(0.9)
    longs = sorted(d[d["acc"] <= lo].index)
    shorts = sorted(d[d["acc"] >= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r18-sloan", strat_daily, legs, "2009-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_sloan.json", "w"), indent=2, ensure_ascii=False)
