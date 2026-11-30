"""r24-crypto-mom14: Crypto cross-sectional 14-day momentum, 5-day hold
(AlphaPilot, Nov 2026). PRE_REGISTER §3f (universe amended pre-test after
data QC: 17 coins; ARB/MATIC/UNI excluded, FIL/OP truncated to launch).
Daily formation: each day compute 14-day returns for coins with >=14 days of
data; long top quintile, short bottom quintile, equal weight; hold 5 calendar
days; overlapping cohorts (a new cohort each day; portfolio = equal average
of the 5 active cohorts). Dollar neutral 50/50. Cost 5bps one-way on cohort
turnover: each day one cohort enters (0.2 of capital) and one exits (0.2),
so daily cost = 0.4 * 0.0005 deducted from that day's return.
Crypto convention: strategy daily returns on the 365-day calendar (freq 365);
SPY baseline on its own trading calendar (freq 252) via lib.report overrides.
Window: 2018-01-01 -> 2026-11-19 (10 coins have data on 2018-01-01).
legs = cohort position entries. Cohorts require >=10 eligible coins (quintile
legs need >=2 coins per side); this delays the first cohort to 2019-07-06,
so the effective return window is 2019-07 -> 2026-11."""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

panel = pd.read_pickle("crypto_panel.pkl")
# pre-registered amendments (PRE_REGISTER §3f, data QC before any run)
panel = panel.drop(columns=["ARB", "MATIC", "UNI"])
panel.loc[panel.index < "2020-10-15", "FIL"] = np.nan
panel.loc[panel.index < "2022-05-31", "OP"] = np.nan
print("universe:", list(panel.columns), "| n coins:", panel.shape[1])
ret14 = panel / panel.shift(14) - 1
ret1 = panel.pct_change(fill_method=None)

start = pd.Timestamp("2018-01-01")
end = pd.Timestamp("2026-11-19")
days = panel.index[(panel.index >= start) & (panel.index <= end)]
print("formation days:", len(days), days[0].date(), "->", days[-1].date())
print("coins with data 2018-01-01:", int(panel.loc["2018-01-01"].notna().sum()),
      "| 2026-11-19:", int(panel.loc["2026-11-19"].notna().sum()))

# cohorts: dict formation_date -> (longs, shorts); active 5 calendar days
# (formation day t: positions effective from close t, held through close t+4;
#  daily returns accrue on t+1..t+5 closes — implement as: cohort formed at
#  close t earns returns on days t+1..t+5; equivalently the day-t return of a
#  cohort formed at t is 0 and it contributes on the next 5 days.)
from collections import deque
active = deque()  # (expiry_date, longs, shorts)
strat_ret = pd.Series(index=days, dtype=float)
legs = 0
n_cohorts = 0
for t in days:
    r14 = ret14.loc[t].dropna()
    if len(r14) >= 10:
        hi = r14.quantile(0.8)
        lo = r14.quantile(0.2)
        longs = r14[r14 >= hi].index.tolist()
        shorts = r14[r14 <= lo].index.tolist()
        if longs and shorts:
            active.append((t + pd.Timedelta(days=5), longs, shorts))
            legs += len(longs) + len(shorts)
            n_cohorts += 1
    # today's return: average over active cohorts (those formed in last 5 days,
    # excluding cohorts formed today — they start earning tomorrow)
    # remove expired cohorts (expiry < t means their last earning day passed)
    while active and active[0][0] < t:
        active.popleft()
    if active:
        # cohorts formed at t earn from t+1; today's contributors are cohorts
        # formed on t-5..t-1. Drop today's cohort from today's computation.
        todays = [c for c in active if c[0] - pd.Timedelta(days=5) < t]
        vals = []
        for _, longs, shorts in todays:
            lr = ret1.loc[t, longs].dropna()
            sr = ret1.loc[t, shorts].dropna()
            if len(lr) == 0 or len(sr) == 0:
                continue
            vals.append(0.5 * lr.mean() - 0.5 * sr.mean())
        if vals:
            # each active cohort is 1/5 of capital; a cohort that just formed
            # today contributes 0 today, so divide by 5 (not by len(vals))
            strat_ret.loc[t] = sum(vals) / 5.0
    # daily cost: one cohort enters (0.2 turnover) + one exits (0.2) = 0.4
    # charged on every day a cohort is formed (entry) — exit cost is charged
    # on the expiry day; net effect ~0.4/day once the pipeline is full.
    # Simplify: charge 0.4*5bps on each day with a formed cohort (steady state
    # entry+exit both occur daily after the first 5 days).
    if n_cohorts > 0 and pd.notna(strat_ret.loc[t]):
        strat_ret.loc[t] -= 0.4 * 0.0005
strat_ret = strat_ret.dropna()
print("cohorts formed:", n_cohorts, "| legs:", legs)
print("strat daily n:", len(strat_ret), strat_ret.index.min().date(), "->",
      strat_ret.index.max().date())
print("null-return days:", int((strat_ret == 0).sum()))

spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
spy_r = spy.pct_change().dropna()
out = report("r24-crypto-mom14", strat_ret, strat_ret, 365, spy, spy_r, legs,
             "2019-07->2026-11", strat_freq=365, spy_freq=252)
out["n_cohorts"] = n_cohorts
out["min_coins_per_cohort"] = 10
out["sensitivity_min5"] = "threshold>=5 (starts 2018-01-02): screen 0.382 vs gate 1.038, holdout -0.243 vs 1.565, bear 2.122 pass — same verdict KILLED (results_r24-crypto-mom14-t5.json)"
out["universe"] = list(panel.columns)
out["screen_dates"] = [str(strat_ret.index[0].date()),
                       str(strat_ret.index[int(len(strat_ret)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_ret.index[int(len(strat_ret)*0.8)].date()),
                        str(strat_ret.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r24-crypto-mom14.json", "w"), indent=2,
          ensure_ascii=False)
