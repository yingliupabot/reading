"""r19-fx-value: Menkhoff et al. (2017) currency value factor, G10 minus AUD/NZD.
Universe: 7 currencies vs USD (EUR, GBP, JPY, CHF, CAD, NOK, SEK).
AUD/NZD DROPPED per pre-registered fallback: FRED has no monthly DEX series
(DEXALUS/DEXNZUS return FRED error pages) and no monthly CPI series
(AU/NZ CPI is quarterly; no monthly CPALTT01 series exists).
Signal: VAL = -(ln q_t - ln q_{t-60m}), q = S x (CPI_f / CPI_US),
S = month-end spot (USD per 1 foreign; DEXJPUS/DEXSZUS/DEXCAUS/DEXNOUS/
DEXSDUS inverted). CPI: US = CPIAUCSL level; foreign = CPALTT01 YoY rates
cumulated into a 5y log change = sum of ln(1+pi/100) over the 5 annual
observations (base cancels in the 5y change). CPI vintage: latest observation
with date <= decision month - 1 (publication lag, point-in-time).
Long top 3 / short bottom 3, equal weight (+/-1/6 each, 0.5/0.5), hold 1m.
Total return = spot change + carry (i_f - i_us)/12, IR3TIB01 monthly,
EUR uses the German rate; missing rate -> carry 0 that month.
Execution: month-end signal, next trading day close (SPY calendar), earn
from the day after; cost 5bps on turnover, charged on the execution day.
Window: decisions Dec 2005 -> Sep 2026, holding months Jan 2006 -> Oct 2026.
"""
import pandas as pd, numpy as np, json, sys, os
sys.path.insert(0, ".")
from lib import report, monthly_returns

FRED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads", "fred")
SPY = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
CAL = SPY.index

def load_fred(s):
    d = pd.read_csv(os.path.join(FRED, f"{s}.csv"), index_col=0, parse_dates=True)
    return d.iloc[:, 0]

# spot in USD per 1 foreign unit. Two views: (a) full-history month-end table
# for the 5y lookback (raw DEX daily index, 1999+); (b) daily returns on the
# SPY calendar for the holding-period engine.
def spot_raw(dex, invert):
    s = load_fred(dex)
    if invert:
        s = 1.0 / s
    return s

SPOT_RAW = {
    "EUR": spot_raw("DEXUSEU", False),
    "GBP": spot_raw("DEXUSUK", False),
    "JPY": spot_raw("DEXJPUS", True),
    "CHF": spot_raw("DEXSZUS", True),
    "CAD": spot_raw("DEXCAUS", True),
    "NOK": spot_raw("DEXNOUS", True),
    "SEK": spot_raw("DEXSDUS", True),
}
SPOT = {c: s.reindex(CAL).ffill() for c, s in SPOT_RAW.items()}
# month-end spot (last daily value in each month, from full history)
ME = {}
for c, s in SPOT_RAW.items():
    ME[c] = s.resample("M").last()
ME = pd.DataFrame(ME)
print("month-end spot:", ME.shape, ME.index.min(), "->", ME.index.max())

CPI_US = load_fred("CPIAUCSL")  # level index, monthly
YOY = {
    "EUR": load_fred("CPALTT01DEM659N"),
    "GBP": load_fred("CPALTT01GBM659N"),
    "JPY": load_fred("CPALTT01JPM659N"),
    "CHF": load_fred("CPALTT01CHM659N"),
    "CAD": load_fred("CPALTT01CAM659N"),
    "NOK": load_fred("CPALTT01NOM659N"),
    "SEK": load_fred("CPALTT01SEM659N"),
}
IR = {
    "EUR": load_fred("IR3TIB01DEM156N"),
    "GBP": load_fred("IR3TIB01GBM156N"),
    "JPY": load_fred("IR3TIB01JPM156N"),
    "CHF": load_fred("IR3TIB01CHM156N"),
    "CAD": load_fred("IR3TIB01CAM156N"),
    "NOK": load_fred("IR3TIB01NOM156N"),
    "SEK": load_fred("IR3TIB01SEM156N"),
    "USD": load_fred("IR3TIB01USM156N"),
}

def ln5y_foreign(yoy, v):
    """ln(P_v / P_{v-60m}) from YoY rates at v, v-12, ..., v-48."""
    tot = 0.0
    for k in range(5):
        d = v - pd.DateOffset(months=12 * k)
        if d not in yoy.index:
            return None
        tot += np.log(1.0 + float(yoy.loc[d]) / 100.0)
    return tot

