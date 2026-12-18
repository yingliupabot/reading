"""2026-12-16（claude，0445 PT）原样沿用 2026-12-15-0445 版（本行为唯一改动）。"""
"""2026-12-15（claude，0445 PT）沿用 2026-12-13-0445 版，只给 finish() 加 prefix 参数（带择时空头、但按占用本金评估的组合，notes_impl 开头如实写）。
2026-12-13（claude，0445 PT）原样沿用 2026-12-12-1245/etf_engine.py。
2026-12-12（claude，1245 PT）沿用 2026-12-11-1020/etf_engine.py，只给 finish() 加 freq 参数（日度/月度评估）。
原说明：2026-12-11 第二轮（claude）ETF 版共用引擎：目标权重 → 日收益、换手、开仓次数、空头名义；成本三档、毛版、逐年收益、写结果。
口径同 2026-12-11/common_run.py：多空版 self_financing（策略侧不扣 RF）+ GC 0.5%/年借券费；只做多版未投资部分按 RF 计息。"""
import os
import numpy as np, pandas as pd
import lib

START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR
PRICES = lib.PRICES


def load(tickers, start="1996-01-01", col="adj_close"):
    p = pd.read_parquet(PRICES, columns=["date", "ticker", col])
    p = p[p.ticker.isin(set(tickers) | {"SPY"})]
    c = p.pivot(index="date", columns="ticker", values=col).sort_index()
    spy_days = c["SPY"].dropna().index
    c = c.loc[spy_days].loc[start:"2026-12-10"]
    return c


def month_ends(idx):
    return idx[np.asarray(lib.month_end_mask(idx))]


def rebalance_dates(idx):
    me = month_ends(idx)
    first = me[me < pd.Timestamp(START)][-1]
    last = me[me < pd.Timestamp(END)][-1]
    return me[(me >= first) & (me <= last)]


def simulate(target, closes, rf_d, long_short):
    """target：日期×标的权重（只在调仓日有值，其余 NaN；调仓日空行 = 全部清仓）。"""
    w = target.reindex(closes.index).ffill().fillna(0.0)
    w = w.loc[:, (w != 0).any()]
    ret = closes[w.columns].pct_change(fill_method=None).fillna(0.0)
    held = w.shift(1).fillna(0.0)
    turn = (w - w.shift(1, fill_value=0.0)).abs().sum(axis=1)
    gross = (held * ret).sum(axis=1)
    if not long_short:
        gross = gross + (1.0 - held.sum(axis=1)) * rf_d.shift(1).fillna(0.0)
    short_on = (-held.clip(upper=0)).sum(axis=1)
    prev = w.shift(1, fill_value=0.0)
    entries = int(((np.sign(w) != np.sign(prev)) & (w != 0)).loc[START:END].sum().sum())
    return dict(gross=gross, turn=turn, short_on=short_on, entries=entries,
                rebalances=int((turn.loc[START:END] > 1e-9).sum()))


def finish(P, closes_spy, NAME, VAR, long_short, impl_note, extra=None, freq="M", prefix=None):
    spy_d = closes_spy["SPY"].pct_change(fill_method=None).fillna(0.0)
    C = closes_spy[["SPY"]]

    def build(cost_bps):
        return P["gross"] - cost_bps / 1e4 * P["turn"] - P["short_on"] * BORROW / 252

    def run(cost_bps, cs=None):
        kw = dict(borrow_fee_ann=BORROW, has_short_leg=True, self_financing=True) if long_short else {}
        return lib.evaluate(build(cost_bps), spy_d, C, START, END, freq, NAME, turnover=P["turn"],
                            n_trades=P["entries"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, **kw)

    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    kw = dict(self_financing=True) if long_short else {}
    g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, C, START, END, freq, NAME + "_gross",
                     turnover=P["turn"], n_trades=P["entries"], n_eff=450, cost_bps=0, **kw)
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
    net = build(5).loc[START:END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"variant": VAR, "etf_entries": P["entries"], "rebalances_with_change": P["rebalances"],
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "notes_impl": (prefix if prefix else "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提" if long_short else
                               "只做多，未投资部分按 RF 计息") + "；交易次数 = ETF 层面开仓/翻向次数；" + impl_note})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    print("gross:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out["gross_0bps"].items()})
    return out
