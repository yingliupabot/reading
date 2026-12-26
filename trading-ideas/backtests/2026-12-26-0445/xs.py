"""2026-12-26（claude，0445 PT）标普 500 历史名单选股共用：读面板、当时名单、行业，把每次调仓的权重交给 gate.judge()。
口径照 2026-12-25-rescore/rescore7.py 的 r643：对照「拿着不动」= 当时全部成分股等权；持有中停止交易的之后收益记 0；开盘价只留真买卖那天的。"""
import os
import numpy as np, pandas as pd
import lib, gate
P = pd.read_pickle(os.path.join(lib.WORK, "panel.pkl")); C = P["adj_close"]; days = C.index
O = P["open"] * C / P["close"]
MEM = pd.read_parquet(os.path.join(lib.WORK, "data", "sp", "membership_intervals.parquet"))
MEMBER = pd.DataFrame(False, index=days, columns=C.columns)
for t, a, z in zip(MEM.ticker, MEM.start, MEM.end.fillna(pd.Timestamp("2099-01-01"))):
    if t in MEMBER.columns and t != "SPY":
        MEMBER.loc[(days >= a) & (days < z), t] = True
# 当天真实报价 = 拆股调整后的收盘 × 之后所有拆股倍数
_s = P["stock_splits"].fillna(0.0).replace(0.0, 1.0)
RAW = P["close"] * (_s[::-1].cumprod()[::-1] / _s)
R = C.pct_change(fill_method=None)


def month_ends(start="2005-12-01"):
    p = pd.Series(days.to_period("M"), days); m = days[(p != p.shift(-1)).values]
    return [d for d in m if d >= pd.Timestamp(start) and d != days[-1]]


def names_at(d, min_hist=None):
    m = MEMBER.loc[d]; x = [t for t in m.index[m] if np.isfinite(C.at[d, t])]
    return x


def sectors():
    """每只股票每天的 GICS 行业：用公开仓库里当天之前最近一次的写法，再早的用第一次的；没收录的（多半 2012 年以前退市）
    按它有价格的头 252 天日收益和 9 只行业 ETF 相关最高的那个定。房地产 2016-09-01 以前归金融，通信服务 2018-09-24 以前按旧写法。"""
    z = pd.read_csv(os.path.join(lib.WORK, "sectors.csv"), parse_dates=["date"])
    z["sector"] = z.sector.replace({"Telecommunication Services": "Communication Services", "Telecommunications Services": "Communication Services"})
    etf = {"XLB": "Materials", "XLE": "Energy", "XLF": "Financials", "XLI": "Industrials", "XLK": "Information Technology", "XLP": "Consumer Staples",
           "XLU": "Utilities", "XLV": "Health Care", "XLY": "Consumer Discretionary"}
    ec, _, _ = lib.etf(list(etf), start="2003-06-01"); er = ec[list(etf)].pct_change(fill_method=None)
    out, guessed = {}, 0
    for t in C.columns:
        if t == "SPY":
            continue
        base = t.rsplit("-", 1)[0] if t[-6:].isdigit() and "-" in t else t
        h = z[z.sym == base].sort_values("date")
        if len(h):
            s = pd.Series(h.sector.values, h.date.values); s = s[~s.index.duplicated(keep="last")]
            v = s.reindex(days.union(s.index)).ffill().bfill().reindex(days)
        else:
            r = R[t].dropna().iloc[:252]
            if len(r) < 60:
                continue
            v = pd.Series(etf[er.reindex(r.index).corrwith(r).idxmax()], days); guessed += 1
        v = v.copy(); v[(v == "Real Estate") & (days < "2016-09-01")] = "Financials"
        out[t] = v
    return pd.DataFrame(out), guessed


