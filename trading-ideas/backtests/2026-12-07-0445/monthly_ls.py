"""2026-12-07-0445 claude: copied unchanged from 2026-12-06-0445/monthly_ls.py. 2026-12-06-0445 claude：月频截面多空的共用引擎（规则见 PRE_REGISTER.md「三条共同口径」）。"""
import os, json
import numpy as np, pandas as pd
import lib
from lib import COST

START_HOLD, END_HOLD = "2007-01-01", "2026-11-30"
HERE = os.path.dirname(os.path.abspath(__file__))


def load(D, start, cols=("close", "adj_close")):
    p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", *cols])
    p = p[p.date >= start]
    out = {c: p.pivot(index="date", columns="ticker", values=c).sort_index() for c in cols}
    mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
    mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
    idx = out[cols[0]].index
    inmem = pd.DataFrame(False, index=idx, columns=out[cols[0]].columns)
    for _, m in mem.iterrows():
        if m.ticker in inmem.columns:
            inmem.loc[(idx >= m.start) & (idx < m.end), m.ticker] = True
    return out, inmem


def month_ends(idx):
    s = pd.Series(idx, index=idx)
    return list(s.groupby([idx.year, idx.month]).max())


def simulate(A, books, label_key, long_only=False):
    """A: 复权收盘宽表。books: {形成日 t: (long_list, short_list)}，t 为月末交易日。
    返回 (日收益 Series, 交易数, 诊断)。"""
    ret = A.pct_change(fill_method=None)
    idx = A.index
    mes = [d for d in month_ends(idx)]
    hold_mes = [d for d in mes if pd.Timestamp(START_HOLD) <= d <= pd.Timestamp(END_HOLD)]
    # 形成日 = 持有月的前一个月末
    form = {}
    for i, d in enumerate(mes):
        if d in hold_mes and i > 0:
            form[d] = mes[i - 1]
    daily = []
    longx = []  # 多头腿 − SPY 毛日收益
    trades = 0
    prev_w = pd.Series(dtype=float)  # 上月末漂移后的权重（多正空负）
    nl, ns = [], []
    spy = ret["SPY"]
    for hm in hold_mes:
        t = form[hm]
        L, S = books.get(t, ([], []))
        w = pd.Series(dtype=float)
        if len(L):
            w = pd.concat([w, pd.Series(1.0 / len(L), index=L)])
        if len(S) and not long_only:
            w = w.add(pd.Series(-1.0 / len(S), index=S), fill_value=0.0)
        nl.append(len(L)); ns.append(len(S) if not long_only else 0)
        turn = w.subtract(prev_w, fill_value=0.0).abs().sum()
        new_pos = len(set(w.index[w > 0]) - set(prev_w.index[prev_w > 0])) + len(set(w.index[w < 0]) - set(prev_w.index[prev_w < 0]))
        trades += new_pos
        days = idx[(idx > t) & (idx <= hm)]
        R = ret.loc[days].reindex(columns=w.index).fillna(0.0)
        # 买入持有：各腿按复利漂移
        lw = w[w > 0]; sw = -w[w < 0]
        def leg(ww):
            if len(ww) == 0:
                return pd.Series(0.0, index=days), ww
            g = (1 + R[ww.index]).cumprod().mul(ww, axis=1)
            val = g.sum(axis=1)
            prevv = val.shift(1).fillna(ww.sum())
            return (val / prevv - 1) * ww.sum(), g.iloc[-1]
        lr, lend = leg(lw)
        sr, send = leg(sw)
        r = lr - sr
        r.iloc[0] -= turn * COST
        daily.append(r)
        longx.append((lr / (lw.sum() if len(lw) else 1)) - spy.loc[days])
        nav = float((1 + r).prod())
        prev_w = (pd.concat([lend, -send]) if len(send) else lend.copy()) / nav
    r = pd.concat(daily)
    lx = pd.concat(longx)
    diag = {"avg_long_names": float(np.mean(nl)), "avg_short_names": float(np.mean(ns)),
            "empty_months": int(sum(1 for a in nl if a == 0))}
    return r, trades, lx, diag


def finish(key, r, trades, lx, diag, A, extra=None):
    spy_px = A["SPY"].dropna()
    spy_d = spy_px.pct_change()
    spy_close = spy_px.loc[START_HOLD:END_HOLD]
    rm = lib.monthly_returns(r)
    sm = lib.monthly_returns(spy_d.loc[r.index])
    sample = f"{rm.index[0]:%Y-%m}->{rm.index[-1]:%Y-%m}"
    rep = lib.report(key, r, rm, 12, spy_close, sm, trades, sample)
    nb = r.index.difference(lib.bear_mask(spy_close)[lambda s: s].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252),
                       "spy_sharpe": lib.sharpe(spy_d.reindex(nb), 252)}
    lxm = lib.monthly_returns(lx)
    scr_lx, hold_lx = lib.split80(lxm)
    diag.update({"long_minus_spy_gross_month_mean_screen": float(scr_lx.mean()),
                 "long_minus_spy_gross_month_mean_holdout": float(hold_lx.mean()),
                 "ann_return": float(rm.mean() * 12), "ann_vol": float(rm.std() * np.sqrt(12)),
                 "corr_with_spy_monthly": float(np.corrcoef(rm, sm)[0, 1])})
    rep["diag"] = diag
    if extra:
        rep.update(extra)
    f = rep["full"]
    rep["catalog"] = {"sample": sample, "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
                      "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
                      "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
                      "trades": int(trades)}
    with open(os.path.join(HERE, f"results_{key}.json"), "w") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1, default=float)
    s, h, b = rep["screen"], rep["holdout"], rep["bear"]
    print(key, "trades", trades, "| screen", lib.fmt(s["strat_sharpe"]), "gate", lib.fmt(s["gate"]), s["pass"],
          "| hold", lib.fmt(h["strat_sharpe"]), "gate", lib.fmt(h["gate"]), h["pass"],
          "| bear", lib.fmt(b["strat_sharpe"]), "vs", lib.fmt(b["spy_sharpe"]), b["pass"],
          "| full", lib.fmt(f["strat_sharpe"]), "vs", lib.fmt(f["spy_sharpe"]), "| compliant", rep["compliant"])
    print(json.dumps(diag)); print(rep["catalog"])
    return rep
