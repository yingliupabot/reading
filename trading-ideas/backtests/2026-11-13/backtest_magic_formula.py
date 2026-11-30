"""r17-magic-formula: Greenblatt magic formula (value + quality double rank).
Pre-registered in PRE_REGISTER.md. S&P 500 ex-financials ex-utilities; each
May first trading day, rank by EY = EBIT/EV and ROC = EBIT/(NWC + net PPE);
combined rank sum; top 30 equal weight, hold 12 months. EV = mktcap
(price x latest annual shares) + total debt (LT + current) - cash.
Only fiscal years filed before the rebalance date. Long-only.
First rebalance 2009-05 (needs FY2008).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, mktcap,
                          total_debt, build_daily, run_report)

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        sec = sector(t)
        if sec in ("Financials", "Utilities"):
            continue
        fy = latest_fy(t, R)
        if fy is None:
            continue
        ebit = df.at[fy, "ebit"]
        ca, cl, ppe = df.at[fy, "ca"], df.at[fy, "cl"], df.at[fy, "ppe"]
        cash = df.at[fy, "cash"]
        if any(pd.isna(v) for v in (ebit, ca, cl, ppe, cash)):
            continue
        mc = mktcap(t, R, fy)
        td = total_debt(t, fy)
        if mc is None or td is None:
            continue
        ev = mc + td - float(cash)
        denom = (float(ca) - float(cl)) + float(ppe)
        if ev <= 0 or denom <= 0:
            continue
        ey = float(ebit) / ev
        roc = float(ebit) / denom
        rows.append((t, ey, roc))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "ey", "roc"]).set_index("t")
    d["r_ey"] = d["ey"].rank(ascending=False, method="average")
    d["r_roc"] = d["roc"].rank(ascending=False, method="average")
    d["combined"] = d["r_ey"] + d["r_roc"]
    top30 = sorted(d.nsmallest(30, "combined").index)
    holdings_list.append((R, top30, []))
    cohort.append((y, len(rows), len(top30)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, holdings):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
out = run_report("r17-magic-formula", strat_daily, legs, "2009-05->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_magic_formula.json", "w"), indent=2, ensure_ascii=False)
