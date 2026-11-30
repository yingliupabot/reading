#!/usr/bin/env python3
"""r5-pca-residual-reversal: Avellaneda & Lee (2010) style PCA residual reversal,
simplified to a fixed large-cap universe, daily, 1-day hold.

Main spec (see notes.md for disclosures):
- Universe: fixed large caps listed continuously since 2010 (chosen at 2026 point
  in time -> survivorship bias disclosed; a FAIL here is conservative, a WIN
  would require a point-in-time universe re-check before acceptance).
- Each trading day t: trailing 60 trading days of daily simple returns.
  SVD/PCA on demeaned returns (stocks x days). K principal components.
  Fitted returns = projection onto top-K PCs; residual = actual - fitted.
- Score_i = cumulative 60d residual_i / (std of daily residual_i * sqrt(60)).
- At close t: long 5 lowest scores, short 5 highest scores, equal weight,
  dollar-neutral (long leg 50%, short leg 50%). Hold for day t+1.
- Cost: 5 bps one-way on sum |weight change| vs previous day's weights
  (drift ignored; disclosed approximation, second-order for a daily strategy).
- Baseline: SPY buy-and-hold over the same trading window, no cost.
- Sharpe: rf=0, daily mean/std * sqrt(252). Max DD from equity curve (start 1).

Variants: K=3, K=10; sector-neutral (per sector long 1 lowest / short 1 highest).
Subsamples are computed from the daily strategy return series (costs included).
"""
import json, os, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
COST = 0.0005
WINDOW = 60

# ticker -> GICS-ish sector (manual, for the sector-neutral variant only)
UNIVERSE = {
    # Technology
    "AAPL": "tech", "MSFT": "tech", "NVDA": "tech", "CSCO": "tech",
    "ORCL": "tech", "ADBE": "tech", "CRM": "tech", "INTC": "tech",
    # Communication
    "GOOG": "comm", "NFLX": "comm", "DIS": "comm", "CMCSA": "comm",
    # Health care
    "JNJ": "health", "UNH": "health", "PFE": "health", "MRK": "health",
    "ABT": "health", "AMGN": "health", "LLY": "health",
    # Financials
    "JPM": "fin", "BAC": "fin", "WFC": "fin", "GS": "fin",
    "MS": "fin", "AXP": "fin",
    # Energy
    "XOM": "energy", "CVX": "energy", "COP": "energy", "SLB": "energy",
    # Staples
    "WMT": "staples", "COST": "staples", "PG": "staples", "KO": "staples",
    "PEP": "staples",
    # Discretionary
    "HD": "disc", "AMZN": "disc", "MCD": "disc", "NKE": "disc",
    "LOW": "disc", "SBUX": "disc",
    # Industrials
    "CAT": "indust", "HON": "indust", "UNP": "indust", "BA": "indust",
    "LMT": "indust",
}

def load_prices():
    import yfinance as yf
    tickers = list(UNIVERSE) + ["SPY"]
    df = yf.download(tickers, start="2010-01-01", end="2026-10-31",
                     auto_adjust=True, progress=False, threads=True)
    close = df["Close"] if "Close" in df else df
    close = close.dropna(how="all")
    # keep only stocks present from early 2010 (first 20 trading days) with
    # <2% missing over the whole sample
    keep = []
    for t in UNIVERSE:
        s = close[t]
        if s.iloc[:20].isna().sum() == 0 and s.isna().mean() < 0.02:
            keep.append(t)
    close = close[keep + ["SPY"]].ffill().dropna()
    close.to_csv(os.path.join(HERE, "prices.csv"))
    return close, keep

def run_strategy(rets, scores_dates, scores, keep, mode, K):
    """rets: DataFrame of daily returns (index=dates, cols=stocks+SPY).
    scores: array (n_signal_days, n_stocks) aligned to scores_dates (the day
    whose close generates the trade, executed for the NEXT trading day).
    Returns daily strategy returns indexed by holding dates."""
    dates = rets.index
    date_to_pos = {d: i for i, d in enumerate(dates)}
    strat_rets, trade_dates, prev_w = [], [], None
    leg_openings = 0
    prev_side = {}
    for si, d in enumerate(scores_dates):
        pos = date_to_pos.get(d)
        if pos is None or pos + 1 >= len(dates):
            continue
        sc = scores[si]
        order = np.argsort(sc)  # ascending: most negative first
        w = np.zeros(len(keep))
        if mode == "main":
            longs = order[:5]; shorts = order[-5:]
            w[longs] = 0.5 / 5; w[shorts] = -0.5 / 5
            side = {keep[i]: (1 if w[i] > 0 else -1) for i in list(longs) + list(shorts)}
        elif mode == "sector":
            sectors = {}
            for i, t in enumerate(keep):
                sectors.setdefault(UNIVERSE[t], []).append(i)
            longs, shorts = [], []
            for sec, idxs in sectors.items():
                idxs_sorted = sorted(idxs, key=lambda i: sc[i])
                if len(idxs_sorted) >= 2:
                    longs.append(idxs_sorted[0]); shorts.append(idxs_sorted[-1])
            n = len(longs)
            w[longs] = 0.5 / n; w[shorts] = -0.5 / n
            side = {keep[i]: (1 if w[i] > 0 else -1) for i in longs + shorts}
        else:
            raise ValueError(mode)
        for t, s in side.items():
            if prev_side.get(t) != s:
                leg_openings += 1
        prev_side = side
        if prev_w is None:
            cost = COST * np.abs(w).sum()  # initial entry, one-way
        else:
            cost = COST * np.abs(w - prev_w).sum()
        prev_w = w
        r_next = rets.iloc[pos + 1][keep].values
        strat_rets.append(float(np.dot(w, r_next) - cost))
        trade_dates.append(dates[pos + 1])
    return pd.Series(strat_rets, index=trade_dates), leg_openings

