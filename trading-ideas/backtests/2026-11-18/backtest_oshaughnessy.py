"""r21-oshaughnessy-trending-value: O'Shaughnessy Trending Value.
Pre-registered in PRE_REGISTER.md §3j. S&P 500 ex-financials ex-utilities,
May first trading day rebalance, latest FY filed before rebalance date.
Six ratios -> composite percentile (cheapest 10%) -> top 25 by 6m momentum.
EBITDA = ebit + dda (annual_r21.pkl). All six ratios must be computable.
"""
import pandas as pd, numpy as np, json, sys, pickle
sys.path.insert(0, ".")
import edgar_common as ec

ec.ANNUAL = pickle.load(open("annual_r21.pkl", "rb"))
ANNUAL = ec.ANNUAL
PANEL = ec.PANEL
from edgar_common import (sector, may_first_td, latest_fy, mktcap,
                          total_debt, build_daily, run_report, price_before)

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
        if fy is None or (fy - 1) not in df.index:
            continue
        ebit = df.at[fy, "ebit"]
        dda = df.at[fy, "dda"]
        cash = df.at[fy, "cash"]
        equity = df.at[fy, "equity"]
        rev = df.at[fy, "rev"]
        cfo = df.at[fy, "cfo"]
        ni = df.at[fy, "ni"]
        sh_wa = df.at[fy, "shares_wa"]
        sh_wa_prev = df.at[fy - 1, "shares_wa"]
        div = df.at[fy, "div"]
        if any(pd.isna(v) for v in (ebit, dda, cash, equity, rev, cfo, ni,
                                     sh_wa, sh_wa_prev)):
            continue
        if float(ebit) + float(dda) <= 0 or float(cfo) <= 0 or float(equity) <= 0 \
                or float(rev) <= 0 or float(ni) <= 0 or float(sh_wa) <= 0:
            continue
        mc = mktcap(t, R, fy)
        td = total_debt(t, fy)
        p = price_before(t, R)
        if mc is None or td is None or p is None:
            continue
        ev = mc + td - float(cash)
        if ev <= 0:
            continue
        eps = float(ni) / float(sh_wa)
        if eps <= 0:
            continue
        pb = mc / float(equity)
        pe = p / eps
        ps = mc / float(rev)
        ebitda_ev = (float(ebit) + float(dda)) / ev
        pcf = mc / float(cfo)
        divy = (0.0 if pd.isna(div) else float(div)) / mc
        buyback_y = (float(sh_wa_prev) - float(sh_wa)) / float(sh_wa_prev)
        shy = divy + buyback_y
        # 6m momentum: price now vs 6 calendar months before rebalance date
        s = PANEL[t].dropna()
        s6 = s[s.index < pd.Timestamp(R) - pd.DateOffset(months=6)]
        if len(s6) == 0:
            continue
        mom6 = p / float(s6.iloc[-1]) - 1
        rows.append((t, pb, pe, ps, ebitda_ev, pcf, shy, mom6))
    if len(rows) < 100:
        print(y, "too few:", len(rows))
        continue
    d = pd.DataFrame(rows, columns=["t", "pb", "pe", "ps", "ebitda_ev", "pcf",
                                    "shy", "mom6"]).set_index("t")
    for c in ["pb", "pe", "ps", "ebitda_ev", "pcf"]:
        d["r_" + c] = d[c].rank(pct=True)
    d["r_shy"] = (-d["shy"]).rank(pct=True)  # higher yield = cheaper
    d["composite"] = d[[c for c in d.columns if c.startswith("r_")]].mean(axis=1)
    thresh = d["composite"].quantile(0.10)
    cheap = d[d["composite"] <= thresh]
    top = sorted(cheap.nlargest(min(25, len(cheap)), "mom6").index)
    holdings_list.append((R, top, []))
    cohort.append((y, len(rows), len(cheap), len(top)))
print("rebalances:", len(holdings_list))
print("cohort (year, scorable, cheapest10%, holdings):", cohort)

strat_daily, legs = build_daily(holdings_list)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
print("legs:", legs)
out = run_report("r21-oshaughnessy-trending-value", strat_daily, legs, f"{holdings_list[0][0].date()}->2026-11")
out["cohort"] = cohort
json.dump(out, open("results_oshaughnessy.json", "w"), indent=2, ensure_ascii=False)