def ln5y_us(v):
    if v not in CPI_US.index or (v - pd.DateOffset(months=60)) not in CPI_US.index:
        return None
    return float(np.log(CPI_US.loc[v] / CPI_US.loc[v - pd.DateOffset(months=60)]))

months = pd.period_range("2005-12", "2026-09", freq="M")
# daily spot returns per currency (SPY calendar)
DRET = {c: SPOT[c].pct_change() for c in SPOT}

strat_daily = pd.Series(index=CAL, dtype=float)
cost_day, legs = {}, 0
prev_w = {}
signals = {}
for j, pm in enumerate(months):
    m_end = ME.index[ME.index.to_period("M") == pm]
    if len(m_end) == 0:
        continue
    # CPI vintage: latest obs <= decision month - 1
    cutoff = (pm - 1).to_timestamp("M")
    vals = {}
    for c in SPOT:
        yoy = YOY[c]
        avail = yoy[yoy.index <= cutoff]
        if len(avail) == 0:
            continue
        v = avail.index[-1]
        lf = ln5y_foreign(yoy, v)
        lu = ln5y_us(v)
        if lf is None or lu is None:
            continue
        s_now = ME.loc[ME.index.to_period("M") == pm, c]
        s_60 = ME.loc[ME.index.to_period("M") == (pm - 60), c]
        if len(s_now) == 0 or len(s_60) == 0:
            continue
        s_now, s_60 = float(s_now.iloc[0]), float(s_60.iloc[0])
        if s_now <= 0 or s_60 <= 0:
            continue
        vals[c] = -(np.log(s_now / s_60) + lf - lu)
    if len(vals) < 6:
        print(pm, "too few valued:", len(vals))
        continue
    svals = pd.Series(vals).sort_values()
    longs = list(svals.index[-3:])
    shorts = list(svals.index[:3])
    signals[pm] = (longs, shorts)
    w = {c: 1.0 / 6.0 for c in longs}
    w.update({c: -1.0 / 6.0 for c in shorts})
    # execution: next trading day after month-end
    m_date = ME.index[ME.index.to_period("M") == pm][0]
    i = CAL.searchsorted(m_date, side="right")
    exec_day = CAL[min(i, len(CAL) - 1)]
    for k in set(prev_w) | set(w):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost_day[exec_day] = turnover * 0.0005
    # holding days: (exec_day, next exec_day]
    nxt_pm = months[j + 1] if j + 1 < len(months) else None
    if nxt_pm is not None:
        nxt_me = ME.index[ME.index.to_period("M") == nxt_pm]
        nxt_exec = CAL[min(CAL.searchsorted(nxt_me[0], side="right"), len(CAL) - 1)] if len(nxt_me) else CAL[-1]
    else:
        nxt_exec = CAL[-1]
    days = CAL[(CAL > exec_day) & (CAL <= nxt_exec)]
    if len(days) == 0:
        prev_w = w
        continue
    # daily return: spot + carry accrued evenly over the holding days
    r = pd.DataFrame({c: DRET[c].loc[days] for c in w})
    # carry per currency for this holding month (monthly rates at signal month)
    carry = {}
    for c in w:
        rf = IR[c].reindex([pd.Timestamp(pm.to_timestamp("M"))])
        rus = IR["USD"].reindex([pd.Timestamp(pm.to_timestamp("M"))])
        rf = rf.ffill().iloc[0] if len(rf.dropna()) else np.nan
        rus = rus.ffill().iloc[0] if len(rus.dropna()) else np.nan
        # use last available rate <= signal month
        rf_s = IR[c][IR[c].index <= pd.Timestamp(pm.to_timestamp("M"))]
        rus_s = IR["USD"][IR["USD"].index <= pd.Timestamp(pm.to_timestamp("M"))]
        rf = float(rf_s.iloc[-1]) if len(rf_s) else 0.0
        rus = float(rus_s.iloc[-1]) if len(rus_s) else 0.0
        carry[c] = (rf - rus) / 100.0 / 12.0 / len(days)
    r = r + pd.Series(carry)
    strat_daily.loc[days] = (r * pd.Series(w)).sum(axis=1, skipna=True)
    prev_w = w
strat_daily = strat_daily.dropna()
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
print("signals:", len(signals), "legs:", legs)
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(SPY.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
out = report("r19-fx-value", strat_daily, strat_m.loc[common], 12, SPY, spy_m.loc[common], legs, "2006-01->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_fx_value.json", "w"), indent=2, ensure_ascii=False)
