"""r90 Keel MA-crossover + trailing stop on crypto majors (full history).
See PRE_REGISTER_r90.md. Per-coin state machine, daily closes.
Execution: decisions at execution day e use closes <= e-lag+1 (lag=2 primary:
signal/stop from data through e-1, trade at close e, position held from close e,
returns from day e+1). Sensitivity lag=1.
Costs: 5bps/side on traded notional. Account starts $1.
"""
import json
import sys

import numpy as np
import pandas as pd

PANEL = "panel_keel.csv"
COINS = ["BTC", "ETH", "XRP", "BCH", "LTC", "ADA", "XLM", "NEO", "EOS", "XMR"]
COST = 0.0005
RISK = 0.006          # 0.6% of account at risk per trade (Keel config)
MAX_W = 0.5           # max weight per position
STOP_FRAC = 0.5       # stop distance = 0.5 x annualised 25d price vol
FAST, SLOW = 16, 64
WARMUP = 250


def sharpe(r, annual):
    r = np.asarray(r, dtype=float)
    if len(r) < 2 or np.std(r) == 0:
        return float("nan")
    return float(np.mean(r) / np.std(r) * np.sqrt(annual))


def max_dd(r):
    eq = np.cumprod(1 + np.asarray(r))
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def run(w, lag=2):
    """w: closes frame (crypto calendar). Returns equity curve + trade log."""
    n = len(w)
    closes = {c: w[c].values for c in COINS}
    sma_fast = {c: w[c].rolling(FAST).mean().values for c in COINS}
    sma_slow = {c: w[c].rolling(SLOW).mean().values for c in COINS}
    sig = {}
    for c in COINS:
        s = np.zeros(n, dtype=int)
        ok = (~np.isnan(sma_fast[c])) & (~np.isnan(sma_slow[c]))
        s[ok] = np.where(sma_fast[c][ok] > sma_slow[c][ok], 1, -1)
        sig[c] = s
    # 25d price-change vol, annualised (x sqrt(365))
    dclose = {c: np.concatenate([[0.0], np.diff(w[c].values)]) for c in COINS}
    vol25 = {}
    for c in COINS:
        v = np.full(n, np.nan)
        dc = dclose[c]
        for i in range(24, n):
            v[i] = np.std(dc[i - 24:i + 1], ddof=1) * np.sqrt(365.0)
        vol25[c] = v

    # state per coin
    st = {c: {"pos": 0, "units": 0.0, "best": np.nan, "gap": np.nan,
              "lock_long": False, "lock_short": False} for c in COINS}
    target = np.zeros((n, len(COINS)))   # target units after execution day e
    eq = np.ones(n)                      # equity after close e
    trades = []                          # (day_idx, coin, side, units, price, cost)
    legs = 0

    for e in range(WARMUP, n):
        s = e - lag + 1  # signal index (closes <= s known at execution day e)
        # --- P&L for day e uses target[e-1] (position held during day e) ---
        if e > 0:
            pnl = 0.0
            for j, c in enumerate(COINS):
                pnl += target[e - 1, j] * (closes[c][e] - closes[c][e - 1])
            # costs for trades executing at close e are deducted below, after
            # target[e] is decided; here apply P&L only, costs added after.
            eq[e] = eq[e - 1] + pnl
        # --- decisions for execution day e (info set closes <= s) ---
        cost_e = 0.0
        for j, c in enumerate(COINS):
            S = st[c]
            # 1) trailing stop check on the currently held position (target[e-1])
            if S["pos"] != 0 and not np.isnan(S["best"]):
                if S["pos"] == 1:
                    S["best"] = max(S["best"], closes[c][s])
                    stop_level = S["best"] - S["gap"]
                    if closes[c][s] <= stop_level:
                        # exit long at close e
                        cost_e += COST * abs(S["units"]) * closes[c][e]
                        legs += 1
                        trades.append((e, c, "stop-exit-long", S["units"], closes[c][e]))
                        S["pos"] = 0
                        S["units"] = 0.0
                        S["lock_long"] = True
                else:
                    S["best"] = min(S["best"], closes[c][s])
                    stop_level = S["best"] + S["gap"]
                    if closes[c][s] >= stop_level:
                        cost_e += COST * abs(S["units"]) * closes[c][e]
                        legs += 1
                        trades.append((e, c, "stop-exit-short", S["units"], closes[c][e]))
                        S["pos"] = 0
                        S["units"] = 0.0
                        S["lock_short"] = True
            # 2) cross handling (signal at s vs s-1)
            if s >= 1 and sig[c][s] != 0 and sig[c][s - 1] != 0 and sig[c][s] != sig[c][s - 1]:
                if sig[c][s] == 1:  # bullish cross
                    S["lock_short"] = False
                    if S["pos"] == -1:
                        # flip short -> long (close short leg + open long)
                        cost_e += COST * abs(S["units"]) * closes[c][e]
                        legs += 1
                        trades.append((e, c, "flip-close-short", S["units"], closes[c][e]))
                        S["pos"] = 0
                        S["units"] = 0.0
                        cst = _open_long(S, c, e, s, eq, closes, vol25, trades)
                        cost_e += cst
                        legs += 1
                    elif S["pos"] == 0 and not S["lock_long"]:
                        cst = _open_long(S, c, e, s, eq, closes, vol25, trades)
                        cost_e += cst
                        legs += 1
                else:  # bearish cross
                    S["lock_long"] = False
                    if S["pos"] == 1:
                        cost_e += COST * abs(S["units"]) * closes[c][e]
                        legs += 1
                        trades.append((e, c, "flip-close-long", S["units"], closes[c][e]))
                        S["pos"] = 0
                        S["units"] = 0.0
                        cst = _open_short(S, c, e, s, eq, closes, vol25, trades)
                        cost_e += cst
                        legs += 1
                    elif S["pos"] == 0 and not S["lock_short"]:
                        cst = _open_short(S, c, e, s, eq, closes, vol25, trades)
                        cost_e += cst
                        legs += 1
            target[e, j] = S["units"]
        eq[e] -= cost_e
    # equity curve -> daily returns (return day x uses eq[x]/eq[x-1]-1)
    rets = np.zeros(n)
    rets[1:] = eq[1:] / eq[:-1] - 1
    first_ret = WARMUP + 1
    return {"eq": eq, "rets": rets, "target": target, "trades": trades,
            "legs": legs, "first_ret": first_ret}


