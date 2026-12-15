"""2026-12-15 加挖轮抢救（claude）：r544b、r558b、r559b，规则见 PRE_REGISTER_rescue.md。"""
import sys
import numpy as np, pandas as pd
import lib, batch2_engine as E
from backtest_batch2 import base, sma, vol, run_rows, S0
from backtest_batch3 import add_tqqq


def r544b():
    U = ["QQQ", "GLD", "IEF"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        q = [t for t in U if C.loc[d, t] > sma(C, t, d, 200)]
        w = pd.Series(0.0, index=U)
        if q:
            iv = 1 / vol(C, q, d, 60); w[q] = iv / iv.sum()
        rows[d] = w
    return run_rows(rows, C, rf_d, "r544b-schwoerer-rpm-ief-rescue",
                    "r544 抢救：TLT 换 IEF，其余同 r544（QQQ/GLD/IEF 高于 200 日均线者 60 日逆波动加权，都不入选持现金；月调）")


def r558b():
    U = ["SPY", "IEF", "GLD"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        iv = 1 / vol(C, U, d, 63)
        b = iv / iv.sum()
        tr = pd.Series({t: float(np.clip((C.loc[d, t] / sma(C, t, d, 200) - 1) / 0.05, -1, 1)) for t in U})
        rows[d] = b * (0.5 + 0.5 * tr)
    return run_rows(rows, C, rf_d, "r558b-rp3-trend-tilted-ief-rescue",
                    "r558 抢救：TLT 换 IEF，其余同 r558")


def r559b():
    U = ["SPY", "QQQ"]
    C, rf_d, me_all, me = base(U)
    C = add_tqqq(C, rf_d)
    idx = C.index
    s200 = C["SPY"].rolling(200).mean(); q200 = C["QQQ"].rolling(200).mean()
    mem = np.asarray(lib.month_end_mask(idx))
    s0 = idx.get_loc(idx[idx >= pd.Timestamp(S0)][0]) - 1
    on = None; rows = {}
    for i in range(s0, len(idx) - 1):
        sp, qq = C["SPY"].iloc[i], C["QQQ"].iloc[i]
        up = sp > 1.04 * s200.iloc[i] and qq >= 0.97 * q200.iloc[i]
        dn = sp < 0.97 * s200.iloc[i] or qq < 0.97 * q200.iloc[i]
        prev = on
        if on is None:
            on = bool(up)
        elif up:
            on = True
        elif dn:
            on = False
        if on != prev or mem[i]:
            rows[idx[i]] = pd.Series({"TQQQ_SYN": 0.6 if on else 0.0})
    return run_rows(rows, C, rf_d, "r559b-tqqq-dual-gate-cash-rescue",
                    "r559 抢救：TLT 全换现金（进攻 60% 合成 TQQQ + 40% 现金，防守 100% 现金），双门规则同 r559；日频", freq="D")


REG = {"r544b": r544b, "r558b": r558b, "r559b": r559b}
if __name__ == "__main__":
    for k in sys.argv[1:] or list(REG):
        o = REG[k](); f, h = o["full"], o["holdout"]
        print(k, o["tier"], "t=%.2f a=%.3f b=%.2f | ho a=%.3f t=%.2f sh=%.2f | t10=%.2f %s legs=%d" % (
            f["t_gate"], f["alpha_annual"], f["beta"], h["alpha_annual"], h["t_gate"], o["segments"]["holdout"]["sharpe"],
            o["cost_sensitivity"]["10bps"]["t_gate"], o["cost_sensitivity"]["10bps"]["tier"], o["leg_trades"]))
