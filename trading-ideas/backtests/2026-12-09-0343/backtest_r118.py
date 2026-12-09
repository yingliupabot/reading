"""r118 Night Shift (cpavlov): overnight cross-sectional momentum, long only.
See PRE_REGISTER_r118.md. Monthly basket (top 10% by trailing 63d mean overnight
return among names with 63d median dollar volume > $25M), MOC in / MOO out,
QQQ 200d MA regime gate, 15% vol target (21d), exposure capped at 2x.
Costs 5bps/side. Gate via shared gate.py (2026-12-08); v2026-12-09 ref only."""
import json, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_backtest import run_gate, write_results, WORK, ROUND
import gate as gate_v1

RUN_DIR = os.path.normpath(os.path.join(os.path.dirname(ROUND), "..", "..", "2026-12-09-daily-digging"))
COST = 0.0005

def main(cost_bps=COST, tag=""):
    z = np.load(os.path.join(WORK, "universe_r118.npz"), allow_pickle=True)
    tickers = [str(t) for t in z["tickers"]]
    dates = pd.DatetimeIndex(z["dates"])
    n_t, n_d = z["adjclose"].shape
    adjclose = z["adjclose"].astype(np.float64)
    adjopen = z["open"].astype(np.float64) * np.where(
        z["close"].astype(np.float64) > 0,
        z["adjclose"].astype(np.float64) / np.where(z["close"].astype(np.float64) > 0,
                                                    z["close"].astype(np.float64), np.nan),
        np.nan)
    volume = z["volume"].astype(np.float64)
    # overnight return r_on[t] = adjopen[t]/adjclose[t-1] - 1
    r_on = np.full_like(adjclose, np.nan)
    r_on[:, 1:] = adjopen[:, 1:] / adjclose[:, :-1] - 1.0
    # dollar volume + trailing 63d median; trailing 63d mean overnight return
    dv = adjclose * volume
    dv_df = pd.DataFrame(dv.T, index=dates)
    ron_df = pd.DataFrame(r_on.T, index=dates)
    med63 = dv_df.rolling(63, min_periods=63).median().values.T
    sig63 = ron_df.rolling(63, min_periods=63).mean().values.T
    # month-ends (last trading day of each calendar month)
    is_me = np.array([dates[i].month != dates[i + 1].month if i + 1 < n_d else True
                      for i in range(n_d)])
    me_idx = np.where(is_me)[0]
    # QQQ regime gate (Adj Close from panel)
    q = pd.read_csv(os.path.join(WORK, "panel_qqq_spy_2006.csv"), index_col=0, parse_dates=True)
    qqq = q["QQQ"].reindex(dates).values.astype(float)
    spy = q["SPY"].reindex(dates).values.astype(float)
    assert not np.isnan(qqq).any() and not np.isnan(spy).any()
    ma200 = pd.Series(qqq).rolling(200, min_periods=200).mean().values
    # basket per month-end: map month-end index -> basket (top 10% by signal)
    sel = {}
    basket_log = []
    for j in me_idx:
        liquid = (~np.isnan(sig63[:, j])) & (med63[:, j] > 25e6)
        L = int(liquid.sum())
        if L == 0:
            continue
        k = max(1, int(0.10 * L))
        s = sig63[:, j]
        idx = np.where(liquid)[0]
        top = idx[np.argsort(-s[idx])[:k]]
        sel[int(j)] = top
        basket_log.append({"month_end": str(dates[j].date()), "liquid": L,
                           "basket_n": int(k),
                           "basket": [tickers[i] for i in top]})
    # basket return per day: basket for return date t is the one selected at the
    # latest month-end STRICTLY before t (selected at close, first traded that night)
    basket_ret = np.full(n_d, np.nan)
    me_sorted = sorted(sel.keys())
    p = 0
    cur = None
    for t in range(n_d):
        while p < len(me_sorted) and me_sorted[p] < t:
            cur = sel[me_sorted[p]]
            p += 1
        if cur is None:
            continue
        vals = r_on[cur, t]
        vals = vals[~np.isnan(vals)]
        if len(vals):
            basket_ret[t] = float(vals.mean())
    # first return date: first month-end with a basket, +1
    first_ret = min(sel.keys()) + 1
    print("first month-end with basket:", dates[first_ret - 1].date(), "| first return date:", dates[first_ret].date())
    u = basket_ret.copy()  # unlevered basket return series
    # exposure from trailing 21d vol of u (through t-1), gate from prior close
    strat = np.zeros(n_d)
    exposure = np.zeros(n_d)
    for t in range(first_ret, n_d):
        gate_on = (not np.isnan(ma200[t - 1])) and (qqq[t - 1] > ma200[t - 1])
        if not gate_on or np.isnan(u[t]):
            exposure[t] = 0.0
            strat[t] = 0.0
            continue
        hist = u[max(first_ret, t - 21):t]
        hist = hist[~np.isnan(hist)]
        if len(hist) >= 5:
            sd = float(hist.std(ddof=1))
            ex = 0.15 / (sd * np.sqrt(252)) if sd > 0 else 1.0
        else:
            ex = 1.0
        ex = float(min(max(ex, 0.0), 2.0))
        exposure[t] = ex
        strat[t] = ex * u[t] - cost_bps * ex * (2.0 + u[t])
    # return series = first_ret .. end
    s = strat[first_ret:]
    dts = [d.date() for d in dates[first_ret:]]
    spy_ret = spy[first_ret:] / spy[first_ret - 1:-1] - 1.0
    assert len(s) == len(spy_ret) == len(dts), (len(s), len(spy_ret), len(dts))
    n = len(s)
    split = int(0.8 * n)
    print("N=%d split=%d date=%s" % (n, split, dts[split]))
    peak = pd.Series(spy).cummax().values
    dd = spy / peak - 1.0
    bear_full = (dd <= -0.20)
    bear = bear_full[first_ret:]
    print("bear days in window:", int(bear.sum()))
    print("basket size: mean %.1f min %d max %d | liquid mean %.0f" % (
        np.mean([b["basket_n"] for b in basket_log]),
        min(b["basket_n"] for b in basket_log), max(b["basket_n"] for b in basket_log),
        np.mean([b["liquid"] for b in basket_log])))
    print("gate-on days: %d/%d (%.1f%%) | mean exposure (on): %.2f | exposure==2x share: %.1f%%" % (
        int((exposure[first_ret:] > 0).sum()), n,
        100 * (exposure[first_ret:] > 0).mean(),
        float(exposure[first_ret:][exposure[first_ret:] > 0].mean()),
        100 * (exposure[first_ret:] >= 2.0).mean()))
    out = run_gate(s, spy_ret, dts, split, bear_mask=bear, periods_per_year=252)
    out["strategy"] = "r118 Night Shift (cpavlov) — proxy universe S&P500+Nasdaq100"
    out["published"] = {"window": "2005->2026", "cagr": 0.315, "sharpe": 1.82,
                        "sharpe_5bps": 0.95, "sharpe_oos_2020_2026": 1.50,
                        "max_dd": -0.18, "cost_paper": "2bps/side",
                        "note": "author numbers at 2bps/side on retail-attention universe; this run: 5bps/side, proxy universe"}
    out["basket"] = {"months": len(basket_log),
                     "mean_basket_n": float(np.mean([b["basket_n"] for b in basket_log])),
                     "mean_liquid": float(np.mean([b["liquid"] for b in basket_log])),
                     "gate_on_share": float((exposure[first_ret:] > 0).mean()),
                     "mean_exposure_on": float(exposure[first_ret:][exposure[first_ret:] > 0].mean())}
    out["trades"] = {"nights": int((exposure[first_ret:] > 0).sum())}
    # v2026-12-09 reference
    import importlib.util
    spec = importlib.util.spec_from_file_location("gate_v2", os.path.join(RUN_DIR, "gate.py"))
    gv2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gv2)
    rf_daily = gate_v1.load_rf_daily(os.path.join(WORK, "ff_rf_daily.csv"))
    rf_p, filled = gate_v1.rf_for_periods(dts, rf_daily)
    ref = gv2.evaluate(np.asarray(s, float), np.asarray(spy_ret, float), rf_p,
                       split, periods_per_year=252, bear_mask=bear, rf_filled=filled,
                       n_eff=450)
    out["gate_v2026_12_09_reference"] = {
        "tier": ref["tier"], "reason": ref["reason"],
        "win_threshold": ref["win_threshold"],
        "holdout_t_gate": ref["holdout"]["t_gate"], "holdout_sharpe": ref["segments"]["holdout"]["sharpe"],
        "note": "reference only; this round judges under the 2026-12-08 gate"}
    write_results("results_r118%s.json" % tag, out)
    np.save(os.path.join(WORK, "strat_r118%s.npy" % tag), s)
    np.save(os.path.join(WORK, "spy_r118%s.npy" % tag), spy_ret)
    with open(os.path.join(WORK, "dates_r118%s.json" % tag), "w") as f:
        json.dump([str(d) for d in dts], f)
    with open(os.path.join(WORK, "basket_log_r118%s.json" % tag), "w") as f:
        json.dump(basket_log, f, indent=1)
    return out

if __name__ == "__main__":
    out = main()
    # 10bps cost sensitivity (report only)
    out10 = main(cost_bps=0.0010, tag="_10bps")
    print("10bps sensitivity tier:", out10["tier"], "|", out10["reason"],
          "| t_gate %.2f holdout alpha %.2f%%" % (out10["full"]["t_gate"],
                                                   out10["holdout"]["alpha_annual"] * 100))
