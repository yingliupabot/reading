"""r91 TQQQ 5-min ORB selected version (Aziz & Zarattini, SSRN 7778440).
See PRE_REGISTER_r91.md. Daily strategy returns = QQQ total return + ORB day-trade P&L.
Gate via shared gate.py (2026-12-08 version); v2026-12-09 numbers computed for reference only.
Data files: tqqq-5m.tsv + yfinance QQQ/SPY daily (cached under _work/)."""
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import load_panel, run_gate, write_results, WORK, ROUND
import gate as gate_v1  # 2026-12-08 gate (imported by common_backtest via ../common)

RUN_DIR = os.path.join(os.path.dirname(ROUND), "..", "..", "2026-12-09-daily-digging")
RUN_DIR = os.path.normpath(RUN_DIR)
COST = 0.0005
COST_10BPS = 0.0010

def load_intraday():
    path = os.path.join(RUN_DIR, "tqqq-5m.tsv")
    df = pd.read_csv(path, sep="\t", parse_dates=["Date"])
    df["day"] = df["Date"].dt.date
    return df

def run_orb(df, cost_bps):
    """Walk each day; return (daily_orb_pnl_pct array aligned to days, trades list)."""
    days = sorted(df["day"].unique())
    by_day = {d: g for d, g in df.groupby("day")}
    first_vol = {}
    for d in days:
        g = by_day[d]
        first_vol[d] = float(g.iloc[0]["Volume"])
    vol_hist = []
    account = 1.0
    pnl_pct = np.zeros(len(days))
    trades = []
    for i, d in enumerate(days):
        g = by_day[d].reset_index(drop=True)
        vol_hist.append(first_vol[d])
        if i < 20:
            continue  # volume filter needs 20 prior days
        b1 = g.iloc[0]
        o1, h1, l1, c1, v1 = float(b1["Open"]), float(b1["High"]), float(b1["Low"]), float(b1["Close"]), float(b1["Volume"])
        # filters
        if c1 == o1:
            continue
        direction = 1 if c1 > o1 else -1
        if abs(c1 - o1) < 0.5 * (h1 - l1):
            continue
        if v1 <= float(np.mean(vol_hist[i - 20:i])):
            continue
        vwap1 = (h1 + l1 + c1) / 3.0
        entry = float(g.iloc[1]["Open"])
        if direction == 1 and entry <= vwap1:
            continue
        if direction == -1 and entry >= vwap1:
            continue
        stop = l1 if direction == 1 else h1
        R = abs(entry - stop)
        if R <= 0:
            continue
        shares = min(0.01 * account / R, 4.0 * account / entry)
        target = entry + direction * 10.0 * R
        exit_price, reason = None, None
        if (direction == 1 and entry <= stop) or (direction == -1 and entry >= stop):
            exit_price, reason = entry, "gap_through_stop"
        else:
            for j in range(1, len(g)):
                bar = g.iloc[j]
                lo, hi = float(bar["Low"]), float(bar["High"])
                if direction == 1:
                    if lo <= stop:
                        exit_price, reason = stop, "stop"
                        break
                    if hi >= target:
                        exit_price, reason = target, "target"
                        break
                else:
                    if hi >= stop:
                        exit_price, reason = stop, "stop"
                        break
                    if lo <= target:
                        exit_price, reason = target, "target"
                        break
            if exit_price is None:
                exit_price, reason = float(g.iloc[-1]["Close"]), "eod"
        pnl = direction * shares * (exit_price - entry) - cost_bps * shares * (entry + exit_price)
        pnl_pct[i] = pnl / account
        trades.append({"date": str(d), "dir": int(direction), "entry": entry,
                       "exit": exit_price, "reason": reason, "shares": float(shares),
                       "R": float(R), "pnl_pct": float(pnl / account),
                       "cost": float(cost_bps * shares * (entry + exit_price) / account)})
        # account compounds at day level in main() via qqq + pnl; here account is
        # start-of-day value, updated after the day in main loop below.
    return days, pnl_pct, trades

