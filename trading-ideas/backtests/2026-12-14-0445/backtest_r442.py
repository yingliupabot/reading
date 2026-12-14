"""2026-12-14（claude，0445 PT）第三批：r442 收益加速度 Γ（Ardila, Forro & Sornette），S&P 500 十分位多空；
预注册救援 r442b（1 个月实施延迟）。规则见 PRE_REGISTER_r442.md。用法：python3 backtest_r442.py r442 [r442b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr
from backtest_r438_r440 import C, mem, idx, Cv, universe, sort_pick

NAMES = {"r442": "r442-sp500-return-acceleration", "r442b": "r442b-sp500-return-acceleration-1m-delay"}
DELAY = 0


def pick(d):
    F = d - 1
    G = F - DELAY
    ci, names = universe(F, 252 + DELAY)
    a = Cv[G, ci] / Cv[G - 126, ci] - 1 - (Cv[G - 126, ci] / Cv[G - 252, ci] - 1)
    return sort_pick(a, names, 10, low_long=False)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r442"]:
        DELAY = 0 if v == "r442" else 21
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        out = cr.finish(C, P, NAMES[v], v, False,
                        "加速度 = 近 126 日收益 − 之前 126 日收益%s，最高十分位多、最低十分位空，等权" % ("（延迟 21 日）" if DELAY else ""))
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"])
