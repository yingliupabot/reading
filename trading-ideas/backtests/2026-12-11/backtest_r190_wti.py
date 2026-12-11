"""r190 WTI BNO-USO expiry spread. PRE_REGISTER_batch1.md r190.
Window: trading days D-3..D+3 around CME WTI expiry D (3rd business day before
25th of month prior to delivery month). Long BNO / short USO equal notional,
zero-cost (self_financing=True). Outside window: cash.
Execution: weight decided at close t earns t+1 close-to-close return (standard).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb
from pandas.tseries.holiday import USFederalHolidayCalendar

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
uso = adj["USO"]; bno = adj["BNO"]; spy = adj["SPY"]

hols = USFederalHolidayCalendar().holidays(start="2006-01-01", end="2027-01-01")
bday = pd.offsets.CustomBusinessDay(holidays=hols)

def wti_expiry(year, month):
    y, m = (year, month - 1) if month > 1 else (year - 1, 12)
    return pd.Timestamp(y, m, 25) - 3 * bday

exps = []
for y in range(2006, 2027):
    for mo in range(1, 13):
        exps.append(wti_expiry(y, mo))
exps = sorted(set(exps))

# trading calendar = days where SPY trades
cal = spy.dropna().index
cal_set = set(cal)
# window days: trading days within [D-3bd, D+3bd] in trading-day units:
# use trading-day offsets from D (D snapped to nearest trading day <= D)
win_days = set()
for D in exps:
    # D as trading day: nearest trading day on/before D
    dd = D
    while dd not in cal_set:
        dd -= pd.Timedelta(days=1)
    pos = cal.get_loc(dd)
    for k in range(-3, 4):
        j = pos + k
        if 0 <= j < len(cal):
            win_days.add(cal[j])

# daily returns (adjusted)
r_bno = bno.pct_change()
r_uso = uso.pct_change()
r_spy = spy.pct_change()
dates = cal[(cal >= pd.Timestamp("2007-06-01")) & (cal <= pd.Timestamp("2026-12-10"))]
# keep only days where both legs have returns
mask = r_bno.reindex(dates).notna() & r_uso.reindex(dates).notna() & r_spy.reindex(dates).notna()
dates = dates[mask]
w = np.array([1.0 if d in win_days else 0.0 for d in dates])
# position decided at close t earns return t+1: shift weight by 1 (weight for day t = w at t-1)
w_earn = np.concatenate([[0.0], w[:-1]])
rb = r_bno.reindex(dates).values
ru = r_uso.reindex(dates).values
rs = r_spy.reindex(dates).values
# gross spread return (zero-cost): long BNO - short USO
gross = w_earn * (rb - ru)
# borrow fee on short leg: 0.5%/yr while held
gross = gross - w_earn * (0.005 / 252.0)
# turnover: |dw| per leg, two legs
turn = np.abs(np.diff(np.concatenate([[0.0], w_earn])))
n = len(dates)
split = int(0.8 * n)
bear = cb.bear_mask_from_spy(spy.reindex(dates))
out, rf_p = cb.run_gate(gross - turn * 0.0005, rs, dates, split,
                        self_financing=True, bear_mask=bear, periods_per_year=252,
                        turnover_per_year=float(turn.sum() / (n / 252.0)),
                        cost_bps=5, label="只当组合零件", ff_freq="D",
                        has_short_leg=True, borrow_fee_ann=0.005)
out["trades"] = {"expiries_in_window": int(len([e for e in exps if pd.Timestamp("2007-06-01") <= e <= pd.Timestamp("2026-12-10")])),
                 "window_days": int(w.sum()), "round_trips": int((np.diff(w) > 0).sum())}
out["window_days_in"] = int(w.sum())
stress = cb.stress_test(gross, rs, dates, split, turn, self_financing=True,
                        bear_mask=bear, periods_per_year=252, ff_freq="D",
                        has_short_leg=True, borrow_fee_ann=0.005)
out["stress"] = {str(k): {"tier": v["tier"], "reason": v["reason"],
                          "t_gate": v["full"]["t_gate"],
                          "holdout_t": v["holdout"]["t_gate"],
                          "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                          "holdout_alpha_ann": v["holdout"]["alpha_annual"]} for k, v in stress.items()}
# 10bps hard gate: if 10bps tier is killed -> final killed
if stress[10]["tier"] == "killed" and out["tier"] != "killed":
    out["tier"] = "killed"
    out["reason"] = "10bps 压力测试不过：" + stress[10]["reason"]
    out["killed_by"] = "cost_stress_10bps"
cb.write_results("results_r190-wti-bno-uso-spread_5bps.json", out)
print("n:", n, "split:", split, dates[split].date())
print("expiries:", out["trades"])
