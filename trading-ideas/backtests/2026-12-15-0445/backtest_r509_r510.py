"""2026-12-15（claude，0445 PT）第四批：Alpha191 #046（r509）、#049（r510）搬到时点 S&P 500（arXiv 2601.06499），十分位多空；
预注册救援 b 版（五分位）。规则见 PRE_REGISTER_r509.md / r510.md。用法：python3 backtest_r509_r510.py r509 [r509b r510 r510b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r509": "r509-sp500-alpha191-046-mean-reversion-ratio", "r509b": "r509b-sp500-alpha191-046-quintile",
         "r510": "r510-sp500-alpha191-049-downward-pressure-ratio", "r510b": "r510b-sp500-alpha191-049-quintile"}
C, mem = xe.load_panel()
idx = C.index
col = {t: i for i, t in enumerate(C.columns)}
p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "close", "high", "low"])
p = p[(p.date >= xe.LOAD_FROM) & (p.date <= idx[-1])]
CL, HI, LO = (p.pivot(index="date", columns="ticker", values=c).reindex(index=idx, columns=C.columns).values
              for c in ("close", "high", "low"))
Q, SIG = 10, None


def s046(F, ci):
    x = CL[F - 23:F + 1][:, ci]
    m = sum(x[-k:].mean(axis=0) for k in (3, 6, 12, 24)) / 4
    return m / x[-1]


def s049(F, ci):
    h = HI[F - 12:F + 1][:, ci]; l = LO[F - 12:F + 1][:, ci]
    mid = h + l
    mv = np.maximum(np.abs(np.diff(h, axis=0)), np.abs(np.diff(l, axis=0)))
    up = mid[1:] >= mid[:-1]; dn = mid[1:] <= mid[:-1]
    a = np.where(up, 0.0, mv).sum(axis=0)       # 中点下降日的幅度和
    b = np.where(dn, 0.0, mv).sum(axis=0)       # 中点上升日的幅度和
    with np.errstate(invalid="ignore", divide="ignore"):
        return a / (a + b)


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    ok = np.isfinite(CL[F - 29:F + 1][:, ci]).all(axis=0) & np.isfinite(HI[F - 29:F + 1][:, ci]).all(axis=0) \
        & np.isfinite(LO[F - 29:F + 1][:, ci]).all(axis=0) & np.isfinite(C.values[d, ci])
    s = SIG(F, ci)
    ok &= np.isfinite(s)
    sr = pd.Series(s[ok], index=[t for t, o in zip(m, ok) if o]).rank(method="first")
    n = len(sr); k = int(n / Q)
    return list(sr[sr > n - k].index), list(sr[sr <= k].index)     # 最高多、最低空


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r509", "r510"]:
        Q = 5 if v.endswith("b") else 10
        SIG = s046 if v.startswith("r509") else s049
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        desc = ("Alpha191 #046 = (3/6/12/24 日均收盘价平均)/收盘价" if v.startswith("r509") else
                "Alpha191 #049 = 12 日中点下降日幅度和 / 两侧幅度和")
        out = cr.finish(C, P, NAMES[v], v, False, desc + "；最高 1/%d 多、最低 1/%d 空，等权月调（原文市值加权）" % (Q, Q))
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"], "| leg", round(out["avg_leg_size"], 1))