def stats(s, baseline):
    eq = (1 + s).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    sharpe = float(s.mean() / s.std(ddof=1) * np.sqrt(252)) if s.std(ddof=1) > 0 else float("nan")
    b_eq = (1 + baseline).cumprod()
    b_dd = (b_eq / b_eq.cummax() - 1).min()
    b_sharpe = float(baseline.mean() / baseline.std(ddof=1) * np.sqrt(252))
    return {
        "sample": f"{s.index[0].date()}->{s.index[-1].date()}",
        "n_days": int(len(s)),
        "strategy_cum_pct": round(float((eq.iloc[-1] - 1) * 100), 2),
        "baseline_cum_pct": round(float((b_eq.iloc[-1] - 1) * 100), 2),
        "excess_pp": round(float((eq.iloc[-1] - b_eq.iloc[-1]) * 100), 2),
        "strategy_sharpe": round(sharpe, 3),
        "baseline_sharpe": round(b_sharpe, 3),
        "strategy_maxdd_pct": round(float(dd * 100), 2),
        "baseline_maxdd_pct": round(float(b_dd * 100), 2),
    }

def main():
    prices_path = os.path.join(HERE, "prices.csv")
    if os.path.exists(prices_path):
        close = pd.read_csv(prices_path, index_col=0, parse_dates=True)
        keep = [t for t in UNIVERSE if t in close.columns]
    else:
        close, keep = load_prices()
    print(f"universe kept: {len(keep)} stocks: {keep}")
    print(f"prices: {close.index[0].date()} -> {close.index[-1].date()}, rows={len(close)}")
    rets = close.pct_change().dropna()
    stock_rets = rets[keep].values  # (T, N)
    dates = rets.index
    results = {}
    for K in (5, 3, 10):
        # rolling PCA scores
        sig_dates, sig_scores = [], []
        for t in range(WINDOW, len(dates) - 1):
            win = stock_rets[t - WINDOW:t]  # (60, N), days t-60..t-1
            X = win - win.mean(axis=0, keepdims=True)
            # SVD of (days x stocks); right singular vectors = loadings
            try:
                _, _, Vt = np.linalg.svd(X, full_matrices=False)
            except np.linalg.LinAlgError:
                continue
            Vk = Vt[:K].T  # (N, K)
            fitted = X @ Vk @ Vk.T
            resid = X - fitted
            cum = resid.sum(axis=0)
            sd = resid.std(axis=0, ddof=1)
            sd = np.where(sd > 0, sd, np.nan)
            score = cum / (sd * np.sqrt(WINDOW))
            sig_dates.append(dates[t])
            sig_scores.append(score)
        sig_scores = np.array(sig_scores)
        np.save(os.path.join(HERE, f"scores_K{K}.npy"), sig_scores)
        for mode in ("main", "sector"):
            if mode == "sector" and K != 5:
                continue
            s, openings = run_strategy(rets, sig_dates, sig_scores, keep, mode, K)
            base = rets.loc[s.index, "SPY"]
            key = f"K{K}_{mode}"
            st = stats(s, base)
            st["leg_openings"] = int(openings)
            st["rebalance_days"] = int(len(s))
            results[key] = st
            print(key, json.dumps(st, ensure_ascii=False))
            # subsamples from the main series only
            if key == "K5_main":
                for label, mask in [
                    ("2010-2015", (s.index < "2016-01-01")),
                    ("2016-2026", (s.index >= "2016-01-01")),
                    ("recent10y", (s.index >= "2016-10-31")),
                ]:
                    sub = s[mask]; bsub = base[mask]
                    results[f"K5_main_{label}"] = stats(sub, bsub)
                    print(f"K5_main_{label}", json.dumps(results[f"K5_main_{label}"], ensure_ascii=False))
                s.to_csv(os.path.join(HERE, "strategy_daily.csv"))
                base.to_csv(os.path.join(HERE, "baseline_daily.csv"))
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump({"universe": keep, "sectors": {t: UNIVERSE[t] for t in keep},
                   "results": results}, f, indent=2, ensure_ascii=False)
    print("done")

if __name__ == "__main__":
    main()
