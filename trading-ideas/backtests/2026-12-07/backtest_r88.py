"""r88 K-of-N SOXL leg backtest (faithful QC translation, see PRE_REGISTER_r88.md).

Timing: score[d] from closes through day d; position held during day d =
alloc(score[d-2]) (QC Rebalance 1 min before close uses closes through t-1,
trades at close t, return accrues day t+1). First Rebalance at window index 250
(warmup 250), first return day index 251.
Costs: 5bps/side on weight changes, cost = 0.0005 * sum|dW|, charged on the
first day the new weights apply. Initial entry charged too.
"""
import json
import sys

import numpy as np
import pandas as pd

PANEL = "panel_r88.csv"
COST = 0.0005


def load_panel():
    p = pd.read_csv(PANEL, index_col=0, parse_dates=True)
    return p


def compute_scores(w):
    """w: DataFrame of Adj Close sliced to the test window (index = trading days).
    Returns score array (int 0..6) per day index, computed from closes through that day."""
    qqq = w["QQQ"]
    spy = w["SPY"]
    smh = w["SMH"]
    soxl = w["SOXL"]
    vix = w["VIX"]
    n = len(w)
    score = np.zeros(n, dtype=int)

    ratio = qqq / spy
    ratio_sma50 = ratio.rolling(50).mean()
    a1 = (ratio > ratio_sma50).fillna(False).values

    soxl_sma150 = soxl.rolling(150).mean()
    a2 = (soxl > soxl_sma150).fillna(False).values

    vix_sma20 = vix.rolling(20).mean()
    a3 = (vix < vix_sma20).fillna(False).values

    lo14 = qqq.rolling(14).min()
    hi14 = qqq.rolling(14).max()
    rng = hi14 - lo14
    stoch = 100.0 * (qqq - lo14) / rng.replace(0, np.nan)
    # insufficient history (<14 closes) -> True; high==low -> True (QC code)
    a4 = np.ones(n, dtype=bool)
    valid = (~rng.isna().values) & (rng.values != 0)
    a4[valid] = (stoch.values[valid] < 80.0)
    a4[(~rng.isna().values) & (rng.values == 0)] = True

    a5 = np.zeros(n, dtype=bool)
    a5[63:] = (smh.values[63:] > smh.values[:-63])

    qqq_sma150 = qqq.rolling(150).mean()
    sma = qqq_sma150.values
    # QC: sma_hist[-1] > sma_hist[-11] (SMA today vs 10 days ago); first SMA value
    # is at index 149, 11th at index 159.
    a6 = np.zeros(n, dtype=bool)
    for i in range(159, n):
        if not np.isnan(sma[i]) and not np.isnan(sma[i - 10]):
            a6[i] = sma[i] > sma[i - 10]

    score = a1.astype(int) + a2.astype(int) + a3.astype(int) + a4.astype(int) + a5.astype(int) + a6.astype(int)
    return score


def alloc_from_score(s):
    """weights dict per score: SOXL / SOXS / GLD."""
    if s >= 5:
        return {"SOXL": 1.0, "SOXS": 0.0, "GLD": 0.0}
    if s <= 2:
        return {"SOXL": 0.0, "SOXS": 0.2, "GLD": 0.8}
    return {"SOXL": 0.0, "SOXS": 0.0, "GLD": 1.0}


def run_window(w, lag=2, warmup=250):
    """w: window-sliced Adj Close frame (dropna applied). Returns dict of series/stats."""
    n = len(w)
    score = compute_scores(w)
    assets = ["SOXL", "SOXS", "GLD"]
    rets = w[assets].pct_change().fillna(0.0)
    # weights held during day d = alloc(score[d-lag]); first return day = warmup+1
    W = np.zeros((n, 3))
    first_ret = warmup + 1
    for d in range(first_ret, n):
        a = alloc_from_score(score[d - lag])
        W[d] = [a["SOXL"], a["SOXS"], a["GLD"]]
    gross = (W * rets[assets].values).sum(axis=1)
    # costs on weight changes (incl. initial entry from zero weights)
    dW = np.abs(np.diff(W, axis=0)).sum(axis=1)
    cost = np.zeros(n)
    cost[1:] = COST * dW
    # only charge cost on days we actually hold (first_ret onward); diff before that is zero anyway
    net = gross - cost
    # legs: assets whose weight changed on a day with a trade. legs_per_day[i]
    # = change W[i] -> W[i+1], i.e. the trade executed at close of day i+1;
    # the first entry trade (W[first_ret-1] -> W[first_ret]) is element
    # first_ret-1 and must be counted.
    legs_per_day = (np.abs(np.diff(W, axis=0)) > 1e-12).sum(axis=1)
    legs = int(legs_per_day[first_ret - 1:].sum())
    switches = int((legs_per_day[first_ret - 1:] > 0).sum())
    spy_ret = w["SPY"].pct_change().fillna(0.0).values
    dates = w.index
    out = {
        "dates": dates,
        "score": score,
        "W": W,
        "net": net,
        "gross": gross,
        "cost": cost,
        "spy": spy_ret,
        "legs": legs,
        "switches": switches,
        "first_ret": first_ret,
        "n_ret": n - first_ret,
    }
    return out


def sharpe(r):
    r = np.asarray(r, dtype=float)
    if len(r) < 2 or np.std(r) == 0:
        return float("nan")
    return float(np.mean(r) / np.std(r) * np.sqrt(252))


