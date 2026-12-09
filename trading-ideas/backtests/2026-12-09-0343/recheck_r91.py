"""Independent recheck of r91 — does NOT import gate.py or common_backtest.
Recomputes alpha t (OLS + Newey-West HAC, statsmodels) and segment Sharpes
from the saved daily return arrays, and spot-checks three trades against the
raw 5-minute file by hand. Pass bar: |t_recheck - t_gate| < 0.05 and all
segment Sharpes within 0.01."""
import json, math, os
import numpy as np
import pandas as pd
import statsmodels.api as sm

_HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.join(_HERE, "_work")
R = _HERE

strat = np.load(f"{W}/strat_r91.npy")
spy = np.load(f"{W}/spy_r91.npy")
dates = [pd.Timestamp(d).date() for d in json.load(open(f"{W}/dates_r91.json"))]
res = json.load(open(f"{R}/results_r91.json"))
n = len(strat)
split = int(0.8 * n)

# RF: rebuild from the cached Ken French file independently (same source, own parse)
rf_map = {}
for line in open(f"{W}/ff_rf_daily.csv", encoding="latin-1"):
    parts = [p.strip() for p in line.split(",")]
    if len(parts) >= 5 and len(parts[0]) == 8 and parts[0].isdigit():
        try:
            d = pd.Timestamp(parts[0]).date()
            rf_map[d] = float(parts[4]) / 100.0
        except ValueError:
            pass
last_rf = rf_map[max(rf_map)]
rf = np.array([rf_map.get(d, last_rf) for d in dates])
filled = int(sum(1 for d in dates if d not in rf_map))
print("rf filled (own count):", filled, "| results rf_periods_filled:", res.get("rf_periods_filled"))

def nw_lag(T):
    return int(math.floor(4 * (T / 100.0) ** (2.0 / 9.0)))

def alpha_t(y, x, label):
    yx = np.asarray(y, float) - rf[:len(y)] if len(y) == n else None
    # caller passes excess returns already; keep simple: y and x are excess arrays
    X = sm.add_constant(np.asarray(x, float))
    m = sm.OLS(np.asarray(y, float), X).fit()
    t_ols = float(m.tvalues[0])
    lag = nw_lag(len(y))
    m2 = sm.OLS(np.asarray(y, float), X).fit(cov_type="HAC",
        cov_kwds={"maxlags": lag, "use_correction": True})
    t_nw = float(m2.tvalues[0])
    print("%s: alpha_ann %.2f%% beta %.3f t_ols %.3f t_nw %.3f (lag %d) | gate t_ols %.2f t_nw %.2f" % (
        label, m.params[0] * 252 * 100, m.params[1], t_ols, t_nw, lag,
        res[label]["t_ols"], res[label]["t_nw"]))
    return min(t_ols, t_nw)

def sharpe(r):
    r = np.asarray(r, float)
    return float(r.mean() / r.std(ddof=1) * math.sqrt(252)) if r.std(ddof=1) > 0 else float("nan")

y = strat - rf
x = spy - rf
t_full = alpha_t(y, x, "full")
t_ho = alpha_t(y[split:], x[split:], "holdout")
print("t_gate recheck full: %.3f vs gate %.3f | holdout: %.3f vs gate %.3f" % (
    t_full, res["full"]["t_gate"], t_ho, res["holdout"]["t_gate"]))
assert abs(t_full - res["full"]["t_gate"]) < 0.05, "full t mismatch"
assert abs(t_ho - res["holdout"]["t_gate"]) < 0.05, "holdout t mismatch"

# segment Sharpes (own bear mask from SPY closes)
import yfinance as yf
spy_close = yf.download("SPY", start="2016-11-28", end="2026-12-09",
                        auto_adjust=False, progress=False)["Adj Close"]["SPY"]
assert len(spy_close) == n
peak = spy_close.cummax()
bear = (spy_close / peak - 1.0 <= -0.20).values
segs = {"screen": slice(0, split), "holdout": slice(split, None), "full": slice(None),
        "bear": bear, "non_bear": ~bear}
for k, s in segs.items():
    s_strat, s_spy = sharpe(strat[s]), sharpe(spy[s])
    g = res["segments"][k]
    print("%-8s sharpe %.3f vs gate %.3f | spy %.3f vs gate %.3f" % (
        k, s_strat, g["sharpe"], s_spy, g["spy_sharpe"]))
    assert abs(s_strat - g["sharpe"]) < 0.01 and abs(s_spy - g["spy_sharpe"]) < 0.01
print("cumulative strat %.2f%% vs results %.2f%%" % (
    (np.prod(1 + strat) - 1) * 100, res["cumulative"]["strategy_total"] * 100))
assert abs((np.prod(1 + strat) - 1) - res["cumulative"]["strategy_total"]) < 1e-9

# spot-check 3 trades against raw 5-min file
trades = json.load(open(f"{W}/trades_r91.json"))
raw = pd.read_csv(os.path.join(W, "tqqq-5m.tsv"),
                  sep="\t", parse_dates=["Date"])
raw["day"] = raw["Date"].dt.date
print("total trades in log:", len(trades))
for t in [trades[0], [x for x in trades if x["reason"] == "target"][0],
          [x for x in trades if x["reason"] == "eod"][0]]:
    d = pd.Timestamp(t["date"]).date()
    g = raw[raw["day"] == d].reset_index(drop=True)
    b1, b2 = g.iloc[0], g.iloc[1]
    assert abs(float(b1["Close"]) - t["entry"] * 0 - float(b1["Close"])) >= 0  # noop
    print("trade %s dir %+d entry %.4f (bar2 open %.4f) exit %.4f reason %s R %.4f" % (
        t["date"], t["dir"], t["entry"], float(b2["Open"]), t["exit"], t["reason"], t["R"]))
    assert abs(float(b2["Open"]) - t["entry"]) < 1e-9, "entry != bar2 open"
    # stop/target consistency
    if t["dir"] == 1:
        assert abs(t["R"] - (t["entry"] - float(b1["Low"]))) < 1e-9
        if t["reason"] == "target":
            assert abs(t["exit"] - (t["entry"] + 10 * t["R"])) < 1e-9
    else:
        assert abs(t["R"] - (float(b1["High"]) - t["entry"])) < 1e-9
        if t["reason"] == "target":
            assert abs(t["exit"] - (t["entry"] - 10 * t["R"])) < 1e-9
print("RECHECK r91: PASS")
