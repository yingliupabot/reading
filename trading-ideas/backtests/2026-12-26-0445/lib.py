"""2026-12-26（claude，0445 PT）沿用 2026-12-25-0445，只改结束日。本轮共用：读 ETF 日线、国库券利率，调 gate.judge()/site_tier()，写 results 和 returns。
数据在 $WORK（不进仓库），见 download_data.sh。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get("WORK", "_work")
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import gate
RF_SOURCE = "hybrid（Ken French 到 2021-11-30 + FRED DTB3/252，GitHub 副本）"


def etf(tickers, start="2004-01-01", end="2026-12-24"):
    """复权收盘、复权开盘（原始开盘 × 复权收盘 ÷ 原始收盘）、原始收盘；日期 = SPY 交易日。"""
    t = sorted(set(tickers) | {"SPY", "QQQ"})
    p = pd.read_parquet(os.path.join(WORK, "data", "sp", "prices.parquet"),
                        columns=["date", "ticker", "open", "close", "adj_close"], filters=[("ticker", "in", t)])
    pv = {k: p.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("open", "close", "adj_close")}
    idx = pv["adj_close"]["SPY"].dropna().loc[start:end].index
    c, o, raw = pv["adj_close"].loc[idx], pv["open"].loc[idx], pv["close"].loc[idx]
    return c, o * c / raw, raw


def rf(idx):
    d = gate.load_rf_daily(os.path.join(WORK, "rf_daily_hybrid.csv"))
    v, filled = gate.rf_for_periods([x.date() for x in idx], d)
    return v, filled


def bench(idx):
    c, _, _ = etf([])
    r = c.pct_change(fill_method=None).reindex(idx).fillna(0.0)
    return r["QQQ"].values, r["SPY"].values


def spread(t):
    for l in open(os.path.join(HERE, "..", "common", "spreads.csv")):
        f = l.split(",")
        if f[0] == t:
            return float(f[1])
    return 20.0


def save(name, tier, idx, strat, extra):
    q, s = bench(idx)
    a = list(idx.strftime("%Y-%m-%d")).index(tier["window"][0]); b = list(idx.strftime("%Y-%m-%d")).index(tier["window"][1]) + 1
    sl = slice(a, b); x = np.asarray(strat)[sl]
    cum = lambda r: float(np.prod(1 + r) - 1)
    bear = (np.cumprod(1 + s) / np.maximum.accumulate(np.cumprod(1 + s)) - 1 <= -0.20)[sl]
    out = {"id": name, "tier": tier, "rf_source": RF_SOURCE, "cum_strategy": cum(x), "cum_qqq": cum(q[sl]), "cum_spy": cum(s[sl]),
           "sharpe_rf0": gate.sharpe(x, 252), "sharpe_rf0_spy": gate.sharpe(s[sl], 252), "sharpe_rf0_qqq": gate.sharpe(q[sl], 252),
           "bear_sharpe": gate.sharpe(x[bear], 252), "bear_sharpe_spy": gate.sharpe(s[sl][bear], 252),
           "maxdd_spy": gate.max_drawdown(s[sl]), "maxdd_qqq": gate.max_drawdown(q[sl]),
           "yearly": {str(k): round(float(v), 4) for k, v in ((1 + pd.Series(x, idx[sl])).groupby(idx[sl].year).prod() - 1).items()}}
    out.update(extra)
    json.dump(out, open(os.path.join(HERE, "results_%s.json" % name), "w"), ensure_ascii=False, indent=1)
    pd.DataFrame({"date": idx[sl].strftime("%Y-%m-%d"), "strategy": np.round(x, 8), "spy": np.round(s[sl], 8), "qqq": np.round(q[sl], 8)}).to_csv(
        os.path.join(HERE, "returns_%s.csv" % name), index=False)
    g = tier; r = g["report_only"]
    print("%-48s %s t %.2f %s late %s | post %s y%.1f | cagr %.3f qqq %.3f dd %.3f SRx %.2f/%.2f hold %.1f n %d | %s" % (
        name, g["grade"], g["t"], g["t_by"], g["t_late"], g["post_t"], g["post_years"], r["cagr"], r["cagr_qqq"], r["max_drawdown"],
        r["sharpe_excess"], r["sharpe_excess_qqq"], g["hold_days"], g["trades"], g["why"]), flush=True)
    return out


def judge_etf(name, w, published, frequency, cost_bps=None, start="2006-01-01", extra=None, cash_like=(), **kw):
    """w：日期 × 标的 的每日收盘后目标权重（已铺满每天）。"""
    c, o, raw = etf(list(w.columns)); idx = c.loc[start:].index; T = list(w.columns)
    w = w.reindex(idx).fillna(0.0); f, filled = rf(idx); q, s = bench(idx)
    out = gate.judge(c.loc[idx, T].values, w.values, q, s, f, [d.date() for d in idx], published, market="美国ETF", frequency=frequency,
                     fixed_names=False, open_=o.loc[idx, T].values, cost_bps=cost_bps, cash_like=cash_like, **kw)
    cb = 5.0 if cost_bps is None else np.asarray(cost_bps, float)
    ro = gate.next_day_returns(c.loc[idx, T].values, w.values, f, o.loc[idx, T].values, cb)
    rc = gate.next_day_returns(c.loc[idx, T].values, w.values, f, None, cb)
    worse = rc if out["t_late"] is not None and out["t_late"] < min(out["t_by"].values()) else ro
    turn = float(np.abs(np.diff(w.values, axis=0)).sum() / (len(idx) / 252))
    e = {"tickers": T, "turnover_per_year_oneway_sum": round(turn, 2), "rf_filled_days": filled, "returns_file_fill": "次日收盘" if worse is rc else "次日开盘"}
    e.update(extra or {})
    return save(name, out, idx, worse, e)
