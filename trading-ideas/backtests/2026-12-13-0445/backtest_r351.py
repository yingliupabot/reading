"""2026-12-13（claude，0445 PT）第二批：r351 季末月动量（Brown 2014），及预注册救援 r351b（赢家腿 vs SPY）。
规则见 PRE_REGISTER_r351.md。用法：python3 backtest_r351.py r351 [r351b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r351": "r351-sp500-quarter-end-month-momentum", "r351b": "r351b-sp500-quarter-end-month-winners-vs-spy"}
C, mem = xe.load_panel()
idx = C.index
Cv = C.values
col = {t: i for i, t in enumerate(C.columns)}
VAR = None


def pick(d):
    nxt_month = idx[d + 1].month if d + 1 < len(idx) else None
    if nxt_month not in (3, 6, 9, 12):
        return None, None
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    px = Cv[F - 252:F + 1][:, ci]
    ok = ~np.isnan(px).any(axis=0)
    ci = ci[ok]; names = [t for t, o in zip(m, ok) if o]
    mom = Cv[F - 21, ci] / Cv[F - 252, ci] - 1
    q = pd.qcut(pd.Series(mom).rank(method="first"), 10, labels=False).values
    L = [names[i] for i in range(len(names)) if q[i] == 9]
    S = [names[i] for i in range(len(names)) if q[i] == 0]
    if VAR.endswith("b"):
        S = ["SPY"]
    return L, S


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r351"]:
        VAR = v
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        # 引擎只在建仓日记换手；持仓月结束（下一个调仓日不再开仓）时每腿补平仓换手 1
        active = [pick(d)[0] is not None for d in pos]
        exits = 0
        for k in range(1, len(pos)):
            if active[k - 1] and not active[k]:
                P["turn"].iloc[pos[k]] += 2.0
                exits += 1
        out = cr.finish(C, P, NAMES[v], v, False,
                        "只在 3/6/9/12 月持有 S&P 500 12-1 动量%s；空仓月收益 0；平仓换手已补记"
                        % ("赢家十分位多、等额 SPY 空" if v.endswith("b") else "十分位等权多空"),
                        extra={"active_months": int(sum(active)), "exit_events": exits})
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"])