def judge(name, rows, published, frequency, cost=5.0, ours=False, extra=None, daily=None):
    """rows：{决定日: Series(权重)}，中间沿用上一次；daily：已铺满每天的权重表（和 rows 二选一）。"""
    if daily is None:
        W = pd.DataFrame(rows).T.sort_index().astype(float).fillna(0.0)
        W = W.reindex(columns=[c for c in C.columns if c in W.columns])
        full = W.reindex(days).ffill().fillna(0.0)
    else:
        full = daily.reindex(days).fillna(0.0)
    idx = days[days >= "2006-01-01"]
    cols = [t for t in C.columns if t != "SPY" and MEMBER.loc[idx, t].any()]
    full = full.reindex(index=idx, columns=cols, fill_value=0.0)
    held = (full != 0) | (full.shift(1) != 0) | (full.shift(2) != 0)
    F = C[cols].ffill().reindex(idx); c0 = C.loc[idx, cols]
    px = c0.where(MEMBER.loc[idx, cols]).where(~held, F)
    deal = (full != full.shift(1)).shift(1, fill_value=False)
    op = O.loc[idx, cols].where(px.notna() & c0.notna() & deal)
    op = op.where(op > 0, px)
    f, filled = lib.rf(idx); q, s = lib.bench(idx); D = [d.date() for d in idx]
    cb = np.asarray(cost, float) if not isinstance(cost, dict) else np.asarray([cost[t] for t in cols], float)
    kw = dict(market="美股", frequency=frequency, fixed_names=False, todays_list=False, ours=ours)
    out = gate.judge(px.values, full.values, q, s, f, D, published, open_=op.values, cost_bps=cb, **kw)
    ro = gate.next_day_returns(px.values, full.values, f, op.values, cb); rc = gate.next_day_returns(px.values, full.values, f, None, cb)
    g0 = gate.next_day_returns(px.values, full.values, f, op.values, 0.0)
    a = int(np.argmax(np.abs(full.values).sum(1) > 0)) + 2
    worse = rc if out["t_late"] is not None and out["t_late"] < min(out["t_by"].values()) else ro
    if isinstance(cost, dict):
        out["cost_bps"] = round(float(np.average(cb, weights=np.abs(full.diff().fillna(0)).sum().values)), 2)     # 按成交金额加权的平均单边成本
    n = (full != 0).sum(axis=1).iloc[a:]
    last = {t: C[t].last_valid_index() for t in cols}
    e = {"universe": "当时的标普 500 成分股（Johnbrick123/sp500-data）", "names_min_max": [int(n[n > 0].min()), int(n.max())],
         "turnover_per_year_oneway_sum": round(float(full.diff().abs().sum().sum() / (len(idx) / 252)), 2), "rf_filled_days": filled,
         "t_gross_qqq_spy": round(min(gate.alpha_test(g0[a:], b[a:], f[a:], 252)["t_gate"] for b in (q, s)), 3),
         "stopped_while_held": int(sum(held.loc[held.index > last[t], t].any() for t in cols if last[t] < days[-1])),
         "returns_file_fill": "次日收盘" if worse is rc else "次日开盘"}
    if isinstance(cost, dict):                                                    # 只报告：价差按最少的 1 美分算，t 是多少
        import math
        c1 = np.asarray([gate.ib_cost_bps(v, 0.0) if math.isfinite(v) and v > 0 else 20.0 for v in (float(RAW.loc[idx, t].where(MEMBER.loc[idx, t]).median()) for t in cols)])
        g1 = gate.next_day_returns(px.values, full.values, f, op.values, c1); e["t_one_cent_spread_qqq_spy"] = round(min(gate.alpha_test(g1[a:], b[a:], f[a:], 252)["t_gate"] for b in (q, s)), 3)
    e.update(extra or {})
    r = lib.save(name, out, idx, worse, e); print("     gross t(QQQ/SPY)", e["t_gross_qqq_spy"], "turn", e["turnover_per_year_oneway_sum"], "names", e["names_min_max"], "stopped", e["stopped_while_held"], flush=True)
    return r
