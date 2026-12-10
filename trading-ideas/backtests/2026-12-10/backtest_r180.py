"""r180：S&P 500 负残差输家月度做多（非对称特质反转，Baldi-Lanfranchi, Collin-Dufresne & Daniel 2026）；
r180b：同一规则周度版（PRE_REGISTER_r180.md §14 写死的救援）。用法：python3 backtest_r180.py [r180|r180b]"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe

VAR = sys.argv[1] if len(sys.argv) > 1 else "r180"
NAME = {"r180": "r180-sp500-asymmetric-residual-reversal",
        "r180b": "r180b-sp500-asymmetric-residual-reversal-weekly"}[VAR]
FREQ = "M" if VAR == "r180" else "W"
RES_LEN = 21 if VAR == "r180" else 5        # 残差累计天数（F−RES_LEN+1 … F）
BETA_LEN = 252
START, END = "2006-12-01", "2026-11-30"

C, mem = xe.load_panel()
idx = C.index
Rv = C.pct_change(fill_method=None).values
spy_col = list(C.columns).index("SPY")
col = {t: i for i, t in enumerate(C.columns)}
allp = xe.period_end_positions(idx, FREQ)
p_start = allp[idx[allp] < pd.Timestamp(START)][-1]          # START 前最后一个调仓日
p_end = allp[idx[allp] >= pd.Timestamp(END)][0]              # 覆盖 END 的那一期的期末
reb = allp[(allp >= p_start) & (allp <= p_end)]

def pick(d):
    F = d - 1
    lo = F - RES_LEN - BETA_LEN + 1      # beta 窗口起点（含）
    if lo - 1 < 0:
        return None, None
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    win = Rv[lo:F + 1][:, ci]            # beta 窗口 + 残差窗口
    ok = ~np.isnan(win).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    rb = Rv[lo:F - RES_LEN + 1][:, ci]; xb = Rv[lo:F - RES_LEN + 1, spy_col]
    xm = xb - xb.mean()
    beta = (xm[:, None] * (rb - rb.mean(axis=0))).sum(axis=0) / (xm ** 2).sum()
    rr = Rv[F - RES_LEN + 1:F + 1][:, ci]; xr = Rv[F - RES_LEN + 1:F + 1, spy_col]
    res = (rr - beta[None, :] * xr[:, None]).sum(axis=0)
    k = int(0.1 * len(names))
    if k < 5:
        return None, None
    order = np.argsort(res)
    return [names[i] for i in order[:k]], None


P = xe.run_portfolio(C, reb, pick, long_only=True)
spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
closes = C[["SPY"]]


def build(cost_bps):
    return P["gross"] - cost_bps / 1e4 * P["turn"]


def run(cost_bps, cs=None):
    return lib.evaluate(build(cost_bps), spy_d, closes, START, END, FREQ, NAME, turnover=P["turn"],
                        n_trades=P["entries"], n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs)


cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
g = lib.evaluate(build(0), spy_d, closes, START, END, FREQ, NAME + "_gross", turnover=P["turn"],
                 n_trades=P["entries"], n_eff=450, cost_bps=0)
import os
os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
yr = (1 + build(5).loc[START:END]).groupby(lambda x: x.year).prod() - 1
ys = (1 + spy_d.loc[START:END]).groupby(lambda x: x.year).prod() - 1
out.update({"variant": VAR, "rebalances": len(P["sizes"]), "avg_basket_size": float(np.mean(P["sizes"])),
            "stock_entries": P["entries"],
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "yearly_net": {str(k): float(v) for k, v in yr.items()},
            "yearly_spy": {str(k): float(v) for k, v in ys.items()},
            "notes_impl": "只做多、全额投入（策略侧扣 RF）；等权（无市值数据）；退市/价格中断后收益记 0；"
                          "beta 为 252 日 OLS（不收缩，窗口在残差窗口之前）；F = 调仓日前一天（跳一天）"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"])
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
