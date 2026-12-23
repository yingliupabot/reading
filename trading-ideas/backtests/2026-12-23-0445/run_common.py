"""2026-12-23（claude，0445 PT）本轮共用收尾：沿用 2026-12-18-0445/common_run.py 的 finish()，
只多一个 freq 参数（'M' 月度 / 'W' 周度），并把 quint()、半份组合合并 combine() 放在这里。
成本三档、毛版、逐年收益、写结果的口径与 common_run.finish 完全相同。"""
import os
import numpy as np, pandas as pd
import lib, xs_engine as xe

START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR


def quint(s, lo_good=True):
    s = s.dropna().sort_index().sort_values(kind="mergesort")
    n = max(1, int(len(s) / 5))
    lo, hi = list(s.index[:n]), list(s.index[-n:])
    return (lo, hi) if lo_good else (hi, lo)


def combine(Ps, ws):
    """几个零成本多空组合按权重合并（每个组合各自两腿名义 1）。"""
    out = {k: sum(w * P[k] for P, w in zip(Ps, ws)) for k in ("gross", "turn", "short_on")}
    out["entries"] = sum(P["entries"] for P in Ps)
    out["sizes"] = Ps[0]["sizes"]
    return out


def rebalance_positions(idx, freq="M"):
    allp = xe.period_end_positions(idx, freq)
    p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
    p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
    return allp[(allp >= p_start) & (allp <= p_end)]


def finish(C, P, NAME, VAR, LONG_ONLY, impl_note, extra=None, freq="M"):
    spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    closes = C[["SPY"]]

    def build(cost_bps):
        return P["gross"] - cost_bps / 1e4 * P["turn"] - P["short_on"] * BORROW / 252

    def run(cost_bps, cs=None):
        kw = {} if LONG_ONLY else dict(borrow_fee_ann=BORROW, has_short_leg=True, self_financing=True)
        return lib.evaluate(build(cost_bps), spy_d, closes, START, END, freq, NAME, turnover=P["turn"],
                            n_trades=P["entries"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, **kw)

    cs = lib.run_cost_stress(lambda b: run(b))
    out = run(5, cs)
    kw = {} if LONG_ONLY else dict(self_financing=True)
    g = lib.evaluate(build(0) + P["short_on"] * BORROW / 252, spy_d, closes, START, END, freq, NAME + "_gross",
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
                "cash_convention": "多空版零成本：做空回款不计息、闲置现金按 max(0, 1−多头权重) 计（多空版多头满额，故为 0）；只做多版满仓",
                "notes_impl": ("只做多、全额投入（策略侧扣 RF）" if LONG_ONLY else
                               "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提") + "；" + impl_note})
    if extra:
        out.update(extra)
    lib.write(NAME, out)
    print("gross:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out["gross_0bps"].items()})
    print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
    return out


def summary(v, o):
    f = o["full"]; h = o["holdout"]
    print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
          "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2),
          "HO sharpe", round(o["segments"]["holdout"]["sharpe"], 2), "tier", o["tier"], flush=True)
