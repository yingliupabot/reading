"""2026-12-15 加挖轮（claude，19:15 PT 起）批量初筛共用引擎。
沿用同日 0445 轮 etf_engine.py 的口径（月末收盘定信号、下一交易日收盘成交；5bps 基准，10bps 硬门，20bps 降级标注；
gate.py evaluate(n_eff=450)），改三处并在 PRE_REGISTER_batch.md 写明：
1) 交易次数统一按「腿级交易」计：调仓日每条腿权重变化 ≥1 个百分点算一笔（含开平仓）；另报 ETF 层面开仓/翻向次数。
2) 多空/时序类策略按超额收益记账：每条腿收益先减当日 RF（等于期货式 / 零成本记账），策略侧不再扣 RF（self_financing）。
3) 只做多配置：未投资部分按 RF 计息，策略侧扣 RF（与 etf_engine 相同）。"""
import os
import numpy as np, pandas as pd
import lib

START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR
PRICES = lib.PRICES
_CACHE = {}


def load(tickers, start="1996-01-01"):
    key = tuple(sorted(set(tickers) | {"SPY"}))
    if key not in _CACHE:
        p = pd.read_parquet(PRICES, columns=["date", "ticker", "adj_close"])
        p = p[p.ticker.isin(set(key))]
        c = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
        spy_days = c["SPY"].dropna().index
        _CACHE[key] = c.loc[spy_days].loc[start:"2026-12-10"]
    return _CACHE[key]


def month_ends(idx):
    return idx[np.asarray(lib.month_end_mask(idx))]


def rebalance_dates(idx):
    me = month_ends(idx)
    first = me[me < pd.Timestamp(START)][-1]
    last = me[me < pd.Timestamp(END)][-1]
    return me[(me >= first) & (me <= last)]


def to_target(rows, C):
    """rows: {信号日 D: 权重 Series}；在 D 的下一交易日收盘成交。"""
    out = {}
    for d, row in rows.items():
        k = C.index.get_loc(d)
        out[C.index[k + 1]] = row
    return pd.DataFrame(out).T.sort_index().reindex(columns=C.columns).fillna(0.0)


def simulate(target, closes, rf_d, excess):
    w = target.reindex(closes.index).ffill().fillna(0.0)
    w = w.loc[:, (w != 0).any()]
    ret = closes[w.columns].pct_change(fill_method=None).fillna(0.0)
    rfs = rf_d.shift(1).fillna(0.0)
    held = w.shift(1).fillna(0.0)
    turn = (w - w.shift(1, fill_value=0.0)).abs().sum(axis=1)
    if excess:
        gross = (held * ret.sub(rfs, axis=0)).sum(axis=1)
    else:
        gross = (held * ret).sum(axis=1) + (1.0 - held.sum(axis=1)) * rfs
    short_on = (-held.clip(upper=0)).sum(axis=1)
    prev = w.shift(1, fill_value=0.0)
    win = slice(START, END)
    entries = int(((np.sign(w) != np.sign(prev)) & (w != 0)).loc[win].sum().sum())
    legs = int(((w - prev).abs() >= 0.01).loc[win].sum().sum())
    avg_gross = float(w.abs().sum(axis=1).loc[win].mean())
    avg_net = float(w.sum(axis=1).loc[win].mean())
    return dict(gross=gross, turn=turn, short_on=short_on, entries=entries, legs=legs,
                rebalances=int((turn.loc[win] > 1e-9).sum()), avg_gross=avg_gross, avg_net=avg_net)


def finish(P, C, NAME, excess, impl_note, extra=None, freq="M"):
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    CS = C[["SPY"]]

    def build(cost_bps):
        return P["gross"] - cost_bps / 1e4 * P["turn"] - P["short_on"] * BORROW / 252

    def run(cost_bps, cs=None):
        kw = dict(borrow_fee_ann=BORROW, has_short_leg=bool(P["short_on"].max() > 0), self_financing=True) if excess else {}
        return lib.evaluate(build(cost_bps), spy_d, CS, START, END, freq, NAME, turnover=P["turn"],
                            n_trades=P["legs"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, **kw)

    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    kw = dict(self_financing=True) if excess else {}
    g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, CS, START, END, freq, NAME + "_gross",
                     turnover=P["turn"], n_trades=P["legs"], n_eff=450, cost_bps=0, **kw)
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
    net = build(5).loc[START:END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"leg_trades": P["legs"], "etf_entries": P["entries"], "rebalances_with_change": P["rebalances"],
                "avg_gross_exposure": P["avg_gross"], "avg_net_exposure": P["avg_net"],
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "blocked_by_trades": P["legs"] < 100,
                "notes_impl": ("超额收益记账（每腿收益减当日 RF，期货式），策略侧不再扣 RF；空头借券费 GC 0.5%/年逐日计提" if excess else
                               "只做多，未投资部分按 RF 计息，策略侧扣 RF") +
                              "；交易次数 = 腿级交易（调仓日权重变化 ≥1 个百分点）；" + impl_note})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    return out
