"""r19-industry-momentum: Moskowitz & Grinblatt (1999), GICS 11-sector
adaptation (pre-registered: French 49 value-weighted data unreachable from
this VM -- curl 52 / urllib RemoteDisconnected / wget exit 4).
Universe: 11 GICS sectors, equal-weighted sector portfolios from the S&P 500
panel (current constituents; survivorship bias + sector drift noted).
Signal: past 6m cumulative sector return incl. most recent month.
Long top 5 / short bottom 5, equal weight, 6m overlapping hold (1/6 capital
per monthly cohort, JT-style). Month-end signal, next month's returns.
Cost 5bps on cohort turnover. Window monthly 2006-07 -> 2026-10.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from edgar_common import PANEL, SECTOR, TDAYS, SPY_PX
from lib import report, monthly_returns, sharpe, cumret, maxdd

DRET = PANEL.pct_change()
# equal-weighted sector daily returns
sectors = sorted(set(SECTOR.values()))
sec_dret = pd.DataFrame(index=TDAYS)
for s in sectors:
    members = [t for t in PANEL.columns if SECTOR.get(t) == s]
    sec_dret[s] = DRET[members].mean(axis=1, skipna=True)
sec_mret = (1 + sec_dret).resample("M").prod() - 1
sec_mret.index = sec_mret.index.to_period("M")
print("sectors:", sectors)
print("monthly sector returns:", sec_mret.shape, sec_mret.index.min(), "->", sec_mret.index.max())

periods = list(sec_mret.index)
# formations only through 2026-10 (a 2026-11 formation would be held Dec 2026+,
# beyond data); first formation ends 2006-06, first hold month 2006-07
periods = [p for p in periods if p <= pd.Period("2026-10", freq="M")]
cohorts = {}  # formation period -> (longs, shorts)
for i, p in enumerate(periods):
    if i < 5:
        continue
    form = sec_mret.iloc[i - 5:i + 1].prod() - 1  # 6m incl. most recent month
    form = form.dropna()
    if len(form) < 11:
        continue
    longs = sorted(form.nlargest(5).index)
    shorts = sorted(form.nsmallest(5).index)
    cohorts[p] = (longs, shorts)
print("cohorts:", len(cohorts), "first:", list(cohorts)[0], "last:", list(cohorts)[-1])

# monthly strategy returns: each month, average of 6 active cohorts (equal 1/6)
strat_m = pd.Series(index=periods, dtype=float)
cost_m = {}
legs = 0
prev_cohort_w = {}
for j, p in enumerate(periods):
    # cohorts formed at end of q are held during months q+1..q+6, so for
    # holding month p (index j) active cohorts are q in periods[j-6:j]
    active = [cohorts[q] for q in periods[max(0, j - 6):j] if q in cohorts]
    if not active:
        continue
    # weights: each cohort 1/6; within cohort +1/5 long, -1/5 short (dollar-neutral,
    # strategy return = (mean long - mean short)/2 per cohort, averaged over cohorts)
    rets = []
    for longs, shorts in active:
        lr = sec_mret.loc[p, longs].mean()
        sr = sec_mret.loc[p, shorts].mean()
        rets.append((lr - sr) / 2)
    strat_m.loc[p] = float(np.mean(rets))
    # turnover/legs: count new cohort entries each month (10 legs per new cohort)
    if p in cohorts:
        legs += 10
strat_m = strat_m.dropna()
# truncate to full months through 2026-10 (Nov 2026 is partial)
strat_m = strat_m.loc[:pd.Period("2026-10", freq="M")]
strat_m.index = strat_m.index.to_timestamp("M")
# cost: each monthly cohort turns over 1/6 of capital; new cohort notional 1/6,
# gross turnover per month ~ (1/6)*2 (enter new + exit old) on $1 capital, but
# L/S legs: entering 10 positions of 1/6*1/10... simpler: cost per month =
# (fraction of capital replaced) x 5bps x 2 sides. Replaced fraction per month
# = 1/6 of the portfolio (one cohort out, one in), each cohort is $0.5 long +
# $0.5 short => turnover = 2*(1/6) = 1/3 of notional. Apply monthly.
cost_rate = (1.0 / 3.0) * 0.0005
strat_m = strat_m - cost_rate
print("strat monthly n:", len(strat_m), strat_m.index.min(), "->", strat_m.index.max())
print("legs:", legs)

# daily series for bear segment: approximate from monthly by mapping each
# month's return to its days (only used for bear Sharpe; build daily via
# sector daily returns with the same cohort logic at daily frequency is
# expensive -- instead expand monthly returns evenly across trading days).
# NOTE: bear Sharpe from daily series built this way understates daily vol;
# to keep the bear test honest, build the daily series properly below.
# --- proper daily build ---
strat_daily = pd.Series(index=TDAYS, dtype=float)
# month-end trading days
_tmp = pd.Series(TDAYS, index=TDAYS)
me_td = _tmp.groupby(_tmp.index.to_period("M")).max()
for j, p in enumerate(periods):
    active = [cohorts[q] for q in periods[max(0, j - 6):j] if q in cohorts]
    if not active:
        continue
    days = TDAYS[(TDAYS.to_period("M") == p)]
    if len(days) == 0:
        continue
    # daily sector returns averaged across active cohorts
    rets = []
    for longs, shorts in active:
        lr = sec_dret.loc[days, longs].mean(axis=1)
        sr = sec_dret.loc[days, shorts].mean(axis=1)
        rets.append((lr - sr) / 2)
    strat_daily.loc[days] = np.mean(rets, axis=0)
strat_daily = strat_daily.dropna()
strat_daily = strat_daily.loc[:pd.Timestamp("2026-10-30")]
# apply monthly cost on first trading day of each holding month
for p in periods:
    days = TDAYS[(TDAYS.to_period("M") == p)]
    if len(days) and days[0] in strat_daily.index:
        strat_daily.loc[days[0]] -= cost_rate
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

spy_daily = SPY_PX.pct_change()
spy_m = monthly_returns(spy_daily.loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
# strat_m was built pre-cost-adjustment? No: strat_m already cost-adjusted above.
out = report("r19-industry-momentum", strat_daily, strat_m.loc[common], 12, SPY_PX, spy_m.loc[common], legs, "2006-07->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_industry_momentum.json", "w"), indent=2, ensure_ascii=False)
