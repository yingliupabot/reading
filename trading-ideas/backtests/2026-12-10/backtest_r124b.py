"""r124b: GLD/IEF cross-asset momentum regime, DAILY check version (rescue of r124).
PRE_REGISTER_r124b.md. Gate v2026-12-09, n_eff=450.
Each trading day close: if GLD and IEF 252-trading-day total returns both > 0,
hold GLD next day, else cash (RF). Costs 5bps/side per switch.
"""
import sys, os
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_bt import bear_mask_from_spy, run_gate, write_results

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")

panel = pd.read_csv(os.path.join(WORK, "panel_main.csv"), index_col=0, parse_dates=True)
gld = panel["GLD"].dropna()
ief = panel["IEF"].dropna()
spy = panel["SPY"].dropna()
idx = gld.index.intersection(ief.index).intersection(spy.index)
gld, ief, spy = gld.loc[idx], ief.loc[idx], spy.loc[idx]

LOOK = 252
gld_252 = gld / gld.shift(LOOK) - 1.0
ief_252 = ief / ief.shift(LOOK) - 1.0
signal = ((gld_252 > 0) & (ief_252 > 0)).astype(float)  # decided at close of day t
pos = signal.shift(1).fillna(0.0)  # position held during day t+1
gld_ret = gld.pct_change()

def build(cost_bps):
    pos_arr = pos.values
    switches = np.abs(np.diff(np.concatenate([[0.0], pos_arr]))).sum()
    strat = pos_arr * gld_ret.values
    # cost on switch days (charged on the day the new position starts)
    chg = np.abs(np.diff(np.concatenate([[0.0], pos_arr]))) > 0
    strat = strat - np.where(chg, cost_bps / 10000.0, 0.0)
    return strat, int(switches)

spy_rets = spy.pct_change().values[1:]
strat_dates = [d.date() for d in idx[1:]]
n = len(idx) - 1
split_idx = int(0.8 * n)
bear = bear_mask_from_spy(spy)[1:]
# drop first row (NaN returns) from strategy inputs: rebuild strat/spy aligned below
print("n days:", n, "start:", idx[0].date(), "end:", idx[-1].date(), "split:", idx[split_idx].date())

for cost in (5, 10):
    strat_full, switches = build(cost)
    strat = strat_full[1:]  # drop first NaN-return day to align with spy_rets
    trades = 2 * switches  # each switch = one exit + one entry (legs counted per switch round-trip half)
    # trades convention: count position changes as trades (entries+exits)
    trades = int(switches)
    print(f"--- cost {cost}bps: switches={switches}, trades(counted as switches)={trades}")
    out = run_gate(strat, spy_rets, strat_dates, split_idx, bear_mask=bear)
    out["strategy"] = "r124b-gld-ief-momentum-regime-daily"
    out["cost_bps_one_way"] = cost
    out["trades"] = trades
    out["switches"] = switches
    out["turnover_per_year"] = float(switches / ((idx[-1] - idx[0]).days / 365.25))
    out["cost_drag_bps_per_year"] = float(cost * switches / ((idx[-1] - idx[0]).days / 365.25))
    out["rf_source"] = "Ken French official direct download 2026-12-10 (through 2026-10-30, last-value filled after)"
    write_results(f"results_r124b_{cost}bps.json", out)
