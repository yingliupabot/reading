"""r19-distress-oscore: Ohlson (1980) O-score distress anomaly, decile L/S.
S&P 500 ex-financials; O = -1.32 -0.407*log(TA) +6.03*(TL/TA) -1.43*(WC/TA)
+0.0757*(CL/CA) -2.37*(NI/TA) -1.83*(FFO/TL) +0.285*INTWO -1.72*OENEG
-0.521*CHIN; TL=assets-equity, WC=ca-cl, FFO=cfo proxy, INTWO=NI<0 in both
t and t-1, OENEG=TL>TA, CHIN=(NI_t-NI_{t-1})/(|NI_t|+|NI_{t-1}|).
June last trading day rebalance, long lowest decile / short highest decile,
equal weight, hold 12m. Also reports the long leg alone.
First rebalance 2010-06 (FY2009: 101 rankable >= 100; FY2008: 2).
Pre-registered.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import (ANNUAL, sector, june_last_td, latest_fy,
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

holdings_list, cohort = [], []
for y in range(2010, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANNUAL.items():
        if sector(t) == "Financials":
            continue
        fy = latest_fy(t, R)
        if fy is None:
            continue
        o = oscore(df, fy)
        if o is None:
            continue
        rows.append((t, float(o)))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "o"]).set_index("t")
    lo = d["o"].quantile(0.1)   # healthiest (lowest O) -> long
    hi = d["o"].quantile(0.9)   # most distressed -> short
    longs = sorted(d[d["o"] <= lo].index)
    shorts = sorted(d[d["o"] >= hi].index)
    holdings_list.append((R, longs, shorts))
    cohort.append((y, len(rows), len(longs), len(shorts)))
print("rebalances:", len(holdings_list))
print("cohort (year, universe, longs, shorts):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("legs:", legs)
long_daily, _ = build_daily([(r, l, []) for r, l, s in holdings_list])
long_m = monthly_returns(long_daily)
out = run_report("r19-distress-oscore", strat_daily, legs, "2010-06->2026-11")
out["long_leg"] = {"sharpe": sharpe(long_m, 12), "cum": cumret(long_m), "maxdd": maxdd(long_m)}
out["cohort"] = cohort
print("long leg:", json.dumps(out["long_leg"], indent=2))
json.dump(out, open("results_distress_oscore.json", "w"), indent=2, ensure_ascii=False)
