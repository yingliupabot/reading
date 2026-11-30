"""r18-nsi: Net share issuance anomaly (Pontiff & Woodgate 2008, JF).
Pre-registered in PRE_REGISTER.md. S&P 500 (all sectors); each May first
trading day, rank by NSI = ln(weighted-average shares_t / shares_{t-1})
(latest filed fiscal year vs prior year, EDGAR shares_wa); long lowest
quintile, short highest quintile, equal weight, hold 12 months. $0.5/$0.5,
return = (R_long - R_short)/2. Also reports the long leg alone.
First rebalance 2009-05 (needs FY2007-2008 share counts).
Known limitation (same as r17 shareholder-yield): share counts are NOT
split-adjusted in XBRL, so a stock split looks like issuance; no cleaning,
measured as-is, noted.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None or fy - 1 not in df.index:
            continue
        s_t = df.at[fy, "shares_wa"] if "shares_wa" in df.columns else np.nan
        s_p = df.at[fy - 1, "shares_wa"] if "shares_wa" in df.columns else np.nan
        if pd.isna(s_t) or pd.isna(s_p) or s_t <= 0 or s_p <= 0:
            continue
        rows.append((t, float(np.log(s_t / s_p))))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "nsi"]).set_index("t")
    lo = d["nsi"].quantile(0.2)
    hi = d["nsi"].quantile(0.8)
    longs = sorted(d[d["nsi"] <= lo].index)
    shorts = sorted(d[d["nsi"] >= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r18-nsi", strat_daily, legs, "2009-05->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_nsi.json", "w"), indent=2, ensure_ascii=False)