def _size(S, c, e, s, eq, closes, vol25):
    """Units for a new trade at execution day e. Returns (units, cost)."""
    gap = STOP_FRAC * vol25[c][s]
    if np.isnan(gap) or gap <= 0:
        return 0.0, 0.0
    acct = eq[e - 1] if e > 0 else 1.0
    units = RISK * acct / gap
    w = units * closes[c][e] / acct
    if w > MAX_W:
        units = MAX_W * acct / closes[c][e]
    return units, COST * abs(units) * closes[c][e]


def _open_long(S, c, e, s, eq, closes, vol25, trades):
    units, cost = _size(S, c, e, s, eq, closes, vol25)
    if units <= 0:
        return 0.0
    S["pos"] = 1
    S["units"] = units
    S["best"] = closes[c][e]
    S["gap"] = STOP_FRAC * vol25[c][s]
    trades.append((e, c, "open-long", units, closes[c][e]))
    return cost


def _open_short(S, c, e, s, eq, closes, vol25, trades):
    units, cost = _size(S, c, e, s, eq, closes, vol25)
    if units <= 0:
        return 0.0
    S["pos"] = -1
    S["units"] = -units
    S["best"] = closes[c][e]
    S["gap"] = STOP_FRAC * vol25[c][s]
    trades.append((e, c, "open-short", -units, closes[c][e]))
    return cost


def spy_series(start, end):
    import yfinance as yf
    s = yf.download("SPY", start=start, end=end, auto_adjust=False, progress=False)["Adj Close"]
    return s["SPY"] if hasattr(s, "columns") else s


