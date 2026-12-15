"""2026-12-15（claude，0445 PT）第五批：Alpha191 #184（r511）搬到时点 S&P 500（arXiv 2601.06499），十分位多空；
预注册救援 r511b（五分位）。规则见 PRE_REGISTER_r511.md。用法：python3 backtest_r511.py r511 [r511b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r511": "r511-sp500-alpha191-184-price-gap-correlation", "r511b": "r511b-sp500-alpha191-184-quintile"}
C, mem = xe.load_panel()
idx = C.index
col = {t: i for i, t in enumerate(C.columns)}
p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "open", "close"])
p = p[(p.date >= xe.LOAD_FROM) & (p.date <= idx[-1])]
OP, CL = (p.pivot(index="date", columns="ticker", values=c).reindex(index=idx, columns=C.columns).values for c in ("open", "close"))
GAP = OP - CL
Q = 10


def pick(d):
    F = d - 1
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[t] for t in m])
    g = GAP[F - 200:F + 1][:, ci]; c = CL[F - 200:F + 1][:, ci]
    ok = np.isfinite(g).all(axis=0) & np.isfinite(c).all(axis=0) & np.isfinite(C.values[d, ci])
    x = g[:-1]; y = c[1:]                      # (前一日 OPEN−CLOSE, 当日 CLOSE)，200 对
    xm = x - x.mean(axis=0); ym = y - y.mean(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = (xm * ym).sum(axis=0) / np.sqrt((xm ** 2).sum(axis=0) * (ym ** 2).sum(axis=0))
    names = [t for t, o in zip(m, ok) if o]
    cs = pd.Series(corr[ok], index=names); gs = pd.Series(g[-1][ok], index=names)
    s = cs.rank(pct=True) + gs.rank(pct=True)
    s = s.dropna()
    sr = s.rank(method="first")
    n = len(sr); k = int(n / Q)
    return list(sr[sr > n - k].index), list(sr[sr <= k].index)


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r511"]:
        Q = 5 if v.endswith("b") else 10
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        out = cr.finish(C, P, NAMES[v], v, False,
                        "Alpha191 #184 = RANK(CORR(前一日 OPEN−CLOSE, CLOSE, 200)) + RANK(OPEN−CLOSE)；最高 1/%d 多、最低 1/%d 空，等权月调（原文市值加权）" % (Q, Q))
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"], "| leg", round(out["avg_leg_size"], 1))
