"""2026-12-16（claude，0445 PT）原样沿用 2026-12-15-0445 版（本行为唯一改动）。"""
"""2026-12-15（claude，0445 PT）原样沿用 2026-12-14-0445 版。
2026-12-14（claude，0445 PT）原样沿用 2026-12-13-0445/xs_engine.py。"""
"""2026-12-13（claude，0445 PT）原样沿用 2026-12-12-1245/xs_engine.py。
2026-12-12（claude，1245 PT）原样沿用 2026-12-11/xs_engine.py。
2026-12-11（claude）沿用 2026-12-10/xs_engine.py，只把价格读到 2026-12-10。
原说明 2026-12-10（claude）S&P 500 时点成分截面组合的共用引擎：读面板、按调仓日组腿、算日收益/换手/空头名义。

腿的做法（与 2026-12-09-0445/backtest_r123.py 同一口径）：调仓日收盘等权建仓，持有期内买入持有漂移、
不再平衡；价格中断（退市/并购）后收益记 0。多空零成本组合：每期两腿各从 1 单位起步，
日 pnl = ΔL − ΔS（相对期初本金 1）。只做多：日收益 = V_t / V_{t-1} − 1。
换手：每条腿 Σ|新权重 − 漂移后旧权重|（相对腿市值），首次建仓算 1。
"""
import os
import numpy as np
import pandas as pd
import lib

LOAD_FROM = "2000-06-01"


def load_panel(end="2026-12-10"):
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
    p = p[(p.date >= LOAD_FROM) & (p.date <= end)]
    C = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    C = C.loc[C["SPY"].dropna().index]
    mem = pd.read_parquet(os.path.join(lib.WORK, "data", "sp", "membership_intervals.parquet"))
    return C, mem


def members_at(mem, date, columns):
    m = mem[(mem.start <= date) & (mem.end.isna() | (mem.end > date))].ticker
    cols = set(columns)
    return [t for t in m if t in cols and t != "SPY"]


def period_end_positions(idx, freq):
    """每月（M）或每周（W）最后一个交易日的位置。"""
    mask = lib.month_end_mask(idx) if freq == "M" else lib.week_end_mask(idx)
    return np.where(np.asarray(mask))[0]


def run_portfolio(C, reb_pos, pick, long_only):
    """reb_pos：调仓日位置（升序）；pick(d) -> (longs, shorts)（shorts 在 long_only 时忽略）。
    返回 dict：gross（日毛收益 Series）、turn（日换手）、short_on（日空头名义）、entries、sizes。"""
    idx = C.index
    R = C.pct_change(fill_method=None)
    Rv = R.values
    col = {t: i for i, t in enumerate(C.columns)}
    gross = np.zeros(len(idx)); turn = np.zeros(len(idx)); short_on = np.zeros(len(idx))
    prev = {"L": None, "S": None}
    entries, sizes = 0, []
    for k, d in enumerate(reb_pos):
        nxt = reb_pos[k + 1] if k + 1 < len(reb_pos) else None
        if nxt is None:
            break
        longs, shorts = pick(d)
        if longs is None:
            prev = {"L": None, "S": None}
            continue
        legs = {"L": longs} if long_only else {"L": longs, "S": shorts}
        paths = {}
        for leg, names in legs.items():
            ci = [col[t] for t in names]
            r = np.nan_to_num(Rv[d + 1:nxt + 1][:, ci], nan=0.0)
            g = np.cumprod(1 + r, axis=0)
            V = np.concatenate([[1.0], g.mean(axis=1)])
            paths[leg] = V
            # 换手：新等权 vs 上期漂移后权重
            new_w = pd.Series(1.0 / len(names), index=names)
            old = prev[leg]
            if old is None:
                turn[d] += 1.0
            else:
                turn[d] += float(new_w.sub(old, fill_value=0.0).abs().sum())
            entries += len(set(names) - (set(old.index) if old is not None else set()))
            end_w = g[-1] / g[-1].sum()
            prev[leg] = pd.Series(end_w, index=names)
        sl = slice(d + 1, nxt + 1)
        if long_only:
            V = paths["L"]
            gross[sl] = V[1:] / V[:-1] - 1
        else:
            L, S = paths["L"], paths["S"]
            gross[sl] = np.diff(L) - np.diff(S)
            short_on[sl] = S[:-1]
        sizes.append(len(longs))
    s = lambda a: pd.Series(a, index=idx)
    return {"gross": s(gross), "turn": s(turn), "short_on": s(short_on), "entries": entries, "sizes": sizes}
