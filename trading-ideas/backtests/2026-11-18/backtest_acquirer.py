"""r21-acquirer-multiple: Carlisle Acquirer's Multiple (EV/EBIT, lowest 30).
Pre-registered in PRE_REGISTER.md §3h. S&P 500 ex-financials ex-utilities,
May first trading day rebalance, latest FY filed before rebalance date.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, mktcap,
                          total_debt, build_daily, run_report)
import pickle as _pk, edgar_common as _ec
_ec.ANNUAL = _pk.load(open("annual_r21.pkl", "rb"))
ANNUAL = _ec.ANNUAL  # FIXED parser (end-date keying), see PRE_REGISTER_addendum_s5.md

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
        cash = df.at[fy, "cash"]
        if any(pd.isna(v) for v in (ebit, cash)):
            continue
        if float(ebit) <= 0:
            continue
        mc = mktcap(t, R, fy)
        td = total_debt(t, fy)
        if mc is None or td is None:
            continue
        ev = mc + td - float(cash)
        if ev <= 0:
            continue
        rows.append((t, float(ebit) / ev))  # EBIT/EV yield; lowest multiple = highest yield
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "ey"]).set_index("t")
    top30 = sorted(d.nlargest(30, "ey").index)
    holdings_list.append((R, top30, []))
    cohort.append((y, len(rows), len(top30)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, holdings):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
print("legs:", legs)
out = run_report("r21-acquirer-multiple", strat_daily, legs, f"{holdings_list[0][0].date()}->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_acquirer_multiple.json", "w"), indent=2, ensure_ascii=False)
