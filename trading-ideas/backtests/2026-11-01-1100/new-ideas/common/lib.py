"""Shared backtest helpers. Conventions fixed in PRE_REGISTER.md:
cost 5bps one-way on traded notional; Sharpe rf=0 (mean/std*sqrt(freq));
baseline = contemporaneous SPY buy-and-hold, same frequency/window/segment.
"""
import pandas as pd, numpy as np, json, os

BASE = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-01-daily-digging-1100/new-ideas")

def load():
    d = pd.read_csv(BASE + "/common/prices_daily.csv", index_col=0, parse_dates=True)
    me = pd.read_csv(BASE + "/common/prices_monthend.csv", index_col=0, parse_dates=True)
    return d, me

def sharpe(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def maxdd(r):
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return None
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())

def segment_report(name, strat, spy, freq, bear_mask, split_idx):
    """strat, spy: same-index return Series. split_idx: first holdout position.
    bear_mask: boolean Series aligned with strat (True = bear period)."""
    strat, spy = strat.align(spy, join="inner")
    bear_mask = bear_mask.reindex(strat.index).fillna(False).astype(bool)
    def block(s, b):
        s = s.dropna(); b = b.reindex(s.index)
        sh = sharpe(s, freq)
        bsh = sharpe(b, freq)
        gate = None if bsh is None else max(0.6, bsh + 0.5)
        return {
            "n": int(len(s)), "strategy_cumret_pct": round(cumret(s) * 100, 2),
            "spy_cumret_pct": round(cumret(b) * 100, 2),
            "strategy_sharpe": None if sh is None else round(sh, 3),
            "spy_sharpe": None if bsh is None else round(bsh, 3),
            "gate": None if gate is None else round(gate, 3),
            "pass": bool(sh is not None and gate is not None and sh >= gate),
            "strategy_maxdd_pct": None if maxdd(s) is None else round(maxdd(s) * 100, 2),
            "spy_maxdd_pct": None if maxdd(b) is None else round(maxdd(b) * 100, 2),
        }
    sel = slice(0, split_idx); hol = slice(split_idx, None)
    full = block(strat, spy)
    s = block(strat.iloc[sel], spy.iloc[sel])
    h = block(strat.iloc[hol], spy.iloc[hol])
    b = block(strat[bear_mask], spy[bear_mask])
    nb = block(strat[~bear_mask], spy[~bear_mask])
    # bear gate is different: strat bear sharpe >= spy bear sharpe (no +0.5, no 0.6 floor)
    b["pass"] = bool(b["strategy_sharpe"] is not None and b["spy_sharpe"] is not None
                      and b["strategy_sharpe"] >= b["spy_sharpe"])
    b["gate"] = b["spy_sharpe"]
    return {"full": full, "selection": s, "holdout": h, "bear": b, "nonbear": nb}

def monthly_weights_sim(target_w, rets):
    """target_w: DataFrame (holding months x assets) of target weights decided
    at prior month-end. rets: DataFrame of monthly returns, same index/cols.
    Returns (net_ret Series, legs int, n_rebalances int). Cost = 0.0005*turnover
    where turnover = sum|target - drifted_prev_weights|."""
    net = []; legs = 0; prev_w = None
    for m in target_w.index:
        w = target_w.loc[m]
        if prev_w is None:
            cost = 0.0005 * 1.0
            legs += int((w != 0).sum())
        else:
            # drift previous weights by last month's returns
            r_prev = rets.loc[m_prev]
            gross = float((prev_w * (1 + r_prev)).sum())
            drifted = prev_w * (1 + r_prev) / gross
            drifted = drifted.fillna(0)
            cost = 0.0005 * float((w - drifted).abs().sum())
            legs += int(((w - drifted).abs() > 1e-12).sum())
        gross_ret = float((w * rets.loc[m]).sum())
        net.append(gross_ret - cost)
        prev_w = w.copy(); m_prev = m
    return pd.Series(net, index=target_w.index), legs, len(target_w)
