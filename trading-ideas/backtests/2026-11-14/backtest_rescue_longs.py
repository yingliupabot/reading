"""r18 rescue variants: long-only legs of the three EDGAR long-short strategies.
Pre-registered in PRE_REGISTER.md §3 (rescue standard) + r17 precedent
(asset-growth -> asset-growth-long): when a long-short spread fails because
the SHORT leg bleeds in bull markets while the LONG leg is a real component
(full-window Sharpe > SPY), test the long leg standalone with the full gate
report (segments + bear). Formations identical to the parent scripts;
only the short leg is dropped.
- r18-gpa-long: top GP/A decile, ex-financials, June rebalance.
- r18-sloan-long: lowest-accrual decile, ex-financials, June rebalance.
- r18-nsi-long: lowest-NSI quintile, all sectors, May rebalance.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, may_first_td,
                          latest_fy, build_daily, run_report)

def formation_gpa():
    hl, cohort = [], []
    for y in range(2009, 2027):
        R = june_last_td(y)
        rows = []
        for t, df in ANNUAL.items():
            if sector(t) == "Financials":
                continue
            fy = latest_fy(t, R)
            if fy is None:
                continue
            gp, assets = df.at[fy, "gp"], df.at[fy, "assets"]
            if pd.isna(gp) or pd.isna(assets) or assets <= 0:
                continue
            rows.append((t, float(gp) / float(assets)))
        if len(rows) < 100:
            continue
        d = pd.DataFrame(rows, columns=["t", "gpa"]).set_index("t")
        longs = sorted(d[d["gpa"] >= d["gpa"].quantile(0.9)].index)
        hl.append((R, longs, []))
        cohort.append((y, len(rows), len(longs)))
    return hl, cohort

def formation_sloan():
    hl, cohort = [], []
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
            rows.append((t, (float(ni) - float(cfo)) / ((float(a_t) + float(a_p)) / 2)))
        if len(rows) < 100:
            continue
        d = pd.DataFrame(rows, columns=["t", "acc"]).set_index("t")
        longs = sorted(d[d["acc"] <= d["acc"].quantile(0.1)].index)
        hl.append((R, longs, []))
        cohort.append((y, len(rows), len(longs)))
    return hl, cohort

def formation_nsi():
    hl, cohort = [], []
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
            continue
        d = pd.DataFrame(rows, columns=["t", "nsi"]).set_index("t")
        longs = sorted(d[d["nsi"] <= d["nsi"].quantile(0.2)].index)
        hl.append((R, longs, []))
        cohort.append((y, len(rows), len(longs)))
    return hl, cohort

for sid, fn, window in [("r18-gpa-long", formation_gpa, "2010-07->2026-11"),
                        ("r18-sloan-long", formation_sloan, "2010-07->2026-11"),
                        ("r18-nsi-long", formation_nsi, "2010-05->2026-11")]:
    hl, cohort = fn()
    strat_daily, legs = build_daily(hl)
    print(sid, "rebalances:", len(hl), "legs:", legs, "cohort:", cohort)
    print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
    out = run_report(sid, strat_daily, legs, window)
    out["cohort"] = cohort
    json.dump(out, open(f"results_{sid}.json", "w"), indent=2, ensure_ascii=False)
