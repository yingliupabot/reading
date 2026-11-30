"""r19 rescue: long-leg-only variants of the four EDGAR long-short entries.
Diagnosis (same for all four, cf. r18-gpa/sloan/nsi): the short leg bleeds in
the bull market -- low B/M / distressed / high-inventory-growth / low-R&D
stocks do not fall, they lag. Fix: drop the short leg, hold only the long leg
(top B/M decile / healthiest O-score decile / lowest inventory-growth decile /
highest R&D-intensity quintile), same rebalance dates, same execution/cost.
Each variant runs the full gate flow (pre-register, two segments, bear).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy, mktcap,
                          build_daily, run_report)
from lib import sharpe, cumret, maxdd, monthly_returns

def oscore(df, fy):
    if fy not in df.index or (fy - 1) not in df.index:
        return None
    ta = df.at[fy, "assets"]; eq = df.at[fy, "equity"]
    ca = df.at[fy, "ca"]; cl = df.at[fy, "cl"]
    ni = df.at[fy, "ni"]; ni1 = df.at[fy - 1, "ni"]
    cfo = df.at[fy, "cfo"]
    if any(pd.isna(x) for x in [ta, eq, ca, cl, ni, ni1, cfo]):
        return None
    if ta <= 0 or ca <= 0:
        return None
    tl = ta - eq
    if tl <= 0:
        return None
    wc = ca - cl
    intwo = 1.0 if (ni < 0 and ni1 < 0) else 0.0
    oeneg = 1.0 if tl > ta else 0.0
    denom = abs(ni) + abs(ni1)
    if denom == 0:
        return None
    chin = (ni - ni1) / denom
    return (-1.32 - 0.407 * np.log(ta) + 6.03 * (tl / ta) - 1.43 * (wc / ta)
            + 0.0757 * (cl / ca) - 2.37 * (ni / ta) - 1.83 * (cfo / tl)
            + 0.285 * intwo - 1.72 * oeneg - 0.521 * chin)

def cohorts_value_hml():
    out = []
    for y in range(2009, 2027):
        R = june_last_td(y); rows = []
        for t, df in ANNUAL.items():
            if sector(t) == "Financials":
                continue
            fy = latest_fy(t, R)
            if fy is None: continue
            eq = df.at[fy, "equity"]
            if pd.isna(eq): continue
            mc = mktcap(t, R, fy)
            if mc is None or mc <= 0: continue
            rows.append((t, float(eq) / float(mc)))
        if len(rows) < 100: continue
        d = pd.DataFrame(rows, columns=["t", "bm"]).set_index("t")
        out.append((R, sorted(d[d["bm"] >= d["bm"].quantile(0.9)].index), []))
    return out

def cohorts_oscore():
    out = []
    for y in range(2010, 2027):
        R = june_last_td(y); rows = []
        for t, df in ANNUAL.items():
            if sector(t) == "Financials":
                continue
            fy = latest_fy(t, R)
            if fy is None: continue
            o = oscore(df, fy)
            if o is None: continue
            rows.append((t, float(o)))
        if len(rows) < 100: continue
        d = pd.DataFrame(rows, columns=["t", "o"]).set_index("t")
        out.append((R, sorted(d[d["o"] <= d["o"].quantile(0.1)].index), []))
    return out

def cohorts_inventory():
    out = []
    for y in range(2011, 2027):
        R = june_last_td(y); rows = []
        for t, df in ANNUAL.items():
            fy = latest_fy(t, R)
            if fy is None or (fy - 1) not in df.index: continue
            inv = df.at[fy, "inv"]; inv1 = df.at[fy - 1, "inv"]
            if pd.isna(inv) or pd.isna(inv1) or inv1 == 0: continue
            rows.append((t, float(inv - inv1) / float(inv1)))
        if len(rows) < 100: continue
        d = pd.DataFrame(rows, columns=["t", "g"]).set_index("t")
        out.append((R, sorted(d[d["g"] <= d["g"].quantile(0.1)].index), []))
    return out

def cohorts_rnd():
    out = []
    for y in range(2010, 2027):
        R = june_last_td(y); rows = []
        for t, df in ANNUAL.items():
            fy = latest_fy(t, R)
            if fy is None: continue
            rnd = df.at[fy, "rnd"]
            if pd.isna(rnd): continue
            mc = mktcap(t, R, fy)
            if mc is None or mc <= 0: continue
            rows.append((t, float(rnd) / float(mc)))
        if len(rows) < 100: continue
        d = pd.DataFrame(rows, columns=["t", "r"]).set_index("t")
        out.append((R, sorted(d[d["r"] >= d["r"].quantile(0.8)].index), []))
    return out

for sid, fn, window in [
    ("r19-value-hml-long", cohorts_value_hml, "2009-06->2026-11"),
    ("r19-distress-oscore-long", cohorts_oscore, "2010-06->2026-11"),
    ("r19-inventory-growth-long", cohorts_inventory, "2011-06->2026-11"),
    ("r19-rnd-intensity-long", cohorts_rnd, "2010-06->2026-11"),
]:
    holdings = fn()
    strat_daily, legs = build_daily(holdings)
    print(sid, "cohorts:", len(holdings), "legs:", legs,
          "daily n:", len(strat_daily))
    out = run_report(sid, strat_daily, legs, window)
    json.dump(out, open(f"results_{sid.replace('r19-', '')}.json", "w"), indent=2, ensure_ascii=False)