def main():
    df = load_intraday()
    panel = load_panel(["QQQ", "SPY"], "2016-11-28", "2026-12-09", "panel_qqq_spy_daily.csv")
    panel = panel.dropna(how="all")
    qqq_close = panel["QQQ"].dropna()
    spy_close = panel["SPY"].dropna()
    print("QQQ days:", len(qqq_close), qqq_close.index[0].date(), "->", qqq_close.index[-1].date())
    print("SPY days:", len(spy_close), spy_close.index[0].date(), "->", spy_close.index[-1].date())

    days, pnl5, trades = run_orb(df, COST)
    print("ORB trades at 5bps:", len(trades))
    # align: strategy days = 5-min days; qqq/spy daily indexed by same trading days
    q_dates = [d.date() for d in qqq_close.index]
    assert q_dates == days, "day mismatch: %d vs %d" % (len(q_dates), len(days))
    qqq_ret = qqq_close.pct_change().fillna(0.0).values
    spy_ret = spy_close.pct_change().fillna(0.0).values
    # account compounding: pnl_pct is pnl / start-of-day account. Sizing is linear
    # in account (shares = min(0.01*A/R, 4*A/entry)), so pnl_pct is independent
    # of the account level and strat = qqq_ret + pnl_pct compounds correctly.
    account = 1.0
    strat = np.zeros(len(days))
    for i in range(len(days)):
        strat[i] = qqq_ret[i] + pnl5[i]
        account *= (1.0 + strat[i])
    print("account path check: final %.4f (qqq-only %.4f)" % (
        account, float(np.prod(1.0 + qqq_ret))))
    dates = days
    n = len(days)
    split = int(0.8 * n)
    print("N=%d split=%d date=%s" % (n, split, dates[split]))
    peak = spy_close.cummax()
    dd = spy_close / peak - 1.0
    bear = (dd <= -0.20).values
    print("bear days:", int(bear.sum()))
    out = run_gate(strat, spy_ret, dates, split, bear_mask=bear, periods_per_year=252)
    out["strategy"] = "r91 TQQQ 5-min ORB selected (Aziz & Zarattini SSRN 7778440) + QQQ hold"
    out["published"] = {"window": "2016-01->2026-11", "trades": 547, "win_rate": 0.36,
                        "r_per_trade": 0.48, "sharpe": 1.44, "max_dd": -0.294,
                        "end_value_25k": 1464606, "cost_paper": "$0.0005/share, zero slippage"}
    out["trades"] = {"orb_trades": len(trades),
                     "win_rate": float(np.mean([1 if t["pnl_pct"] > 0 else 0 for t in trades])) if trades else None,
                     "exit_reasons": {r: int(sum(1 for t in trades if t["reason"] == r))
                                      for r in ("stop", "target", "eod", "gap_through_stop")}}
    # cost sensitivity: 10bps one-way
    _d, pnl10, _t = run_orb(df, COST_10BPS)
    strat10 = qqq_ret + pnl10
    out10 = run_gate(strat10, spy_ret, dates, split, bear_mask=bear, periods_per_year=252)
    out["cost_sensitivity_10bps"] = {"t_gate": out10["full"]["t_gate"],
                                     "t_ols": out10["full"]["t_ols"], "t_nw": out10["full"]["t_nw"],
                                     "tier": out10["tier"], "reason": out10["reason"],
                                     "holdout_alpha_ann": out10["holdout"]["alpha_annual"],
                                     "orb_trades": len(_t)}
    # v2026-12-09 reference (report only): repo gate.py with n_eff=450
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate_v2", os.path.join(RUN_DIR, "gate.py"))
    gv2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gv2)
    rf_daily = gate_v1.load_rf_daily(os.path.join(WORK, "ff_rf_daily.csv"))
    rf_p, filled = gate_v1.rf_for_periods(dates, rf_daily)
    ref = gv2.evaluate(np.asarray(strat, float), np.asarray(spy_ret, float), rf_p,
                       split, periods_per_year=252, bear_mask=bear, rf_filled=filled,
                       n_eff=450)
    out["gate_v2026_12_09_reference"] = {
        "tier": ref["tier"], "reason": ref["reason"],
        "win_threshold": ref["win_threshold"], "bonferroni_threshold": ref["bonferroni_threshold"],
        "holdout_t_gate": ref["holdout"]["t_gate"], "holdout_sharpe": ref["segments"]["holdout"]["sharpe"],
        "note": "reference only; this round judges under the 2026-12-08 gate"}
    write_results("results_r91.json", out)
    with open(os.path.join(WORK, "trades_r91.json"), "w") as f:
        json.dump(trades, f, indent=1)
        f.write("\n")
    np.save(os.path.join(WORK, "strat_r91.npy"), strat)
    np.save(os.path.join(WORK, "spy_r91.npy"), spy_ret)
    with open(os.path.join(WORK, "dates_r91.json"), "w") as f:
        json.dump([str(d) for d in dates], f)
    print("trades:", len(trades), "| win rate %.3f" % out["trades"]["win_rate"])
    print("exit reasons:", out["trades"]["exit_reasons"])

if __name__ == "__main__":
    main()