def seg_stats(net, spy, mask):
    r = net[mask]
    b = spy[mask]
    cum = float(np.prod(1 + r) - 1) if len(r) else float("nan")
    cum_b = float(np.prod(1 + b) - 1) if len(b) else float("nan")
    return {
        "n_days": int(mask.sum()),
        "sharpe": sharpe(r),
        "spy_sharpe": sharpe(b),
        "cum": cum,
        "spy_cum": cum_b,
        "gate": max(0.6, sharpe(b) + 0.2) if len(b) else float("nan"),
    }


def max_dd(net):
    eq = np.cumprod(1 + net)
    dd = eq / np.maximum.accumulate(eq) - 1
    return float(dd.min())


def report(res, label, split_date=None):
    net = res["net"]
    spy = res["spy"]
    dates = res["dates"]
    fr = res["first_ret"]
    idx = np.arange(len(dates)) >= fr
    print(f"--- {label} ---")
    print(f"return days: {int(idx.sum())} ({dates[fr].date()} -> {dates[-1].date()})")
    print(f"switches: {res['switches']}, legs: {res['legs']}")
    full = seg_stats(net, spy, idx)
    print("FULL:", json.dumps(full, indent=None))
    print("maxDD strategy:", round(max_dd(net[idx]), 4), " SPY:", round(max_dd(spy[idx]), 4))
    print("total cost drag (pp):", round(float(res["cost"][idx].sum()) * 100, 2))
    if split_date is not None:
        scr = idx & (dates <= split_date)
        hol = idx & (dates > split_date)
        print("SCREEN:", json.dumps(seg_stats(net, spy, scr)))
        print("HOLDOUT:", json.dumps(seg_stats(net, spy, hol)))
        # bear segment (SPY dd <= -20% within window, merged, strategy-sample days only)
        spy_close = None
        print("screen pass:", seg_stats(net, spy, scr)["sharpe"] >= seg_stats(net, spy, scr)["gate"],
              "| holdout pass:", seg_stats(net, spy, hol)["sharpe"] >= seg_stats(net, spy, hol)["gate"])
    return full


def main():
    p = load_panel()
    mode = sys.argv[1] if len(sys.argv) > 1 else "main"

    if mode == "replication":
        w = p.loc["2020-06-01":"2026-05-29"].dropna().copy()
        res = run_window(w, lag=2)
        full = report(res, "REPLICATION 2020-06-01->2026-05-29 (lag=2)")
        # CAGR from net returns
        net = res["net"][res["first_ret"]:]
        yrs = res["n_ret"] / 252.0
        cagr = float(np.prod(1 + net) ** (1 / yrs) - 1)
        print("CAGR:", round(cagr, 4), " cum:", round(float(np.prod(1 + net) - 1), 4))
        print("published: Sharpe 2.008, CAGR 129.04%, cum +14293%, MaxDD -31.9%, orders 1025")
        # sensitivity: lag=1
        res1 = run_window(w, lag=1)
        full1 = report(res1, "REPLICATION lag=1 (sensitivity)")
        net1 = res1["net"][res1["first_ret"]:]
        print("lag1 CAGR:", round(float(np.prod(1 + net1) ** (1 / yrs) - 1), 4))
        return

    # main window
    w = p.loc["2011-01-01":"2026-11-30"].dropna().copy()
    res = run_window(w, lag=2)
    split = pd.Timestamp("2023-12-01")
    report(res, "MAIN 2011-01-01->2026-11-30 (lag=2)", split_date=split)
    # bear segment
    spy_close = w["SPY"].values
    runmax = np.maximum.accumulate(spy_close)
    dd = spy_close / runmax - 1
    bear = (dd <= -0.20)
    idx = np.arange(len(w)) >= res["first_ret"]
    bear_mask = idx & bear
    print("BEAR days in sample:", int(bear_mask.sum()))
    print("BEAR:", json.dumps(seg_stats(res["net"], res["spy"], bear_mask)))
    print("bear pass:", seg_stats(res["net"], res["spy"], bear_mask)["sharpe"] >= seg_stats(res["net"], res["spy"], bear_mask)["spy_sharpe"])
    # sensitivity lag=1
    res1 = run_window(w, lag=1)
    report(res1, "MAIN lag=1 (sensitivity)", split_date=split)
    bear1 = seg_stats(res1["net"], res1["spy"], bear_mask)
    print("BEAR lag1:", json.dumps(bear1))
    # save results
    out = {
        "window": "2011-01-01->2026-11-30",
        "split": "screen<=2023-12-01, holdout>=2023-12-04",
        "lag": 2,
        "switches": res["switches"],
        "legs": res["legs"],
        "screen": seg_stats(res["net"], res["spy"], idx & (w.index <= split)),
        "holdout": seg_stats(res["net"], res["spy"], idx & (w.index > split)),
        "full": seg_stats(res["net"], res["spy"], idx),
        "bear": seg_stats(res["net"], res["spy"], bear_mask),
        "max_dd": max_dd(res["net"][idx]),
        "max_dd_spy": max_dd(res["spy"][idx]),
        "lag1_screen": seg_stats(res1["net"], res1["spy"], idx & (w.index <= split)),
        "lag1_holdout": seg_stats(res1["net"], res1["spy"], idx & (w.index > split)),
        "lag1_bear": bear1,
        "lag1_legs": res1["legs"],
    }
    with open("results_r88.json", "w") as f:
        json.dump(out, f, indent=2, default=str)
    # daily series for the record
    pd.DataFrame({"date": w.index, "net": res["net"], "spy": res["spy"],
                  "score": res["score"],
                  "w_soxl": res["W"][:, 0], "w_soxs": res["W"][:, 1], "w_gld": res["W"][:, 2]}).to_csv(
        "strategy_daily_r88.csv", index=False)
    print("saved results_r88.json + strategy_daily_r88.csv")


if __name__ == "__main__":
    main()
