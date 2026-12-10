"""r184：S&P 500 同业相对反转（Dai, Medhat, Novy-Marx & Rizova 2023 的 IRR，同业 = 收益相关最高的 20 只同成分股）；
r184b：只做多 IRR 最低 10%（PRE_REGISTER_r184.md §14）。用法：python3 backtest_r184.py [r184|r184b]"""
import sys, os
import numpy as np, pandas as pd
import lib, xs_engine as xe

VAR = sys.argv[1] if len(sys.argv) > 1 else "r184"
NAME = {"r184": "r184-sp500-peer-relative-reversal", "r184b": "r184b-sp500-peer-relative-reversal-long"}[VAR]
LONG_ONLY = VAR == "r184b"
START, END = "2006-12-01", "2026-11-30"
BORROW = lib.GC_BORROW_FLOOR
N_PEERS = 20

C, mem = xe.load_panel()
idx = C.index
Cv = C.values
Rv = C.pct_change(fill_method=None).values
col = {t: i for i, t in enumerate(C.columns)}
allp = xe.period_end_positions(idx, "M")
p_start = allp[idx[allp] < pd.Timestamp(START)][-1]
p_end = allp[idx[allp] >= pd.Timestamp(END)][0]
reb = allp[(allp >= p_start) & (allp <= p_end)]


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    win = Rv[F - 272:F + 1][:, ci]
    ok = ~np.isnan(win).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    rc = Rv[F - 272:F - 20][:, ci]                 # F-272 … F-21，252 天
    cm = np.corrcoef(rc.T)
    np.fill_diagonal(cm, -np.inf)
    peers = np.argsort(-cm, axis=1)[:, :N_PEERS]
    R = Cv[F, ci] / Cv[F - 21, ci] - 1
    irr = R - R[peers].mean(axis=1)
    k = int(0.1 * len(names))
    if k < 5:
        return None, None
    order = np.argsort(irr)
    return [names[i] for i in order[:k]], [names[i] for i in order[-k:]]


P = xe.run_portfolio(C, reb, pick, long_only=LONG_ONLY)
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
                           "零成本多空（self_financing），空头借券费 GC 0.5%/年逐日计提") +
                          "；等权；退市/价格中断后收益记 0；同业 = 当月合格股票里 F-272…F-21 日收益相关最高的 20 只；"
                          "IRR = 21 日收益 − 同业 21 日收益均值；F = 调仓日前一天；无财报剔除（无日期数据）"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"])
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