def report(res, w, label):
    rets = res["rets"]
    fr = res["first_ret"]
    idx = np.arange(len(w)) >= fr
    print(f"--- {label} ---")
    print(f"return days: {int(idx.sum())} ({w.index[fr].date()} -> {w.index[-1].date()})")
    print(f"legs: {res['legs']}, trades logged: {len(res['trades'])}")
    print(f"final equity: {res['eq'][-1]:.4f} (start 1.0)")
    print("FULL Sharpe:", round(sharpe(rets[idx], 365), 4),
          "cum:", round(float(np.prod(1 + rets[idx]) - 1), 4),
          "MaxDD:", round(max_dd(rets[idx]), 4))
    return idx


def main():
    p = pd.read_csv(PANEL, index_col=0, parse_dates=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "main"

    if mode == "sanity":
        w = p.loc["2024-08-15":"2026-12-01"].dropna().copy()
        for lag in (2, 1):
            res = run(w, lag=lag)
            idx = report(res, w, f"SANITY lag={lag} 2024-08-15->2026-12-01")
        print("published (different universe): Sharpe 1.40, cum +23.2%, MaxDD -4.8%, 119 trades")
        return

    w = p.loc["2018-01-01":"2026-11-30"].dropna().copy()
    results = {}
    for lag in (2, 1):
        res = run(w, lag=lag)
        rets = res["rets"]
        dates = w.index
        fr = res["first_ret"]
        idx = np.arange(len(w)) >= fr
        split = pd.Timestamp("2025-04-08")
        scr = idx & (dates <= split)
        hol = idx & (dates > split)
        spy = spy_series("2018-01-01", "2026-12-01")
        spy_ret = spy.pct_change().dropna()
        spy_dd = spy / spy.cummax() - 1

        def spy_seg(lo, hi):
            r = spy_ret.loc[lo:hi].values
            return {"n_days": len(r), "sharpe": sharpe(r, 252),
                    "cum": float(np.prod(1 + r) - 1) if len(r) else float("nan")}

        def seg(mask):
            r = rets[mask]
            return {"n_days": int(mask.sum()), "sharpe": sharpe(r, 365),
                    "cum": float(np.prod(1 + r) - 1) if len(r) else float("nan")}

        dd_crypto = spy_dd.reindex(dates, method="ffill").values
        bear = idx & (dd_crypto <= -0.20)
        bear_spy_days = spy_dd[spy_dd <= -0.20]
        out = {
            "window": "2018-01-01->2026-11-30", "lag": lag,
            "legs": res["legs"], "n_trades": len(res["trades"]),
            "screen": {**seg(scr), "spy_sharpe": spy_seg("2018-09-08", "2025-04-08")["sharpe"],
                       "gate": max(0.6, spy_seg("2018-09-08", "2025-04-08")["sharpe"] + 0.2)},
            "holdout": {**seg(hol), "spy_sharpe": spy_seg("2025-04-09", "2026-11-30")["sharpe"],
                        "gate": max(0.6, spy_seg("2025-04-09", "2026-11-30")["sharpe"] + 0.2)},
            "full": {**seg(idx), "spy_sharpe": spy_seg("2018-09-08", "2026-11-30")["sharpe"]},
            "bear": {**seg(bear),
                     "spy_sharpe": sharpe(spy_ret.loc[bear_spy_days.index].values, 252)},
            "max_dd": max_dd(rets[idx]),
            "final_eq": float(res["eq"][-1]),
        }
        print(f"=== lag={lag} ===")
        print(json.dumps(out, indent=2))
        print("screen pass:", out["screen"]["sharpe"] >= out["screen"]["gate"],
              "| holdout pass:", out["holdout"]["sharpe"] >= out["holdout"]["gate"],
              "| bear pass:", out["bear"]["sharpe"] >= out["bear"]["spy_sharpe"])
        results[lag] = out
        if lag == 2:
            with open("results_r90.json", "w") as f:
                json.dump(out, f, indent=2, default=str)
            pd.DataFrame({"date": dates, "eq": res["eq"], "ret": rets}).to_csv(
                "strategy_daily_r90.csv", index=False)
            with open("trades_r90.json", "w") as f:
                json.dump([[int(t[0]), t[1], t[2], float(t[3]), float(t[4])]
                           for t in res["trades"]], f)
    print("saved results_r90.json + strategy_daily_r90.csv + trades_r90.json")


if __name__ == "__main__":
    main()
