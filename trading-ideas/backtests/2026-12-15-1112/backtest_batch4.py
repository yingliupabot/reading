"""2026-12-15 加挖轮第四批（claude）：Gayed & Bilello《Leverage for the Long Run》（SSRN 2741701，2016-03，Dow Award）
的杠杆轮动 LRS 及其 QuantConnect 实现、Nasdaq-100 延伸版（r568–r573）。规则见 PRE_REGISTER_batch4.md（跑前冻结）。"""
import sys
import numpy as np, pandas as pd
import lib, batch2_engine as E
from backtest_batch2 import base, run_rows, S0

FEE = 0.01   # 论文假设：杠杆年成本 1%


def lev(C, rf_d, src, L, name):
    r = C[src].pct_change(fill_method=None).fillna(0.0)
    syn = L * r - (L - 1) * rf_d.shift(1).fillna(0.0) - FEE / 252
    C[name] = (1 + syn).cumprod()
    return C


def lrs(NAME, src, L, note, sig=None, off=None):
    U = [src] + ([off] if off else [])
    C, rf_d, me_all, me = base(U)
    C = lev(C.copy(), rf_d, src, L, "LEV")
    sig = sig or src
    s = C[sig]; m = s.rolling(200).mean()
    idx = C.index
    s0 = idx.get_loc(idx[idx >= pd.Timestamp(S0)][0]) - 1
    rows, on = {}, None
    for i in range(s0, len(idx) - 1):
        now = bool(s.iloc[i] > m.iloc[i])
        if now != on:
            w = pd.Series(0.0, index=["LEV"] + ([off] if off else []))
            if now:
                w["LEV"] = 1.0
            elif off:
                w[off] = 1.0
            rows[idx[i]] = w
            on = now
    return run_rows(rows, C, rf_d, NAME, note, freq="D")


def r568():
    return lrs("r568-gayed-bilello-lrs-spy-1p25x", "SPY", 1.25,
               "SPY 收盘 > 200 日均线持 1.25 倍 SPY（日再平衡合成：1.25×SPY − 0.25×RF − 1%/年），否则现金（T-bill）；日频，信号日次日收盘成交")


def r569():
    return lrs("r569-gayed-bilello-lrs-spy-2x", "SPY", 2.0,
               "SPY 收盘 > 200 日均线持 2 倍 SPY（合成：2×SPY − RF − 1%/年），否则现金；日频")


def r570():
    return lrs("r570-gayed-bilello-lrs-spy-3x", "SPY", 3.0,
               "SPY 收盘 > 200 日均线持 3 倍 SPY（合成：3×SPY − 2×RF − 1%/年），否则现金；日频")


def r571():
    return lrs("r571-quantconnect-lrs-sso-own-sma-shy", "SPY", 2.0,
               "QuantConnect 策略库实现：2 倍 SPY（合成）自身收盘 > 其 200 日均线持有，否则 SHY；日频",
               sig="LEV", off="SHY")


def r572():
    return lrs("r572-lrs-ext-qqq-2x", "QQQ", 2.0,
               "延伸（论文只做 S&P 500）：QQQ 收盘 > 200 日均线持 2 倍 QQQ（合成），否则现金；日频")


def r573():
    return lrs("r573-lrs-ext-qqq-3x", "QQQ", 3.0,
               "延伸（论文只做 S&P 500）：QQQ 收盘 > 200 日均线持 3 倍 QQQ（合成），否则现金；日频")


REG = {k: globals()[k] for k in ["r568", "r569", "r570", "r571", "r572", "r573"]}


def main(keys):
    rows = []
    for k in keys:
        out = REG[k]()
        f, h, sg = out["full"], out["holdout"], out["segments"]
        rows.append(dict(key=k, tier=out["tier"], t=f["t_gate"], alpha=f["alpha_annual"], beta=f["beta"],
                         ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sharpe=sg["holdout"]["sharpe"],
                         t10=out["cost_sensitivity"]["10bps"]["t_gate"], tier10=out["cost_sensitivity"]["10bps"]["tier"],
                         legs=out["leg_trades"], mdd=sg["full"].get("max_dd")))
    df = pd.DataFrame(rows)
    df.to_csv("screen_summary_batch4%s.csv" % ("" if len(keys) == len(REG) else "_" + "_".join(keys)), index=False)
    print(df.round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:] or list(REG))
