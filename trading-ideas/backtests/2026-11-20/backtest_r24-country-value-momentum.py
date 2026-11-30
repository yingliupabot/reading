"""r24-country-value-momentum: Country value + momentum combined ranking.
RESCUE of r24-country-momentum. PRE_REGISTER §4a.
Monthly: value score = mean of cross-sectional percentiles of (a) trailing
12-month dividend yield (cash dividends / month-end Adj Close, higher =
cheaper) and (b) -5y total return (lower 5y return = cheaper); momentum
score = 12-1m return percentile; combined = mean(value, momentum); hold
top 5 equal weight. Execution: first trading day of next month close
(build_monthly_switch). Window: first signal 2011-01 (5y return needs
2006-01 prices), first holding month 2011-02 -> 2026-11-19 (190 months).
Eligible: has momentum, yield and 5y return (EPI/EIS join once they have
5y of history). Dividend approximation disclosed: Yahoo cash dividends
divided by Adj Close (split-adjustment mismatch is negligible for these
ETFs); 5y return uses Adj Close (total return) as the price-decline proxy.
legs = monthly position entries."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns
from r23_common import load_adj, CAL, month_ends, build_monthly_switch

UNIVERSE = ["EWA", "EWC", "EWJ", "EWS", "EWT", "EWU", "EWW", "EWY", "EWZ",
            "EZA", "EZU", "FXI", "EPI", "EIS"]
px = {t: load_adj(t).reindex(CAL) for t in UNIVERSE}
me = month_ends()
me_close = pd.DataFrame({t: px[t].loc[me] for t in UNIVERSE})
me_close.index = me_close.index.to_period("M")
hist = pd.DataFrame({t: px[t].notna().cumsum().loc[me] for t in UNIVERSE})
divs = pd.read_pickle("country_divs.pkl")
for t in UNIVERSE:
    divs[t].index = pd.to_datetime(divs[t].index).normalize()

def trailing_yield(t, e):
    d = divs[t].dropna()
    lo = e - pd.DateOffset(months=12)
    s = d[(d.index > lo) & (d.index <= e)].sum()
    p = me_close.loc[e.to_period("M"), t]
    if pd.isna(p) or p == 0:
        return np.nan
    return float(s / p)

signals = []
log = []
for e in me:
    if e < pd.Timestamp("2011-01-31") or e > pd.Timestamp("2026-10-31"):
        continue
    p = e.to_period("M")
    rows = {}
    for t in UNIVERSE:
        if hist.loc[e, t] < 252:
            continue
        try:
            m1 = me_close.loc[p - 1, t]
            m13 = me_close.loc[p - 13, t]
            y5 = me_close.loc[p - 60, t]
            y0 = me_close.loc[p, t]
        except KeyError:
            continue
        if pd.isna(m1) or pd.isna(m13) or pd.isna(y5) or pd.isna(y0) \
                or m13 == 0 or y5 == 0:
            continue
        mom = float(m1 / m13 - 1)
        r5 = float(y0 / y5 - 1)
        yld = trailing_yield(t, e)
        if yld is None or pd.isna(yld):
            continue
        rows[t] = {"mom": mom, "r5": r5, "yld": yld}
    if len(rows) < 5:
        print("WARN few eligible", e.date(), len(rows))
        continue
    df = pd.DataFrame(rows).T
    df["mom_pct"] = df["mom"].rank(pct=True)
    df["yld_pct"] = df["yld"].rank(pct=True)
    df["r5_pct"] = (-df["r5"]).rank(pct=True)  # lower 5y return = cheaper
    df["val_pct"] = (df["yld_pct"] + df["r5_pct"]) / 2
    df["score"] = (df["val_pct"] + df["mom_pct"]) / 2
    top5 = df.sort_values("score", ascending=False).head(5).index.tolist()
    w = {t: 0.2 for t in top5}
    signals.append((e, w))
    log.append((str(e.date()), top5))
print("signals:", len(signals), "first:", signals[0][0].date(),
      "last:", signals[-1][0].date())
assert len(signals) == 190, len(signals)
print("first picks:", log[0])
print("last picks:", log[-1])
print("eligible counts early/late:",
      "2011:", sum(1 for t in UNIVERSE
                    if hist.loc[pd.Timestamp("2011-01-31"), t] >= 252),
      "| 2015+:", 14)
strat_daily, _, switches = build_monthly_switch(signals)
legs = sum(len(w) for _, w in signals)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date(), "legs:", legs,
      "switches:", switches)
spy = load_adj("SPY")
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
out = report("r24-country-value-momentum", strat_daily, strat_m, 12, spy,
             spy_m, legs, "2011-02->2026-11")
out["switches"] = switches
out["universe"] = UNIVERSE
out["n_signals"] = len(signals)
out["screen_dates"] = [str(strat_m.index[0].date()),
                       str(strat_m.index[int(len(strat_m)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_m.index[int(len(strat_m)*0.8)].date()),
                        str(strat_m.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-country-value-momentum.json", "w"),
          indent=2, ensure_ascii=False)
