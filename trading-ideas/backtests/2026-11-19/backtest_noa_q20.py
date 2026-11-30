"""r22-noa-q20 (RESCUE of r22-noa long-only):
Diagnosis: long-only lowest-decile NOA is real (full Sharpe 1.240 vs SPY 1.051,
cum +3658% vs +1037%, bear passes) but screen gap 0.330 / holdout gap 0.110.
Early years are thin (2009 universe 62 -> decile 6 stocks); concentration
idiosyncratic-vol drag is the diagnosed cause. Variant: same signal, same
execution, widest portfolio = lowest QUINTILE (top 20%) instead of decile.
No other parameter changes. If this fails, the NOA line closes.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
import pickle as _pk, edgar_common as _ec
_ec.ANNUAL = _pk.load(open("annual_r21.pkl", "rb"))
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, total_debt,
                          build_daily, run_report)

holdings_lo = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None:
            continue
        if any(pd.isna(df.at[fy, c]) for c in ("assets", "equity", "cash")):
            continue
        td = total_debt(t, fy)
        if td is None:
            continue
        assets = float(df.at[fy, "assets"])
        if assets <= 0:
            continue
        noa = (float(df.at[fy, "equity"]) + td - float(df.at[fy, "cash"])) / assets
        rows.append((t, noa))
    if len(rows) < 50:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "noa"]).set_index("t")
    n_q = max(1, len(d) // 5)
    lo = sorted(d.nsmallest(n_q, "noa").index)
    holdings_lo.append((R, lo, []))
    cohort.append((y, len(d), len(lo)))
print("rebalances:", len(holdings_lo))
print("cohort (year, universe, quintile n):", cohort)

strat_daily, legs = build_daily(holdings_lo)
print("daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs)
out = run_report("r22-noa-q20", strat_daily, legs, "2009-05->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_noa_q20.json", "w"), indent=2, ensure_ascii=False)
