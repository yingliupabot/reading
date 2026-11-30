"""共用：读价格、SPY、窗口/分段、绩效统计。口径见 PRE_REGISTER.md。"""
import json, re
import numpy as np, pandas as pd

START, END = "2015-01-02", "2026-11-25"
COST = 0.0005

def load_prices(d):
    p = pd.read_parquet(f"{d}/sp/prices.parquet", columns=["date", "ticker", "adj_close"])
    p = p[(p.date >= "2014-06-01")]
    px = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    ret = px.pct_change(fill_method=None)
    return px, ret

def window(ret):
    r = ret.loc[START:END]
    return r.index

def segments(idx, spy):
    n = len(idx); cut = int(round(n * 0.8))
    screen, hold = idx[:cut], idx[cut:]
    lvl = (1 + spy.loc[idx].fillna(0)).cumprod()
    bear = pd.Series(False, index=idx)
    peak_i = 0; i = 0; vals = lvl.values
    # 找出所有 回撤>=20% 的段：前高 -> 谷底
    eps = []
    run_peak = vals[0]; run_peak_i = 0; in_dd = False; trough_i = None; trough = None
    for i, v in enumerate(vals):
        if v >= run_peak:
            if in_dd and trough / run_peak - 1 <= -0.20:
                eps.append((run_peak_i, trough_i))
            run_peak, run_peak_i, in_dd, trough, trough_i = v, i, False, None, None
        else:
            in_dd = True
            if trough is None or v < trough:
                trough, trough_i = v, i
    if in_dd and trough / run_peak - 1 <= -0.20:
        eps.append((run_peak_i, trough_i))
    for a, b in eps:
        bear.iloc[a + 1:b + 1] = True   # 收益日：前高次日 -> 谷底当天
    return screen, hold, bear, [(str(idx[a].date()), str(idx[b].date())) for a, b in eps]

def sharpe(r):
    r = pd.Series(r).dropna()
    s = r.std()
    return float(r.mean() / s * np.sqrt(252)) if s > 0 else float("nan")

def maxdd(r):
    lvl = (1 + r.fillna(0)).cumprod()
    return float((lvl / lvl.cummax() - 1).min())

def cum(r):
    return float((1 + r.fillna(0)).prod() - 1)

def report(strat, spy, idx, trades, extra=None):
    screen, hold, bear, eps = segments(idx, spy)
    s, b = strat.loc[idx].fillna(0), spy.loc[idx].fillna(0)
    out = {
        "sample": f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}",
        "sharpe": round(sharpe(s), 3), "baseline_sharpe": round(sharpe(b), 3),
        "strategy": f"{cum(s)*100:+.2f}%", "baseline": f"{cum(b)*100:+.2f}%",
        "excess_pp": round((cum(s) - cum(b)) * 100, 2),
        "max_dd": f"{maxdd(s)*100:.2f}%", "trades": int(trades),
    }
    seg = {}
    for name, ix in [("screen", screen), ("holdout", hold)]:
        ss, bb = sharpe(s.loc[ix]), sharpe(b.loc[ix])
        seg[name] = {"from": str(ix[0].date()), "to": str(ix[-1].date()), "sharpe": round(ss, 3),
                     "spy": round(bb, 3), "gate": round(max(0.6, bb + 0.5), 3), "pass": bool(ss >= max(0.6, bb + 0.5))}
    bi = bear[bear].index; nbi = bear[~bear].index
    seg["bear"] = {"episodes": eps, "sharpe": round(sharpe(s.loc[bi]), 3), "spy": round(sharpe(b.loc[bi]), 3),
                   "pass": bool(sharpe(s.loc[bi]) >= sharpe(b.loc[bi]))}
    seg["non_bear"] = {"sharpe": round(sharpe(s.loc[nbi]), 3), "spy": round(sharpe(b.loc[nbi]), 3)}
    seg["invested_days_pct"] = round(float((strat.loc[idx].abs() > 0).mean() * 100), 1) if extra is None else extra
    return out, seg

def clean(o):
    """NaN -> None，保证 results.json 是合法 JSON"""
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, float) and o != o: return None
    return o
