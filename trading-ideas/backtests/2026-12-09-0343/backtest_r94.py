"""r94 Concretum fast-alpha overlay (Zarattini & Pagani, QuanTips #2).
See PRE_REGISTER_r94.md. SPY 5-min, Kaufman ATR(14) breakout baseline +
5-min mean-reversion execution overlay, 15-min execution grid, 2%/day vol target.
Runs BOTH enhanced (r94 verdict) and baseline (diagnostic). Costs 5bps/side.
Gate via shared gate.py (2026-12-08); v2026-12-09 ref only."""
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import load_panel, run_gate, write_results, WORK, ROUND
import gate as gate_v1

RUN_DIR = os.path.normpath(os.path.join(os.path.dirname(ROUND), "..", "..", "2026-12-09-daily-digging"))
COST = 0.0005

def build_daily(df5):
    """Daily bars from 5-min file (raw prices). Returns DataFrame indexed by date."""
    g = df5.groupby("day")
    out = pd.DataFrame({
        "open": g["Open"].first(), "high": g["High"].max(),
        "low": g["Low"].min(), "close": g["Close"].last()})
    return out

def wilder_atr(daily, n=14):
    prev_close = daily["close"].shift(1)
    tr = pd.DataFrame({
        "a": daily["high"] - daily["low"],
        "b": (daily["high"] - prev_close).abs(),
        "c": (daily["low"] - prev_close).abs()}).max(axis=1)
    return tr.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()

def simulate_day(bars, open_px, upper, lower, shares, account, cost_bps, enhanced):
    """bars: DataFrame of the day's 5-min bars (start-labeled). Returns (pnl, trades).
    15-min nodes are every 3rd bar (index 2,5,8,...); last bar is EOD."""
    n = len(bars)
    closes = bars["Close"].values.astype(float)
    opens = bars["Open"].values.astype(float)
    pos = 0            # +1 long, -1 short, 0 flat
    entry_px = None
    pend = 0           # pending entry direction
    armed = False      # overlay arming for entry
    pend_exit = False
    armed_exit = False
    pnl = 0.0
    trades = 0
    last = n - 1
    for j in range(n):
        is_node = (j % 3 == 2)
        is_eod = (j == last)
        r5 = (closes[j] / closes[j - 1] - 1.0) if j >= 1 else 0.0
        # --- node actions use armed state from BEFORE this bar (overlay waits
        # for a pullback bar, then executes at the NEXT 15-min node) ---
        if is_eod:
            if pos != 0:
                pnl += pos * shares * (closes[j] - entry_px) - cost_bps * shares * (entry_px + closes[j])
                trades += 1
                pos = 0
            break
        if is_node:
            node_close = closes[j]
            # 1) stop / exit
            if pos != 0:
                stop_hit = (pos == 1 and node_close <= open_px) or (pos == -1 and node_close >= open_px)
                if stop_hit and not pend_exit:
                    pend_exit = True
                    armed_exit = False
                if pend_exit and (armed_exit or not enhanced):
                    pnl += pos * shares * (node_close - entry_px) - cost_bps * shares * (entry_px + node_close)
                    trades += 1
                    pos = 0
                    entry_px = None
                    pend_exit = False
                    armed_exit = False
            # 2) pending direction flips on a fresh opposite breakout (before entry)
            if pos == 0 and not pend_exit and pend != 0:
                if pend == 1 and node_close < lower:
                    pend, armed = -1, False
                elif pend == -1 and node_close > upper:
                    pend, armed = 1, False
            # 3) entry / new breakout (only if flat after any exit above)
            if pos == 0 and not pend_exit:
                if pend != 0 and (armed or not enhanced):
                    pos = pend
                    entry_px = node_close
                    pend = 0
                    armed = False
                elif pend == 0:
                    if node_close > upper:
                        if enhanced:
                            pend, armed = 1, False
                        else:
                            pos, entry_px = 1, node_close
                    elif node_close < lower:
                        if enhanced:
                            pend, armed = -1, False
                        else:
                            pos, entry_px = -1, node_close
        # --- arming updates from THIS bar's 5-min return (for later nodes) ---
        if j >= 1:
            if enhanced and pend != 0 and not armed:
                if (pend == 1 and r5 < 0) or (pend == -1 and r5 > 0):
                    armed = True
            if enhanced and pend_exit and not armed_exit:
                if (pos == 1 and r5 > 0) or (pos == -1 and r5 < 0):
                    armed_exit = True
    return pnl, trades

