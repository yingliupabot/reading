"""2026-12-26（claude，0445 PT）原样沿用 2026-12-25-0445。期货共用：读 pysystemtrade 公开数据，次日收盘成交、扣成本和换月费，调 gate.site_tier()。规则见 PRE_REGISTER_batch2.md。"""
import os
import numpy as np, pandas as pd
import lib, gate
D = os.environ.get("PST", "_work/pysystemtrade") + "/data/futures"
END = "2024-03-28"
FULL = {"CORN_mini": "CORN", "WHEAT_mini": "WHEAT", "SOYBEAN_mini": "SOYBEAN", "CRUDE_W_micro": "CRUDE_W", "GAS_US_mini": "GAS_US"}
cfg = pd.read_csv(D + "/csvconfig/instrumentconfig.csv").set_index("Instrument")
spr = pd.read_csv(D + "/csvconfig/spreadcosts.csv").set_index("Instrument").SpreadCost
rollc = pd.read_csv(D + "/csvconfig/rollconfig.csv").set_index("Instrument")


def _daily(x):
    return x.groupby(x.index.normalize()).last()


def load(names):
    """返回 dict of DataFrame（SPY 交易日 × 合约）：r 日收益、px 在手合约价、adj 复权价、near/far 两档日收益、R 换期收益、cost 每边真实收费(bps)、roll 换月日。"""
    c, _, _ = lib.etf([]); idx = c.loc["2004-06-01":END].index
    out = {k: {} for k in ("r", "px", "adj", "near", "far", "R", "cost", "roll")}
    for n in names:
        m = pd.read_csv(f"{D}/multiple_prices_csv/{n}.csv", index_col=0, parse_dates=True).loc["2003":]
        a = _daily(pd.read_csv(f"{D}/adjusted_prices_csv/{n}.csv", index_col=0, parse_dates=True).iloc[:, 0].dropna())
        full = idx.union(a.index).union(m.index.normalize().unique())
        adj = a.reindex(full).ffill(limit=15).reindex(idx)
        g = _daily(m)
        P = g.PRICE.reindex(full).ffill(limit=15).reindex(idx); C = g.CARRY.reindex(full).ffill(limit=15).reindex(idx)
        kp = g.PRICE_CONTRACT.reindex(full).ffill().reindex(idx); kc = g.CARRY_CONTRACT.reindex(full).ffill().reindex(idx)
        r = adj.diff() / P.shift(1)
        rc = C.diff() / C.shift(1)                                   # CARRY 那一档：换合约那天，若新合约就是昨天的 PRICE 合约，用昨天的 PRICE 算
        same = kc == kc.shift(1)
        alt = (C - P.shift(1)) / P.shift(1)
        rc = rc.where(same, alt.where(kc == kp.shift(1)))
        yr = lambda k: k // 10000 + (k // 100 % 100) / 12
        dist = yr(kp) - yr(kc)                                       # >0：CARRY 是近档
        R = np.log(C / P) / dist
        neardf = rc if int(rollc.CarryOffset[n]) < 0 else r
        fardf = r if int(rollc.CarryOffset[n]) < 0 else rc
        ok = neardf.notna() & fardf.notna()
        f = FULL.get(n, n)
        comm = float(cfg.PerBlock[f]) / float(cfg.Pointsize[f])
        out["r"][n], out["px"][n], out["adj"][n] = r, P, adj
        out["near"][n], out["far"][n] = neardf.where(ok), fardf.where(ok)
        out["R"][n] = R.where(np.isfinite(R)); out["cost"][n] = (float(spr[f]) + comm) / P * 1e4 + float(cfg.Percentage[f]) * 100
        out["roll"][n] = (kp != kp.shift(1)) & kp.shift(1).notna()
    return {k: pd.DataFrame(v) for k, v in out.items()}


