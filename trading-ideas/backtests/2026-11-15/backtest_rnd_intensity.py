"""r19-rnd-intensity: Chan, Lakonishok & Sougiannis (2001) R&D intensity,
quintile L/S. S&P 500 firms disclosing R&D only (missing -> excluded).
Signal = R&D expense (latest filed FY) / mktcap at rebalance.
June last trading day rebalance, long top quintile / short bottom quintile,
equal weight, hold 12m. Also reports the long leg alone.
First rebalance 2010-06: FY2008 disclosers only 61 (<100, r18 convention:
skip years with <100 rows); FY2009 disclosers 116. Pre-registered.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy, mktcap,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

holdings_list, cohort = [], []
for y in range(2010, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None:
            continue
        rnd = df.at[fy, "rnd"]
        if pd.isna(rnd):
            continue
        mc = mktcap(t, R, fy)
        if mc is None or mc <= 0:
            continue
        rows.append((t, float(rnd) / float(mc)))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "r"]).set_index("t")
    lo = d["r"].quantile(0.8)
    hi = d["r"].quantile(0.2)
    longs = sorted(d[d["r"] >= lo].index)
    shorts = sorted(d[d["r"] <= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r19-rnd-intensity", strat_daily, legs, "2010-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_rnd_intensity.json", "w"), indent=2, ensure_ascii=False)
