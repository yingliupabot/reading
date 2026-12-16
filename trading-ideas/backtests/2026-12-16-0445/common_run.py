"""2026-12-16（claude，0445 PT）原样沿用 2026-12-15-0445 版（本行为唯一改动）。"""
"""2026-12-15（claude，0445 PT）原样沿用 2026-12-14-0445 版。
2026-12-14（claude，0445 PT）原样沿用 2026-12-13-0445/common_run.py。"""
"""2026-12-13（claude，0445 PT）原样沿用 2026-12-12-1245/common_run.py。
2026-12-12（claude，1245 PT）原样沿用 2026-12-11/common_run.py。
2026-12-11（claude）本轮截面多空/只做多的共用收尾：成本三档、毛版、逐年收益、写结果。
与 2026-12-10/backtest_r184.py 末段同一口径，只是抽成函数。"""
import os
import numpy as np, pandas as pd
import lib, xs_engine as xe

START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR


def finish(C, P, NAME, VAR, LONG_ONLY, impl_note, extra=None):
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    closes = C[["SPY"]]

    def build(cost_bps):
        return P["gross"] - cost_bps / 1e4 * P["turn"] - P["short_on"] * BORROW / 252

    def run(cost_bps, cs=None):
        kw = {} if LONG_ONLY else dict(borrow_fee_ann=BORROW, has_short_leg=True, self_financing=True)
        return lib.evaluate(build(cost_bps), spy_d, closes, START, END, "M", NAME, turnover=P["turn"],
                            n_trades=P["entries"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, **kw)

    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    kw = {} if LONG_ONLY else dict(self_financing=True)
    g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, closes, START, END, "M", NAME + "_gross",
                     turnover=P["turn"], n_trades=P["entries"], n_eff=450, cost_bps=0, **kw)
    os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
    net = build(5).loc[START:END]
    yr = (1 + net).groupby(lambda x: x.year).prod() - 1
    out.update({"variant": VAR, "rebalances": len(P["sizes"]), "avg_leg_size": float(np.mean(P["sizes"])),
                "stock_entries": P["entries"],
                "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                               "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                               "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
                "yearly_net": {str(k): float(v) for k, v in yr.items()},
                "notes_impl": ("只做多、全额投入（策略侧扣 RF）" if LONG_ONLY else
                               "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提") + "；" + impl_note})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    print("gross:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out["gross_0bps"].items()})
    print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
    return out


def rebalance_positions(idx):
    allp = xe.period_end_positions(idx, "M")
    p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
    p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
    return allp[(allp >= p_start) & (allp <= p_end)]
