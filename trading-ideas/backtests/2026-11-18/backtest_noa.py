"""r22-noa: Hirshleifer et al. (2004) net operating assets.
Pre-registered in PRE_REGISTER.md §3b. NOA/TA = (equity + total debt - cash) /
assets, annual_r21.pkl (fixed parser). Coverage check: first formation year
with computable universe >= 50 is 2009 (62 tickers); 2006-2008 have 0.
Window therefore shifts to 2009->2026 (17.5y of returns, >= 15y floor).
Main spec: long-only lowest decile equal-weight, hold 12 months.
Attached spec: long-short (long lowest / short highest decile).
Rebalance May first trading day; only FYs filed before rebalance date.
No financials exclusion (paper has none; consistent with r17-r19 practice).
Orthogonality (report only): Spearman corr of NOA/TA rank vs accrual rank
((ni-cfo)/assets) and asset-growth rank (assets YoY), averaged by year.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
import pickle as _pk, edgar_common as _ec
_ec.ANNUAL = _pk.load(open("annual_r21.pkl", "rb"))
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, total_debt,
                          build_daily, run_report)
from scipy.stats import spearmanr

holdings_lo, holdings_ls = [], []
cohort = []
spear_acc, spear_gro = [], []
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
        # orthogonality inputs (same FY)
        ni = df.at[fy, "ni"]
        cfo = df.at[fy, "cfo"]
        acc = (float(ni) - float(cfo)) / assets if not (pd.isna(ni) or pd.isna(cfo)) else np.nan
        gro = np.nan
        if fy - 1 in df.index and not pd.isna(df.at[fy - 1, "assets"]) and float(df.at[fy - 1, "assets"]) > 0:
            gro = assets / float(df.at[fy - 1, "assets"]) - 1
        rows.append((t, noa, acc, gro))
    if len(rows) < 50:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "noa", "acc", "gro"]).set_index("t")
    n_dec = max(1, len(d) // 10)
    lo = sorted(d.nsmallest(n_dec, "noa").index)
    hi = sorted(d.nlargest(n_dec, "noa").index)
    holdings_lo.append((R, lo, []))
    holdings_ls.append((R, lo, hi))
    cohort.append((y, len(d), len(lo)))
    # orthogonality (report only)
    sub = d.dropna(subset=["acc"])
    if len(sub) > 10:
        spear_acc.append(float(spearmanr(sub["noa"], sub["acc"]).statistic))
    sub = d.dropna(subset=["gro"])
    if len(sub) > 10:
        spear_gro.append(float(spearmanr(sub["noa"], sub["gro"]).statistic))
print("rebalances:", len(holdings_lo))
print("cohort (year, universe, decile n):", cohort)
print("Spearman NOA vs accrual (mean over years):", round(float(np.mean(spear_acc)), 3),
      "n_years:", len(spear_acc))
print("Spearman NOA vs asset growth (mean over years):", round(float(np.mean(spear_gro)), 3),
      "n_years:", len(spear_gro))

strat_daily, legs = build_daily(holdings_lo)
print("long-only daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs)
out = run_report("r22-noa", strat_daily, legs, "2009-05->2026-11")
out["cohort"] = cohort
out["spearman_accrual_mean"] = float(np.mean(spear_acc))
out["spearman_asset_growth_mean"] = float(np.mean(spear_gro))
json.dump(out, open("results_noa.json", "w"), indent=2, ensure_ascii=False)

strat_daily_ls, legs_ls = build_daily(holdings_ls)
print("long-short daily n:", len(strat_daily_ls), "legs:", legs_ls)
out_ls = run_report("r22-noa-ls", strat_daily_ls, legs_ls, "2009-05->2026-11")
out_ls["cohort"] = cohort
json.dump(out_ls, open("results_noa_ls.json", "w"), indent=2, ensure_ascii=False)