def main(cost_bps=COST, tag=""):
    df = pd.read_csv(os.path.join(RUN_DIR, "spy-5m.tsv"), sep="\t", parse_dates=["Date"])
    df["day"] = df["Date"].dt.date
    days = sorted(df["day"].unique())
    by_day = {d: g.reset_index(drop=True) for d, g in df.groupby("day")}
    daily = build_daily(df)
    daily = daily.reindex(pd.DatetimeIndex([pd.Timestamp(d) for d in days]))
    atr = wilder_atr(daily, 14)
    dret = daily["close"].pct_change()
    sig14 = dret.rolling(14, min_periods=14).std(ddof=1)
    # SPY daily baseline (Yahoo adj)
    panel = load_panel(["SPY"], "2016-11-28", "2026-12-09", "panel_spy_daily_r94.csv")
    spy_close = panel["SPY"].dropna()
    spy_ret = spy_close.pct_change().fillna(0.0).values
    spy_dates = [d.date() for d in spy_close.index]
    assert spy_dates == days, "day mismatch"
    results = {}
    for enhanced in (True, False):
        name = "enhanced" if enhanced else "baseline"
        account = 1.0
        strat = np.zeros(len(days))
        ntrades = 0
        ndays_traded = 0
        for i, d in enumerate(days):
            if i < 15:  # need ATR(14) + sigma14 from prior days
                continue
            a = atr.iloc[i - 1] if i >= 1 else np.nan
            s14 = sig14.iloc[i - 1] if i >= 1 else np.nan
            if np.isnan(a) or np.isnan(s14) or s14 <= 0:
                continue
            bars = by_day[d]
            open_px = float(bars.iloc[0]["Open"])
            upper = open_px + 0.5 * float(a)
            lower = open_px - 0.5 * float(a)
            notional = 0.02 * account / float(s14)
            shares = notional / open_px
            pnl, tr = simulate_day(bars, open_px, upper, lower, shares, account, cost_bps, enhanced)
            strat[i] = pnl / account
            account *= (1.0 + strat[i])
            ntrades += tr
            if tr:
                ndays_traded += 1
        n = len(days)
        split = int(0.8 * n)
        peak = spy_close.cummax()
        dd = spy_close / peak - 1.0
        bear = (dd <= -0.20).values
        out = run_gate(strat, spy_ret, days, split, bear_mask=bear, periods_per_year=252)
        out["strategy"] = "r94 Concretum fast-alpha overlay (%s), SPY 5-min, truncated 2016-11->2026-12" % name
        out["published"] = {"window": "2007-01->2026-01", "baseline_sharpe": 0.87,
                            "enhanced_sharpe": 0.99, "baseline_cagr": 0.13,
                            "cost_paper": "$0.0035/share, zero slippage",
                            "note": "paper window 19y; this run truncated to 10.03y (data start 2016-11-28)"}
        out["trades"] = {"round_trips": int(ntrades), "days_with_trades": int(ndays_traded)}
        if enhanced:
            import importlib.util
            spec = importlib.util.spec_from_file_location("gate_v2", os.path.join(RUN_DIR, "gate.py"))
            gv2 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(gv2)
            rf_daily = gate_v1.load_rf_daily(os.path.join(WORK, "ff_rf_daily.csv"))
            rf_p, filled = gate_v1.rf_for_periods(days, rf_daily)
            ref = gv2.evaluate(np.asarray(strat, float), np.asarray(spy_ret, float), rf_p,
                               split, periods_per_year=252, bear_mask=bear, rf_filled=filled,
                               n_eff=450)
            out["gate_v2026_12_09_reference"] = {
                "tier": ref["tier"], "reason": ref["reason"],
                "win_threshold": ref["win_threshold"],
                "holdout_t_gate": ref["holdout"]["t_gate"],
                "holdout_sharpe": ref["segments"]["holdout"]["sharpe"],
                "note": "reference only; this round judges under the 2026-12-08 gate"}
        write_results("results_r94_%s%s.json" % (name, tag), out)
        results[name] = out
        print("%s: trades %d | days traded %d | tier %s" % (name, ntrades, ndays_traded, out["tier"]))
        np.save(os.path.join(WORK, "strat_r94_%s%s.npy" % (name, tag)), strat)
    return results

if __name__ == "__main__":
    res = main()
    # 10bps sensitivity on enhanced only (report only)
    res10 = main(cost_bps=0.0010, tag="_10bps")
    e10 = res10["enhanced"]
    print("10bps enhanced tier:", e10["tier"], "|", e10["reason"],
          "| t_gate %.2f holdout alpha %.2f%%" % (e10["full"]["t_gate"],
                                                   e10["holdout"]["alpha_annual"] * 100))
