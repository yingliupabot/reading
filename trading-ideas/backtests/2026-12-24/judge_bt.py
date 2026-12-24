"""Harness for tier gate v2026-12-23. judge() wrapper: Yahoo adj OHLC, RF, costs from spreads.csv.
Weights: DataFrame indexed by decision date (close), columns tickers, target weights after close.
Daily grid = SPY trading days from window start; weights forward-filled on that grid
(decision only on rebalance dates; judge lags execution to next day open/close).
Cost: swing 5bps floor; spreads.csv value if larger; 20bps if ticker not in table (AGENT.md).
Short-line candidates must pass explicit cost_bps per ticker (ib_cost_bps) via run(..., cost_override).
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate, yahoo_fetch
WORK = os.path.join(HERE, "_work"); os.makedirs(WORK, exist_ok=True)
END = "2026-12-24"  # exclusive; last close 2026-12-23

SPREADS = {}
for line in open(os.path.join(HERE, "spreads.csv")):
    p = line.strip().split(",")
    if len(p) >= 2 and p[0] not in ("ETF",) and not line.startswith("#"):
        try: SPREADS[p[0]] = float(p[1])
        except ValueError: pass

def cost_for(tickers):
    return [max(5.0, SPREADS.get(t, 20.0)) for t in tickers]

_rf = None
def rf_series(index):
    global _rf
    if _rf is None:
        cache = os.path.join(WORK, "ff_rf_daily.csv")
        d, src = gate.load_rf_daily_with_source(cache if os.path.exists(cache) else None)
        s = pd.Series(d); s.index = pd.to_datetime(s.index)
        _rf = (s.sort_index(), src, max(d))
        print("rf source", src, "last", max(d))
    s, src, last = _rf
    filled = int(sum(1 for d in index if d.date() > last))
    return s.reindex(index, method="ffill").fillna(0.0), src, filled

def ohlc(tickers, start="2005-06-01"):
    closes, opens = {}, {}
    for t in tickers:
        df = yahoo_fetch.fetch(t, start=start)
        df = df[df.index < END]
        closes[t], opens[t] = df["Close"], df["Open"]
    return pd.DataFrame(closes), pd.DataFrame(opens)

def run(name, weights, published, market="美国ETF", frequency="月频", fixed_names=False,
        ours=False, todays_list=None, cash_like_tickers=(), cost_override=None,
        window_start="2006-01-01", extra=None):
    """weights: DataFrame decision-date x ticker. Returns judge dict + report extras, writes results_<name>.json"""
    tickers = list(weights.columns)
    all_t = list(dict.fromkeys(tickers + ["QQQ", "SPY"]))
    close, open_ = ohlc(all_t)
    idx = close["SPY"].dropna().index
    idx = idx[(idx >= window_start) & (idx < END)]
    close, open_ = close.reindex(idx), open_.reindex(idx)
    w = weights.reindex(idx, method="ffill").fillna(0.0)
    # before first decision: zero weights (judge trims to first nonzero +2)
    first = weights.index.min()
    w.loc[w.index < first] = 0.0
    rf, rf_src, rf_filled = rf_series(idx)
    qqq = close["QQQ"].pct_change().fillna(0.0).values
    spy = close["SPY"].pct_change().fillna(0.0).values
    costs = cost_override if cost_override is not None else cost_for(tickers)
    cash_like = tuple(tickers.index(t) for t in cash_like_tickers)
    out = gate.judge(close[tickers].values, w.values, qqq, spy, rf.values,
                     [d.date() for d in idx], published, market=market, frequency=frequency,
                     fixed_names=fixed_names, open_=open_[tickers].values,
                     cash_like=cash_like, cost_bps=costs, ours=ours, todays_list=todays_list)
    # report extras: cumulative vs QQQ/SPY over judge window, turnover
    a = idx.get_loc(pd.Timestamp(out["window"][0])); b = idx.get_loc(pd.Timestamp(out["window"][1]))
    dw = w.diff().abs().sum(axis=1)
    years = (b - a + 1) / 252.0
    res = {"id": name, "tier": out, "rf_source": rf_src, "rf_filled_days": rf_filled,
           "tickers": tickers, "cost_bps": costs,
           "turnover_per_year_oneway": round(float(dw.iloc[a:b+1].sum() / years), 3),
           "cum_qqq": round(float(close["QQQ"].iloc[b] / close["QQQ"].iloc[a] - 1), 4),
           "cum_spy": round(float(close["SPY"].iloc[b] / close["SPY"].iloc[a] - 1), 4)}
    if extra: res.update(extra)
    with open(os.path.join(HERE, f"results_{name}.json"), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(name, out["grade"], "t=", out["t"], "post_t=", out["post_t"], "trades=", out["trades"],
          "hold=", out["hold_days"], "use=", out["use"], "|", out["why"])
    return res

def month_ends(idx):
    s = pd.Series(idx, index=idx)
    return s.groupby([idx.year, idx.month]).last().values

def weights_monthly(idx, decide):
    """decide(month_end_date) -> dict ticker->weight or None(keep). Returns weights df on month-ends."""
    rows = {}
    for d in month_ends(idx):
        r = decide(pd.Timestamp(d))
        if r is not None: rows[pd.Timestamp(d)] = r
    return pd.DataFrame(rows).T.fillna(0.0)
