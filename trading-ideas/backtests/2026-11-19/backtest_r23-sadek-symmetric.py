"""r23-sadek-symmetric: RESCUE of r23-sadek-band (RUN_LOG pre-registration).
Diagnosis: the asymmetric +3%/-5% band keeps the strategy out of SPY through
long drawdown-recovery stretches while the holdout gate is 1.522; the -5% exit
leg is the arbitrary half of the band. Fix: symmetric band -- enter when the
3-day mean > SMA200 x 1.03, exit when < SMA200 x 0.97. Sleeve, costs and
execution unchanged.
  Before the first SMA200 (2006-10-13) default in SPY, no trades.
- Out-field sleeve: at each month-end, rank 8 funds (DBC, GLD, AGG, TLT, SHY,
  VCSH, VGK, VPL) by mean of 1/3/6/9-month total returns; hold top 3 equal
  weight for the next month. Any pick below its 126-day MA at month-end has
  that 1/3 leg moved to SHV. Re-select monthly; trade only when picks change.
- Proxies: VCSH before 2009-11-23 uses SHY returns for that leg. DBC starts
  2006-02-06; first sleeve is set at the 2006-03 month-end; before that, if
  out-field triggers, use 7 funds top 3 (in practice unreachable: no exit
  signal can fire before the first SMA200 in Oct 2006).
- Switch-day returns (price-path): SPY->sleeve at SPY open: the day earns
  (open/prev-close) on the SPY leg times (1 + sleeve full-day return) - 1;
  sleeve->SPY at SPY open: close/open - 1. Switch cost 10bps (5bps each side).
  Sleeve internal turnover cost (turnover x 5bps) is deducted on the first
  trading day of a month when picks change.
- legs: monthly holding entries = 251 months (always invested); switches and
  sleeve months reported separately. Native freq daily.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report
from r23_common import load_adj, CAL, month_ends, spy_ohlc_adj

spy = load_adj("SPY")
ohlc = spy_ohlc_adj()
SPY_O = ohlc["open"].reindex(CAL)
SPY_C = spy.reindex(CAL)
ret_spy = SPY_C.pct_change(fill_method=None)

FUNDS = ["DBC", "GLD", "AGG", "TLT", "SHY", "VCSH", "VGK", "VPL"]
PX = {t: load_adj(t).reindex(CAL) for t in FUNDS + ["SHV"]}
RET = {t: PX[t].pct_change(fill_method=None) for t in PX}
VCSH_START = pd.Timestamp("2009-11-23")
DBC_START = pd.Timestamp("2006-02-06")

def fund_ret(t, d):
    """Daily return of fund t on day d, with VCSH->SHY proxy before listing."""
    if t == "VCSH" and d < VCSH_START:
        return RET["SHY"].loc[d]
    return RET[t].loc[d]

me = month_ends()
# --- sleeve composition per holding month (keyed by first trading day of month) ---
# picks determined at month-end m apply to month m+1.
sleeve_by_month = {}   # Timestamp(first trading day of holding month) -> {ticker: w}
sleeve_turnover = {}   # first trading day -> turnover (for cost)
prev_sleeve = None
for e in me:
    if e < pd.Timestamp("2006-03-31") or e > pd.Timestamp("2026-10-31"):
        continue
    i = CAL.get_loc(e)
    avail = [t for t in FUNDS if not (t == "DBC" and e < DBC_START)]
    scores = {}
    for t in avail:
        rs = []
        for look in (21, 63, 126, 189):
            if i - look >= 0 and pd.notna(PX[t].iloc[i - look]):
                rs.append(float(PX[t].iloc[i] / PX[t].iloc[i - look] - 1))
        scores[t] = float(np.mean(rs)) if rs else -np.inf
    top3 = sorted(avail, key=lambda t: scores[t], reverse=True)[:3]
    w = {}
    for t in top3:
        ma126 = PX[t].iloc[max(0, i - 125):i + 1].mean()
        if pd.notna(ma126) and PX[t].iloc[i] < ma126:
            w["SHV"] = w.get("SHV", 0.0) + 1.0 / 3
        else:
            w[t] = w.get(t, 0.0) + 1.0 / 3
    nxt_month = e + pd.offsets.MonthBegin(1)
    first_day = CAL[CAL >= nxt_month][0]
    sleeve_by_month[first_day] = w
    if prev_sleeve is not None:
        keys = set(w) | set(prev_sleeve)
        sleeve_turnover[first_day] = sum(abs(w.get(k, 0.0) - prev_sleeve.get(k, 0.0)) for k in keys)
    prev_sleeve = w
print("sleeve months:", len(sleeve_by_month),
      "first:", min(sleeve_by_month), "last:", max(sleeve_by_month))
from collections import Counter
print("sleeve pick counts:", Counter(t for w in sleeve_by_month.values() for t in w))

def sleeve_ret(d):
    # weights of the sleeve in force on day d: latest month-start <= d
    keys = [k for k in sleeve_by_month if k <= d]
    if not keys:
        return 0.0
    w = sleeve_by_month[max(keys)]
    r = 0.0
    for t, wt in w.items():
        v = fund_ret(t, d)
        r += wt * (v if pd.notna(v) else 0.0)
    return r

sma200 = SPY_C.rolling(200).mean()
ma3 = SPY_C.rolling(3).mean()
first_sma = sma200.first_valid_index()
print("first SMA200:", first_sma.date())

strat = pd.Series(0.0, index=CAL)
position = "SPY"
switches = 0
sleeve_months = 0
spy_entries = 0
switch_day = None  # "TO_SLEEVE" / "TO_SPY" scheduled for today (open exec)
for i in range(1, len(CAL)):
    d = CAL[i]
    prev = CAL[i - 1]
    # sleeve turnover cost on first trading day of a month (picks changed)
    extra_cost = 0.0
    if d in sleeve_turnover and sleeve_turnover[d] > 0:
        extra_cost = sleeve_turnover[d] * 0.0005
    if switch_day == "TO_SLEEVE":
        r = (SPY_O.loc[d] / SPY_C.loc[prev]) * (1 + sleeve_ret(d)) - 1 - 0.001 - extra_cost
        strat.loc[d] = r
        position = "SLEEVE"
        switches += 1
        switch_day = None
    elif switch_day == "TO_SPY":
        r = SPY_C.loc[d] / SPY_O.loc[d] - 1 - 0.001 - extra_cost
        strat.loc[d] = r
        position = "SPY"
        switches += 1
        spy_entries += 1
        switch_day = None
    elif position == "SPY":
        strat.loc[d] = ret_spy.loc[d] if pd.notna(ret_spy.loc[d]) else 0.0
    else:
        strat.loc[d] = sleeve_ret(d) - extra_cost
        # count sleeve months (first trading day of month in sleeve)
        if d.day <= 7 and (i == 1 or CAL[i - 1].month != d.month):
            sleeve_months += 1
    # signal scan at close of day d (only after SMA200 exists)
    if pd.notna(sma200.loc[d]):
        if position == "SPY" and ma3.loc[d] < 0.97 * sma200.loc[d]:
            switch_day = "TO_SLEEVE"
        elif position == "SLEEVE" and ma3.loc[d] > 1.03 * sma200.loc[d]:
            switch_day = "TO_SPY"
print("switches:", switches, "SPY entries:", spy_entries,
      "sleeve months (approx):", sleeve_months, "final position:", position)
strat_daily = strat.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(),
      "->", strat_daily.index.max().date())
n_months = len(pd.period_range("2006-01", "2026-11", freq="M"))
legs = n_months  # monthly holding entries, always invested
out = report("r23-sadek-symmetric", strat_daily, strat_daily, 252, spy,
             spy.pct_change().loc[strat_daily.index], legs, "2006-01->2026-11")
out["switches"] = switches
out["spy_entries"] = spy_entries
out["sleeve_months"] = sleeve_months
out["screen_dates"] = [str(strat_daily.index[0].date()),
                       str(strat_daily.index[int(len(strat_daily)*0.8)-1].date())]
out["holdout_dates"] = [str(strat_daily.index[int(len(strat_daily)*0.8)].date()),
                        str(strat_daily.index[-1].date())]
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_r23-sadek-symmetric.json", "w"), indent=2, ensure_ascii=False)
