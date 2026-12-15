"""2026-12-15 加挖轮第二批（claude）引擎：与 batch_engine.py 同口径，只改一处（PRE_REGISTER_batch2.md 写明）：
持仓在两次调仓之间随价格漂移（不再每日回到目标权重），调仓日换手 = Σ|目标 − 漂移后权重|。这样季度/年度再平衡的静态组合才有意义。
只做多：未投资部分按 RF 计息，策略侧扣 RF。窗口起点按策略可传（start）。"""
import os
import numpy as np, pandas as pd
import lib
import batch_engine as E0

END = "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR
load = E0.load
month_ends = E0.month_ends


def rebalance_dates(idx, start, every=1, months=None):
    me = month_ends(idx)
    first = me[me < pd.Timestamp(start)][-1]
    last = me[me < pd.Timestamp(END)][-1]
    me = me[(me >= first) & (me <= last)]
    if months is not None:
        me = me[[d.month in months for d in me] | (me == first)]
    return me


def simulate_drift(trades, closes, rf_d, start):
    """trades: {成交日: 目标权重 Series（满额或含现金）}；成交日收盘按目标调仓。"""
    cols = sorted(set().union(*[set(s.index[s != 0]) for s in trades.values()]) or {"SPY"})
    R = closes[cols].pct_change(fill_method=None).fillna(0.0).values
    rfs = rf_d.shift(1).fillna(0.0).values
    idx = closes.index
    tdays = {idx.get_loc(d): s.reindex(cols).fillna(0.0).values for d, s in trades.items()}
    h = np.zeros(len(cols))
    gross = np.zeros(len(idx)); turn = np.zeros(len(idx)); legs = np.zeros(len(idx))
    entries = np.zeros(len(idx)); held_w = np.zeros((len(idx), len(cols)))
    for t in range(len(idx)):
        if t > 0:
            cash = 1.0 - h.sum()
            g = (h * R[t]).sum() + cash * rfs[t]
            gross[t] = g
            h = h * (1 + R[t]) / (1 + g)
        held_w[t] = h
        if t in tdays:
            tgt = tdays[t]
            d = np.abs(tgt - h)
            turn[t] = d.sum(); legs[t] = (d >= 0.01).sum()
            entries[t] = ((tgt > 0) & (h <= 1e-12)).sum()
            h = tgt.copy()
    s = pd.Series
    win = (idx >= pd.Timestamp(start)) & (idx <= pd.Timestamp(END))
    return dict(gross=s(gross, idx), turn=s(turn, idx), short_on=s(0.0, idx), legs=int(legs[win].sum()),
                entries=int(entries[win].sum()), rebalances=int((turn[win] > 1e-9).sum()),
                avg_gross=float(held_w[win].sum(axis=1).mean()), avg_net=float(held_w[win].sum(axis=1).mean()),
                avg_w=pd.DataFrame(held_w[win], columns=cols).mean().round(3).to_dict())


def to_trades(rows, C):
    out = {}
    for d, row in rows.items():
        k = C.index.get_loc(d)
        out[C.index[k + 1]] = row
    return out


def finish(P, C, NAME, impl_note, start, extra=None, freq="M"):
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    CS = C[["SPY"]]

    def build(cost_bps):
        return P["gross"] - cost_bps / 1e4 * P["turn"]

    def run(cost_bps, cs=None):
        return lib.evaluate(build(cost_bps), spy_d, CS, start, END, freq, NAME, turnover=P["turn"],
                            n_trades=P["legs"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs)

    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    g = lib.evaluate(build(0), spy_d, CS, start, END, freq, NAME + "_gross", turnover=P["turn"],
                     n_trades=P["legs"], n_eff=450, cost_bps=0)
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
    net = build(5).loc[start:END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"leg_trades": P["legs"], "etf_entries": P["entries"], "rebalances_with_change": P["rebalances"],
                "avg_invested": P["avg_gross"], "avg_weights": P["avg_w"],
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "blocked_by_trades": P["legs"] < 100,
                "notes_impl": "只做多，未投资部分按 RF 计息，策略侧扣 RF；持仓在调仓之间随价格漂移；"
                              "交易次数 = 腿级交易（调仓日权重变化 ≥1 个百分点）；" + impl_note})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    return out
