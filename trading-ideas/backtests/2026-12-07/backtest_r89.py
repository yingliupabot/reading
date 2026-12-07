"""r89 Keel Carver trend-acceleration on crypto majors (full history).
See PRE_REGISTER_r89.md. Signal per Keel's rule page; sizing per Carver vol-targeting
(25% annual target vol per coin, gross leverage cap 2.0); no IDM, no buffer (documented).
Execution lag=2 (same convention as r88): position[d] = weights(forecast[d-2]).
Costs: 5bps/side on sum|dW|. Strategy Sharpe on crypto daily returns (sqrt(365));
SPY benchmark Sharpe on SPY trading days (sqrt(252)).
"""
import json
import sys

import numpy as np
import pandas as pd

PANEL = "panel_keel.csv"
COST = 0.0005
COINS = ["BTC", "ETH", "XRP", "BCH", "LTC", "ADA", "XLM", "NEO", "EOS", "XMR"]
SPEED = 16
TARGET_VOL = 0.25
MAX_LEV = 2.0


def sharpe(r, annual):
    r = np.asarray(r, dtype=float)
    if len(r) < 2 or np.std(r) == 0:
        return float("nan")
    return float(np.mean(r) / np.std(r) * np.sqrt(annual))


def compute_forecast(close):
    """close: Series of daily closes. Returns forecast array (clip +-20)."""
    ewma_fast = close.ewm(span=SPEED, adjust=False).mean()
    ewma_slow = close.ewm(span=64, adjust=False).mean()
    dclose = close.diff()
    vol_pp = dclose.rolling(36).std()  # price-points vol (std of daily price changes)
    trend = (ewma_fast - ewma_slow) / vol_pp
    raw = trend - trend.shift(SPEED)
    # trailing 90d mean |raw|, expanding until 90 available
    scale = raw.abs().rolling(90, min_periods=1).mean()
    fc = (raw / scale * 10.0).clip(-20, 20)
    return fc.values


def run_window(w, warmup=250, lag=2):
    """w: DataFrame of closes (crypto calendar, dropna). Returns dict."""
    n = len(w)
    fc = np.column_stack([compute_forecast(w[c]) for c in COINS])  # n x 10
    rets = w[COINS].pct_change().fillna(0.0).values
    # 36d return vol per coin
    vol = w[COINS].pct_change().rolling(36).std().values  # daily std
    W = np.zeros((n, len(COINS)))
    daily_target = TARGET_VOL / np.sqrt(365.0)
    for d in range(warmup + 1, n):
        f = fc[d - lag]
        s = vol[d - lag]
        wth = np.zeros(len(COINS))
        ok = (~np.isnan(f)) & (~np.isnan(s)) & (s > 0)
        wth[ok] = (f[ok] / 10.0) * (daily_target / s[ok])
        lev = np.abs(wth).sum()
        if lev > MAX_LEV:
            wth = wth * (MAX_LEV / lev)
        W[d] = wth
    gross = (W * rets).sum(axis=1)
    dW = np.abs(np.diff(W, axis=0)).sum(axis=1)
    cost = np.zeros(n)
    cost[1:] = COST * dW
    net = gross - cost
    legs_per_day = (np.abs(np.diff(W, axis=0)) > 1e-12).sum(axis=1)
    first_ret = warmup + 1
    legs = int(legs_per_day[first_ret - 1:].sum())
    switches = int((legs_per_day[first_ret - 1:] > 0).sum())
    return {"net": net, "W": W, "fc": fc, "first_ret": first_ret,
            "legs": legs, "switches": switches, "cost": cost}


def max_dd(r):
    eq = np.cumprod(1 + np.asarray(r))
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def seg(net, mask, annual=365):
    r = net[mask]
    return {"n_days": int(mask.sum()), "sharpe": sharpe(r, annual),
            "cum": float(np.prod(1 + r) - 1) if len(r) else float("nan")}


def spy_series(start, end):
    import yfinance as yf
    s = yf.download("SPY", start=start, end=end, auto_adjust=False, progress=False)["Adj Close"]
    s = s["SPY"] if hasattr(s, "columns") else s
    return s


