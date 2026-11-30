"""r24-country-momentum: Country ETF momentum rotation (Asness, Moskowitz &
Pedersen 2013, Value and Momentum Everywhere). PRE_REGISTER §3a.
Monthly: at each month-end, 12-1m return (month-end close t-1m / t-13m - 1)
for 14 single-country iShares ETFs; eligible if >=252 trading days of
history; hold top 5 equal weight. Execution: first trading day of next month
close (r23_common.build_monthly_switch). Window: first signal 2007-02,
first holding month 2007-03 -> 2026-11-19. legs = monthly position entries."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends, build_monthly_switch

UNIVERSE = ["EWA", "EWC", "EWJ", "EWS", "EWT", "EWU", "EWW", "EWY", "EWZ",
            "EZA", "EZU", "FXI", "EPI", "EIS"]
px = {t: load_adj(t).reindex(CAL) for t in UNIVERSE}
me = month_ends()
# month-end close table indexed by monthly Period (robust: DateOffset
# arithmetic from a month-end usually lands on a non-trading day).
me_close = pd.DataFrame({t: px[t].loc[me] for t in UNIVERSE})
me_close.index = me_close.index.to_period("M")
# trading-days history count at each month-end
hist = pd.DataFrame({t: px[t].notna().cumsum().loc[me] for t in UNIVERSE})

signals = []
picks_log = []
for e in me:
    if e < pd.Timestamp("2007-02-28") or e > pd.Timestamp("2026-10-31"):
        continue
    p = e.to_period("M")
    m12_1 = {}
    for t in UNIVERSE:
        if hist.loc[e, t] < 252:
            continue
        try:
            p1 = me_close.loc[p - 1, t]
            p13 = me_close.loc[p - 13, t]
        except KeyError:
            continue
        if pd.isna(p1) or pd.isna(p13) or p13 == 0:
            continue
        m12_1[t] = float(p1 / p13 - 1)
    top5 = sorted(m12_1, key=m12_1.get, reverse=True)[:5]
    if len(top5) < 5:
        print("WARN short list", e.date(), top5)
    w = {t: 1.0 / len(top5) for t in top5}
    signals.append((e, w))
    picks_log.append((str(e.date()), top5, {t: round(m12_1[t], 4) for t in top5}))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
assert len(signals) == 237, len(signals)
assert all(len(w) == 5 for _, w in signals), "short pick list in some month"
print("first picks:", picks_log[0])
print("last picks:", picks_log[-1])
# eligible universe size over time
elig_counts = [sum(1 for t in UNIVERSE if hist.loc[e, t] >= 252)
               for e, _ in signals]
print("eligible ETFs: min", min(elig_counts), "max", max(elig_counts),
      "first year:", elig_counts[0], "2011+:", elig_counts[48])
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
out = report("r24-country-momentum", strat_daily, strat_m, 12, spy, spy_m,
             legs, "2007-03->2026-11")
out["switches"] = switches
out["universe"] = UNIVERSE
out["n_signals"] = len(signals)
out["screen_dates"] = [str(strat_m.index[0].date()),
                       str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()),
                        str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-country-momentum.json", "w"),
          indent=2, ensure_ascii=False)
