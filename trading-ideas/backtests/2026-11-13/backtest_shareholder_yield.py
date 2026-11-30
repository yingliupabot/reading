"""r17-shareholder-yield: Faber shareholder yield, three-component version.
Pre-registered in PRE_REGISTER.md. S&P 500 ex-financials; each May first
trading day, SY = dividend yield (trailing-12m common dividends / mktcap)
+ net buyback yield (1 - shares_t / shares_{t-1}) + net debt paydown yield
((total debt_{t-1} - total debt_t) / mktcap); top 10% equal weight, hold 12
months. Only fiscal years filed before the rebalance date. Shares via
balance-sheet shares outstanding, fallback weighted-average basic shares.
Long-only. First rebalance 2009-05 (needs FY2007 + FY2008).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, mktcap,
                          total_debt, build_daily, run_report, shares_at)

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        if sector(t) == "Financials":
            continue
        fy = latest_fy(t, R)
        if fy is None or fy - 1 not in df.index:
            continue
        div = df.at[fy, "div"]
        if pd.isna(div):
            continue
        mc = mktcap(t, R, fy)
        if mc is None or mc <= 0:
            continue
        sh_t, sh_p = shares_at(t, fy), shares_at(t, fy - 1)
        if sh_t is None or sh_p is None or sh_p <= 0:
            continue
        d_t, d_p = total_debt(t, fy), total_debt(t, fy - 1)
        if d_t is None or d_p is None:
            continue
        sy = (float(div) / mc
              + (1 - sh_t / sh_p)
              + ((d_p - d_t) / mc))
        rows.append((t, sy))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    s = pd.Series({t: v for t, v in rows})
    cut = s.quantile(0.9)
    top = sorted(s[s >= cut].index)
    holdings_list.append((R, top, []))
    cohort.append((y, len(rows), len(top)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, holdings):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
out = run_report("r17-shareholder-yield", strat_daily, legs, "2009-05->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_shareholder_yield.json", "w"), indent=2, ensure_ascii=False)