def main():
    p = pd.read_csv(PANEL, index_col=0, parse_dates=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "main"

    if mode == "sanity":
        w = p.loc["2024-08-15":"2026-12-01"].dropna().copy()
        res = run_window(w)
        net = res["net"]
        idx = np.arange(len(w)) >= res["first_ret"]
        s = seg(net, idx)
        print("SANITY 2024-08-15->2026-12-01 (Keel window, my universe):")
        print(json.dumps(s, indent=2))
        print("MaxDD:", round(max_dd(net[idx]), 4), " legs:", res["legs"], " switches:", res["switches"])
        print("published (different universe): Sharpe 0.75, cum +53.4%, MaxDD -28.7%")
        return

    w = p.loc["2018-01-01":"2026-11-30"].dropna().copy()
    res = run_window(w)
    net = res["net"]
    dates = w.index
    fr = res["first_ret"]
    idx = np.arange(len(w)) >= fr
    split = pd.Timestamp("2025-04-08")
    scr = idx & (dates <= split)
    hol = idx & (dates > split)
    # SPY benchmark over same calendar span
    spy = spy_series("2018-01-01", "2026-12-01")
    spy_ret = spy.pct_change().dropna()
    spy_dd = (spy / spy.cummax() - 1)
    # SPY stats per segment (SPY trading days within segment calendar ranges)
    def spy_seg(lo, hi):
        r = spy_ret.loc[lo:hi].values
        return {"n_days": len(r), "sharpe": sharpe(r, 252),
                "cum": float(np.prod(1 + r) - 1) if len(r) else float("nan")}
    spy_full = spy_seg("2018-09-08", "2026-11-30")
    spy_scr = spy_seg("2018-09-08", "2025-04-08")
    spy_hol = spy_seg("2025-04-09", "2026-11-30")
    # bear: SPY dd <= -20% mapped to crypto calendar (ffill)
    dd_crypto = spy_dd.reindex(dates, method="ffill").values
    bear = idx & (dd_crypto <= -0.20)
    bear_spy_days = spy_dd[spy_dd <= -0.20]
    bear_spy = {"n_days": int(len(bear_spy_days)),
                "sharpe": sharpe(spy_ret.loc[bear_spy_days.index].values, 252)}
    out = {
        "window": "2018-01-01->2026-11-30",
        "split": "screen<=2025-04-08, holdout>=2025-04-09",
        "lag": 2, "speed": SPEED, "coins": COINS,
        "switches": res["switches"], "legs": res["legs"],
        "screen": {**seg(net, scr), "spy_sharpe": spy_scr["sharpe"], "spy_cum": spy_scr["cum"],
                   "gate": max(0.6, spy_scr["sharpe"] + 0.2)},
        "holdout": {**seg(net, hol), "spy_sharpe": spy_hol["sharpe"], "spy_cum": spy_hol["cum"],
                    "gate": max(0.6, spy_hol["sharpe"] + 0.2)},
        "full": {**seg(net, idx), "spy_sharpe": spy_full["sharpe"], "spy_cum": spy_full["cum"]},
        "bear": {**seg(net, bear), "spy_sharpe": bear_spy["sharpe"], "bear_days_spy": bear_spy["n_days"]},
        "max_dd": max_dd(net[idx]),
        "total_cost_drag_pp": round(float(res["cost"][idx].sum()) * 100, 2),
    }
    print(json.dumps(out, indent=2))
    print("screen pass:", out["screen"]["sharpe"] >= out["screen"]["gate"],
          "| holdout pass:", out["holdout"]["sharpe"] >= out["holdout"]["gate"],
          "| bear pass:", out["bear"]["sharpe"] >= out["bear"]["spy_sharpe"])
    with open("results_r89.json", "w") as f:
        json.dump(out, f, indent=2, default=str)
    pd.DataFrame({"date": dates, "net": net,
                  **{f"w_{c}": res["W"][:, j] for j, c in enumerate(COINS)}}).to_csv(
        "strategy_daily_r89.csv", index=False)
    print("saved results_r89.json + strategy_daily_r89.csv")


if __name__ == "__main__":
    main()
