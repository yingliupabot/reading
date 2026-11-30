"""r24-teo-etf-momentum-100d: Rayner Teo 4-ETF momentum system (GLD/SPY/TLT/DBC,
top 2). PRE_REGISTER §4b. Independent backtest:
https://www.edgeandnoise.com/p/rayner-teo-etf-momentum-system-backtest
Monthly: at each month-end, eligible = close > 100-day MA; rank eligible by
12-month return; hold top 2 at 50% each; shortfall goes to BIL (T-bills);
0 eligible -> 100% BIL. Execution: first trading day of next month close.
Adaptation disclosed: source signals on the first trading day of the month;
this round uses month-end close signals to match the catalog's monthly
convention (1 trading day shift, mechanism unchanged).
Window: first signal 2007-02, first holding month 2007-03 -> 2026-11-19.
legs = sum of monthly position entries."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends, build_monthly_switch

UNIVERSE = ["GLD", "SPY", "TLT", "DBC"]
px = {t: load_adj(t).reindex(CAL) for t in UNIVERSE}
ma200 = {t: px[t].rolling(100).mean() for t in UNIVERSE}
me = month_ends()
me_close = pd.DataFrame({t: px[t].loc[me] for t in UNIVERSE})
me_close.index = me_close.index.to_period("M")

signals = []
log = []
for e in me:
    if e < pd.Timestamp("2007-02-28") or e > pd.Timestamp("2026-10-31"):
        continue
    p = e.to_period("M")
    elig = {}
    for t in UNIVERSE:
        c = me_close.loc[p, t]
        m = ma200[t].loc[e]
        if pd.isna(c) or pd.isna(m):
            continue
        if c > m:
            try:
                p12 = me_close.loc[p - 12, t]
            except KeyError:
                continue
            if pd.isna(p12) or p12 == 0:
                continue
            elig[t] = float(c / p12 - 1)
    top2 = sorted(elig, key=elig.get, reverse=True)[:2]
    w = {t: 0.5 for t in top2}
    if len(top2) < 2:
        w["BIL"] = 1.0 - 0.5 * len(top2)
    signals.append((e, w))
    log.append((str(e.date()), top2, {t: round(v, 4) for t, v in elig.items()}))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
assert len(signals) == 237, len(signals)
assert all(len(w) >= 1 for _, w in signals), "empty weights in some month"
print("first:", log[0])
print("last:", log[-1])
print("months 100% BIL:", sum(1 for _, w in signals if list(w) == ["BIL"]))
print("months with BIL leg:", sum(1 for _, w in signals if "BIL" in w))
strat_daily, _, switches = build_monthly_switch(signals)
legs = sum(len(w) for _, w in signals)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs (position entries):", legs,
      "switches:", switches)
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r24-teo-etf-momentum-100d", strat_daily, strat_m, 12, spy, spy_m,
             legs, "2007-03->2026-11")
out["switches"] = switches
out["universe"] = UNIVERSE
out["n_signals"] = len(signals)
out["screen_dates"] = [str(strat_m.index[0].date()),
                       str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()),
                        str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-teo-etf-momentum-100d.json", "w"),
          indent=2, ensure_ascii=False)
