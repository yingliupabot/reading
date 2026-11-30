"""r21-neff-lowpe-yield: Neff low P/E + dividend discipline (total return / P/E).
Pre-registered in PRE_REGISTER.md §3i. S&P 500 (no sector exclusion), May
first trading day rebalance, latest FY filed before rebalance date.
EPS = ni / shares_wa (basic). Div yield = div / mktcap (NaN div treated as 0:
no dividend tag = no dividend paid). Total return ratio = (EPS growth +
div yield) / P/E. Screens (fixed before running): P/E < 0.70 x universe
median P/E; ratio > 1.5 x universe median ratio; EPS growth in (7%, 20%).
Hold top 30 by ratio, equal weight (fewer if fewer pass).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, mktcap,
                          total_debt, build_daily, run_report, price_before)
import pickle as _pk, edgar_common as _ec
_ec.ANNUAL = _pk.load(open("annual_r21.pkl", "rb"))
ANNUAL = _ec.ANNUAL  # FIXED parser (end-date keying), see PRE_REGISTER_addendum_s5.md

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    rows = []
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None or (fy - 1) not in df.index:
            continue
        ni, ni_prev = df.at[fy, "ni"], df.at[fy - 1, "ni"]
        sh, sh_prev = df.at[fy, "shares_wa"], df.at[fy - 1, "shares_wa"]
        div = df.at[fy, "div"]
        if any(pd.isna(v) for v in (ni, ni_prev, sh, sh_prev)):
            continue
        if sh <= 0 or sh_prev <= 0 or ni_prev <= 0:
            continue
        eps = float(ni) / float(sh)
        eps_prev = float(ni_prev) / float(sh_prev)
        if eps <= 0 or eps_prev <= 0:
            continue
        g = eps / eps_prev - 1
        p = price_before(t, R)
        mc = mktcap(t, R, fy)
        if p is None or mc is None:
            continue
        pe = p / eps
        divy = (0.0 if pd.isna(div) else float(div)) / mc
        ratio = (g + divy) / pe
        rows.append((t, pe, g, divy, ratio))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "pe", "g", "divy", "ratio"]).set_index("t")
    med_pe = d["pe"].median()
    med_ratio = d["ratio"].median()
    sel = d[(d["pe"] < 0.70 * med_pe) & (d["ratio"] > 1.5 * med_ratio)
            & (d["g"] > 0.07) & (d["g"] < 0.20)]
    if len(sel) == 0:
        print(y, "no passers; universe", len(d), "med_pe", round(med_pe, 2),
              "med_ratio", round(med_ratio, 4))
        continue
    top = sorted(sel.nlargest(min(30, len(sel)), "ratio").index)
    holdings_list.append((R, top, []))
    cohort.append((y, len(rows), len(sel), len(top)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, passers, holdings):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
print("legs:", legs)
out = run_report("r21-neff-lowpe-yield", strat_daily, legs, f"{holdings_list[0][0].date()}->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_neff.json", "w"), indent=2, ensure_ascii=False)
