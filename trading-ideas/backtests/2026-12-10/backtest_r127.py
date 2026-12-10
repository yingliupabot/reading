"""r127: FOMC pre-meeting left-tail risk (SKEW proxy) -> hold SPX 5 days post-meeting.
PRE_REGISTER_r127.md. Gate v2026-12-09, n_eff=450.
Signal: SKEW close 2 trading days before FOMC announcement day; trigger if SKEW >
expanding median of all prior SKEW closes. Entry at announcement-day close, hold 5
trading days, exit at close of 5th day. Costs 5bps/side (entry day -5bps, exit day -5bps).
"""
import sys, os
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_bt import load_panel, bear_mask_from_spy, run_gate, write_results, max_dd
import gate

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")

panel = pd.read_csv(os.path.join(WORK, "panel_main.csv"), index_col=0, parse_dates=True)
spy_close = panel["SPY"].dropna()
spy_ret = spy_close.pct_change().dropna()
dates = spy_ret.index  # return dates; return on date d is close d-1 -> close d
cal = pd.read_csv(os.path.join(WORK, "fomc_calendar.csv"), parse_dates=["date"])
meetings = sorted(pd.to_datetime(cal["date"]).dt.date.tolist())
meetings = [d for d in meetings if pd.Timestamp("2006-01-01").date() <= d <= pd.Timestamp("2026-12-09").date()]
print("meetings in window:", len(meetings))

skew = pd.read_csv(os.path.join(WORK, "skew_daily.csv"), index_col=0, parse_dates=True)
skew_s = skew.iloc[:, 0].dropna()
skew_s.index = pd.to_datetime(skew_s.index).date

# trading-day index (dates of SPY closes)
tdays = [d.date() for d in spy_close.index]
tpos = {d: i for i, d in enumerate(tdays)}

def build(cost_bps):
    strat = np.zeros(len(dates))
    n_trig = 0
    events = []
    for m in meetings:
        # entry day: first trading day >= announcement date
        if m in tpos:
            e_idx = tpos[m]
        else:
            nxt = [d for d in tdays if d > m]
            if not nxt:
                continue
            e_idx = tpos[nxt[0]]
        sig_idx = e_idx - 2  # 2 trading days before announcement
        if sig_idx < 0:
            continue
        sig_day = tdays[sig_idx]
        hist = skew_s[skew_s.index < sig_day].tail(1260)  # trailing 5y median (PRE_REGISTER amendment)
        if len(hist) < 100:
            continue
        trig = bool(skew_s.loc[sig_day] > hist.median()) if sig_day in skew_s.index else False
        events.append((str(m), str(sig_day), float(skew_s.loc[sig_day]) if sig_day in skew_s.index else None,
                       float(hist.median()), trig))
        if not trig:
            continue
        n_trig += 1
        # entry at close of e_idx (announcement day): cost on that day's strat return
        # holding days: e_idx+1 .. e_idx+5 (their SPY returns); exit cost on last day
        ridx_entry = list(dates).index(pd.Timestamp(tdays[e_idx])) if pd.Timestamp(tdays[e_idx]) in dates else None
        # dates are return dates; return index of day X = position of X in `dates`
        date_list = [d.date() for d in dates]
        try:
            i_entry = date_list.index(tdays[e_idx])
        except ValueError:
            continue
        strat[i_entry] += -cost_bps / 10000.0
        for k in range(1, 6):
            j = i_entry + k
            if j >= len(dates):
                break
            strat[j] += float(spy_ret.iloc[j])
            if k == 5:
                strat[j] += -cost_bps / 10000.0
    return strat, n_trig, events

# split by event order: first 80% events screen
n_ev = len(meetings)
n_screen_ev = int(0.8 * n_ev)
split_event = meetings[n_screen_ev]
date_list = [d.date() for d in dates]
if split_event in tpos:
    split_idx = date_list.index(split_event)
else:
    nxt = [d for d in tdays if d > split_event]
    split_idx = date_list.index(nxt[0])
print("n_events:", n_ev, "screen events:", n_screen_ev, "split event:", split_event, "split_idx:", split_idx,
      "split date:", dates[split_idx].date())

spy_rets = spy_ret.values.astype(float)
bear = bear_mask_from_spy(spy_close)[1:]  # align with returns (drop first close, no return)

for cost in (5, 10):
    strat, n_trig, events = build(cost)
    trades = 2 * n_trig
    print(f"--- cost {cost}bps: triggered {n_trig}/{n_ev} events, trades={trades}")
    out = run_gate(strat, spy_rets, [d.date() for d in dates], split_idx, bear_mask=bear)
    out["strategy"] = "r127-fomc-skew-tail"
    out["cost_bps_one_way"] = cost
    out["trades"] = trades
    out["events"] = n_ev
    out["events_triggered"] = n_trig
    out["events_screen"] = n_screen_ev
    out["events_holdout"] = n_ev - n_screen_ev
    out["turnover_per_year"] = float(trades / ((dates[-1] - dates[0]).days / 365.25))
    out["cost_drag_bps_per_year"] = float(2 * cost * n_trig / ((dates[-1] - dates[0]).days / 365.25))
    out["rf_source"] = "Ken French official direct download 2026-12-10 (through 2026-10-30, last-value filled after)"
    write_results(f"results_r127_{cost}bps.json", out)
    if cost == 5:
        pd.DataFrame(events, columns=["meeting", "signal_day", "skew", "expanding_median", "triggered"]).to_csv(
            os.path.join(ROUND, "events_r127.csv"), index=False)