def simulate(F, w, f, floor=5.0, mult=1.0):
    """w[i] 第 i 天收盘定，i+1 收盘成交，吃 i+2 起的收益。"""
    r, cost = F["r"].fillna(0.0).values, F["cost"].ffill().bfill().values
    W = w.values; new = np.vstack([np.zeros((1, W.shape[1])), W[:-1]]); old = np.vstack([np.zeros((1, W.shape[1])), new[:-1]])
    cb = np.maximum(cost, floor)
    x = f + (old * r).sum(1) - mult * (np.abs(new - old) * cb).sum(1) / 1e4 - mult * (np.abs(old) * F["roll"].values * 2 * cost).sum(1) / 1e4
    return x


def grade(name, F, w, published, frequency, ours=False, start="2006-01-01", extra=None):
    idx = w.index[w.index >= start]; w = w.loc[idx]; F = {k: v.loc[idx, w.columns] for k, v in F.items()}
    assert not (F["r"].isna() & (w.shift(2).fillna(0) != 0)).any().any(), "拿着仓位却没有价格"
    f, filled = lib.rf(idx); q, s = lib.bench(idx)
    a = int(np.argmax(np.abs(w.values).sum(1) > 0)) + 2
    used = (w != 0).any(); have = F["r"].notna() & used
    own = f + (F["r"].where(have).mean(axis=1)).fillna(0).values
    topn = w.abs().mean().idxmax(); top = f + F["r"][topn].fillna(0).values
    st, x2, real, gross = simulate(F, w, f), simulate(F, w, f, mult=2.0), simulate(F, w, f, floor=0.0), simulate(F, w, f, floor=0.0, mult=0.0)
    cb = np.maximum(F["cost"], 5.0)
    kw = dict(market="期货", frequency=frequency, hold_days=gate.avg_hold_days(w.values), trades=gate.count_trades(w.values), fixed_names=False,
              short=gate.short_buys(w.values), cost_bps=[round(float(v), 2) for v in cb.median()], ours=ours)
    t = gate.site_tier(st[a:], q[a:], s[a:], own[a:], f[a:], [d.date() for d in idx[a:]], published, top=top[a:], strat_2x=x2[a:], **kw)
    mt = lambda x, i=0: round(min(gate.alpha_test(x[a:][i:], b[a:][i:], f[a:][i:], 252)["t_gate"] for b in (q, s, own, top)), 3)
    p15 = int(np.searchsorted(idx[a:], pd.Timestamp("2016-01-01")))
    e = {"instruments": list(w.columns), "top": topn, "t_real_cost_only": mt(real), "t_gross": mt(gross), "t_since_2016": mt(st, p15),
         "turnover_per_year_oneway_sum": round(float(w.diff().abs().sum().sum() / len(idx) * 252), 1), "avg_gross": round(float(w.abs().sum(1)[a:].mean()), 2),
         "vol_ann": round(float(np.std(st[a:]) * 252 ** .5), 4), "rf_filled_days": filled}
    e.update(extra or {})
    o = lib.save(name, t, idx, st, e); print("     real-cost t", e["t_real_cost_only"], "gross t", e["t_gross"], "since2016 t", e["t_since_2016"], "turn", e["turnover_per_year_oneway_sum"], "gross lev", e["avg_gross"], "vol", e["vol_ann"], "top", topn)
    return o


def month_ends(idx):
    p = pd.Series(idx.to_period("M"), idx)
    return idx[(p != p.shift(-1)).values]


def ls(score_long, score_short, idx, cols):
    """两个函数按月末给出多头、空头名单 → 每日权重，每腿 100%。"""
    w = pd.DataFrame(np.nan, idx, cols)
    for d in month_ends(idx)[:-1]:
        L, S = score_long(d), score_short(d)
        row = pd.Series(0.0, cols)
        if len(L) and len(S):
            row[L] = 1 / len(L); row[S] = -1 / len(S)
        w.loc[d] = row
    return w.ffill().fillna(0.0)
