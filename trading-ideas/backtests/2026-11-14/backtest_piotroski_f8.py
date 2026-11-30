"""r18-piotroski-f8: Piotroski F-Score, 8-item version (gross margin dropped).
Pre-registered in PRE_REGISTER.md. No academic standard definition -- this is
a library adaptation of Piotroski (JAR 2000); the r17 9-item version was
blocked by data (7 legs) because banks/insurers/REITs do not report gross
margin. Same as r17-piotroski-fscore except: (a) drop item (8) gross-margin
improvement; (b) thresholds scaled by proportion: long F >= 7 (was 8/9),
short F <= 2 (was 2/9). Value bucket = top B/M quintile; May first trading
day; equal weight; hold 12 months. $0.5/$0.5. Also reports the long leg.
First rebalance 2009-05. Coverage is counted first: if legs < 100, blocked.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, may_first_td, latest_fy, mktcap,
                          build_daily, run_report, shares_at)
from lib import sharpe, cumret, maxdd, monthly_returns

def fscore8(t, fy):
    df = ANNUAL.get(t)
    if df is None:
        return None
    for y in (fy, fy - 1, fy - 2):
        if y not in df.index:
            return None
    g = lambda c, y: df.at[y, c]
    need = [g("ni", fy), g("ni", fy - 1), g("cfo", fy), g("assets", fy),
            g("assets", fy - 1), g("assets", fy - 2), g("ltdebt", fy),
            g("ltdebt", fy - 1), g("ca", fy), g("ca", fy - 1), g("cl", fy),
            g("cl", fy - 1), g("rev", fy), g("rev", fy - 1)]
    if any(pd.isna(v) for v in need):
        return None
    lt = {}
    for y in (fy, fy - 1):
        v = g("ltdebt", y)
        lt[y] = 0.0 if (pd.isna(v) and df["ltdebt"].notna().sum() == 0) else v
    if any(pd.isna(v) for v in lt.values()):
        return None
    sh_t, sh_p = shares_at(t, fy), shares_at(t, fy - 1)
    if sh_t is None or sh_p is None:
        return None
    roa_t = g("ni", fy) / g("assets", fy - 1)
    roa_p = g("ni", fy - 1) / g("assets", fy - 2)
    cfo_t = g("cfo", fy) / g("assets", fy - 1)
    s = 0
    s += 1 if roa_t > 0 else 0
    s += 1 if cfo_t > 0 else 0
    s += 1 if roa_t > roa_p else 0
    s += 1 if g("cfo", fy) > g("ni", fy) else 0
    s += 1 if lt[fy] / g("assets", fy) < lt[fy - 1] / g("assets", fy - 1) else 0
    s += 1 if g("ca", fy) / g("cl", fy) > g("ca", fy - 1) / g("cl", fy - 1) else 0
    s += 1 if sh_t <= sh_p else 0
    s += 1 if g("rev", fy) / g("assets", fy) > g("rev", fy - 1) / g("assets", fy - 1) else 0
    return s

holdings_list = []
cohort = []
for y in range(2009, 2027):
    R = may_first_td(y)
    bm = {}
    for t, df in ANNUAL.items():
        fy = latest_fy(t, R)
        if fy is None:
            continue
        eq = df.at[fy, "equity"]
        if pd.isna(eq):
            continue
        mc = mktcap(t, R, fy)
        if mc is None or mc <= 0:
            continue
        bm[t] = float(eq) / mc
    if len(bm) < 100:
        print(y, "too few for B/M:", len(bm))
        continue
    s = pd.Series(bm)
    cut = s.quantile(0.8)
    bucket = sorted(s[s >= cut].index)
    scored = {}
    for t in bucket:
        fy = latest_fy(t, R)
        f = fscore8(t, fy)
        if f is not None:
            scored[t] = f
    longs = sorted([t for t, f in scored.items() if f >= 7])
    shorts = sorted([t for t, f in scored.items() if f <= 2])
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(bm), len(bucket), len(scored), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, bm_universe, bucket, scored, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
if legs < 100:
    print("BLOCKED: legs < 100")
    out = {"id": "r18-piotroski-f8", "blocked": True, "legs": int(legs), "cohort": cohort}
    json.dump(out, open("results_piotroski_f8.json", "w"), indent=2, ensure_ascii=False)
else:
    long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
    long_m = monthly_returns(long_daily)
    out = run_report("r18-piotroski-f8", strat_daily, legs, "2009-05->2026-11")
    out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
    out["cohort"] = cohort
    print("long leg:", json.dumps(out["long_leg"], indent=2))
    json.dump(out, open("results_piotroski_f8.json", "w"), indent=2, ensure_ascii=False)
